package com.metalcore;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraftforge.common.ToolActions;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for Arcon's explicit hoe enchantment category. */
public final class ArconHoeEnchantments {
    private static final ThreadLocal<Boolean> HARVEST_GUARD = ThreadLocal.withInitial(() -> false);
    private static final Map<UUID, List<PendingReplant>> PENDING_REPLANTS = new HashMap<>();

    private static final class PendingReplant {
        private final ServerLevel level;
        private final BlockPos pos;
        private final BlockState cropState;
        private final Item seed;
        private int ticks;

        private PendingReplant(ServerLevel level, BlockPos pos, BlockState cropState, Item seed) {
            this.level = level;
            this.pos = pos.immutable();
            this.cropState = cropState;
            this.seed = seed;
        }
    }

    private ArconHoeEnchantments() {}

    public static boolean hasAreaTilling(ItemStack tool) {
        return tool.getItem() instanceof HoeItem && value(tool, "till_area") > 0.0D;
    }

    public static void applyHarvestArea(ServerPlayer player, BlockPos origin, BlockState originState) {
        ItemStack tool = player.getMainHandItem();
        if (HARVEST_GUARD.get() || tool.isEmpty() || !(tool.getItem() instanceof HoeItem)
                || !(originState.getBlock() instanceof CropBlock crop) || !crop.isMaxAge(originState)) return;

        int size = areaSize(tool, "harvest_area");
        if (size <= 1) return;

        HARVEST_GUARD.set(true);
        try {
            for (BlockPos pos : area(origin, size)) {
                if (pos.equals(origin) || !player.level().hasChunkAt(pos)) continue;
                BlockState state = player.level().getBlockState(pos);
                if (state.getBlock() instanceof CropBlock nearbyCrop && nearbyCrop.isMaxAge(state)) {
                    player.gameMode.destroyBlock(pos);
                }
            }
        } finally {
            HARVEST_GUARD.set(false);
        }
    }

    public static List<ItemStack> modifyDrops(List<ItemStack> original, Player player, ItemStack tool,
                                               ServerLevel level, BlockPos pos, BlockState state) {
        if (tool.isEmpty() || !(tool.getItem() instanceof HoeItem)
                || !(state.getBlock() instanceof CropBlock crop) || !crop.isMaxAge(state)) return original;

        Item produce = produceItem(state);
        Item seed = seedItem(state);
        if (produce == Items.AIR || seed == Items.AIR) return original;

        List<ItemStack> result = new ArrayList<>(original);
        if (chance(tool, "crop_yield", player)) result.add(new ItemStack(produce));
        if (chance(tool, "seed_yield", player)) result.add(new ItemStack(seed));

        if (player instanceof ServerPlayer serverPlayer && chance(tool, "replant", player)) {
            PENDING_REPLANTS.computeIfAbsent(serverPlayer.getUUID(), ignored -> new ArrayList<>())
                    .add(new PendingReplant(level, pos, crop.defaultBlockState(), seed));
        }
        return result;
    }

    /** Replants harvested crops after the block-break operation has removed the original block. */
    public static void processPendingReplants(ServerPlayer player) {
        List<PendingReplant> pending = PENDING_REPLANTS.get(player.getUUID());
        if (pending == null) return;

        Iterator<PendingReplant> iterator = pending.iterator();
        while (iterator.hasNext()) {
            PendingReplant entry = iterator.next();
            if (entry.level != player.serverLevel() || ++entry.ticks > 40) {
                iterator.remove();
                continue;
            }
            if (!entry.level.hasChunkAt(entry.pos)) continue;
            if (!entry.level.isEmptyBlock(entry.pos)) {
                iterator.remove();
                continue;
            }
            if (!entry.cropState.canSurvive(entry.level, entry.pos)) {
                iterator.remove();
                continue;
            }
            if (consumeSeed(player, entry.seed)) {
                entry.level.setBlock(entry.pos, entry.cropState, 3);
                iterator.remove();
            }
        }
        if (pending.isEmpty()) PENDING_REPLANTS.remove(player.getUUID());
    }

