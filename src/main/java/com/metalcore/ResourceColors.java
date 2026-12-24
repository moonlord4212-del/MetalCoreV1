package com.metalcore;

import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterColorHandlersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ResourceColors {
    @SubscribeEvent
    public static void registerBlockColors(RegisterColorHandlersEvent.Block event) {
        ModBlocks.STORAGE_BLOCKS.forEach((id, block) ->
            event.getBlockColors().register(
                (state, level, pos, tintIndex) -> MetalCatalogue.colorForId(id),
                block.get()
            )
        );
    }

    @SubscribeEvent
    public static void registerItemColors(RegisterColorHandlersEvent.Item event) {
        ModItems.STORAGE_BLOCK_ITEMS.forEach((id, item) ->
            event.getItemColors().register(
                (stack, tintIndex) -> MetalCatalogue.colorForId(id),
                item.get()
            )
        );
    }

    private ResourceColors() {}
}
