package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Queue;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.level.BlockEvent;

/** Tracks player-placed tree blocks in chunk NBT so forest felling never consumes builds. */
public final class ArconPlacedWoodData {
    private static final String DATA_KEY = "metalcore_player_placed_wood";

    private ArconPlacedWoodData() {}

    public static void markPlayerPlaced(Level level, BlockPos pos) {
        if (level.isClientSide || !(level instanceof ServerLevel serverLevel)) return;
        BlockState state = level.getBlockState(pos);
        if (!isTreeBlock(state)) return;
        LevelChunk chunk = serverLevel.getChunkAt(pos);
        CompoundTag data = chunk.getPersistentData();
        long[] old = data.getLongArray(DATA_KEY);
        long packed = pos.asLong();
        for (long value : old) if (value == packed) return;
        long[] updated = java.util.Arrays.copyOf(old, old.length + 1);
        updated[old.length] = packed;
        data.putLongArray(DATA_KEY, updated);
    }

    public static boolean isPlayerPlaced(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel serverLevel) || !level.hasChunkAt(pos)) return true;
        long packed = pos.asLong();
        for (long value : serverLevel.getChunkAt(pos).getPersistentData().getLongArray(DATA_KEY)) {
            if (value == packed) return true;
        }
        return false;
    }

    public static boolean isTreeBlock(BlockState state) {
        return state.is(net.minecraft.tags.BlockTags.LOGS) || state.is(net.minecraft.tags.BlockTags.LEAVES);
    }

    public static void onBlockPlace(BlockEvent.EntityPlaceEvent event) {
        if (event.getEntity() instanceof net.minecraft.world.entity.player.Player) {
            markPlayerPlaced((Level) event.getLevel(), event.getPos());
        }
    }

    public static void fellConnectedTree(BlockEvent.BreakEvent event) {
        if (!(event.getPlayer() instanceof ServerPlayer player)
                || !(player.level() instanceof ServerLevel level)) return;
        ItemStack tool = player.getMainHandItem();
        if (!ArconAxeEnchantments.hasForestFelling(tool)) return;
        BlockPos start = event.getPos().immutable();
        if (!isTreeBlock(event.getState()) || isPlayerPlaced(level, start)) return;

        Queue<BlockPos> queue = new ArrayDeque<>();
        Set<BlockPos> visited = new HashSet<>();
        queue.add(start);
        visited.add(start);
        while (!queue.isEmpty()) {
            BlockPos current = queue.remove();
            for (int x = -1; x <= 1; x++) {
                for (int y = -1; y <= 1; y++) {
                    for (int z = -1; z <= 1; z++) {
                        if (x == 0 && y == 0 && z == 0) continue;
                        BlockPos next = current.offset(x, y, z);
                        if (visited.contains(next) || !level.hasChunkAt(next)) continue;
                        BlockState nextState = level.getBlockState(next);
                        if (!isTreeBlock(nextState) || isPlayerPlaced(level, next)) continue;
                        BlockPos immutable = next.immutable();
                        visited.add(immutable);
                        queue.add(immutable);
                    }
                }
            }
        }

        // The original block is handled by vanilla after this event; destroy every other
        // connected natural log/leaf through normal loot processing with the same held axe.
        for (BlockPos pos : visited) {
            if (!pos.equals(start)) level.destroyBlock(pos, true, player);
        }
    }

    private static boolean isTreeBlock(BlockState state) {
        return ArconPlacedWoodData.isTreeBlock(state);
    }
}
