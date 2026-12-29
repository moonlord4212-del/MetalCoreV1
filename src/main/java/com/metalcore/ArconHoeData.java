package com.metalcore;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/** Stores the Green Thumb strength on farmland created with an enchanted hoe. */
public final class ArconHoeData extends SavedData {
    private static final String DATA_KEY = "metalcore_green_thumb_farmland";
    private static final String POSITIONS_KEY = "positions";
    private static final String LEVELS_KEY = "levels";
    private final Map<Long, Integer> farmland = new HashMap<>();

    private ArconHoeData() {}

    private static ArconHoeData load(CompoundTag tag) {
        ArconHoeData data = new ArconHoeData();
        long[] positions = tag.getLongArray(POSITIONS_KEY);
        int[] levels = tag.getIntArray(LEVELS_KEY);
        for (int i = 0; i < Math.min(positions.length, levels.length); i++) {
            if (levels[i] > 0) data.farmland.put(positions[i], levels[i]);
        }
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        long[] positions = new long[farmland.size()];
        int[] levels = new int[farmland.size()];
        int index = 0;
        for (Map.Entry<Long, Integer> entry : farmland.entrySet()) {
            positions[index] = entry.getKey();
            levels[index] = entry.getValue();
            index++;
        }
        tag.putLongArray(POSITIONS_KEY, positions);
        tag.putIntArray(LEVELS_KEY, levels);
        return tag;
    }

    private static ArconHoeData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(
                ArconHoeData::load, ArconHoeData::new, DATA_KEY);
    }

    public static void mark(ServerLevel level, BlockPos farmlandPos, int enchantmentLevel) {
        if (enchantmentLevel <= 0) return;
        ArconHoeData data = get(level);
        Integer previous = data.farmland.put(farmlandPos.asLong(), enchantmentLevel);
        if (previous == null || previous != enchantmentLevel) data.setDirty();
    }

    public static int getLevel(ServerLevel level, BlockPos cropPos) {
        return get(level).farmland.getOrDefault(cropPos.below().asLong(), 0);
    }

    public static void clear(ServerLevel level, BlockPos pos) {
        ArconHoeData data = get(level);
        if (data.farmland.remove(pos.asLong()) != null) data.setDirty();
    }
}
