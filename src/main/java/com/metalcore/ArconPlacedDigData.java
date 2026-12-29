package com.metalcore;

import java.util.ArrayDeque;
import java.util.HashSet;
import java.util.Queue;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.level.BlockEvent;

/** Tracks player-placed diggable blocks and performs bounded Earthmover clearing. */
public final class ArconPlacedDigData extends SavedData {
    private static final String DATA_KEY = "metalcore_player_placed_dig_blocks";
    private static final String POSITIONS_KEY = "positions";
    private static final int MAX_BLOCKS = 64;
    private static final ThreadLocal<Boolean> DIG_GUARD = ThreadLocal.withInitial(() -> false);
    private final Set<Long> playerPlaced = new HashSet<>();

    private ArconPlacedDigData() {}

    private static ArconPlacedDigData load(CompoundTag tag) {
        ArconPlacedDigData data = new ArconPlacedDigData();
        for (long position : tag.getLongArray(POSITIONS_KEY)) data.playerPlaced.add(position);
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        tag.putLongArray(POSITIONS_KEY, playerPlaced.stream().mapToLong(Long::longValue).toArray());
        return tag;
    }

    private static ArconPlacedDigData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(
                ArconPlacedDigData::load, ArconPlacedDigData::new, DATA_KEY);
    }

    private static boolean isDiggable(BlockState state) {
        return state.is(net.minecraft.world.level.block.Blocks.SAND)
                || state.is(net.minecraft.world.level.block.Blocks.RED_SAND)
                || state.is(net.minecraft.world.level.block.Blocks.GRAVEL)
                || state.is(net.minecraft.world.level.block.Blocks.SOUL_SAND);
    }

    public static void onBlockPlace(BlockEvent.EntityPlaceEvent event) {
        if (!(event.getEntity() instanceof net.minecraft.world.entity.player.Player)
                || !(event.getLevel() instanceof Level level) || level.isClientSide
                || !(level instanceof ServerLevel serverLevel) || !isDiggable(level.getBlockState(event.getPos()))) return;
        ArconPlacedDigData data = get(serverLevel);
        if (data.playerPlaced.add(event.getPos().asLong())) data.setDirty();
    }

    public static void clearPlayerPlaced(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel serverLevel)) return;
        ArconPlacedDigData data = get(serverLevel);
        if (data.playerPlaced.remove(pos.asLong())) data.setDirty();
    }

    public static void breakConnected(BlockEvent.BreakEvent event) {
        if (DIG_GUARD.get() || !(event.getPlayer() instanceof ServerPlayer player)
                || !(player.level() instanceof ServerLevel level)) return;
        ItemStack tool = player.getMainHandItem();
        if (tool.isEmpty() || !(tool.getItem() instanceof net.minecraft.world.item.ShovelItem)
                || net.minecraft.world.item.enchantment.EnchantmentHelper.getEnchantments(tool).entrySet().stream()
                        .noneMatch(entry -> entry.getKey() instanceof ArconEnchantment arcon
                                && arcon.spec().category().equals("shovel")
                                && arcon.spec().effect().equals("dig_area"))) return;
        BlockPos start = event.getPos().immutable();
        if (!isDiggable(event.getState()) || placementData.playerPlaced.contains(start.asLong())) return;

        ArconPlacedDigData placementData = get(level);
        Queue<BlockPos> queue = new ArrayDeque<>();
        Set<Long> visitedKeys = new HashSet<>();
        Set<BlockPos> visited = new HashSet<>();
        queue.add(start);
        visited.add(start);
        visitedKeys.add(start.asLong());

        while (!queue.isEmpty() && visited.size() < MAX_BLOCKS) {
            BlockPos current = queue.remove();
            for (int x = -1; x <= 1 && visited.size() < MAX_BLOCKS; x++) {
                for (int y = -1; y <= 1 && visited.size() < MAX_BLOCKS; y++) {
                    for (int z = -1; z <= 1 && visited.size() < MAX_BLOCKS; z++) {
                        if (x == 0 && y == 0 && z == 0) continue;
                        BlockPos next = current.offset(x, y, z);
                        if (!level.hasChunkAt(next) || visitedKeys.contains(next.asLong())) continue;
                        BlockState nextState = level.getBlockState(next);
                        if (!isDiggable(nextState) || placementData.playerPlaced.contains(next.asLong())) continue;
                        visited.add(next.immutable());
                        visitedKeys.add(next.asLong());
                        queue.add(next.immutable());
                    }
                }
            }
        }

        DIG_GUARD.set(true);
        try {
            for (BlockPos pos : visited) {
                if (pos.equals(start)) continue;
                BlockState state = level.getBlockState(pos);
                if (state.isAir()) continue;
                Block.dropResources(state, level, pos, level.getBlockEntity(pos), player, tool);
                level.destroyBlock(pos, false, player);
                clearPlayerPlaced(level, pos);
            }
        } finally {
            DIG_GUARD.set(false);
        }
    }
}