    /** Adds the enchantment's growth chance to normal crop random ticks near its holder. */
    public static void applyGreenThumbGrowth(ServerLevel level, BlockPos pos, BlockState state,
                                             RandomSource random) {
        if (!(state.getBlock() instanceof CropBlock)) return;
        IntegerProperty ageProperty = null;
        for (var property : state.getProperties()) {
            if (property instanceof IntegerProperty integer && property.getName().equals("age")) {
                ageProperty = integer;
                break;
            }
        }
        if (ageProperty == null) return;

        int age = state.getValue(ageProperty);
        int maxAge = ageProperty.getPossibleValues().stream().mapToInt(Integer::intValue).max().orElse(age);
        if (age >= maxAge) return;

        double x = pos.getX() + 0.5D;
        double y = pos.getY() + 0.5D;
        double z = pos.getZ() + 0.5D;
        for (ServerPlayer player : level.players()) {
            if (player.distanceToSqr(x, y, z) > 64.0D) continue;
            double chance = value(player.getMainHandItem(), "crop_growth");
            if (chance <= 0.0D || random.nextDouble() * 100.0D >= chance) continue;
            level.setBlock(pos, state.setValue(ageProperty, age + 1), 2);
            return;
        }
    }

    /** Applies the 1x1 through 10x10 tilling square, charging durability once per use. */
    public static InteractionResult tillArea(UseOnContext context) {
        if (!(context.getPlayer() instanceof ServerPlayer player)) return InteractionResult.PASS;
        ItemStack tool = context.getItemInHand();
        Level level = context.getLevel();
        int size = areaSize(tool, "till_area");
        int changed = 0;

        for (BlockPos pos : area(context.getClickedPos(), size)) {
            if (!level.hasChunkAt(pos)) continue;
            BlockState state = level.getBlockState(pos);
            BlockState tilled = state.getToolModifiedState(
                    level, pos, player, tool, ToolActions.HOE_TILL);
            if (tilled == null) continue;
            level.playSound(null, pos, SoundEvents.HOE_TILL, SoundSource.BLOCKS, 1.0F, 1.0F);
            level.setBlock(pos, tilled, 11);
            changed++;
        }

        if (changed == 0) return InteractionResult.PASS;
        tool.hurtAndBreak(1, player, entity -> entity.broadcastBreakEvent(context.getHand()));
        return InteractionResult.SUCCESS;
    }

    private static List<BlockPos> area(BlockPos center, int size) {
        List<BlockPos> positions = new ArrayList<>(size * size);
        int start = -(size / 2);
        for (int x = start; x < start + size; x++) {
            for (int z = start; z < start + size; z++) {
                positions.add(center.offset(x, 0, z));
            }
        }
        return positions;
    }

    private static int areaSize(ItemStack tool, String effect) {
        return Math.max(1, Math.min(10, (int) Math.round(value(tool, effect))));
    }

    private static boolean chance(ItemStack tool, String effect, Player player) {
        double percent = Math.max(0.0D, Math.min(100.0D, value(tool, effect)));
        return percent > 0.0D && player.getRandom().nextDouble() * 100.0D < percent;
    }

    private static double value(ItemStack tool, String effect) {
        if (tool.isEmpty()) return 0.0D;
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("hoe")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }

    private static boolean consumeSeed(ServerPlayer player, Item seed) {
        for (int slot = 0; slot < player.getInventory().getContainerSize(); slot++) {
            ItemStack stack = player.getInventory().getItem(slot);
            if (!stack.is(seed) || stack.isEmpty()) continue;
            stack.shrink(1);
            if (stack.isEmpty()) player.getInventory().setItem(slot, ItemStack.EMPTY);
            return true;
        }
        return false;
    }

    private static Item produceItem(BlockState state) {
        String path = blockPath(state);
        return switch (path) {
            case "wheat" -> Items.WHEAT;
            case "carrots" -> Items.CARROT;
            case "potatoes" -> Items.POTATO;
            case "beetroots" -> Items.BEETROOT;
            default -> Items.AIR;
        };
    }

    private static Item seedItem(BlockState state) {
        String path = blockPath(state);
        return switch (path) {
            case "wheat" -> Items.WHEAT_SEEDS;
            case "carrots" -> Items.CARROT;
            case "potatoes" -> Items.POTATO;
            case "beetroots" -> Items.BEETROOT_SEEDS;
            default -> Items.AIR;
        };
    }

    private static String blockPath(BlockState state) {
        var key = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        return key == null ? "" : key.getPath();
    }
}
