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
        CompoundTag placed = data.getCompound(DATA_KEY);
        String key = Long.toString(pos.asLong());
        if (placed.contains(key)) return;
        placed.putBoolean(key, true);
        data.put(DATA_KEY, placed);
    }

    public static boolean isPlayerPlaced(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel serverLevel) || !level.hasChunkAt(pos)) return true;
        CompoundTag placed = serverLevel.getChunkAt(pos).getPersistentData().getCompound(DATA_KEY);
        return placed.contains(Long.toString(pos.asLong()));
    }

    public static void clearPlayerPlaced(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel serverLevel) || !level.hasChunkAt(pos)) return;
        LevelChunk chunk = serverLevel.getChunkAt(pos);
        CompoundTag data = chunk.getPersistentData();
        CompoundTag placed = data.getCompound(DATA_KEY);
        placed.remove(Long.toString(pos.asLong()));
        if (placed.isEmpty()) data.remove(DATA_KEY);
        else data.put(DATA_KEY, placed);
    }

    public static boolean isTreeBlock(BlockState state) {
        return state.is(net.minecraft.tags.BlockTags.LOGS) || state.is(net.minecraft.tags.BlockTags.LEAVES);
    }

    public static void onBlockPlace(BlockEvent.EntityPlaceEvent event) {
        if (event.getEntity() instanceof net.minecraft.world.entity.player.Player
                && event.getLevel() instanceof Level level) {
            markPlayerPlaced(level, event.getPos());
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
}
