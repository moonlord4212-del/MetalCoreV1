package com.metalcore;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Supplier;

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

    // Stable, typed handles for blocks used by runtime systems.
    public static final RegistryObject<Block> COAL_GENERATOR;
    public static final RegistryObject<Block> PRESS;
    public static final RegistryObject<Block> CRUSHER;
    public static final RegistryObject<Block> WEAPON_STATION;
    public static final RegistryObject<Block> METAL_CRAFTING_TABLE;
    public static final RegistryObject<Block> ENERGY_CABLE;
    public static final RegistryObject<Block> FLUID_PIPE;
    public static final RegistryObject<Block> GAS_PIPE;
    public static final RegistryObject<Block> ITEM_PIPE;

    static {
        for (GeneratedCatalog.Ore ore : GeneratedCatalog.ORES) {
            register(ore.blockId(), false, ore.hardness(), ore.resistance());
        }
        for (String metal : GeneratedCatalog.METALS) {
            if (!GeneratedCatalog.VANILLA_BASE_METALS.contains(metal)) {
                register(metal + "_block", true, 5.0F, 6.0F);
            }
        }
        COAL_GENERATOR = registerCustom("coal_generator", CoalGeneratorBlock::new);
        PRESS = registerCustom("press", PressBlock::new);
        CRUSHER = registerCustom("crusher", CrusherBlock::new);
        WEAPON_STATION = registerCustom("weapon_station", WeaponStationBlock::new);
        METAL_CRAFTING_TABLE = registerCustom("metal_crafting_table", MetalCraftingTableBlock::new);
        ENERGY_CABLE = registerCustom("energy_cable", EnergyCableBlock::new);
        FLUID_PIPE = registerCustom("fluid_pipe", () -> new TransportPipeBlock("fluid_pipe"));
        GAS_PIPE = registerCustom("gas_pipe", () -> new TransportPipeBlock("gas_pipe"));
        ITEM_PIPE = registerCustom("item_pipe", () -> new TransportPipeBlock("item_pipe"));
        for (GeneratedContentCatalog.Block block : GeneratedContentCatalog.BLOCKS) {
            register(block.id(), block.sound(), block.hardness(), block.resistance(), block.toolTier() != null);
        }
    }

    private static RegistryObject<Block> register(String id, boolean storage, float hardness, float resistance) {
        return register(id, storage ? "metal" : "stone", hardness, resistance, true);
    }

    private static RegistryObject<Block> register(String id, String sound, float hardness, float resistance, boolean requiresTool) {
        SoundType soundType = switch (sound) {
            case "metal" -> SoundType.METAL;
            case "wood" -> SoundType.WOOD;
            default -> SoundType.STONE;
        };
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .strength(hardness, resistance)
                .sound(soundType);
        if (requiresTool) properties.requiresCorrectToolForDrops();
        RegistryObject<Block> block = BLOCKS.register(id, () -> new Block(properties));
        BY_ID.put(id, block);
        ModItems.registerBlockItem(id, block);
        return block;
    }

    private static RegistryObject<Block> registerCustom(String id, Supplier<? extends Block> factory) {
        RegistryObject<Block> block = BLOCKS.register(id, () -> factory.get());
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
