package com.metalcore;

import java.util.Map;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

public final class ModCreativeTabs {
    public static final DeferredRegister<CreativeModeTab> CREATIVE_TABS =
        DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MetalCore.MOD_ID);

    public static final RegistryObject<CreativeModeTab> ORES = CREATIVE_TABS.register("ores", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.ores"))
            .icon(() -> new ItemStack(ModItems.METAL_ORE_ITEMS.values().iterator().next().get()))
            .displayItems((parameters, output) -> {
                acceptAll(output, ModItems.METAL_ORE_ITEMS);
                acceptAll(output, ModItems.DUST_ORE_ITEMS);
                acceptAll(output, ModItems.CRYSTAL_ORE_ITEMS);
            }).build()
    );

    public static final RegistryObject<CreativeModeTab> INGOTS = CREATIVE_TABS.register("ingots", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.ingots"))
            .icon(() -> new ItemStack(ModItems.METAL_INGOTS.values().iterator().next().get()))
            .displayItems((parameters, output) -> acceptAll(output, ModItems.METAL_INGOTS))
            .build()
    );

    public static final RegistryObject<CreativeModeTab> RAW_METALS = CREATIVE_TABS.register("raw_metals", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.raw_metals"))
            .icon(() -> new ItemStack(ModItems.METAL_RAW.values().iterator().next().get()))
            .displayItems((parameters, output) -> acceptAll(output, ModItems.METAL_RAW))
            .build()
    );

    public static final RegistryObject<CreativeModeTab> NUGGETS = CREATIVE_TABS.register("nuggets", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.nuggets"))
            .icon(() -> new ItemStack(ModItems.METAL_NUGGETS.values().iterator().next().get()))
            .displayItems((parameters, output) -> acceptAll(output, ModItems.METAL_NUGGETS))
            .build()
    );

    public static final RegistryObject<CreativeModeTab> BLOCKS = CREATIVE_TABS.register("blocks", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.blocks"))
            .icon(() -> new ItemStack(ModItems.STORAGE_BLOCK_ITEMS.values().iterator().next().get()))
            .displayItems((parameters, output) -> acceptAll(output, ModItems.STORAGE_BLOCK_ITEMS))
            .build()
    );

    public static final RegistryObject<CreativeModeTab> DUST = CREATIVE_TABS.register("dust", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.dust"))
            .icon(() -> new ItemStack(ModItems.EXTRA_DUSTS.values().iterator().next().get()))
            .displayItems((parameters, output) -> {
                acceptAll(output, ModItems.METAL_DUSTS);
                acceptAll(output, ModItems.EXTRA_DUSTS);
            }).build()
    );

    public static final RegistryObject<CreativeModeTab> CRYSTALS = CREATIVE_TABS.register("crystals", () ->
        CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.metalcore.crystals"))
            .icon(() -> new ItemStack(ModItems.CRYSTALS.values().iterator().next().get()))
            .displayItems((parameters, output) -> acceptAll(output, ModItems.CRYSTALS))
            .build()
    );

    private static void acceptAll(
        CreativeModeTab.Output output,
        Map<String, RegistryObject<net.minecraft.world.item.Item>> items
    ) {
        items.values().forEach(item -> output.accept(item.get()));
    }

    private ModCreativeTabs() {}
}
