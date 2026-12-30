package com.metalcore;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.Container;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

public final class MetalCraftingTableMenu extends AbstractContainerMenu {
    private static final int RESULT_SLOT = 9;
    private static final int PLAYER_SLOT_START = 10;
    private static final int PLAYER_SLOT_END = 46;

    private final MetalCraftingTableBlockEntity table;
    private final MetalCraftingTableBlockEntity.PersistentCraftingGrid craftingGrid;
    private final SimpleContainer resultInventory = new SimpleContainer(1);
    private final ContainerLevelAccess access;
    private final Level level;
    private Recipe<CraftingContainer> currentRecipe;

    public MetalCraftingTableMenu(int id, Inventory playerInventory, FriendlyByteBuf buffer) {
        this(id, playerInventory, getTable(playerInventory, buffer));
    }

    private static MetalCraftingTableBlockEntity getTable(Inventory inventory, FriendlyByteBuf buffer) {
        BlockPos pos = buffer.readBlockPos();
        if (inventory.player.level().getBlockEntity(pos) instanceof MetalCraftingTableBlockEntity table) {
            return table;
        }
        throw new IllegalStateException("Metal crafting table menu opened without its block entity");
    }

    public MetalCraftingTableMenu(int id, Inventory playerInventory, MetalCraftingTableBlockEntity table) {
        super(ModMenuTypes.METAL_CRAFTING_TABLE.get(), id);
        this.table = table;
        this.craftingGrid = table.getCraftingGrid();
        this.access = ContainerLevelAccess.create(table.getLevel(), table.getBlockPos());
        this.level = playerInventory.player.level();
        this.craftingGrid.addListener(this);

        for (int slot = 0; slot < MetalCraftingTableBlockEntity.GRID_SIZE; slot++) {
            addSlot(new Slot(craftingGrid, slot, 30 + (slot % 3) * 18, 17 + (slot / 3) * 18));
        }

        addSlot(new Slot(resultInventory, 0, 124, 35) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }

            @Override
            public boolean mayPickup(Player player) {
                return hasItem();
            }

            @Override
            public void onTake(Player player, ItemStack stack) {
                stack.onCraftedBy(player.level(), player, stack.getCount());
                consumeCraftingRecipe(player);
                super.onTake(player, stack);
            }
        });

        for (int row = 0; row < 3; row++) {
            for (int column = 0; column < 9; column++) {
                addSlot(new Slot(playerInventory, column + row * 9 + 9,
                        8 + column * 18, 84 + row * 18));
            }
        }
        for (int column = 0; column < 9; column++) {
            addSlot(new Slot(playerInventory, column, 8 + column * 18, 142));
        }

        slotsChanged(craftingGrid);
    }

    @Override
    public void slotsChanged(Container container) {
        super.slotsChanged(container);
        if (container == craftingGrid) updateResult();
    }

    private void updateResult() {
        if (level.isClientSide) return;
        currentRecipe = level.getRecipeManager()
                .getRecipesFor(RecipeType.CRAFTING, craftingGrid, level)
                .stream()
                .findFirst()
                .orElse(null);
        ItemStack result = currentRecipe == null
                ? ItemStack.EMPTY
                : currentRecipe.assemble(craftingGrid, level.registryAccess());
        resultInventory.setItem(0, result);
        broadcastChanges();
    }

    private void consumeCraftingRecipe(Player player) {
        Recipe<CraftingContainer> recipe = currentRecipe;
        if (recipe == null || level.isClientSide) return;

        NonNullList<ItemStack> remainders = recipe.getRemainingItems(craftingGrid);
        player.awardRecipes(List.of(recipe));

        for (int slot = 0; slot < MetalCraftingTableBlockEntity.GRID_SIZE; slot++) {
            if (!craftingGrid.getItem(slot).isEmpty()) {
                craftingGrid.removeItem(slot, 1);
            }
            ItemStack remainder = remainders.get(slot);
            if (!remainder.isEmpty()) insertRemainder(player, slot, remainder);
        }

        craftingGrid.setChanged();
        updateResult();
    }

    private void insertRemainder(Player player, int slot, ItemStack remainder) {
        ItemStack existing = craftingGrid.getItem(slot);
        if (existing.isEmpty()) {
            craftingGrid.setItem(slot, remainder.copy());
            return;
        }

        if (ItemStack.isSameItemSameTags(existing, remainder)) {
            int capacity = Math.max(0, existing.getMaxStackSize() - existing.getCount());
            int moved = Math.min(capacity, remainder.getCount());
            if (moved > 0) {
                existing.grow(moved);
                remainder.shrink(moved);
                craftingGrid.setChanged();
            }
        }

        if (!remainder.isEmpty() && !player.getInventory().add(remainder)) {
            player.drop(remainder, false);
        }
    }

    private static boolean canFitEntireStack(ItemStack stack, Inventory inventory) {
        int remaining = stack.getCount();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            ItemStack existing = inventory.getItem(slot);
            if (existing.isEmpty()) {
                remaining -= Math.min(inventory.getMaxStackSize(), stack.getMaxStackSize());
            } else if (ItemStack.isSameItemSameTags(existing, stack)) {
                int limit = Math.min(existing.getMaxStackSize(), stack.getMaxStackSize());
                remaining -= Math.max(0, limit - existing.getCount());
            }
            if (remaining <= 0) return true;
        }
        return false;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        ItemStack empty = ItemStack.EMPTY;
        if (index < 0 || index >= slots.size()) return empty;
        Slot slot = slots.get(index);
        if (slot == null || !slot.hasItem()) return empty;

        if (index == RESULT_SLOT) {
            ItemStack firstCrafted = ItemStack.EMPTY;
            while (slot.hasItem()) {
                ItemStack output = slot.getItem();
                if (!canFitEntireStack(output, player.getInventory())) break;
                ItemStack before = output.copy();
                if (!moveItemStackTo(output, PLAYER_SLOT_START, PLAYER_SLOT_END, true)) break;
                if (!output.isEmpty()) break;
                if (firstCrafted.isEmpty()) firstCrafted = before.copy();
                slot.onQuickCraft(output, before);
                slot.onTake(player, before);
            }
            return firstCrafted;
        }

        ItemStack stack = slot.getItem();
        ItemStack original = stack.copy();
        boolean moved;
        if (index < MetalCraftingTableBlockEntity.GRID_SIZE) {
            moved = moveItemStackTo(stack, PLAYER_SLOT_START, PLAYER_SLOT_END, true);
        } else {
            moved = moveItemStackTo(stack, 0, MetalCraftingTableBlockEntity.GRID_SIZE, false);
        }
        if (!moved) return empty;

        if (stack.isEmpty()) slot.set(ItemStack.EMPTY);
        else slot.setChanged();
        if (stack.getCount() == original.getCount()) return empty;
        slot.onTake(player, stack);
        return original;
    }

    @Override
    public void removed(Player player) {
        super.removed(player);
        craftingGrid.removeListener(this);
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, ModBlocks.METAL_CRAFTING_TABLE.get());
    }
}
