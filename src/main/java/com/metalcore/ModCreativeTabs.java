package com.metalcore;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

public class ModCreativeTabs {
    public static final DeferredRegister<CreativeModeTab> CREATIVE_TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MetalCore.MOD_ID);
    public static final RegistryObject<CreativeModeTab> METALCORE_TAB = CREATIVE_TABS.register("metalcore", () -> CreativeModeTab.builder()
        .title(Component.translatable("itemGroup.metalcore"))
        .icon(() -> new ItemStack(ModItems.SILVER_INGOT.get()))
        .displayItems((parameters, output) -> {
            output.accept(ModItems.TIN_INGOT.get());
            output.accept(ModItems.ZINC_INGOT.get());
            output.accept(ModItems.SILVER_INGOT.get());
            output.accept(ModItems.VANADIUM_INGOT.get());
            output.accept(ModItems.MOLYBDENUM_INGOT.get());
            output.accept(ModItems.BISMUTH_INGOT.get());
            output.accept(ModItems.ALUMINUM_INGOT.get());
            output.accept(ModItems.NICKEL_INGOT.get());
            output.accept(ModItems.COBALT_INGOT.get());
            output.accept(ModItems.CHROMIUM_INGOT.get());
            output.accept(ModItems.TITANIUM_INGOT.get());
            output.accept(ModItems.TUNGSTEN_INGOT.get());
            output.accept(ModItems.LEAD_INGOT.get());
            output.accept(ModItems.LITHIUM_INGOT.get());
            output.accept(ModItems.MAGNESIUM_INGOT.get());
            output.accept(ModItems.PLATINUM_INGOT.get());
            output.accept(ModItems.URANIUM_INGOT.get());
            output.accept(ModItems.IRIDIUM_INGOT.get());
            output.accept(ModItems.OSMIUM_INGOT.get());
            output.accept(ModItems.PALLADIUM_INGOT.get());
        }).build());
    private ModCreativeTabs() {}
}
