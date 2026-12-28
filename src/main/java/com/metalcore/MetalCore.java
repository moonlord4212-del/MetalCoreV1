package com.metalcore;

import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

@Mod(MetalCore.MOD_ID)
public final class MetalCore {
    public static final String MOD_ID = "metalcore";

    public MetalCore() {
        IEventBus modBus = FMLJavaModLoadingContext.get().getModEventBus();
        ModEntities.ENTITY_TYPES.register(modBus);
        ModBlocks.BLOCKS.register(modBus);
        ModBlockEntities.BLOCK_ENTITIES.register(modBus);
        ModItems.ITEMS.register(modBus);
        ModEnchantments.ENCHANTMENTS.register(modBus);
        ArconMobEffects.EFFECTS.register(modBus);
        ModCreativeTabs.CREATIVE_TABS.register(modBus);
        modBus.addListener(ModCreativeTabs::buildGenericContents);
        ModMenuTypes.MENU_TYPES.register(modBus);
        ModRecipes.RECIPE_SERIALIZERS.register(modBus);
        WeaponAttachmentLayouts.all(); // Load and validate bundled weapon mount layouts at startup.
        ArconNetwork.register();
    }
}
