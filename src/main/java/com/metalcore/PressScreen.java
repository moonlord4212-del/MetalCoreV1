package com.metalcore;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
public final class PressScreen extends AbstractContainerScreen<PressMenu> {
    private static final int PANEL_WIDTH=176,PANEL_HEIGHT=86;
    private static final ResourceLocation PANEL=new ResourceLocation(MetalCore.MOD_ID,"textures/gui/press_panel.png");
    private static final ResourceLocation ARROW=new ResourceLocation(MetalCore.MOD_ID,"textures/gui/press_arrow_full.png");
    private static final ResourceLocation ENERGY=new ResourceLocation(MetalCore.MOD_ID,"textures/gui/press_energy_fill.png");
    private static final ResourceLocation INVENTORY=new ResourceLocation("minecraft","textures/gui/container/generic_54.png");
    public PressScreen(PressMenu menu,Inventory inv,Component title){super(menu,inv,title);imageWidth=PANEL_WIDTH;imageHeight=182;inventoryLabelY=92;}
    @Override protected void renderBg(GuiGraphics g,float partialTick,int mouseX,int mouseY){
        g.blit(PANEL,leftPos,topPos,0,0,PANEL_WIDTH,PANEL_HEIGHT);
        g.blit(INVENTORY,leftPos,topPos+PANEL_HEIGHT,0,126,176,96,256,256);
        int pw=menu.getProgressWidth();if(pw>0)g.blit(ARROW,leftPos+91,topPos+35,0,0,pw,15,22,15);
        int eh=menu.getEnergyFillHeight();if(eh>0)g.blit(ENERGY,leftPos+151,topPos+23+53-eh,0,53-eh,8,eh,8,53);
    }
    @Override protected void renderLabels(GuiGraphics g,int mouseX,int mouseY){
        g.drawString(font,Component.translatable("container.inventory"),inventoryLabelX,inventoryLabelY,0xFF202020,false);
    }
}