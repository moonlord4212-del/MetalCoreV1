package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/** Runtime effects for Arcon's explicit axe enchantment category. */
public final class ArconAxeEnchantments {
    private record LeafNode(BlockPos pos, int distance) {}
    private static final ThreadLocal<Boolean> TREE_GUARD = ThreadLocal.withInitial(() -> false);
    private ArconAxeEnchantments() {}

    public static boolean shouldDamageAxe(ItemStack tool, LivingEntity user) {
        if (tool.isEmpty() || !(tool.getItem() instanceof AxeItem)) return true;
        double save = Math.max(0.0D, Math.min(100.0D, value(tool, "durability_save")));
        return save <= 0.0D || user.getRandom().nextFloat() >= save / 100.0D;
    }

    public static List<ItemStack> modifyDrops(List<ItemStack> original, Player player, BlockState state) {
        ItemStack tool = player.getMainHandItem();
        if (player.level().isClientSide || tool.isEmpty() || !(tool.getItem() instanceof AxeItem)
                || original.isEmpty() || !state.is(BlockTags.LOGS)) return original;
        if (chance(tool, "wood_yield", player)) {
            for (ItemStack drop : new ArrayList<>(original)) {
                if (drop.is(state.getBlock().asItem())) {
                    original.add(drop.copyWithCount(1));
                    break;
                }
            }
        }
        if (chance(tool, "bark_yield", player)) original.add(new ItemStack(ModItems.get("bark").get()));
        return original;
    }

    public static void applyTreeEffects(ServerPlayer player, BlockPos start, BlockState origin) {
        ItemStack tool = player.getMainHandItem();
        if (TREE_GUARD.get() || tool.isEmpty() || !(tool.getItem() instanceof AxeItem)
                || !origin.is(BlockTags.LOGS)) return;
        int extraLogs = (int) Math.max(0.0D, Math.min(10.0D, value(tool, "tree_fell")));
        boolean clearLeaves = value(tool, "leaf_clear") > 0.0D;
        if (extraLogs == 0 && !clearLeaves) return;
        Level level = player.level();
        List<BlockPos> logs = collectConnectedLogs(level, start, extraLogs);
        List<BlockPos> leaves = clearLeaves ? collectConnectedLeaves(level, logs) : List.of();
        TREE_GUARD.set(true);
        try {
            for (BlockPos log : logs) {
                if (!log.equals(start) && level.hasChunkAt(log)) player.gameMode.destroyBlock(log);
            }
            for (BlockPos leaf : leaves) {
                if (level.hasChunkAt(leaf) && level.getBlockState(leaf).is(BlockTags.LEAVES)) {
                    level.destroyBlock(leaf, false);
                }
            }
        } finally {
            TREE_GUARD.set(false);
        }
    }

    private static List<BlockPos> collectConnectedLogs(Level level, BlockPos start, int maxAdditional) {
        List<BlockPos> result = new ArrayList<>();
        Queue<BlockPos> queue = new ArrayDeque<>();
        Set<BlockPos> visited = new HashSet<>();
        BlockPos root = start.immutable();
        queue.add(root);
        visited.add(root);
        while (!queue.isEmpty() && result.size() <= maxAdditional) {
            BlockPos current = queue.remove();
            result.add(current);
            if (result.size() > maxAdditional) break;
            for (Direction direction : Direction.values()) {
                BlockPos next = current.relative(direction);
                if (visited.contains(next) || !level.hasChunkAt(next)) continue;
                if (level.getBlockState(next).is(BlockTags.LOGS)) {
                    BlockPos immutable = next.immutable();
                    visited.add(immutable);
                    queue.add(immutable);
                }
            }
        }
        return result;
    }

    private static List<BlockPos> collectConnectedLeaves(Level level, List<BlockPos> logs) {
        List<BlockPos> result = new ArrayList<>();
        Queue<LeafNode> queue = new ArrayDeque<>();
        Map<BlockPos, Integer> visited = new HashMap<>();
        for (BlockPos log : logs) for (Direction direction : Direction.values()) {
            BlockPos next = log.relative(direction);
            if (!level.hasChunkAt(next) || !level.getBlockState(next).is(BlockTags.LEAVES)) continue;
            BlockPos immutable = next.immutable();
            if (visited.putIfAbsent(immutable, 1) == null) queue.add(new LeafNode(immutable, 1));
        }
        while (!queue.isEmpty()) {
            LeafNode node = queue.remove();
            result.add(node.pos());
            if (node.distance() >= 6) continue;
            for (Direction direction : Direction.values()) {
                BlockPos next = node.pos().relative(direction);
                if (!level.hasChunkAt(next) || !level.getBlockState(next).is(BlockTags.LEAVES)) continue;
                BlockPos immutable = next.immutable();
                if (visited.putIfAbsent(immutable, node.distance() + 1) == null) {
                    queue.add(new LeafNode(immutable, node.distance() + 1));
                }
            }
        }
        return result;
    }

    private static boolean chance(ItemStack tool, String effect, Player player) {
        double percent = Math.max(0.0D, Math.min(100.0D, value(tool, effect)));
        return percent > 0.0D && player.getRandom().nextFloat() < percent / 100.0D;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("axe")
                    && arcon.spec().effect().equals(effect)) total += arcon.spec().value(entry.getValue());
        }
        return total;
    }
}
