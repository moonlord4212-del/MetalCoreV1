package com.metalcore;

import com.metalcore.energy.EnergyNetworkManager;
import com.metalcore.energy.IEnergyNetworkConsumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.items.ItemStackHandler;

public final class CrusherBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider, IEnergyNetworkConsumer {
    public static final int ENERGY_CAPACITY = 2240;
    public static final int ENERGY_PER_TICK = 7;
    public static final int ENERGY_INPUT_PER_TICK = 7;
    public static final int PROCESSING_TICKS = 320;

    private static final int INPUT_SLOT = 0;
    private static final int DUST_SLOT = 1;
    private static final int PEBBLE_SLOT = 2;
    private static final int CRUSHER_LOGIC_VERSION = 1;

    private final ItemStackHandler inventory = new ItemStackHandler(3) {
        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return slot == INPUT_SLOT && isValidOre(stack);
        }

        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int index) {
            return index == 0 ? energyStored : index == 1 ? progress : 0;
        }

        @Override
        public void set(int index, int value) {
            if (index == 0) energyStored = Math.max(0, Math.min(ENERGY_CAPACITY, value));
            if (index == 1) progress = Math.max(0, Math.min(PROCESSING_TICKS, value));
        }

        @Override
        public int getCount() {
            return 2;
        }
    };

    private int energyStored;
    private int progress;
    private ResourceLocation activeOreId;

    public CrusherBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.CRUSHER.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, CrusherBlockEntity crusher) {
        if (level.isClientSide) return;

        crusher.pullRearEnergy();

        ItemStack input = crusher.inventory.getStackInSlot(INPUT_SLOT);
        ItemStack dustResult = getDustResult(input);
        if (dustResult.isEmpty()) {
            crusher.progress = 0;
            crusher.activeOreId = null;
            crusher.setLit(false);
            crusher.setChanged();
            return;
        }

        ResourceLocation currentOreId = BuiltInRegistries.ITEM.getKey(input.getItem());
        if (crusher.activeOreId != null && !crusher.activeOreId.equals(currentOreId)) {
            crusher.progress = 0;
        }
        crusher.activeOreId = currentOreId;

        ItemStack pebbleResult = new ItemStack(ModItems.get("stone_pebble").get());
        if (!crusher.canAcceptOutput(DUST_SLOT, dustResult)
                || !crusher.canAcceptOutput(PEBBLE_SLOT, pebbleResult)) {
            crusher.setLit(false);
            crusher.setChanged();
            return;
        }

        if (crusher.energyStored < ENERGY_PER_TICK) {
            crusher.setLit(false);
            crusher.setChanged();
            return;
        }

        crusher.energyStored -= ENERGY_PER_TICK;
        crusher.progress++;
        crusher.setLit(true);

        if (crusher.progress >= PROCESSING_TICKS) {
            crusher.inventory.extractItem(INPUT_SLOT, 1, false);
            crusher.insertOutput(DUST_SLOT, dustResult);
            crusher.insertOutput(PEBBLE_SLOT, pebbleResult);
            crusher.progress = 0;
            crusher.activeOreId = null;
            crusher.setLit(false);
        }
        crusher.setChanged();
    }

    /**
     * Accepts metal ore block items with a matching Arcon metal dust.
     * Vanilla deepslate and nether ore variants are normalized to their base metal ID.
     */
    public static boolean isValidOre(ItemStack stack) {
        return !getMetalId(stack).isEmpty();
    }

    private static String getMetalId(ItemStack stack) {
        if (stack.isEmpty()) return "";
        String path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
        if (path.startsWith("deepslate_")) path = path.substring("deepslate_".length());
        else if (path.startsWith("nether_")) path = path.substring("nether_".length());
        if (!path.endsWith("_ore")) return "";
        String metalId = path.substring(0, path.length() - "_ore".length());
        return GeneratedCatalog.METAL_DUSTS.contains(metalId) ? metalId : "";
    }

    private static ItemStack getDustResult(ItemStack input) {
        String metalId = getMetalId(input);
        if (metalId.isEmpty()) return ItemStack.EMPTY;
        return new ItemStack(ModItems.get(metalId + "_dust").get());
    }

    private boolean canAcceptOutput(int slot, ItemStack result) {
        ItemStack current = inventory.getStackInSlot(slot);
        if (current.isEmpty()) return true;
        return ItemStack.isSameItemSameTags(current, result)
                && current.getCount() + result.getCount()
                <= Math.min(current.getMaxStackSize(), inventory.getSlotLimit(slot));
    }

    private void insertOutput(int slot, ItemStack result) {
        ItemStack current = inventory.getStackInSlot(slot);
        if (current.isEmpty()) {
            inventory.setStackInSlot(slot, result.copy());
        } else {
            ItemStack merged = current.copy();
            merged.grow(result.getCount());
            inventory.setStackInSlot(slot, merged);
        }
    }

    private void setLit(boolean lit) {
        if (level == null || level.isClientSide || !getBlockState().hasProperty(CrusherBlock.LIT)) return;
        BlockState current = getBlockState();
        if (current.getValue(CrusherBlock.LIT) != lit) {
            level.setBlock(worldPosition, current.setValue(CrusherBlock.LIT, lit), 3);
        }
    }

    private void pullRearEnergy() {
        if (level == null || !getBlockState().hasProperty(CrusherBlock.FACING)) return;
        Direction rear = getBlockState().getValue(CrusherBlock.FACING).getOpposite();
        BlockPos cablePos = worldPosition.relative(rear);
        if (!level.getBlockState(cablePos).is(ModBlocks.ENERGY_CABLE.get())
                || energyStored >= ENERGY_CAPACITY) return;

        int maxInput = Math.min(ENERGY_INPUT_PER_TICK, ENERGY_CAPACITY - energyStored);
        int amount = EnergyNetworkManager.extractEnergyForConsumer(level, cablePos, this, maxInput);
        if (amount > 0) {
            energyStored = Math.min(ENERGY_CAPACITY, energyStored + amount);
            setChanged();
        }
    }

    public ItemStackHandler getInventory() {
        return inventory;
    }

    public ContainerData getContainerData() {
        return data;
    }

    @Override
    public boolean isConnectedAtRear(BlockPos cablePos) {
        if (level == null || !getBlockState().hasProperty(CrusherBlock.FACING)) return false;
        Direction rear = getBlockState().getValue(CrusherBlock.FACING).getOpposite();
        return worldPosition.relative(rear).equals(cablePos)
                && level.getBlockState(cablePos).is(ModBlocks.ENERGY_CABLE.get());
    }

    @Override
    public int getEnergyStored() {
        return energyStored;
    }

    @Override
    public int getEnergyCapacity() {
        return ENERGY_CAPACITY;
    }

    @Override
    public int getEnergyInputPerTick() {
        return ENERGY_INPUT_PER_TICK;
    }

    public int getProgress() {
        return progress;
    }

    public SimpleContainer getInventoryForDrops() {
        SimpleContainer drops = new SimpleContainer(inventory.getSlots());
        for (int slot = 0; slot < inventory.getSlots(); slot++) {
            drops.setItem(slot, inventory.getStackInSlot(slot).copy());
        }
        return drops;
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("block.metalcore.crusher");
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new CrusherMenu(id, inventory, this);
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putInt("CrusherLogicVersion", CRUSHER_LOGIC_VERSION);
        tag.put("Inventory", inventory.serializeNBT());
        tag.putInt("EnergyStored", energyStored);
        tag.putInt("Progress", progress);
        if (activeOreId != null) tag.putString("ActiveOre", activeOreId.toString());
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        int logicVersion = tag.contains("CrusherLogicVersion") ? tag.getInt("CrusherLogicVersion") : 0;
        if (logicVersion < 0 || logicVersion > CRUSHER_LOGIC_VERSION) {
            throw new IllegalStateException("Unsupported crusher save logic version: " + logicVersion);
        }
        if (tag.contains("Inventory")) inventory.deserializeNBT(tag.getCompound("Inventory"));
        energyStored = Math.max(0, Math.min(ENERGY_CAPACITY, tag.getInt("EnergyStored")));
        progress = Math.max(0, Math.min(PROCESSING_TICKS, tag.getInt("Progress")));
        activeOreId = tag.contains("ActiveOre")
                ? ResourceLocation.tryParse(tag.getString("ActiveOre")) : null;
    }
}
