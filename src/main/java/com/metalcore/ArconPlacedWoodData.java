package com.metalcore;

import java.util.HashSet;
import java.util.Set;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.level.BlockEvent;

/** Persists player-placed tree blocks so forest felling cannot consume player builds. */
public final class ArconPlacedWoodData extends SavedData {
    private static final String DATA_KEY = "metalcore_player_placed_wood";
    private static final String POSITIONS_KEY = "positions";
    private static final int MAX_FELLED_BLOCKS = 64;
    private static final ThreadLocal<Boolean> FELLING_GUARD = ThreadLocal.withInitial(() -> false);
    private final Set<Long> playerPlaced = new HashSet<>();

    private ArconPlacedWoodData() {}

    private static ArconPlacedWoodData load(CompoundTag tag) {
        ArconPlacedWoodData data = new ArconPlacedWoodData();
        for (long position : tag.getLongArray(POSITIONS_KEY)) data.playerPlaced.add(position);
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        tag.putLongArray(POSITIONS_KEY, playerPlaced.stream().mapToLong(Long::longValue).toArray());
        return tag;
    }

    private static ArconPlacedWoodData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(
                ArconPlacedWoodData::load, ArconPlacedWoodData::new, DATA_KEY);
    }

    public static void markPlayerPlaced(Level level, BlockPos pos) {
        if (level.isClientSide || !(level instanceof ServerLevel serverLevel)
                || !isTreeBlock(level.getBlockState(pos))) return;
        ArconPlacedWoodData data = get(serverLevel);
        if (data.playerPlaced.add(pos.asLong())) data.setDirty();
    }

    public static boolean isPlayerPlaced(ServerLevel level, BlockPos pos) {
        return get(level).playerPlaced.contains(pos.asLong());
    }

    public static void clearPlayerPlaced(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel serverLevel)) return;
        ArconPlacedWoodData data = get(serverLevel);
        if (data.playerPlaced.remove(pos.asLong())) data.setDirty();
    }

    public static boolean isTreeBlock(net.minecraft.world.level.block.state.BlockState state) {
        return state.is(net.minecraft.tags.BlockTags.LOGS) || state.is(net.minecraft.tags.BlockTags.LEAVES);
    }

    public static void onBlockPlace(BlockEvent.EntityPlaceEvent event) {
        if (event.getEntity() instanceof net.minecraft.world.entity.player.Player
                && event.getLevel() instanceof Level level) {
            markPlayerPlaced(level, event.getPos());
        }
    }

    public static void fellConnectedTree(BlockEvent.BreakEvent event) {
        if (FELLING_GUARD.get() || !(event.getPlayer() instanceof ServerPlayer player)
                || !(player.level() instanceof ServerLevel level)) return;
        ItemStack tool = player.getMainHandItem();
        if (!ArconAxeEnchantments.hasForestFelling(tool)) return;
        BlockPos start = event.getPos().immutable();
        if (!isTreeBlock(event.getState()) || isPlayerPlaced(level, start)) return;

        java.util.Queue<BlockPos> queue = new java.util.ArrayDeque<>();
        java.util.Set<BlockPos> visited = new java.util.HashSet<>();
        queue.add(start);
        visited.add(start);
        while (!queue.isEmpty() && visited.size() < MAX_FELLED_BLOCKS) {
            BlockPos current = queue.remove();
            for (int x = -1; x <= 1 && visited.size() < MAX_FELLED_BLOCKS; x++) {
                for (int y = -1; y <= 1 && visited.size() < MAX_FELLED_BLOCKS; y++) {
                    for (int z = -1; z <= 1 && visited.size() < MAX_FELLED_BLOCKS; z++) {
                        if (x == 0 && y == 0 && z == 0) continue;
                        BlockPos next = current.offset(x, y, z);
                        if (visited.contains(next) || !level.hasChunkAt(next)) continue;
                        net.minecraft.world.level.block.state.BlockState nextState = level.getBlockState(next);
                        if (!isTreeBlock(nextState) || isPlayerPlaced(level, next)) continue;
                        BlockPos immutable = next.immutable();
                        visited.add(immutable);
                        queue.add(immutable);
                    }
                }
            }
        }

        // Vanilla handles the original block after this event. For every additional
        // block, explicitly pass the held axe into the loot table before removing it;
        // destroyBlock(..., true, ...) would use an empty tool and lose tool enchantments.
        FELLING_GUARD.set(true);
        try {
            for (BlockPos pos : visited) {
                if (pos.equals(start)) continue;
                net.minecraft.world.level.block.state.BlockState state = level.getBlockState(pos);
                if (state.isAir()) continue;
                net.minecraft.world.level.block.Block.dropResources(
                        state, level, pos, level.getBlockEntity(pos), player, tool);
                level.destroyBlock(pos, false, player);
            }
        } finally {
            FELLING_GUARD.set(false);
        }
    }
}
