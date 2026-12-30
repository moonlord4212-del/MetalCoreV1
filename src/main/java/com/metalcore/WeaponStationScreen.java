package com.metalcore;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;

public final class WeaponStationScreen extends AbstractContainerScreen<WeaponStationMenu> {
    private static final int CREATE_BUTTON_X = 162;
    private static final int CREATE_BUTTON_Y = 110;
    private static final int CREATE_BUTTON_WIDTH = 58;
    private static final int CREATE_BUTTON_HEIGHT = 18;
    private static final int RESULT_X = 38;
    private static final int RESULT_Y = 107;
    private static final int TAB_X = 4;
    private static final int TAB_Y = 5;
    private static final int TAB_WIDTH = 30;
    private static final int TAB_HEIGHT = 14;
    private static final String[] TAB_LABELS = {"ПИ", "ПП", "ВИН", "СН", "ДР", "ХИМ", "ПУЛ"};
    private static final String[] CATEGORY_NAMES = {
            "Пистолеты", "Пистолеты-пулемёты", "Винтовки", "Снайперские винтовки",
            "Дробовики", "Химическое оружие", "Пулемёты"
    };

    public WeaponStationScreen(WeaponStationMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 230;
        imageHeight = 236;
        titleLabelX = 8;
        titleLabelY = -1000;
        inventoryLabelX = 50;
        inventoryLabelY = 139;
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        menu.updateSlotPositions();
        super.render(graphics, mouseX, mouseY, partialTick);
        for (int index = 0; index < CATEGORY_NAMES.length; index++) {
            int x = leftPos + TAB_X + index * 32;
            int y = topPos + TAB_Y;
            if (mouseX >= x && mouseX < x + TAB_WIDTH && mouseY >= y && mouseY < y + TAB_HEIGHT) {
                graphics.renderTooltip(font, Component.literal(CATEGORY_NAMES[index]), mouseX, mouseY);
                break;
            }
        }
    }

    @Override
    protected void renderBg(GuiGraphics graphics, float partialTick, int mouseX, int mouseY) {
        int x = leftPos;
        int y = topPos;
        graphics.fill(x, y, x + imageWidth, y + imageHeight, 0xFF080A0F);
        graphics.fill(x + 2, y + 2, x + imageWidth - 2, y + imageHeight - 2, 0xFF171B24);
        graphics.fill(x + 3, y + 3, x + imageWidth - 3, y + 20, 0xFF0D1118);
        graphics.fill(x + 4, y + 21, x + imageWidth - 4, y + 136, 0xFF11151D);
        graphics.fill(x + 4, y + 138, x + imageWidth - 4, y + imageHeight - 4, 0xFF0D1118);

        for (int index = 0; index < CATEGORY_NAMES.length; index++) {
            int tabX = x + TAB_X + index * 32;
            int tabY = y + TAB_Y;
            int background = index == menu.getSelectedCategory() ? 0xFF6D527F : 0xFF252B36;
            graphics.fill(tabX, tabY, tabX + TAB_WIDTH, tabY + TAB_HEIGHT, background);
            graphics.fill(tabX, tabY, tabX + TAB_WIDTH, tabY + 1, 0xFF9A7BB2);
            int textX = tabX + (TAB_WIDTH - font.width(TAB_LABELS[index])) / 2;
            graphics.drawString(font, TAB_LABELS[index], textX, tabY + 3, 0xFFFFFFFF, false);
        }

        for (Slot slot : menu.slots) {
            if (slot.x >= 0 && slot.x + 18 <= imageWidth && slot.y >= 0 && slot.y + 18 <= imageHeight) {
                drawSlotFrame(graphics, x + slot.x, y + slot.y);
            }
        }

        drawSlotFrame(graphics, x + RESULT_X, y + RESULT_Y);
        graphics.fill(x + CREATE_BUTTON_X, y + CREATE_BUTTON_Y,
                x + CREATE_BUTTON_X + CREATE_BUTTON_WIDTH, y + CREATE_BUTTON_Y + CREATE_BUTTON_HEIGHT, 0xFF292D35);
        graphics.fill(x + CREATE_BUTTON_X, y + CREATE_BUTTON_Y,
                x + CREATE_BUTTON_X + CREATE_BUTTON_WIDTH, y + CREATE_BUTTON_Y + 1, 0xFF555B66);
        String createLabel = "СОБРАТЬ";
        graphics.drawString(font, createLabel,
                x + CREATE_BUTTON_X + (CREATE_BUTTON_WIDTH - font.width(createLabel)) / 2,
                y + CREATE_BUTTON_Y + 5, 0xFF777D87, false);

        if (!menu.isUnlocked(menu.getSelectedCategory())) {
            graphics.drawString(font, "ВСТАВЬТЕ ЧЕРТЁЖ", x + 17, y + 55, 0xFFE6E2EC, false);
            graphics.drawString(font, CATEGORY_NAMES[menu.getSelectedCategory()], x + 17, y + 68, 0xFF9C91AA, false);
        } else {
            graphics.drawString(font, "КОМПОНЕНТЫ", x + 8, y + 92, 0xFFD8D1E2, false);
        }

        // Weapon assembly remains unavailable: modules are not implemented and their slot map is pending.
        graphics.drawString(font, "СБОРКА НЕДОСТУПНА", x + 91, y + 132, 0xFF9297A1, false);
    }

    private static void drawSlotFrame(GuiGraphics graphics, int x, int y) {
        graphics.fill(x, y, x + 18, y + 18, 0xFF05070A);
        graphics.fill(x + 1, y + 1, x + 17, y + 17, 0xFF3B424D);
        graphics.fill(x + 2, y + 2, x + 16, y + 16, 0xFF171B22);
    }

    @Override
    protected void renderLabels(GuiGraphics graphics, int mouseX, int mouseY) {
        graphics.drawString(font, Component.translatable("container.inventory"),
                inventoryLabelX, inventoryLabelY, 0xFFE0E0E0, false);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0) {
            double localX = mouseX - leftPos;
            double localY = mouseY - topPos;
            if (localY >= TAB_Y && localY < TAB_Y + TAB_HEIGHT) {
                for (int index = 0; index < CATEGORY_NAMES.length; index++) {
                    int tabX = TAB_X + index * 32;
                    if (localX >= tabX && localX < tabX + TAB_WIDTH) {
                        if (minecraft.gameMode != null) {
                            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, index);
                        }
                        return true;
                    }
                }
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
