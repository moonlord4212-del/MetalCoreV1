package com.metalcore;

import java.util.Objects;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraftforge.items.SlotItemHandler;

public final class CoalGeneratorMenu extends AbstractContainerMenu {
    private final CoalGeneratorBlockEntity generator;
    private final ContainerLevelAccess access;
    private final ContainerData data;

    public CoalGeneratorMenu(int id, Inventory inventory, FriendlyByteBuf buffer) {
        this(id, inventory, getGenerator(inventory, buffer));
    }

    private static CoalGeneratorBlockEntity getGenerator(Inventory inventory, FriendlyByteBuf buffer) {
        var pos = buffer.readBlockPos();
        if (inventory.player.level().getBlockEntity(pos) instanceof CoalGeneratorBlockEntity generator) return generator;
        throw new IllegalStateException("Coal generator menu opened without its block entity");
    }

    public CoalGeneratorMenu(int id, Inventory inventory, CoalGeneratorBlockEntity generator) {
        super(ModMenuTypes.COAL_GENERATOR.get(), id);
        this.generator = Objects.requireNonNull(generator);
        this.access = ContainerLevelAccess.create(generator.getLevel(), generator.getBlockPos());
        this.data = generator.getContainerData();
        addSlot(new SlotItemHandler(generator.getFuelHandler(), 0, 31, 30));

        for (int row = 0; row < 3; row++) {
            for (int column = 0; column < 9; column++) {
                addSlot(new Slot(inventory, column + row * 9 + 9, 8 + column * 18, 102 + row * 18));
            }
        }
        for (int column = 0; column < 9; column++) {
            addSlot(new Slot(inventory, column, 8 + column * 18, 160));
        }
        addDataSlots(data);
    }

    public int getHeatPercent() { return data.get(0) * 100 / CoalGeneratorBlockEntity.HEAT_UP_TICKS; }
    public int getBurnTicksRemaining() { return data.get(1); }
    public String getBurnTimeDisplay() {
        int totalSeconds = (getBurnTicksRemaining() + 19) / 20;
        return String.format("%d:%02d", totalSeconds / 60, totalSeconds % 60);
    }
    public int getOutputPerTick() { return data.get(3) * 20; }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        ItemStack empty = ItemStack.EMPTY;
        if (index < 0 || index >= slots.size()) return empty;
        Slot slot = slots.get(index);
        if (slot == null || !slot.hasItem()) return empty;
        ItemStack stack = slot.getItem();
        ItemStack original = stack.copy();

        if (index == 0) {
            if (!moveItemStackTo(stack, 1, 37, true)) return empty;
        } else if (stack.is(Items.COAL) || stack.is(Items.COAL_BLOCK)) {
            if (!moveItemStackTo(stack, 0, 1, false)) return empty;
        } else if (index < 28) {
            if (!moveItemStackTo(stack, 28, 37, false)) return empty;
        } else if (!moveItemStackTo(stack, 1, 28, false)) {
            return empty;
        }

        if (stack.isEmpty()) slot.set(ItemStack.EMPTY);
        else slot.setChanged();
        if (stack.getCount() == original.getCount()) return empty;
        slot.onTake(player, stack);
        return original;
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, ModBlocks.get("coal_generator").get());
    }
}
