package com.metalcore;

import java.util.Objects;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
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
        addSlot(new SlotItemHandler(generator.getFuelHandler(), 0, 56, 53));

        for (int row = 0; row < 3; row++) {
            for (int column = 0; column < 9; column++) {
                addSlot(new Slot(inventory, column + row * 9 + 9, 8 + column * 18, 84 + row * 18));
            }
        }
        for (int column = 0; column < 9; column++) {
            addSlot(new Slot(inventory, column, 8 + column * 18, 142));
        }
        addDataSlots(data);
    }

    public int getHeatPercent() { return data.get(0) * 100 / CoalGeneratorBlockEntity.HEAT_UP_TICKS; }
    public int getOutputPerTick() { return data.get(3) * 20; }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, ModBlocks.get("coal_generator").get());
    }
}
