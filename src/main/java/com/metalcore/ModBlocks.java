package com.metalcore;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlocks {
    public static final DeferredRegister<Block> BLOCKS =
        DeferredRegister.create(ForgeRegistries.BLOCKS, MetalCore.MOD_ID);

    public static final Map<String, RegistryObject<Block>> METAL_ORES = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Block>> STORAGE_BLOCKS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Block>> DUST_ORES = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Block>> CRYSTAL_ORES = new LinkedHashMap<>();

    public static final List<String> DUST_ORE_IDS = List.of(
        "sulfur", "saltpeter", "apatite", "borax", "graphite",
        "quartzite", "fluorite", "phosphorite", "cinnabar", "gypsum"
    );
    public static final List<String> CRYSTAL_IDS = List.of(
        "amethyst", "ruby", "sapphire", "emerald", "topaz",
        "onyx", "opal", "garnet", "jade", "tourmaline"
    );

    static {
        for (MetalCatalogue.Entry metal : MetalCatalogue.ENTRIES) {
            METAL_ORES.put(metal.id(), BLOCKS.register(
                metal.id() + "_ore",
                () -> new Block(BlockBehaviour.Properties.copy(Blocks.IRON_ORE))
            ));
            STORAGE_BLOCKS.put(metal.id(), BLOCKS.register(
                metal.id() + "_block",
                () -> new Block(BlockBehaviour.Properties.copy(Blocks.IRON_BLOCK))
            ));
        }
        for (String id : DUST_ORE_IDS) {
            DUST_ORES.put(id, BLOCKS.register(
                id + "_ore",
                () -> new Block(BlockBehaviour.Properties.copy(Blocks.IRON_ORE))
            ));
        }
        for (String id : CRYSTAL_IDS) {
            CRYSTAL_ORES.put(id, BLOCKS.register(
                id + "_ore",
                () -> new Block(BlockBehaviour.Properties.copy(Blocks.IRON_ORE))
            ));
        }
    }

    private ModBlocks() {}
}
