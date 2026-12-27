package com.metalcore;

import com.metalcore.energy.IEnergyNetworkProducer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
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

public final class CoalGeneratorBlockEntity extends BlockEntity implements net.minecraft.world.MenuProvider, IEnergyNetworkProducer {
    public static final int HEAT_UP_TICKS = 20 * 10;
    public static final int REFUEL_GRACE_TICKS = 20 * 20;
    public static final int HEAT_COOLDOWN_TICKS = 20 * 10;
    public static final int OUTPUT_RAMP_UP_TICKS = 20 * 6;
    public static final int OUTPUT_RAMP_DOWN_TICKS = 20 * 4;
    public static final int COAL_BURN_TICKS = 20 * 20;
    public static final int COAL_BLOCK_BURN_TICKS = 20 * 50;
    public static final int OUTPUT_PER_TICK = 28;
    private static final int POWER_SCALE = 100;
    private static final int MAX_OUTPUT_POWER = OUTPUT_PER_TICK * POWER_SCALE;
    private static final int GENERATOR_LOGIC_VERSION = 3;
    private static final int LEGACY_HEAT_UP_TICKS_V1 = 20 * 20;
    private static final int LEGACY_HEAT_UP_TICKS_V2 = 20 * 40;
    private static final int LEGACY_COAL_BURN_TICKS = 20 * 80;
    private static final int LEGACY_COAL_BLOCK_BURN_TICKS = 20 * 260;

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
                case 4 -> outputPower / POWER_SCALE;
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            switch (index) {
                case 0 -> heatTicks = Math.max(0, Math.min(HEAT_UP_TICKS, value));
                case 1 -> burnTicksRemaining = Math.max(0, value);
                case 2 -> totalBurnTicks = Math.max(0, value);
                case 3 -> availableEnergy = Math.max(0, Math.min(OUTPUT_PER_TICK, value));
                case 4 -> outputPower = Math.max(0, Math.min(MAX_OUTPUT_POWER, value * POWER_SCALE));
                default -> { }
            }
        }

        @Override
        public int getCount() {
            return 5;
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
    private int outputPower;
    private int outputRampUpRemainder;
    private int availableEnergy;
    private boolean refuelGraceActive;
    private int refuelGraceTicksRemaining;
    private int shutdownTicksElapsed;
    private int shutdownStartHeat;
    private int shutdownStartPower;

    public CoalGeneratorBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.COAL_GENERATOR.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, CoalGeneratorBlockEntity generator) {
        if (level.isClientSide) return;

        boolean burningThisTick = false;
        if (generator.burnTicksRemaining > 0) {
            generator.advanceBurningTick();
            burningThisTick = true;
        } else if (generator.refuelGraceActive) {
            if (generator.refuelGraceTicksRemaining > 0) {
                generator.refuelGraceTicksRemaining--;
            } else {
                generator.refuelGraceActive = false;
                if (generator.startFuel()) {
                    generator.resetShutdown();
                    generator.advanceBurningTick();
                    burningThisTick = true;
                } else {
                    generator.advanceShutdown();
                }
            }
        } else if (generator.startFuel()) {
            generator.resetShutdown();
            generator.advanceBurningTick();
            burningThisTick = true;
        } else {
            generator.advanceShutdown();
        }

        // Generation and its ramp continue without a cable. Untransferred energy is discarded,
        // never stored for a later cable connection.
        int generatedThisTick = generator.outputPower / POWER_SCALE;
        generator.availableEnergy = generator.hasRearEnergyCable() ? generatedThisTick : 0;

        boolean lit = burningThisTick || generator.refuelGraceActive
                || generator.heatTicks > 0 || generator.outputPower > 0;
        if (state.getValue(CoalGeneratorBlock.LIT) != lit) {
            level.setBlock(pos, state.setValue(CoalGeneratorBlock.LIT, lit), 3);
        }
        generator.setChanged();
    }

    private void advanceBurningTick() {
        refuelGraceActive = false;
        refuelGraceTicksRemaining = 0;
        shutdownTicksElapsed = 0;
        shutdownStartHeat = 0;
        shutdownStartPower = 0;

        heatTicks = Math.min(HEAT_UP_TICKS, heatTicks + 1);
        if (heatTicks >= HEAT_UP_TICKS && outputPower < MAX_OUTPUT_POWER) {
            outputRampUpRemainder += MAX_OUTPUT_POWER;
            int increase = outputRampUpRemainder / OUTPUT_RAMP_UP_TICKS;
            outputRampUpRemainder %= OUTPUT_RAMP_UP_TICKS;
            outputPower = Math.min(MAX_OUTPUT_POWER, outputPower + increase);
        }

        burnTicksRemaining--;
        if (burnTicksRemaining == 0 && !hasFuelInSlot()) {
            refuelGraceActive = true;
            refuelGraceTicksRemaining = REFUEL_GRACE_TICKS;
        }
    }

    private void advanceShutdown() {
        if (shutdownTicksElapsed == 0) {
            shutdownStartHeat = heatTicks;
            shutdownStartPower = outputPower;
        }

        shutdownTicksElapsed = Math.min(HEAT_COOLDOWN_TICKS, shutdownTicksElapsed + 1);
        heatTicks = shutdownStartHeat
                * (HEAT_COOLDOWN_TICKS - shutdownTicksElapsed) / HEAT_COOLDOWN_TICKS;

        int outputElapsed = Math.min(OUTPUT_RAMP_DOWN_TICKS, shutdownTicksElapsed);
        outputPower = shutdownStartPower
                * (OUTPUT_RAMP_DOWN_TICKS - outputElapsed) / OUTPUT_RAMP_DOWN_TICKS;

        if (shutdownTicksElapsed >= HEAT_COOLDOWN_TICKS) {
            heatTicks = 0;
            outputPower = 0;
            outputRampUpRemainder = 0;
            shutdownTicksElapsed = 0;
            shutdownStartHeat = 0;
            shutdownStartPower = 0;
        }
    }

    private void resetShutdown() {
        shutdownTicksElapsed = 0;
        shutdownStartHeat = 0;
        shutdownStartPower = 0;
        outputRampUpRemainder = 0;
    }

    private boolean startFuel() {
        ItemStack stack = fuel.getStackInSlot(0);
        if (stack.is(Items.COAL)) {
            burnTicksRemaining = COAL_BURN_TICKS;
        } else if (stack.is(Items.COAL_BLOCK)) {
            burnTicksRemaining = COAL_BLOCK_BURN_TICKS;
        } else {
            return false;
        }

        totalBurnTicks = burnTicksRemaining;
        stack.shrink(1);
        fuel.setStackInSlot(0, stack);
        setChanged();
        return true;
    }

    private boolean hasFuelInSlot() {
        ItemStack stack = fuel.getStackInSlot(0);
        return stack.is(Items.COAL) || stack.is(Items.COAL_BLOCK);
    }

    private boolean hasRearEnergyCable() {
        if (level == null || !(getBlockState().hasProperty(CoalGeneratorBlock.FACING))) return false;
        Direction rear = getBlockState().getValue(CoalGeneratorBlock.FACING).getOpposite();
        return level.getBlockState(worldPosition.relative(rear)).is(ModBlocks.ENERGY_CABLE.get());
    }

    public boolean isConnectedAtRear(BlockPos cablePos) {
        if (!worldPosition.relative(getBlockState().getValue(CoalGeneratorBlock.FACING).getOpposite()).equals(cablePos)) {
            return false;
        }
        return level != null && level.getBlockState(cablePos).is(ModBlocks.ENERGY_CABLE.get());
    }

    public int extractEnergy(int maxExtract, boolean simulate) {
        int extracted = Math.min(Math.max(0, maxExtract), availableEnergy);
        if (!simulate) {
            availableEnergy -= extracted;
            setChanged();
        }
        return extracted;
    }

    @Override public int getAvailableEnergy() { return availableEnergy; }
    @Override public int getMaxEnergyOutputPerTick() { return OUTPUT_PER_TICK; }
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
        tag.putInt("GeneratorLogicVersion", GENERATOR_LOGIC_VERSION);
        tag.put("Fuel", fuel.serializeNBT());
        tag.putInt("BurnTicksRemaining", burnTicksRemaining);
        tag.putInt("TotalBurnTicks", totalBurnTicks);
        tag.putInt("HeatTicks", heatTicks);
        tag.putInt("OutputPower", outputPower);
        tag.putInt("OutputRampUpRemainder", outputRampUpRemainder);
        tag.putBoolean("RefuelGraceActive", refuelGraceActive);
        tag.putInt("RefuelGraceTicksRemaining", refuelGraceTicksRemaining);
        tag.putInt("ShutdownTicksElapsed", shutdownTicksElapsed);
        tag.putInt("ShutdownStartHeat", shutdownStartHeat);
        tag.putInt("ShutdownStartPower", shutdownStartPower);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        if (tag.contains("Fuel")) fuel.deserializeNBT(tag.getCompound("Fuel"));

        int logicVersion = tag.getInt("GeneratorLogicVersion");
        burnTicksRemaining = Math.max(0, tag.getInt("BurnTicksRemaining"));
        totalBurnTicks = Math.max(0, tag.getInt("TotalBurnTicks"));
        if (logicVersion < GENERATOR_LOGIC_VERSION) {
            int oldHeatScale = logicVersion < 2 ? LEGACY_HEAT_UP_TICKS_V1 : LEGACY_HEAT_UP_TICKS_V2;
            heatTicks = Math.max(0, Math.min(HEAT_UP_TICKS,
                    tag.getInt("HeatTicks") * HEAT_UP_TICKS / oldHeatScale));

            if (totalBurnTicks > 0) {
                int oldBurnScale = totalBurnTicks >= LEGACY_COAL_BLOCK_BURN_TICKS
                        ? LEGACY_COAL_BLOCK_BURN_TICKS : LEGACY_COAL_BURN_TICKS;
                int newBurnScale = totalBurnTicks >= LEGACY_COAL_BLOCK_BURN_TICKS
                        ? COAL_BLOCK_BURN_TICKS : COAL_BURN_TICKS;
                burnTicksRemaining = Math.max(0, Math.min(newBurnScale,
                        burnTicksRemaining * newBurnScale / oldBurnScale));
                totalBurnTicks = newBurnScale;
            }
            outputPower = logicVersion < 2 ? 0
                    : Math.max(0, Math.min(MAX_OUTPUT_POWER, tag.getInt("OutputPower")));
            outputRampUpRemainder = 0;
            refuelGraceActive = false;
            refuelGraceTicksRemaining = 0;
            shutdownTicksElapsed = 0;
            shutdownStartHeat = 0;
            shutdownStartPower = 0;
        } else {
            heatTicks = Math.max(0, Math.min(HEAT_UP_TICKS, tag.getInt("HeatTicks")));
            outputPower = Math.max(0, Math.min(MAX_OUTPUT_POWER, tag.getInt("OutputPower")));
            outputRampUpRemainder = Math.max(0, tag.getInt("OutputRampUpRemainder"));
            refuelGraceActive = tag.getBoolean("RefuelGraceActive");
            refuelGraceTicksRemaining = Math.max(0,
                    Math.min(REFUEL_GRACE_TICKS, tag.getInt("RefuelGraceTicksRemaining")));
            shutdownTicksElapsed = Math.max(0,
                    Math.min(HEAT_COOLDOWN_TICKS, tag.getInt("ShutdownTicksElapsed")));
            shutdownStartHeat = Math.max(0, Math.min(HEAT_UP_TICKS, tag.getInt("ShutdownStartHeat")));
            shutdownStartPower = Math.max(0, Math.min(MAX_OUTPUT_POWER, tag.getInt("ShutdownStartPower")));
        }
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
