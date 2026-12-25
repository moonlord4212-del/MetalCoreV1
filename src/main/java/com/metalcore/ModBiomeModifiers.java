package com.metalcore;

import com.mojang.serialization.Codec;
import net.minecraftforge.common.world.BiomeModifier;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/** Registers Arcon's datapack biome-modifier serializers. */
public final class ModBiomeModifiers {
    private static final DeferredRegister<Codec<? extends BiomeModifier>> SERIALIZERS =
            DeferredRegister.create(ForgeRegistries.Keys.BIOME_MODIFIER_SERIALIZERS, MetalCore.MOD_ID);

    public static final RegistryObject<Codec<? extends BiomeModifier>> HOSTILE_MOB_PACK_SIZES =
            SERIALIZERS.register("hostile_mob_pack_sizes", () -> HostileMobPackSizeBiomeModifier.CODEC);

    private ModBiomeModifiers() {}

    public static void register(IEventBus modBus) {
        SERIALIZERS.register(modBus);
    }
}
