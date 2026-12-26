package com.metalcore;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.common.capabilities.ForgeCapabilities;
import net.minecraftforge.common.util.LazyOptional;
import net.minecraftforge.energy.IEnergyStorage;
import net.minecraftforge.items.IItemHandler;
import net.minecraftforge.items.ItemStackHandler;

public final class CoalGeneratorBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider {
    public static final int HEAT_UP_TICKS = 20 * 20;
    public static final int COAL_BURN_TICKS = 20 * 80;
    public static final int COAL_BLOCK_BURN_TICKS = 20 * 800;
    public static final int OUTPUT_PER_TICK = 28;

    private final ItemStackHandler fuel = new ItemStackHandler(1) {
        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return stack.is(Items.COAL) || stack.is(Items.COAL_BLOCK);
        }

        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };
    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int index) {
            return switch (index) {
                case 0 -> heatTicks;
                case 1 -> burnTicksRemaining;
                case 2 -> totalBurnTicks;
                case 3 -> availableEnergy;
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            switch (index) {
                case 0 -> heatTicks = Math.min(HEAT_UP_TICKS, value);
                case 1 -> burnTicksRemaining = Math.max(0, value);
                case 2 -> totalBurnTicks = Math.max(0, value);
                case 3 -> availableEnergy = Math.max(0, Math.min(OUTPUT_PER_TICK, value));
                default -> { }
            }
        }

        @Override
        public int getCount() {
            return 4;
        }
    };
    private final IEnergyStorage energyStorage = new IEnergyStorage() {
        @Override public int receiveEnergy(int maxReceive, boolean simulate) { return 0; }
        @Override public int extractEnergy(int maxExtract, boolean simulate) {
            return CoalGeneratorBlockEntity.this.extractEnergy(maxExtract, simulate);
        }
        @Override public int getEnergyStored() { return availableEnergy; }
        @Override public int getMaxEnergyStored() { return OUTPUT_PER_TICK; }
        @Override public boolean canExtract() { return true; }
        @Override public boolean canReceive() { return false; }
    };
    private final LazyOptional<IItemHandler> fuelCapability = LazyOptional.of(() -> fuel);
    private final LazyOptional<IEnergyStorage> energyCapability = LazyOptional.of(() -> energyStorage);

    private int burnTicksRemaining;
    private int totalBurnTicks;
    private int heatTicks;
    private int availableEnergy;

    public CoalGeneratorBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.COAL_GENERATOR.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, CoalGeneratorBlockEntity generator) {
        if (level.isClientSide) return;

        if (generator.burnTicksRemaining <= 0) generator.startFuel();
        boolean burningThisTick = generator.burnTicksRemaining > 0;
        if (burningThisTick) {
            generator.heatTicks = Math.min(HEAT_UP_TICKS, generator.heatTicks + 1);
        }

        boolean cableConnected = generator.hasRearEnergyCable();
        generator.availableEnergy = burningThisTick
                && generator.heatTicks >= HEAT_UP_TICKS && cableConnected ? OUTPUT_PER_TICK : 0;
        if (burningThisTick) generator.burnTicksRemaining--;

        boolean lit = generator.availableEnergy > 0;
        if (state.getValue(CoalGeneratorBlock.LIT) != lit) {
            level.setBlock(pos, state.setValue(CoalGeneratorBlock.LIT, lit), 3);
        }
        generator.setChanged();
    }

    private void startFuel() {
        ItemStack stack = fuel.getStackInSlot(0);
        if (stack.is(Items.COAL)) {
            burnTicksRemaining = COAL_BURN_TICKS;
        } else if (stack.is(Items.COAL_BLOCK)) {
            burnTicksRemaining = COAL_BLOCK_BURN_TICKS;
        } else {
            totalBurnTicks = 0;
            return;
        }
        totalBurnTicks = burnTicksRemaining;
        stack.shrink(1);
        fuel.setStackInSlot(0, stack);
        setChanged();
    }

    private boolean hasRearEnergyCable() {
        if (level == null || !(getBlockState().hasProperty(CoalGeneratorBlock.FACING))) return false;
        Direction rear = getBlockState().getValue(CoalGeneratorBlock.FACING).getOpposite();
        return level.getBlockState(worldPosition.relative(rear)).is(ModBlocks.get("energy_cable").get());
    }

    public boolean isConnectedAtRear(BlockPos cablePos) {
        if (!worldPosition.relative(getBlockState().getValue(CoalGeneratorBlock.FACING).getOpposite()).equals(cablePos)) {
            return false;
        }
        return level != null && level.getBlockState(cablePos).is(ModBlocks.get("energy_cable").get());
    }

    public int extractEnergy(int maxExtract, boolean simulate) {
        int extracted = Math.min(Math.max(0, maxExtract), availableEnergy);
        if (!simulate) {
            availableEnergy -= extracted;
            setChanged();
        }
        return extracted;
    }

    public int getAvailableEnergy() { return availableEnergy; }
    public int getHeatPercent() { return heatTicks * 100 / HEAT_UP_TICKS; }
    public ItemStackHandler getFuelHandler() { return fuel; }
    public ContainerData getContainerData() { return data; }

    @Override
    public Component getDisplayName() {
        return Component.translatable("block.metalcore.coal_generator");
    }

    @Override
    public net.minecraft.world.inventory.AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new CoalGeneratorMenu(id, inventory, this);
    }

    @Override
    public void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.put("Fuel", fuel.serializeNBT());
        tag.putInt("BurnTicksRemaining", burnTicksRemaining);
        tag.putInt("TotalBurnTicks", totalBurnTicks);
        tag.putInt("HeatTicks", heatTicks);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        if (tag.contains("Fuel")) fuel.deserializeNBT(tag.getCompound("Fuel"));
        burnTicksRemaining = tag.getInt("BurnTicksRemaining");
        totalBurnTicks = tag.getInt("TotalBurnTicks");
        heatTicks = Math.min(HEAT_UP_TICKS, tag.getInt("HeatTicks"));
        availableEnergy = 0;
    }

    @Override
    public <T> LazyOptional<T> getCapability(Capability<T> capability, Direction side) {
        if (capability == ForgeCapabilities.ITEM_HANDLER && (side == null || side == Direction.UP)) {
            return fuelCapability.cast();
        }
        if (capability == ForgeCapabilities.ENERGY && side == getBlockState().getValue(CoalGeneratorBlock.FACING).getOpposite()) {
            return energyCapability.cast();
        }
        return super.getCapability(capability, side);
    }

    @Override
    public void invalidateCaps() {
        super.invalidateCaps();
        fuelCapability.invalidate();
        energyCapability.invalidate();
    }
}
