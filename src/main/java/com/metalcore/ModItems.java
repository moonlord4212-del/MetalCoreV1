package com.metalcore;

import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModItems {
    public static final DeferredRegister<Item> ITEMS =
        DeferredRegister.create(ForgeRegistries.ITEMS, MetalCore.MOD_ID);

    public static final Map<String, RegistryObject<Item>> METAL_INGOTS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> METAL_NUGGETS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> METAL_RAW = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> METAL_DUSTS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> METAL_ORE_ITEMS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> STORAGE_BLOCK_ITEMS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> DUST_ORE_ITEMS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> EXTRA_DUSTS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> CRYSTAL_ORE_ITEMS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<Item>> CRYSTALS = new LinkedHashMap<>();

    static {
        for (MetalCatalogue.Entry metal : MetalCatalogue.ENTRIES) {
            String id = metal.id();
            METAL_INGOTS.put(id, registerSimple(id + "_ingot"));
            METAL_NUGGETS.put(id, registerSimple(id + "_nugget"));
            METAL_RAW.put(id, registerSimple(id + "_raw"));
            METAL_DUSTS.put(id, registerSimple(id + "_dust"));
            METAL_ORE_ITEMS.put(id, ITEMS.register(
                id + "_ore", () -> new BlockItem(ModBlocks.METAL_ORES.get(id).get(), new Item.Properties())
            ));
            STORAGE_BLOCK_ITEMS.put(id, ITEMS.register(
                id + "_block", () -> new BlockItem(ModBlocks.STORAGE_BLOCKS.get(id).get(), new Item.Properties())
            ));
        }
        for (String id : MetalCatalogue.DUST_ORE_IDS) {
            DUST_ORE_ITEMS.put(id, ITEMS.register(
                id + "_ore", () -> new BlockItem(ModBlocks.DUST_ORES.get(id).get(), new Item.Properties())
            ));
            EXTRA_DUSTS.put(id, registerSimple(id + "_dust"));
        }
        for (String id : MetalCatalogue.CRYSTAL_IDS) {
            CRYSTAL_ORE_ITEMS.put(id, ITEMS.register(
                id + "_ore", () -> new BlockItem(ModBlocks.CRYSTAL_ORES.get(id).get(), new Item.Properties())
            ));
            CRYSTALS.put(id, registerSimple(id + "_crystal"));
        }
    }

    private static RegistryObject<Item> registerSimple(String id) {
        return ITEMS.register(id, () -> new Item(new Item.Properties()));
    }

    private ModItems() {}
}
