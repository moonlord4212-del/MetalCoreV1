package com.metalcore;

import com.metalcore.mixin.FishingHookAccessor;

import java.util.List;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.FishingRodItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.registries.RegistryObject;

/** Runtime for the approved synchronized Multi-Bobber Rig. */
public final class ArconFishingRodEnchantments {
    private static final String GROUP_KEY = "arcon_multi_bobber_group";
    private static final double GROUP_SEARCH_RADIUS = 64.0D;
    private static final double BOBBER_SPACING = 0.10D;

    private ArconFishingRodEnchantments() {}

    private static int level(ItemStack rod, String id) {
        RegistryObject<Enchantment> holder = ModEnchantments.get(id);
        return rod.isEmpty() || holder == null ? 0
                : EnchantmentHelper.getItemEnchantmentLevel(holder.get(), rod);
    }

    private static double value(ItemStack rod, String id) {
        int enchantmentLevel = level(rod, id);
        RegistryObject<Enchantment> holder = ModEnchantments.get(id);
        if (enchantmentLevel <= 0 || holder == null
                || !(holder.get() instanceof ArconEnchantment arcon)) return 0.0D;
        return arcon.spec().value(enchantmentLevel);
    }

    /**
     * Returns null for ordinary vanilla handling. The client keeps vanilla's
     * sound/hand animation path; the server owns the complete multi-hook group.
     */
    public static InteractionResultHolder<ItemStack> tryUse(Level level, Player player, InteractionHand hand) {
        if (level.isClientSide) return null;
        ItemStack rod = player.getItemInHand(hand);
        if (rod.isEmpty() || !(rod.getItem() instanceof FishingRodItem)) return null;

        CompoundTag playerData = player.getPersistentData();
        if (playerData.hasUUID(GROUP_KEY)) {
            UUID groupId = playerData.getUUID(GROUP_KEY);
            List<FishingHook> hooks = findGroupHooks(player, groupId);
            if (!hooks.isEmpty()) {
                synchronizeGroupBite(hooks);
                int rodDamage = 0;
                for (FishingHook hook : hooks) {
                    rodDamage = Math.max(rodDamage, hook.retrieve(rod));
                }
                rod.hurtAndBreak(rodDamage, player, owner -> owner.broadcastBreakEvent(hand));
                playerData.remove(GROUP_KEY);
                level.playSound((Player) null, player.getX(), player.getY(), player.getZ(),
                        SoundEvents.FISHING_BOBBER_RETRIEVE, SoundSource.NEUTRAL, 1.0F,
                        0.4F / (level.getRandom().nextFloat() * 0.4F + 0.8F));
                player.gameEvent(GameEvent.ITEM_INTERACT_FINISH);
                return InteractionResultHolder.sidedSuccess(rod, level.isClientSide);
            }

            playerData.remove(GROUP_KEY);
            if (player.fishing != null && hasGroup(player.fishing, groupId)) {
                player.fishing = null;
            }
        }

        // Preserve vanilla retrieval if a normal single bobber is already active.
        if (player.fishing != null) return null;

        int rigLevel = level(rod, "multi_bobber_rig");
        if (rigLevel <= 0) return null;
        int bobberCount = (int) Math.round(value(rod, "multi_bobber_rig"));
        bobberCount = Math.max(2, Math.min(14, bobberCount));

        int lure = EnchantmentHelper.getFishingSpeedBonus(rod);
        int luck = EnchantmentHelper.getFishingLuckBonus(rod);
        UUID groupId = UUID.randomUUID();
        Vec3 look = player.getLookAngle();
        Vec3 right = new Vec3(-look.z, 0.0D, look.x);
        right = right.lengthSqr() > 1.0E-8D ? right.normalize() : new Vec3(1.0D, 0.0D, 0.0D);

        FishingHook primary = null;
        for (int index = 0; index < bobberCount; index++) {
            FishingHook hook = new FishingHook(player, level, luck, lure);
            hook.getPersistentData().putUUID(GROUP_KEY, groupId);
            double offset = (index - (bobberCount - 1) / 2.0D) * BOBBER_SPACING;
            hook.setPos(hook.getX() + right.x * offset, hook.getY(), hook.getZ() + right.z * offset);
            if (level.addFreshEntity(hook) && primary == null) primary = hook;
        }

        if (primary == null) {
            player.fishing = null;
            return null;
        }

        playerData.putUUID(GROUP_KEY, groupId);
        player.fishing = primary;
        level.playSound((Player) null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.FISHING_BOBBER_THROW, SoundSource.NEUTRAL, 0.5F,
                0.4F / (level.getRandom().nextFloat() * 0.4F + 0.8F));
        player.awardStat(Stats.ITEM_USED.get(rod.getItem()));
        player.gameEvent(GameEvent.ITEM_INTERACT_START);
        return InteractionResultHolder.sidedSuccess(rod, level.isClientSide);
    }

