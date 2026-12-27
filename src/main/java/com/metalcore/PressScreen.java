package com.metalcore;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;

public final class PressScreen extends AbstractContainerScreen<PressMenu> {
    private static final int PANEL_WIDTH = 176;
    private static final int PANEL_HEIGHT = 86;
    private static final float GUI_SCALE = 0.72F;
    private static final ResourceLocation PANEL = new ResourceLocation(MetalCore.MOD_ID, "textures/gui/press_panel.png");
    private static final ResourceLocation ARROW = new ResourceLocation(MetalCore.MOD_ID, "textures/gui/press_arrow_full.png");
    private static final ResourceLocation ENERGY = new ResourceLocation(MetalCore.MOD_ID, "textures/gui/press_energy_fill.png");
    private static final ResourceLocation INVENTORY = new ResourceLocation("minecraft", "textures/gui/container/generic_54.png");

    public PressScreen(PressMenu menu, Inventory inv, Component title) {
        super(menu, inv, title);
        imageWidth = PANEL_WIDTH;
        imageHeight = 182;
        inventoryLabelX = 8;
        inventoryLabelY = 92;
    }

    private double toLogicalX(double x) {
        return width / 2.0D + (x - width / 2.0D) / GUI_SCALE;
    }

    private double toLogicalY(double y) {
        return height / 2.0D + (y - height / 2.0D) / GUI_SCALE;
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        graphics.pose().pushPose();
        graphics.pose().translate(width / 2.0D, height / 2.0D, 0.0D);
        graphics.pose().scale(GUI_SCALE, GUI_SCALE, 1.0F);
        graphics.pose().translate(-width / 2.0D, -height / 2.0D, 0.0D);
        super.render(graphics, (int) Math.round(toLogicalX(mouseX)),
                (int) Math.round(toLogicalY(mouseY)), partialTick);
        graphics.pose().popPose();
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        return super.mouseClicked(toLogicalX(mouseX), toLogicalY(mouseY), button);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        return super.mouseReleased(toLogicalX(mouseX), toLogicalY(mouseY), button);
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        return super.mouseDragged(toLogicalX(mouseX), toLogicalY(mouseY), button,
                dragX / GUI_SCALE, dragY / GUI_SCALE);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double delta) {
        return super.mouseScrolled(toLogicalX(mouseX), toLogicalY(mouseY), delta);
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        g.blit(PANEL, leftPos, topPos, 0, 0, PANEL_WIDTH, PANEL_HEIGHT, PANEL_WIDTH, PANEL_HEIGHT);
        g.blit(INVENTORY, leftPos, topPos + PANEL_HEIGHT, 0, 126, 176, 96, 256, 256);
        int pw = menu.getProgressWidth();
        if (pw > 0) g.blit(ARROW, leftPos + 91, topPos + 35, 0, 0, pw, 15, 22, 15);
        int eh = menu.getEnergyFillHeight();
        if (eh > 0) g.blit(ENERGY, leftPos + 151, topPos + 23 + 53 - eh, 0, 53 - eh, 8, eh, 8, 53);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, Component.translatable("container.inventory"),
                8, 92, 0xFF30343A, false);
    }
}
