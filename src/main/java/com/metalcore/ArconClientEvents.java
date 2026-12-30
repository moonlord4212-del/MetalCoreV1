package com.metalcore;

import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.entity.ZombieRenderer;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ArconClientEvents {
    private static ClientLevel badBalanceLevel;
    private static long badBalanceUntilTick;
    private static double badBalanceSlowdownPercent;

    private ArconClientEvents() {}

    public static void applyPostBlockTurnPenalty(int durationTicks, double slowdownPercent) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.level == null) return;
        badBalanceLevel = minecraft.level;
        badBalanceUntilTick = minecraft.level.getGameTime() + Math.max(1, durationTicks);
        badBalanceSlowdownPercent = Mth.clamp(slowdownPercent, 0.0D, 95.0D);
    }

    public static double getTurnMultiplier(LocalPlayer player) {
        if (player == null) return 1.0D;
        double multiplier = 1.0D;

        if (player.isBlocking()) {
            ItemStack shield = player.getUseItem();
            for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
                if (entry.getKey() instanceof ArconEnchantment arcon
                        && arcon.spec().effect().equals("shield_turn_penalty")) {
                    multiplier *= 1.0D - arcon.spec().value(entry.getValue()) / 100.0D;
                }
            }
        }

        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.level != null && badBalanceLevel == minecraft.level
                && minecraft.level.getGameTime() < badBalanceUntilTick) {
            multiplier *= 1.0D - badBalanceSlowdownPercent / 100.0D;
        } else if (badBalanceLevel != minecraft.level) {
            badBalanceLevel = null;
            badBalanceUntilTick = 0L;
            badBalanceSlowdownPercent = 0.0D;
        }

        return Mth.clamp(multiplier, 0.05D, 1.0D);
    }

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.RUNNER_ZOMBIE.get(), ZombieRenderer::new);
    }

    @SubscribeEvent
    public static void onClientSetup(FMLClientSetupEvent event) {
        event.enqueueWork(() -> {
            MenuScreens.register(ModMenuTypes.COAL_GENERATOR.get(), CoalGeneratorScreen::new);
            MenuScreens.register(ModMenuTypes.PRESS.get(), PressScreen::new);
            MenuScreens.register(ModMenuTypes.CRUSHER.get(), CrusherScreen::new);
            MenuScreens.register(ModMenuTypes.WEAPON_STATION.get(), WeaponStationScreen::new);
            MenuScreens.register(ModMenuTypes.METAL_CRAFTING_TABLE.get(), MetalCraftingTableScreen::new);
        });
    }
}