    /** Applies the approved percentage bonus to vanilla fishing XP. */
    public static int modifyFishingExperience(ItemStack rod, int baseExperience) {
        int enchantmentLevel = level(rod, "experienced_fisher");
        if (enchantmentLevel <= 0 || baseExperience <= 0) return baseExperience;
        double bonusPercent = value(rod, "experienced_fisher");
        return Math.max(baseExperience,
                (int) Math.round(baseExperience * (1.0D + bonusPercent / 100.0D)));
    }

    /**
     * Double Hook scales a fish catch to the enchantment level, capped at
     * ten fish from each bobber. Non-fish loot is left untouched.
     */
    public static ItemStack modifyFishingCatch(ItemStack rod, ItemStack caught) {
        if (caught.isEmpty() || !isFish(caught)) return caught;
        int enchantmentLevel = Math.max(0, Math.min(10, level(rod, "double_hook")));
        if (enchantmentLevel <= 0) return caught;
        ItemStack result = caught.copy();
        result.setCount(Math.min(10, caught.getCount() * enchantmentLevel));
        return result;
    }

    private static boolean isFish(ItemStack stack) {
        return stack.is(net.minecraft.world.item.Items.COD)
                || stack.is(net.minecraft.world.item.Items.SALMON)
                || stack.is(net.minecraft.world.item.Items.TROPICAL_FISH)
                || stack.is(net.minecraft.world.item.Items.PUFFERFISH);
    }

    /** Called after each server-side hook tick; the first bite starts one shared timer. */
    public static void synchronizeBite(FishingHook source) {
        if (source.level().isClientSide) return;
        UUID groupId = groupId(source);
        Player owner = source.getPlayerOwner();
        if (groupId == null || owner == null) return;
        synchronizeGroupBite(findGroupHooks(owner, groupId));
    }

    private static void synchronizeGroupBite(List<FishingHook> hooks) {
        int remaining = 0;
        for (FishingHook hook : hooks) {
            remaining = Math.max(remaining, ((FishingHookAccessor) hook).arcon$getNibble());
        }
        if (remaining <= 0) return;

        var biting = FishingHookAccessor.arcon$getDataBiting();
        for (FishingHook hook : hooks) {
            FishingHookAccessor accessor = (FishingHookAccessor) hook;
            if (accessor.arcon$getNibble() != remaining) accessor.arcon$setNibble(remaining);
            if (!hook.getEntityData().get(biting)) hook.getEntityData().set(biting, true);
        }
    }

    /** Keep Player.fishing pointed at a live group member after any bobber is removed. */
    public static void onHookRemoved(FishingHook removed) {
        Player owner = removed.getPlayerOwner();
        if (owner == null) return;

        UUID groupId = groupId(removed);
        List<FishingHook> remaining = groupId == null
                ? findOwnedHooks(owner) : findGroupHooks(owner, groupId);
        if (!remaining.isEmpty()) {
            owner.fishing = remaining.get(0);
            return;
        }

        if (groupId != null && !owner.level().isClientSide) {
            CompoundTag playerData = owner.getPersistentData();
            if (playerData.hasUUID(GROUP_KEY) && groupId.equals(playerData.getUUID(GROUP_KEY))) {
                playerData.remove(GROUP_KEY);
            }
        }
        if (owner.fishing != null && owner.fishing.isRemoved()) owner.fishing = null;
    }

    private static UUID groupId(FishingHook hook) {
        CompoundTag data = hook.getPersistentData();
        return data.hasUUID(GROUP_KEY) ? data.getUUID(GROUP_KEY) : null;
    }

    private static boolean hasGroup(FishingHook hook, UUID groupId) {
        UUID current = groupId(hook);
        return current != null && current.equals(groupId);
    }

    private static List<FishingHook> findGroupHooks(Player player, UUID groupId) {
        return player.level().getEntitiesOfClass(FishingHook.class,
                player.getBoundingBox().inflate(GROUP_SEARCH_RADIUS),
                hook -> !hook.isRemoved() && hook.getPlayerOwner() == player && hasGroup(hook, groupId));
    }

    /** Client-side entity data is not used as the group registry, so restore any surviving owner hook. */
    private static List<FishingHook> findOwnedHooks(Player player) {
        return player.level().getEntitiesOfClass(FishingHook.class,
                player.getBoundingBox().inflate(GROUP_SEARCH_RADIUS),
                hook -> !hook.isRemoved() && hook.getPlayerOwner() == player);
    }
}
