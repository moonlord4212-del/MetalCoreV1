package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for the approved shears enchantments. */
public final class ArconShearsEnchantments {
    private static final int MAX_CLEARED_LEAVES = 64;
    private static final ThreadLocal<Boolean> BUSH_CUTTER_GUARD = ThreadLocal.withInitial(() -> false);

    private ArconShearsEnchantments() {}

    public static float modifyBreakSpeed(ItemStack tool, BlockState state, float speed) {
        return speed;
    }

    public static List<ItemStack> modifyDrops(Object target, Player player, ItemStack tool,
                                               Level level, BlockPos pos, List<ItemStack> original) {
        List<ItemStack> result = new ArrayList<>(original);
        result.addAll(bonusDrops(level.getBlockState(pos), original, tool, level));
        return result;
    }

    public static boolean shouldDamageShears(ItemStack tool, net.minecraft.world.entity.LivingEntity user) {
        // The approved shears set has no durability-saving enchantment.
        return true;
    }

    public static boolean hasBushCutter(ItemStack tool) {
        return level(tool, "leaf_clear") > 0;
    }

    public static boolean isShears(ItemStack tool) {
        return !tool.isEmpty() && tool.getItem() instanceof ShearsItem;
    }

    public static List<ItemStack> bonusDrops(BlockState state, List<ItemStack> original,
                                              ItemStack tool, Level level) {
        if (level.isClientSide || !isShears(tool) || original.isEmpty()) return List.of();
        double abundant = value(tool, "shear_yield");
        double foliage = value(tool, "vegetation_yield");
        if (abundant <= 0.0D && foliage <= 0.0D) return List.of();

        List<ItemStack> bonus = new ArrayList<>();
        boolean vegetation = isVegetation(state);
        for (ItemStack drop : original) {
            if (drop.isEmpty()) continue;
            double percent = abundant + (vegetation ? foliage : 0.0D);
            int extra = bonusCount(drop.getCount(), percent, level);
            if (extra > 0) bonus.add(drop.copyWithCount(extra));
        }
        return bonus;
    }

    public static void clearConnectedLeaves(Level level, BlockPos origin, boolean includeOrigin) {
        if (level.isClientSide || BUSH_CUTTER_GUARD.get()) return;
        Queue<BlockPos> queue = new ArrayDeque<>();
        Set<Long> visited = new HashSet<>();
        if (includeOrigin && level.getBlockState(origin).is(BlockTags.LEAVES)
                && !isPlayerPlaced(level, origin)) {
            queue.add(origin.immutable());
            visited.add(origin.asLong());
        } else {
            for (int x = -1; x <= 1; x++) {
                for (int y = -1; y <= 1; y++) {
                    for (int z = -1; z <= 1; z++) {
                        if (x == 0 && y == 0 && z == 0) continue;
                        BlockPos next = origin.offset(x, y, z);
                        if (!level.hasChunkAt(next) || !level.getBlockState(next).is(BlockTags.LEAVES)
                                || isPlayerPlaced(level, next) || !visited.add(next.asLong())) continue;
                        queue.add(next.immutable());
                        if (visited.size() >= MAX_CLEARED_LEAVES) break;
                    }
                    if (visited.size() >= MAX_CLEARED_LEAVES) break;
                }
                if (visited.size() >= MAX_CLEARED_LEAVES) break;
            }
        }

        BUSH_CUTTER_GUARD.set(true);
        try {
            while (!queue.isEmpty() && visited.size() <= MAX_CLEARED_LEAVES) {
                BlockPos current = queue.remove();
                if (level.hasChunkAt(current) && level.getBlockState(current).is(BlockTags.LEAVES)) {
                    level.destroyBlock(current, false);
                    ArconPlacedWoodData.clearPlayerPlaced(level, current);
                }
                for (int x = -1; x <= 1 && visited.size() < MAX_CLEARED_LEAVES; x++) {
                    for (int y = -1; y <= 1 && visited.size() < MAX_CLEARED_LEAVES; y++) {
                        for (int z = -1; z <= 1 && visited.size() < MAX_CLEARED_LEAVES; z++) {
                            if (x == 0 && y == 0 && z == 0) continue;
                            BlockPos next = current.offset(x, y, z);
                            if (!level.hasChunkAt(next) || !level.getBlockState(next).is(BlockTags.LEAVES)
                                    || isPlayerPlaced(level, next) || !visited.add(next.asLong())) continue;
                            queue.add(next.immutable());
                        }
                    }
                }
            }
        } finally {
            BUSH_CUTTER_GUARD.set(false);
        }
    }

    private static boolean isPlayerPlaced(Level level, BlockPos pos) {
        return level instanceof net.minecraft.server.level.ServerLevel server
                && ArconPlacedWoodData.isPlayerPlaced(server, pos);
    }

    private static boolean isVegetation(BlockState state) {
        if (state.is(BlockTags.LEAVES) || state.is(BlockTags.FLOWERS)
                || state.is(BlockTags.SAPLINGS) || state.is(BlockTags.CROPS)) return true;
        var key = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        if (key == null) return false;
        String path = key.getPath();
        return path.contains("vine") || path.contains("flower") || path.contains("mushroom")
                || path.endsWith("_grass") || path.endsWith("_fern") || path.endsWith("_roots")
                || path.equals("dead_bush") || path.equals("sugar_cane") || path.equals("cactus")
                || path.equals("bamboo") || path.equals("kelp") || path.equals("seagrass");
    }

    private static int bonusCount(int count, double percent, Level level) {
        double expected = count * Math.max(0.0D, Math.min(200.0D, percent)) / 100.0D;
        int whole = (int) expected;
        if (level.random.nextDouble() < expected - whole) whole++;
        return whole;
    }

    private static int level(ItemStack tool, String effect) {
        int result = 0;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("shears")
                    && arcon.spec().effect().equals(effect)) {
                result = Math.max(result, entry.getValue());
            }
        }
        return result;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("shears")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }
}
