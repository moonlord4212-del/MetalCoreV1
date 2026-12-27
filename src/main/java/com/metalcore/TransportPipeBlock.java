package com.metalcore;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.common.capabilities.ForgeCapabilities;

public final class TransportPipeBlock extends Block {
    public interface GasPipeConnectable {
        boolean canConnectGasPipe(Direction machineSide);
    }

    private static final BooleanProperty NORTH = BlockStateProperties.NORTH;
    private static final BooleanProperty EAST = BlockStateProperties.EAST;
    private static final BooleanProperty SOUTH = BlockStateProperties.SOUTH;
    private static final BooleanProperty WEST = BlockStateProperties.WEST;
    private static final BooleanProperty UP = BlockStateProperties.UP;
    private static final BooleanProperty DOWN = BlockStateProperties.DOWN;

    // Reduce only the three ordinary transport pipes by 0.4 px total.
    // The energy cable uses its own block class and geometry and is untouched.
    private static final VoxelShape CORE = Block.box(5.2, 5.2, 5.2, 10.8, 10.8, 10.8);
    private static final VoxelShape NORTH_ARM = Block.box(5.2, 5.2, 0, 10.8, 10.8, 5.2);
    private static final VoxelShape EAST_ARM = Block.box(10.8, 5.2, 5.2, 16, 10.8, 10.8);
    private static final VoxelShape SOUTH_ARM = Block.box(5.2, 5.2, 10.8, 10.8, 10.8, 16);
    private static final VoxelShape WEST_ARM = Block.box(0, 5.2, 5.2, 5.2, 10.8, 10.8);
    private static final VoxelShape UP_ARM = Block.box(5.2, 10.8, 5.2, 10.8, 16, 10.8);
    private static final VoxelShape DOWN_ARM = Block.box(5.2, 0, 5.2, 10.8, 5.2, 10.8);

    private final String networkId;

    public TransportPipeBlock(String networkId) {
        super(BlockBehaviour.Properties.of().strength(2.0F, 3.0F)
                .sound(SoundType.METAL).noOcclusion());
        if (!networkId.equals("fluid_pipe") && !networkId.equals("gas_pipe")
                && !networkId.equals("item_pipe")) {
            throw new IllegalArgumentException("Unknown Arcon pipe network: " + networkId);
        }
        this.networkId = networkId;
        registerDefaultState(stateDefinition.any()
                .setValue(NORTH, false).setValue(EAST, false)
                .setValue(SOUTH, false).setValue(WEST, false)
                .setValue(UP, false).setValue(DOWN, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, EAST, SOUTH, WEST, UP, DOWN);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return updateConnections(defaultBlockState(), context.getLevel(), context.getClickedPos());
    }

    @Override
    public BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                  LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return state.setValue(propertyFor(direction), canConnectTo(level, pos, direction));
    }

    private BlockState updateConnections(BlockState state, LevelReader level, BlockPos pos) {
        for (Direction direction : Direction.values()) {
            state = state.setValue(propertyFor(direction), canConnectTo(level, pos, direction));
        }
        return state;
    }

    private static BooleanProperty propertyFor(Direction direction) {
        return switch (direction) {
            case NORTH -> NORTH;
            case EAST -> EAST;
            case SOUTH -> SOUTH;
            case WEST -> WEST;
            case UP -> UP;
            case DOWN -> DOWN;
        };
    }

    private boolean canConnectTo(LevelReader level, BlockPos pos, Direction direction) {
        BlockPos neighborPos = pos.relative(direction);
        BlockState neighbor = level.getBlockState(neighborPos);
        // The generator and press are energy-only machines. Their other
        // capabilities (such as the generator's fuel inventory) must not
        // make fluid, gas, or item pipes appear compatible.
        if (neighbor.is(ModBlocks.get("coal_generator").get())
                || neighbor.is(ModBlocks.get("press").get())) {
            return false;
        }
        if (neighbor.is(ModBlocks.get(networkId).get())) {
            return true;
        }

        BlockEntity machine = level.getBlockEntity(neighborPos);
        if (machine == null) {
            return false;
        }
        Direction machineSide = direction.getOpposite();
        return switch (networkId) {
            case "fluid_pipe" ->
                    machine.getCapability(ForgeCapabilities.FLUID_HANDLER, machineSide).isPresent();
            case "item_pipe" ->
                    machine.getCapability(ForgeCapabilities.ITEM_HANDLER, machineSide).isPresent();
            case "gas_pipe" ->
                    machine instanceof GasPipeConnectable gasMachine
                            && gasMachine.canConnectGasPipe(machineSide);
            default -> false;
        };
    }

    private static VoxelShape shapeFor(BlockState state) {
        VoxelShape shape = CORE;
        if (state.getValue(NORTH)) shape = Shapes.or(shape, NORTH_ARM);
        if (state.getValue(EAST)) shape = Shapes.or(shape, EAST_ARM);
        if (state.getValue(SOUTH)) shape = Shapes.or(shape, SOUTH_ARM);
        if (state.getValue(WEST)) shape = Shapes.or(shape, WEST_ARM);
        if (state.getValue(UP)) shape = Shapes.or(shape, UP_ARM);
        if (state.getValue(DOWN)) shape = Shapes.or(shape, DOWN_ARM);
        return shape;
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapeFor(state);
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapeFor(state);
    }
}
