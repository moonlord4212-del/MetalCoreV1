package com.metalcore;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

public final class CoalGeneratorScreen extends AbstractContainerScreen<CoalGeneratorMenu> {
    private static final int PANEL_WIDTH = 176;
    private static final int PANEL_HEIGHT = 78;

    public CoalGeneratorScreen(CoalGeneratorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = PANEL_WIDTH;
        imageHeight = 180;
        inventoryLabelY = 84;
    }

    @Override
    protected void renderBg(GuiGraphics graphics, float partialTick, int mouseX, int mouseY) {
        int x = leftPos;
        int y = topPos;

        // Dedicated compact generator panel; no vanilla furnace background.
        graphics.fill(x, y, x + PANEL_WIDTH, y + PANEL_HEIGHT, 0xFF25292D);
        graphics.fill(x + 1, y + 1, x + PANEL_WIDTH - 1, y + PANEL_HEIGHT - 1, 0xFF343A40);
        graphics.fill(x + 2, y + 2, x + PANEL_WIDTH - 2, y + 3, 0xFF59636B);
        graphics.fill(x + 2, y + PANEL_HEIGHT - 3, x + PANEL_WIDTH - 2, y + PANEL_HEIGHT - 2, 0xFF171A1D);
        graphics.fill(x + 82, y + 8, x + 83, y + 68, 0xFF202529);

        // Dark, single fuel slot on the left.
        graphics.fill(x + 29, y + 28, x + 49, y + 48, 0xFF171A1D);
        graphics.fill(x + 30, y + 29, x + 48, y + 47, 0xFF090B0D);
        graphics.fill(x + 30, y + 29, x + 48, y + 30, 0xFF59636B);
        graphics.fill(x + 30, y + 46, x + 48, y + 47, 0xFF41494F);

        // Fire symbol and remaining burn time.
        drawFire(graphics, x + 91, y + 17);
        graphics.drawString(font, Component.literal(menu.getHeatPercent() + "%"), x + 108, y + 23, 0xFFE6E9EB, false);

        // Lightning symbol and live output in FE/s.
        drawLightning(graphics, x + 92, y + 44);
        graphics.drawString(font, Component.literal(menu.getOutputPerTick() + " FE/s"), x + 108, y + 49, 0xFFE6E9EB, false);

        // Separate inventory backing below the 176x78 generator panel.
        graphics.fill(x, y + PANEL_HEIGHT, x + PANEL_WIDTH, y + imageHeight, 0xFF25292D);
        graphics.fill(x + 1, y + PANEL_HEIGHT + 1, x + PANEL_WIDTH - 1, y + imageHeight - 1, 0xFF343A40);
        graphics.fill(x + 2, y + PANEL_HEIGHT + 2, x + PANEL_WIDTH - 2, y + PANEL_HEIGHT + 3, 0xFF59636B);
    }

    private static void drawFire(GuiGraphics graphics, int x, int y) {
        int flame = 0xFFFF9A35;
        int core = 0xFFFFD35A;
        graphics.fill(x + 3, y, x + 6, y + 3, flame);
        graphics.fill(x + 1, y + 3, x + 8, y + 9, flame);
        graphics.fill(x + 2, y + 9, x + 7, y + 12, flame);
        graphics.fill(x + 3, y + 5, x + 6, y + 10, core);
        graphics.fill(x + 4, y + 8, x + 6, y + 11, 0xFFFFF0A0);
    }

    private static void drawLightning(GuiGraphics graphics, int x, int y) {
        int bolt = 0xFFFFD84A;
        graphics.fill(x + 5, y, x + 10, y + 3, bolt);
        graphics.fill(x + 3, y + 3, x + 8, y + 6, bolt);
        graphics.fill(x + 1, y + 6, x + 6, y + 9, bolt);
        graphics.fill(x + 3, y + 9, x + 7, y + 12, bolt);
        graphics.fill(x + 5, y + 12, x + 8, y + 15, bolt);
    }

    @Override
    protected void renderLabels(GuiGraphics graphics, int mouseX, int mouseY) {
        graphics.drawString(font, Component.translatable("container.inventory"), inventoryLabelX, inventoryLabelY, 0xFFE6E9EB, false);
    }
}
