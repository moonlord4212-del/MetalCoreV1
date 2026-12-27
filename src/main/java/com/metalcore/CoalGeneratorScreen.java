package com.metalcore;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

public final class CoalGeneratorScreen extends AbstractContainerScreen<CoalGeneratorMenu> {
    private static final int PANEL_WIDTH = 176;
    private static final int PANEL_HEIGHT = 78;

    private static final int PANEL_BASE = 0xFF07080B;
    private static final int PANEL_SURFACE = 0xFF10131A;
    private static final int PANEL_INSET = 0xFF0A0D12;
    private static final int PANEL_EDGE = 0xFF3B3446;
    private static final int PANEL_ACCENT = 0xFF80619A;
    private static final int TEXT_MAIN = 0xFFFFFFFF;
    private static final int TEXT_MUTED = 0xFF9AA3AE;
    private static final int HEAT_COLOR = 0xFFFF9A35;
    private static final int OUTPUT_COLOR = 0xFFFFD84A;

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

        // Near-black generator frame with restrained purple edge lighting.
        graphics.fill(x, y, x + PANEL_WIDTH, y + PANEL_HEIGHT, PANEL_BASE);
        graphics.fill(x + 1, y + 1, x + PANEL_WIDTH - 1, y + PANEL_HEIGHT - 1, PANEL_SURFACE);
        graphics.fill(x + 2, y + 2, x + PANEL_WIDTH - 2, y + 3, PANEL_ACCENT);
        graphics.fill(x + 2, y + PANEL_HEIGHT - 3, x + PANEL_WIDTH - 2, y + PANEL_HEIGHT - 2, PANEL_BASE);
        graphics.fill(x + 81, y + 8, x + 82, y + 70, PANEL_EDGE);

        // Two compact readout cards mirror the approved fuel / heat / output layout.
        graphics.fill(x + 86, y + 8, x + 168, y + 36, PANEL_INSET);
        graphics.fill(x + 86, y + 42, x + 168, y + 70, PANEL_INSET);
        graphics.fill(x + 86, y + 8, x + 88, y + 36, PANEL_ACCENT);
        graphics.fill(x + 86, y + 42, x + 88, y + 70, PANEL_ACCENT);
        graphics.fill(x + 88, y + 8, x + 168, y + 9, PANEL_EDGE);
        graphics.fill(x + 88, y + 69, x + 168, y + 70, PANEL_EDGE);

        // One recessed fuel slot on the left; no additional controls or slots.
        graphics.drawString(font, Component.literal("ТОПЛИВО"), x + 22, y + 15, TEXT_MAIN, false);
        graphics.fill(x + 29, y + 28, x + 49, y + 48, PANEL_BASE);
        graphics.fill(x + 30, y + 29, x + 48, y + 47, PANEL_INSET);
        graphics.fill(x + 30, y + 29, x + 48, y + 30, PANEL_EDGE);
        graphics.fill(x + 30, y + 46, x + 48, y + 47, PANEL_EDGE);

        // Heat: flame icon and the live 0–100% value.
        drawFire(graphics, x + 92, y + 15);
        graphics.drawString(font, Component.literal("ТЕПЛО"), x + 107, y + 11, TEXT_MUTED, false);
        graphics.drawString(font, Component.literal(menu.getHeatPercent() + "%"), x + 107, y + 21, TEXT_MAIN, false);

        // Output: lightning icon and live generated power, not stored energy.
        drawLightning(graphics, x + 92, y + 48);
        graphics.drawString(font, Component.literal("ВЫХОД"), x + 107, y + 45, TEXT_MUTED, false);
        graphics.drawString(font, Component.literal(menu.getOutputPerTick() + " FE/s"), x + 107, y + 55, TEXT_MAIN, false);

        // Recessed inventory backing is local to this screen; slot rendering remains vanilla.
        graphics.fill(x, y + PANEL_HEIGHT, x + PANEL_WIDTH, y + imageHeight, PANEL_BASE);
        graphics.fill(x + 1, y + PANEL_HEIGHT + 1, x + PANEL_WIDTH - 1, y + imageHeight - 1, PANEL_SURFACE);
        graphics.fill(x + 2, y + PANEL_HEIGHT + 2, x + PANEL_WIDTH - 2, y + PANEL_HEIGHT + 3, PANEL_ACCENT);
        graphics.fill(x + 2, y + imageHeight - 3, x + PANEL_WIDTH - 2, y + imageHeight - 2, PANEL_BASE);
    }

    private static void drawFire(GuiGraphics graphics, int x, int y) {
        graphics.fill(x + 3, y, x + 7, y + 3, HEAT_COLOR);
        graphics.fill(x + 1, y + 3, x + 9, y + 9, HEAT_COLOR);
        graphics.fill(x + 2, y + 9, x + 8, y + 13, HEAT_COLOR);
        graphics.fill(x + 4, y + 5, x + 7, y + 11, 0xFFFFD35A);
        graphics.fill(x + 4, y + 9, x + 6, y + 12, 0xFFFFF0A0);
    }

    private static void drawLightning(GuiGraphics graphics, int x, int y) {
        graphics.fill(x + 5, y, x + 9, y + 4, OUTPUT_COLOR);
        graphics.fill(x + 3, y + 4, x + 8, y + 7, OUTPUT_COLOR);
        graphics.fill(x + 1, y + 7, x + 6, y + 10, OUTPUT_COLOR);
        graphics.fill(x + 3, y + 10, x + 7, y + 13, OUTPUT_COLOR);
        graphics.fill(x + 5, y + 13, x + 8, y + 15, OUTPUT_COLOR);
    }

    @Override
    protected void renderLabels(GuiGraphics graphics, int mouseX, int mouseY) {
        graphics.drawString(font, Component.translatable("container.inventory"),
            inventoryLabelX, inventoryLabelY, TEXT_MAIN, false);
    }
}
