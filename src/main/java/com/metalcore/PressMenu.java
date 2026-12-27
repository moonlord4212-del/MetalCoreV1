package com.metalcore;
import java.util.Objects;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.items.SlotItemHandler;
public final class PressMenu extends AbstractContainerMenu {
    private final ContainerLevelAccess access;
    private final ContainerData data;
    public PressMenu(int id,Inventory inv,FriendlyByteBuf buf){this(id,inv,getPress(inv,buf));}
    private static PressBlockEntity getPress(Inventory inv,FriendlyByteBuf buf){
        var pos=buf.readBlockPos();
        if(inv.player.level().getBlockEntity(pos) instanceof PressBlockEntity press)return press;
        throw new IllegalStateException("Press menu opened without its block entity");
    }
    public PressMenu(int id,Inventory inv,PressBlockEntity press){
        super(ModMenuTypes.PRESS.get(),id); Objects.requireNonNull(press);
        access=ContainerLevelAccess.create(press.getLevel(),press.getBlockPos()); data=press.getContainerData();
        for(int row=0;row<3;row++)for(int col=0;col<3;col++)
            addSlot(new SlotItemHandler(press.getInventory(),col+row*3,30+col*18,24+row*18));
        addSlot(new SlotItemHandler(press.getInventory(),9,122,34){@Override public boolean mayPlace(ItemStack stack){return false;}});
        for(int row=0;row<3;row++)for(int col=0;col<9;col++)
            addSlot(new Slot(inv,col+row*9+9,8+col*18,104+row*18));
        for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+col*18,162));
        addDataSlots(data);
    }
    public int getEnergyStored(){return data.get(0);}
    public int getProgress(){return data.get(1);}
    public int getEnergyFillHeight(){return data.get(0)*53/PressBlockEntity.ENERGY_CAPACITY;}
    public int getProgressWidth(){return data.get(1)*22/PressBlockEntity.PROCESSING_TICKS;}
    @Override public ItemStack quickMoveStack(Player player,int index){
        ItemStack empty=ItemStack.EMPTY;if(index<0||index>=slots.size())return empty;
        Slot slot=slots.get(index);if(slot==null||!slot.hasItem())return empty;
        ItemStack stack=slot.getItem(),original=stack.copy();
        if(index==9){if(!moveItemStackTo(stack,10,46,true))return empty;}
        else if(index<9){if(!moveItemStackTo(stack,10,46,false))return empty;}
        else if(!moveItemStackTo(stack,0,9,false))return empty;
        if(stack.isEmpty())slot.set(ItemStack.EMPTY);else slot.setChanged();
        if(stack.getCount()==original.getCount())return empty;slot.onTake(player,stack);return original;
    }
    @Override public boolean stillValid(Player player){return stillValid(access,player,ModBlocks.get("press").get());}
}