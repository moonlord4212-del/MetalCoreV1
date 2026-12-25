package com.metalcore;

import com.mojang.serialization.Codec;
import java.util.List;
import java.util.ListIterator;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.MobSpawnSettings.SpawnerData;
import net.minecraftforge.common.world.BiomeModifier;
import net.minecraftforge.common.world.ModifiableBiomeInfo;

/**
 * Expands natural hostile-mob packs to a random size in the 6-7 range.
 * Runs after standard biome modifiers so vanilla and previously-added mod spawns are covered.
 */
public final class HostileMobPackSizeBiomeModifier implements BiomeModifier {
    public static final int MIN_PACK_SIZE = 6;
    public static final int MAX_PACK_SIZE = 7;
    public static final Codec<HostileMobPackSizeBiomeModifier> CODEC =
            Codec.unit(HostileMobPackSizeBiomeModifier::new);

    @Override
    public void modify(Holder<Biome> biome, Phase phase, ModifiableBiomeInfo.BiomeInfo.Builder builder) {
        if (phase != Phase.AFTER_EVERYTHING) return;

        List<SpawnerData> hostileSpawns = builder.getMobSpawnSettings().getSpawner(MobCategory.MONSTER);
        ListIterator<SpawnerData> iterator = hostileSpawns.listIterator();
        while (iterator.hasNext()) {
            SpawnerData original = iterator.next();
            iterator.set(new SpawnerData(original.type, original.getWeight(), MIN_PACK_SIZE, MAX_PACK_SIZE));
        }
    }

    @Override
    public Codec<? extends BiomeModifier> codec() {
        return CODEC;
    }
}
