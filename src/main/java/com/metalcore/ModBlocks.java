package com.metalcore;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlocks {
    public static final DeferredRegister<Block> BLOCKS =
            DeferredRegister.create(ForgeRegistries.BLOCKS, MetalCore.MOD_ID);
    private static final Map<String, RegistryObject<Block>> BY_ID = new LinkedHashMap<>();

    static {
        for (GeneratedCatalog.Ore ore : GeneratedCatalog.ORES) {
            register(ore.blockId(), false, oreHardness(ore.blockId()));
        }
        for (String metal : GeneratedCatalog.METALS) {
            register(metal + "_block", true, 5.0F);
        }
    }

    private static float oreHardness(String blockId) {
        String name = blockId.substring(0, blockId.length() - 4);
        if (Set.of("iron", "copper", "tin", "zinc", "aluminum", "lead", "silver", "gold",
                "bauxite", "hematite", "magnetite", "graphite", "sulfur", "calcite").contains(name)) return 2.2F;
        if (Set.of("cobalt", "nickel", "chromium", "titanium", "vanadium", "manganese",
                "apatite", "fluorite").contains(name)) return 3.6F;
        if (name.contains("crystal") || Set.of("amethyst", "ruby", "sapphire", "topaz", "opal", "garnet").contains(name)) return 5.0F;
        if (name.contains("planetary") || name.contains("deep") || name.contains("void")) return 6.0F;
        return 4.2F;
    }

    private static RegistryObject<Block> register(String id, boolean storage, float hardness) {
        float resistance = storage ? 6.0F : Math.max(3.0F, hardness * 1.6F);
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .strength(hardness, resistance)
                .requiresCorrectToolForDrops()
                .sound(storage ? SoundType.METAL : SoundType.STONE);
        RegistryObject<Block> block = BLOCKS.register(id, () -> new Block(properties));
        BY_ID.put(id, block);
        ModItems.registerBlockItem(id, block);
        return block;
    }

    public static RegistryObject<Block> get(String id) {
        RegistryObject<Block> block = BY_ID.get(id);
        if (block == null) throw new IllegalArgumentException("Unknown Arcon block: " + id);
        return block;
    }

    private ModBlocks() {}
}
