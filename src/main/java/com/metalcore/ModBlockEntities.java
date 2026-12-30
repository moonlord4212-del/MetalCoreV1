package com.metalcore;

import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlockEntities {
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, MetalCore.MOD_ID);

    public static final RegistryObject<BlockEntityType<CoalGeneratorBlockEntity>> COAL_GENERATOR =
            BLOCK_ENTITIES.register("coal_generator", () -> BlockEntityType.Builder
                    .of(CoalGeneratorBlockEntity::new, ModBlocks.COAL_GENERATOR.get()).build(null));

    public static final RegistryObject<BlockEntityType<PressBlockEntity>> PRESS =
            BLOCK_ENTITIES.register("press", () -> BlockEntityType.Builder
                    .of(PressBlockEntity::new, ModBlocks.PRESS.get()).build(null));

    public static final RegistryObject<BlockEntityType<EnergyCableBlockEntity>> ENERGY_CABLE =
            BLOCK_ENTITIES.register("energy_cable", () -> BlockEntityType.Builder
                    .of(EnergyCableBlockEntity::new, ModBlocks.ENERGY_CABLE.get()).build(null));

    public static final RegistryObject<BlockEntityType<CrusherBlockEntity>> CRUSHER =
            BLOCK_ENTITIES.register("crusher", () -> BlockEntityType.Builder
                    .of(CrusherBlockEntity::new, ModBlocks.CRUSHER.get()).build(null));

    public static final RegistryObject<BlockEntityType<WeaponStationBlockEntity>> WEAPON_STATION =
            BLOCK_ENTITIES.register("weapon_station", () -> BlockEntityType.Builder
                    .of(WeaponStationBlockEntity::new, ModBlocks.WEAPON_STATION.get()).build(null));

    public static final RegistryObject<BlockEntityType<MetalCraftingTableBlockEntity>> METAL_CRAFTING_TABLE =
            BLOCK_ENTITIES.register("metal_crafting_table", () -> BlockEntityType.Builder
                    .of(MetalCraftingTableBlockEntity::new, ModBlocks.METAL_CRAFTING_TABLE.get()).build(null));

    private ModBlockEntities() {}
}
