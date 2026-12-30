package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

public final class MetalCraftingTableBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider {
    public static final int GRID_SIZE = 9;
    private static final int SAVE_LOGIC_VERSION = 1;

    private boolean loading;
    private final List<MetalCraftingTableMenu> openMenus = new ArrayList<>();
    private final PersistentCraftingGrid craftingGrid = new PersistentCraftingGrid(this);

    public MetalCraftingTableBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.METAL_CRAFTING_TABLE.get(), pos, state);
    }

    private void onGridChanged() {
        if (loading) return;
        setChanged();
        for (MetalCraftingTableMenu menu : List.copyOf(openMenus)) menu.onCraftingGridChanged();
    }

    void addMenu(MetalCraftingTableMenu menu) {
        openMenus.add(menu);
    }

    void removeMenu(MetalCraftingTableMenu menu) {
        openMenus.remove(menu);
    }

    public PersistentCraftingGrid getCraftingGrid() {
        return craftingGrid;
    }

    public SimpleContainer getInventoryForDrops() {
        SimpleContainer copy = new SimpleContainer(GRID_SIZE);
        for (int slot = 0; slot < GRID_SIZE; slot++) {
            copy.setItem(slot, craftingGrid.getItem(slot).copy());
        }
        return copy;
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("block.metalcore.metal_crafting_table");
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new MetalCraftingTableMenu(id, inventory, this);
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putInt("MetalCraftingTableLogicVersion", SAVE_LOGIC_VERSION);
        ListTag items = new ListTag();
        for (int slot = 0; slot < GRID_SIZE; slot++) {
            ItemStack stack = craftingGrid.getItem(slot);
            if (!stack.isEmpty()) {
                CompoundTag itemTag = stack.save(new CompoundTag());
                itemTag.putByte("Slot", (byte) slot);
                items.add(itemTag);
            }
        }
        tag.put("Items", items);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        int logicVersion = tag.contains("MetalCraftingTableLogicVersion")
                ? tag.getInt("MetalCraftingTableLogicVersion") : 0;
        if (logicVersion < 0 || logicVersion > SAVE_LOGIC_VERSION) {
            throw new IllegalStateException("Unsupported metal crafting table save logic version: " + logicVersion);
        }

        loading = true;
        try {
            craftingGrid.clearContent();
            if (tag.contains("Items", Tag.TAG_LIST)) {
                ListTag items = tag.getList("Items", Tag.TAG_COMPOUND);
                for (int index = 0; index < items.size(); index++) {
                    CompoundTag itemTag = items.getCompound(index);
                    int slot = itemTag.getByte("Slot") & 255;
                    if (slot >= 0 && slot < GRID_SIZE) {
                        craftingGrid.setItem(slot, ItemStack.of(itemTag));
                    }
                }
            }
        } finally {
            loading = false;
        }
    }

    public static final class PersistentCraftingGrid extends SimpleContainer implements CraftingContainer {
        private final MetalCraftingTableBlockEntity owner;

        private PersistentCraftingGrid(MetalCraftingTableBlockEntity owner) {
            super(GRID_SIZE);
            this.owner = owner;
        }

        @Override
        public int getWidth() {
            return 3;
        }

        @Override
        public int getHeight() {
            return 3;
        }

        @Override
        public List<ItemStack> getItems() {
            List<ItemStack> items = new ArrayList<>(getContainerSize());
            for (int slot = 0; slot < getContainerSize(); slot++) items.add(getItem(slot));
            return items;
        }

        @Override
        public void setChanged() {
            super.setChanged();
            owner.onGridChanged();
        }
    }
}
