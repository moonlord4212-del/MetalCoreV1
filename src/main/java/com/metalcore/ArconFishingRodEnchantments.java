package com.metalcore;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.IntSupplier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import com.metalcore.mixin.FishingHookAccessor;

/** Server-side lifecycle and synchronized timing for Arcon multi-bobber fishing rigs. */
@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID)
public final class ArconFishingRodEnchantments {
    private static final double BOBBER_SPACING = 0.35D;
    private static final Map<UUID, Rig> RIGS_BY_MASTER = new HashMap<>();
    private static final Map<UUID, Rig> RIGS_BY_HOOK = new HashMap<>();
    private static final Map<UUID, Rig> RIGS_BY_PLAYER = new HashMap<>();

    private static final class Rig {
        private final UUID ownerId;
        private final FishingHook master;
        private final List<FishingHook> hooks;

        private Rig(ServerPlayer owner, FishingHook master, List<FishingHook> hooks) {
            this.ownerId = owner.getUUID();
            this.master = master;
            this.hooks = hooks;
        }
    }

    private ArconFishingRodEnchantments() {}

    /** Called after vanilla has created the first bobber for a cast. */
    public static void spawnAdditionalBobbers(Level level, Player player, InteractionHand hand) {
        if (level.isClientSide || !(level instanceof ServerLevel serverLevel)
                || !(player instanceof ServerPlayer serverPlayer) || player.fishing == null) return;

        ItemStack rod = player.getItemInHand(hand);
        int bobberCount = bobberCount(rod);
        if (bobberCount <= 1) return;

        FishingHook master = player.fishing;
        if (RIGS_BY_MASTER.containsKey(master.getUUID())) return;

        int luck = EnchantmentHelper.getFishingLuckBonus(rod);
        int lure = EnchantmentHelper.getFishingSpeedBonus(rod);
        Vec3 look = player.getLookAngle();
        Vec3 right = new Vec3(look.z, 0.0D, -look.x);
        if (right.lengthSqr() < 1.0E-6D) right = new Vec3(1.0D, 0.0D, 0.0D);
        else right = right.normalize();

        List<FishingHook> hooks = new ArrayList<>(bobberCount);
        hooks.add(master);
        double center = (bobberCount - 1) / 2.0D;

        for (int index = 0; index < bobberCount; index++) {
            FishingHook hook;
            if (index == 0) {
                hook = master;
            } else {
                hook = new FishingHook(player, serverLevel, luck, lure);
                if (!serverLevel.addFreshEntity(hook)) {
                    hook.discard();
                    continue;
                }
                hooks.add(hook);
            }

            double lateralOffset = (index - center) * BOBBER_SPACING;
            hook.setPos(hook.getX() + right.x * lateralOffset,
                    hook.getY(), hook.getZ() + right.z * lateralOffset);
        }

        // FishingHook's constructor assigns Player.fishing; keep vanilla's first hook as the master.
        player.fishing = master;
        if (hooks.size() <= 1) return;

        Rig rig = new Rig(serverPlayer, master, hooks);
        RIGS_BY_MASTER.put(master.getUUID(), rig);
        RIGS_BY_PLAYER.put(serverPlayer.getUUID(), rig);
        for (FishingHook hook : hooks) RIGS_BY_HOOK.put(hook.getUUID(), rig);
    }

    /** Copies the master bite state immediately before a secondary hook ticks. */
    public static void synchronizeBeforeTick(FishingHook hook) {
        Rig rig = RIGS_BY_HOOK.get(hook.getUUID());
        if (rig == null || hook == rig.master) return;
        if (rig.master.isRemoved() || !rig.master.isAlive()) {
            cleanupRig(rig, true);
            return;
        }
        copyBiteState(rig.master, hook);
    }

    /** Propagates a master tick's new bite state to every secondary hook. */
    public static void synchronizeAfterTick(FishingHook hook) {
        Rig rig = RIGS_BY_MASTER.get(hook.getUUID());
        if (rig == null) return;
        if (rig.master.isRemoved() || !rig.master.isAlive()) {
            cleanupRig(rig, true);
            return;
        }
        for (FishingHook secondary : rig.hooks) {
            if (secondary != rig.master && !secondary.isRemoved()) {
                copyBiteState(rig.master, secondary);
            }
        }
    }

    /** Retrieves every active bobber through vanilla logic and returns their combined rod damage. */
    public static int retrieveRig(FishingHook master, ItemStack rod) {
        Rig rig = RIGS_BY_MASTER.get(master.getUUID());
        if (rig == null) return master.retrieve(rod);

        unregisterRig(rig);
        List<IntSupplier> retrievals = new ArrayList<>(rig.hooks.size());
        for (FishingHook hook : rig.hooks) {
            if (!hook.isRemoved()) retrievals.add(() -> hook.retrieve(rod));
        }
        int totalRodDamage = FishingBobberCount.retrieveAndSum(retrievals.toArray(IntSupplier[]::new));

        Player owner = master.getPlayerOwner();
        if (owner != null && owner.fishing == master) owner.fishing = null;
        return totalRodDamage;
    }

    @SubscribeEvent
    public static void onPlayerLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        cleanupPlayer(event.getEntity());
    }

    public static void cleanupPlayer(Player player) {
        Rig rig = RIGS_BY_PLAYER.get(player.getUUID());
        if (rig != null) cleanupRig(rig, true);
    }

    private static int bobberCount(ItemStack rod) {
        double catalogueValue = 1.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(rod).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("fishing_rod")
                    && arcon.spec().effect().equals("multi_bobber")) {
                catalogueValue = Math.max(catalogueValue, arcon.spec().value(entry.getValue()));
            }
        }
        return FishingBobberCount.clamp((int) Math.round(catalogueValue));
    }

    private static void copyBiteState(FishingHook source, FishingHook target) {
        FishingHookAccessor sourceAccess = (FishingHookAccessor) (Object) source;
        FishingHookAccessor targetAccess = (FishingHookAccessor) (Object) target;

        targetAccess.arcon$setTimeUntilLured(sourceAccess.arcon$getTimeUntilLured());
        targetAccess.arcon$setTimeUntilHooked(sourceAccess.arcon$getTimeUntilHooked());
        targetAccess.arcon$setNibble(sourceAccess.arcon$getNibble());
        targetAccess.arcon$setBiting(sourceAccess.arcon$isBiting());
        targetAccess.arcon$setFishAngle(sourceAccess.arcon$getFishAngle());
        target.getEntityData().set(FishingHookAccessor.arcon$getDataBiting(), sourceAccess.arcon$isBiting());
    }

    private static void cleanupRig(Rig rig, boolean discardHooks) {
        unregisterRig(rig);
        if (discardHooks) {
            for (FishingHook hook : rig.hooks) {
                if (!hook.isRemoved()) hook.discard();
            }
        }
        Player owner = rig.master.getPlayerOwner();
        if (owner != null && owner.fishing == rig.master) owner.fishing = null;
    }

    private static void unregisterRig(Rig rig) {
        RIGS_BY_MASTER.remove(rig.master.getUUID(), rig);
        RIGS_BY_PLAYER.remove(rig.ownerId, rig);
        for (FishingHook hook : rig.hooks) RIGS_BY_HOOK.remove(hook.getUUID(), rig);
    }
}
