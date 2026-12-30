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

public final class CrusherMenu extends AbstractContainerMenu {
    private final ContainerLevelAccess access;
    private final ContainerData data;

    public CrusherMenu(int id, Inventory inventory, FriendlyByteBuf buffer) {
        this(id, inventory, getCrusher(inventory, buffer));
    }

    private static CrusherBlockEntity getCrusher(Inventory inventory, FriendlyByteBuf buffer) {
        var pos = buffer.readBlockPos();
        if (inventory.player.level().getBlockEntity(pos) instanceof CrusherBlockEntity crusher) return crusher;
        throw new IllegalStateException("Crusher menu opened without its block entity");
    }

    public CrusherMenu(int id, Inventory inventory, CrusherBlockEntity crusher) {
        super(ModMenuTypes.CRUSHER.get(), id);
        Objects.requireNonNull(crusher);
        access = ContainerLevelAccess.create(crusher.getLevel(), crusher.getBlockPos());
        data = crusher.getContainerData();

        addSlot(new SlotItemHandler(crusher.getInventory(), 0, 30, 35));
        addSlot(new SlotItemHandler(crusher.getInventory(), 1, 90, 35) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }
        });
        addSlot(new SlotItemHandler(crusher.getInventory(), 2, 111, 37) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }

            @Override
            public boolean isHovering(double mouseX, double mouseY) {
                return mouseX >= x && mouseX < x + 12 && mouseY >= y && mouseY < y + 12;
            }
        });

        for (int row = 0; row < 3; row++) {
            for (int column = 0; column < 9; column++) {
                addSlot(new Slot(inventory, column + row * 9 + 9,
                        8 + column * 18, 104 + row * 18));
            }
        }
        for (int column = 0; column < 9; column++) {
            addSlot(new Slot(inventory, column, 8 + column * 18, 162));
        }
        addDataSlots(data);
    }

    public int getEnergyStored() {
        return data.get(0);
    }

    public int getProgress() {
        return data.get(1);
    }

    public int getEnergyFillHeight() {
        return data.get(0) * 55 / CrusherBlockEntity.ENERGY_CAPACITY;
    }

    public int getProgressWidth() {
        return data.get(1) * 22 / CrusherBlockEntity.PROCESSING_TICKS;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        ItemStack empty = ItemStack.EMPTY;
        if (index < 0 || index >= slots.size()) return empty;
        Slot slot = slots.get(index);
        if (slot == null || !slot.hasItem()) return empty;

        ItemStack stack = slot.getItem();
        ItemStack original = stack.copy();
        if (index < 3) {
            if (!moveItemStackTo(stack, 3, 39, true)) return empty;
        } else if (CrusherBlockEntity.isValidOre(stack)) {
            if (!moveItemStackTo(stack, 0, 1, false)) return empty;
        } else {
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
        return stillValid(access, player, ModBlocks.CRUSHER.get());
    }
}
