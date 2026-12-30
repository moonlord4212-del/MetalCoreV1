package com.metalcore;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

public final class CrusherScreen extends AbstractContainerScreen<CrusherMenu> {
    private static final int PANEL_WIDTH = 176;
    private static final int PANEL_HEIGHT = 86;
    private static final ResourceLocation PANEL =
            new ResourceLocation(MetalCore.MOD_ID, "textures/gui/crusher_panel.png");
    private static final ResourceLocation ARROW =
            new ResourceLocation(MetalCore.MOD_ID, "textures/gui/crusher_arrow_full.png");
    private static final ResourceLocation ENERGY =
            new ResourceLocation(MetalCore.MOD_ID, "textures/gui/crusher_energy_fill.png");
    private static final ResourceLocation INVENTORY =
            new ResourceLocation("minecraft", "textures/gui/container/generic_54.png");

    public CrusherScreen(CrusherMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = PANEL_WIDTH;
        imageHeight = 182;
        inventoryLabelX = 8;
        inventoryLabelY = 92;
    }

    @Override
    protected void renderBg(GuiGraphics graphics, float partialTick, int mouseX, int mouseY) {
        graphics.blit(PANEL, leftPos, topPos, 0, 0,
                PANEL_WIDTH, PANEL_HEIGHT, PANEL_WIDTH, PANEL_HEIGHT);
        graphics.blit(INVENTORY, leftPos, topPos + PANEL_HEIGHT,
                0, 126, 176, 96, 256, 256);

        int progressWidth = menu.getProgressWidth();
        if (progressWidth > 0) {
            graphics.blit(ARROW, leftPos + 57, topPos + 36,
                    0, 0, progressWidth, 15, 22, 15);
        }

        int energyHeight = menu.getEnergyFillHeight();
        if (energyHeight > 0) {
            graphics.blit(ENERGY, leftPos + 147, topPos + 16 + 55 - energyHeight,
                    0, 55 - energyHeight, 13, energyHeight, 13, 55);
        }
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);

        // Restore the panel's small frame over the vanilla 16x16 slot rendering,
        // then draw the pebble at 75% scale, centered inside the 12x12 frame.
        graphics.blit(PANEL, leftPos + 109, topPos + 35,
                109, 35, 16, 16, PANEL_WIDTH, PANEL_HEIGHT);
        ItemStack pebble = menu.slots.get(2).getItem();
        if (!pebble.isEmpty()) {
            graphics.pose().pushPose();
            graphics.pose().translate(leftPos + 117.0D, topPos + 43.0D, 0.0D);
            graphics.pose().scale(0.75F, 0.75F, 1.0F);
            graphics.pose().translate(-(leftPos + 117.0D), -(topPos + 43.0D), 0.0D);
            graphics.renderItem(pebble, leftPos + 110, topPos + 36);
            graphics.renderItemDecorations(font, pebble, leftPos + 110, topPos + 36);
            graphics.pose().popPose();
        }
    }

    @Override
    protected void renderLabels(GuiGraphics graphics, int mouseX, int mouseY) {
        graphics.drawString(font, Component.translatable("container.inventory"),
                8, 92, 0xFF30343A, false);
    }
}
