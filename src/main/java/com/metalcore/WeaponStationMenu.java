package com.metalcore;

import java.util.Objects;
import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.items.SlotItemHandler;

public final class WeaponStationMenu extends AbstractContainerMenu {
    private static final int CATEGORY_COUNT = 7;
    private static final int PLAYER_SLOT_START = 7;
    private static final int PLAYER_SLOT_END = 43;

    // Flattened x/y pairs, copied from the supplied gui_slots.json.
    private static final int[][] SLOT_LAYOUTS = {
            {96,22,122,42,182,40,66,66,108,80},
            {48,44,114,46,195,46,84,80,144,80},
            {119,22,44,50,119,46,198,42,86,80,148,80},
            {108,24,46,54,108,46,196,45,76,80,122,80},
            {40,52,108,44,196,38,150,64,182,78},
            {76,38,120,56,194,56,110,82,156,80},
            {112,22,44,52,112,44,196,42,72,80,122,72}
    };

    private final WeaponStationBlockEntity station;
    private final ContainerLevelAccess access;
    private final ContainerData data;
    private int lastPositionCategory = -1;
    private int lastPositionMask = -1;

    public WeaponStationMenu(int id, Inventory playerInventory, FriendlyByteBuf buffer) {
        this(id, playerInventory, getStation(playerInventory, buffer));
    }

    private static WeaponStationBlockEntity getStation(Inventory inventory, FriendlyByteBuf buffer) {
        BlockPos pos = buffer.readBlockPos();
        if (inventory.player.level().getBlockEntity(pos) instanceof WeaponStationBlockEntity station) {
            return station;
        }
        throw new IllegalStateException("Weapon station menu opened without its block entity");
    }

    public WeaponStationMenu(int id, Inventory playerInventory, WeaponStationBlockEntity station) {
        super(ModMenuTypes.WEAPON_STATION.get(), id);
        this.station = Objects.requireNonNull(station);
        this.access = ContainerLevelAccess.create(station.getLevel(), station.getBlockPos());
        this.data = station.getContainerData();

        addSlot(createBlueprintSlot(121, 48));
        for (int index = 0; index < WeaponStationBlockEntity.COMPONENT_SLOT_COUNT; index++) {
            addSlot(createComponentSlot(index + 1, -1000, -1000));
        }

        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(playerInventory, col + row * 9 + 9, 50 + col * 18, 151 + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(playerInventory, col, 50 + col * 18, 213));
        }

        addDataSlots(data);
        updateSlotPositions();
    }

    public int getSelectedCategory() {
        return data.get(0);
    }

    public int getUnlockedMask() {
        return data.get(1);
    }

    public boolean isUnlocked(int category) {
        return category >= 0 && category < CATEGORY_COUNT && (getUnlockedMask() & (1 << category)) != 0;
    }

    public int getActiveSlotCount() {
        return SLOT_LAYOUTS[getSelectedCategory()].length / 2;
    }

    public static boolean isBlueprintForCategory(ItemStack stack, int category) {
        return WeaponStationBlockEntity.getBlueprintCategory(stack) == category;
    }

    private Slot createBlueprintSlot(int x, int y) {
        return new SlotItemHandler(station.getInventory(), WeaponStationBlockEntity.BLUEPRINT_SLOT, x, y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                int category = getSelectedCategory();
                return super.mayPlace(stack) && isBlueprintForCategory(stack, category) && !isUnlocked(category);
            }
        };
    }

    private Slot createComponentSlot(int inventorySlot, int x, int y) {
        return new SlotItemHandler(station.getInventory(), inventorySlot, x, y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return super.mayPlace(stack) && !WeaponStationBlockEntity.isBlueprint(stack);
            }
        };
    }

    public void updateSlotPositions() {
        int category = getSelectedCategory();
        int mask = getUnlockedMask();
        if (category == lastPositionCategory && mask == lastPositionMask) return;

        boolean unlocked = isUnlocked(category);
        slots.set(0, createBlueprintSlot(unlocked ? -1000 : 121, unlocked ? -1000 : 48));

        int[] layout = SLOT_LAYOUTS[category];
        for (int index = 0; index < WeaponStationBlockEntity.COMPONENT_SLOT_COUNT; index++) {
            if (unlocked && index * 2 + 1 < layout.length) {
                slots.set(index + 1, createComponentSlot(index + 1, layout[index * 2], layout[index * 2 + 1]));
            } else {
                slots.set(index + 1, createComponentSlot(index + 1, -1000, -1000));
            }
        }

        lastPositionCategory = category;
        lastPositionMask = mask;
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId < 0 || buttonId >= CATEGORY_COUNT) return false;
        station.setSelectedCategory(buttonId);
        updateSlotPositions();
        return true;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        ItemStack empty = ItemStack.EMPTY;
        if (index < 0 || index >= slots.size()) return empty;
        Slot slot = slots.get(index);
        if (slot == null || !slot.hasItem()) return empty;

        ItemStack stack = slot.getItem();
        ItemStack original = stack.copy();
        boolean moved;
        if (index < PLAYER_SLOT_START) {
            moved = moveItemStackTo(stack, PLAYER_SLOT_START, PLAYER_SLOT_END, true);
        } else if (isUnlocked(getSelectedCategory())) {
            moved = moveItemStackTo(stack, 1, 1 + getActiveSlotCount(), false);
        } else {
            moved = moveItemStackTo(stack, 0, 1, false);
        }
        if (!moved) return empty;
        if (stack.isEmpty()) slot.set(ItemStack.EMPTY);
        else slot.setChanged();
        if (stack.getCount() == original.getCount()) return empty;
        slot.onTake(player, stack);
        return original;
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, ModBlocks.WEAPON_STATION.get());
    }
}
