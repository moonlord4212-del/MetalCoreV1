package com.metalcore;

import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.common.extensions.IForgeMenuType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModMenuTypes {
    public static final DeferredRegister<MenuType<?>> MENU_TYPES =
            DeferredRegister.create(ForgeRegistries.MENU_TYPES, MetalCore.MOD_ID);

    public static final RegistryObject<MenuType<CoalGeneratorMenu>> COAL_GENERATOR =
            MENU_TYPES.register("coal_generator", () -> IForgeMenuType.create(CoalGeneratorMenu::new));

    public static final RegistryObject<MenuType<PressMenu>> PRESS =
            MENU_TYPES.register("press", () -> IForgeMenuType.create(PressMenu::new));

    public static final RegistryObject<MenuType<CrusherMenu>> CRUSHER =
            MENU_TYPES.register("crusher", () -> IForgeMenuType.create(CrusherMenu::new));

    public static final RegistryObject<MenuType<WeaponStationMenu>> WEAPON_STATION =
            MENU_TYPES.register("weapon_station", () -> IForgeMenuType.create(WeaponStationMenu::new));

    public static final RegistryObject<MenuType<MetalCraftingTableMenu>> METAL_CRAFTING_TABLE =
            MENU_TYPES.register("metal_crafting_table", () -> IForgeMenuType.create(MetalCraftingTableMenu::new));

    private ModMenuTypes() {}
}
