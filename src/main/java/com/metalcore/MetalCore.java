package com.metalcore;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.AddReloadListenerEvent;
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
        MinecraftForge.EVENT_BUS.addListener(MetalCore::onAddReloadListeners);
    }
    private static void onAddReloadListeners(AddReloadListenerEvent event) {
        // This listener is installed for every server datapack reload, including /reload.
        // It runs as part of the reload barrier, so presses see the new generation before ticking again.
        event.addListener((ResourceManagerReloadListener) resourceManager ->
                PressBlockEntity.invalidateAllRecipeCaches());
    }
}
