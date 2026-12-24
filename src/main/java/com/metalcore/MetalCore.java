package com.metalcore;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
@Mod(MetalCore.MOD_ID)
public class MetalCore {
 public static final String MOD_ID="metalcore";
 public MetalCore(){IEventBus bus=FMLJavaModLoadingContext.get().getModEventBus();ModBlocks.BLOCKS.register(bus);ModItems.ITEMS.register(bus);ModCreativeTabs.CREATIVE_TABS.register(bus);}
}