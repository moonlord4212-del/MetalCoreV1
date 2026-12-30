package com.metalcore;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.items.ItemStackHandler;

public final class WeaponStationBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider {
    public static final int STATION_LOGIC_VERSION = 1;
    public static final int BLUEPRINT_SLOT = 0;
    public static final int COMPONENT_SLOT_COUNT = 6;
    private static final int INVENTORY_SIZE = 1 + COMPONENT_SLOT_COUNT;
    private static final int CATEGORY_COUNT = 7;

    private int unlockedMask;
    private int selectedCategory;
    private boolean suppressBlueprintProcessing;
    private boolean processingBlueprint;

    private final ItemStackHandler inventory = new ItemStackHandler(INVENTORY_SIZE) {
        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            if (slot == BLUEPRINT_SLOT) {
                int category = getBlueprintCategory(stack);
                return category >= 0 && !isUnlocked(category);
            }
            return slot > BLUEPRINT_SLOT && slot < INVENTORY_SIZE && !isBlueprint(stack);
        }

        @Override
        public int getSlotLimit(int slot) {
            return slot == BLUEPRINT_SLOT ? 1 : 64;
        }

        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
            if (slot == BLUEPRINT_SLOT) processBlueprintSlot();
        }
    };

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int index) {
            return switch (index) {
                case 0 -> selectedCategory;
                case 1 -> unlockedMask;
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            if (index == 0) selectedCategory = Math.max(0, Math.min(CATEGORY_COUNT - 1, value));
            if (index == 1) unlockedMask = value & ((1 << CATEGORY_COUNT) - 1);
        }

        @Override
        public int getCount() {
            return 2;
        }
    };

    public WeaponStationBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.WEAPON_STATION.get(), pos, state);
    }

    public static int getBlueprintCategory(ItemStack stack) {
        if (stack.isEmpty()) return -1;
        String path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
        return switch (path) {
            case "pistol_blueprint" -> 0;
            case "smg_blueprint" -> 1;
            case "rifle_blueprint" -> 2;
            case "sniper_blueprint" -> 3;
            case "shotgun_blueprint" -> 4;
            case "chemical_blueprint" -> 5;
            case "machinegun_blueprint" -> 6;
            default -> -1;
        };
    }

    public static boolean isBlueprint(ItemStack stack) {
        return getBlueprintCategory(stack) >= 0;
    }

    private boolean isUnlocked(int category) {
        return category >= 0 && category < CATEGORY_COUNT && (unlockedMask & (1 << category)) != 0;
    }

    private void processBlueprintSlot() {
        if (suppressBlueprintProcessing || processingBlueprint || level == null || level.isClientSide) return;
        ItemStack blueprint = inventory.getStackInSlot(BLUEPRINT_SLOT);
        int category = getBlueprintCategory(blueprint);
        if (category < 0 || isUnlocked(category)) return;

        processingBlueprint = true;
        try {
            unlockedMask |= 1 << category;
            inventory.extractItem(BLUEPRINT_SLOT, 1, false);
            setChanged();
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3);
        } finally {
            processingBlueprint = false;
        }
    }

    public void setSelectedCategory(int category) {
        selectedCategory = Math.max(0, Math.min(CATEGORY_COUNT - 1, category));
        setChanged();
    }

    public ItemStackHandler getInventory() {
        return inventory;
    }

    public ContainerData getContainerData() {
        return data;
    }

    public int getUnlockedMask() {
        return unlockedMask;
    }

    public SimpleContainer getInventoryForDrops() {
        SimpleContainer copy = new SimpleContainer(inventory.getSlots());
        for (int slot = 0; slot < inventory.getSlots(); slot++) {
            copy.setItem(slot, inventory.getStackInSlot(slot).copy());
        }
        return copy;
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("item.metalcore.weapon_station");
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory playerInventory, Player player) {
        return new WeaponStationMenu(id, playerInventory, this);
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putInt("WeaponStationLogicVersion", STATION_LOGIC_VERSION);
        tag.put("Inventory", inventory.serializeNBT());
        tag.putInt("UnlockedCategories", unlockedMask);
        tag.putInt("SelectedCategory", selectedCategory);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        int logicVersion = tag.contains("WeaponStationLogicVersion")
                ? tag.getInt("WeaponStationLogicVersion") : 0;
        if (logicVersion < 0 || logicVersion > STATION_LOGIC_VERSION) {
            throw new IllegalStateException("Unsupported weapon station save logic version: " + logicVersion);
        }

        suppressBlueprintProcessing = true;
        try {
            if (tag.contains("Inventory")) inventory.deserializeNBT(tag.getCompound("Inventory"));
        } finally {
            suppressBlueprintProcessing = false;
        }
        unlockedMask = tag.getInt("UnlockedCategories") & ((1 << CATEGORY_COUNT) - 1);
        selectedCategory = Math.max(0, Math.min(CATEGORY_COUNT - 1, tag.getInt("SelectedCategory")));
    }
}
