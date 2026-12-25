package com.metalcore;

import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.core.BlockPos;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Chooses a random entity type from the spawn egg's own mob family.
 * Family membership is data-driven so other mods can extend these groups with entity-type tags.
 */
public final class MobFamilySpawnEggs {
    private static final List<TagKey<EntityType<?>>> FAMILIES = List.of(
            family("zombies"),
            family("skeletons"),
            family("cows"),
            family("spiders"),
            family("horses"),
            family("guardians"),
            family("piglins"),
            family("hoglins"),
            family("llamas"),
            family("illagers"),
            family("slimes"),
            family("cats"),
            family("golems")
    );

    private MobFamilySpawnEggs() {}

    private static TagKey<EntityType<?>> family(String id) {
        return TagKey.create(Registries.ENTITY_TYPE,
                new ResourceLocation(MetalCore.MOD_ID, "mob_families/" + id));
    }

    public static Mob spawn(EntityType<?> originalType, ServerLevel level, ItemStack stack,
                            Player player, BlockPos pos, MobSpawnType reason,
                            boolean alignPosition, boolean invertY) {
        EntityType<?> selectedType = choose(originalType, level);
        return selectedType.spawn(level, stack, player, pos, reason, alignPosition, invertY);
    }

    static EntityType<?> choose(EntityType<?> originalType, ServerLevel level) {
        for (TagKey<EntityType<?>> family : FAMILIES) {
            if (!originalType.is(family)) {
                continue;
            }

            List<EntityType<?>> candidates = ForgeRegistries.ENTITY_TYPES.getValues().stream()
                    .filter(candidate -> candidate.is(family))
                    .toList();
            if (candidates.size() < 2) {
                return originalType;
            }
            return candidates.get(level.getRandom().nextInt(candidates.size()));
        }
        return originalType;
    }
}
