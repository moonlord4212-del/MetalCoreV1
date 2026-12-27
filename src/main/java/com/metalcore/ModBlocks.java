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

    static {
        for (GeneratedCatalog.Ore ore : GeneratedCatalog.ORES) {
            register(ore.blockId(), false, ore.hardness(), ore.resistance());
        }
        for (String metal : GeneratedCatalog.METALS) {
            if (!java.util.Set.of("iron", "copper", "gold").contains(metal)) {
                register(metal + "_block", true, 5.0F, 6.0F);
            }
        }
        registerCustom("coal_generator", CoalGeneratorBlock::new);
        registerCustom("press", PressBlock::new);
        registerCustom("energy_cable", EnergyCableBlock::new);
        registerCustom("fluid_pipe", () -> new TransportPipeBlock("fluid_pipe"));
        registerCustom("gas_pipe", () -> new TransportPipeBlock("gas_pipe"));
        registerCustom("item_pipe", () -> new TransportPipeBlock("item_pipe"));
    }

    private static RegistryObject<Block> register(String id, boolean storage, float hardness, float resistance) {
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .strength(hardness, resistance)
                .requiresCorrectToolForDrops()
                .sound(storage ? SoundType.METAL : SoundType.STONE);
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
