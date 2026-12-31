package com.metalcore;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraftforge.network.NetworkHooks;
import org.jetbrains.annotations.Nullable;

/**
 * Fixed 2x1x1 weapon station. The LEFT half owns the only block entity;
 * the RIGHT half is a visual/interaction partner.
 */
public final class WeaponStationBlock extends BaseEntityBlock {
    public enum Part implements StringRepresentable {
        LEFT("left"),
        RIGHT("right");

        private final String serializedName;

        Part(String serializedName) {
            this.serializedName = serializedName;
        }

        @Override
        public String getSerializedName() {
            return serializedName;
        }
    }

    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final EnumProperty<Part> PART = EnumProperty.create("part", Part.class);

    // Prevent the partner's onRemove callback from recursively removing the first half.
    private static final ThreadLocal<Boolean> REMOVING_PAIR = ThreadLocal.withInitial(() -> false);

    public WeaponStationBlock() {
        super(BlockBehaviour.Properties.of().strength(5.0F, 6.0F)
                .requiresCorrectToolForDrops().sound(SoundType.METAL));
        registerDefaultState(stateDefinition.any()
                .setValue(FACING, Direction.NORTH)
                .setValue(PART, Part.LEFT));
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction facing = context.getHorizontalDirection().getOpposite();
        BlockState left = defaultBlockState().setValue(FACING, facing).setValue(PART, Part.LEFT);
        BlockPos rightPos = context.getClickedPos().relative(facing.getClockWise());
        Level level = context.getLevel();

        // Check the second cell before vanilla places the first one. Returning null
        // makes placement fail without consuming the item or leaving a half station.
        BlockState occupied = level.getBlockState(rightPos);
        if (!occupied.canBeReplaced(context)) return null;
        if (!level.isUnobstructed(left, context.getClickedPos(), CollisionContext.of(context.getPlayer()))) return null;
        BlockState right = left.setValue(PART, Part.RIGHT);
        if (!level.isUnobstructed(right, rightPos, CollisionContext.of(context.getPlayer()))) return null;
        return left;
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity player,
                            net.minecraft.world.item.ItemStack stack) {
        super.setPlacedBy(level, pos, state, player, stack);
        if (level.isClientSide || state.getValue(PART) != Part.LEFT) return;
        BlockPos rightPos = getOtherHalfPos(pos, state);
        BlockState rightState = state.setValue(PART, Part.RIGHT);
        if (level.getBlockState(rightPos).canBeReplaced()) {
            level.setBlock(rightPos, rightState, 3);
        } else {
            // Defensive rollback for unusual placement callbacks/world changes.
            level.setBlock(pos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 3);
        }
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<net.minecraft.world.level.block.Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return state.getValue(PART) == Part.LEFT ? new WeaponStationBlockEntity(pos, state) : null;
    }

    /** Returns the partner position for either half. */
    public static BlockPos getOtherHalfPos(BlockPos pos, BlockState state) {
        Direction right = state.getValue(FACING).getClockWise();
        return state.getValue(PART) == Part.LEFT ? pos.relative(right) : pos.relative(right.getOpposite());
    }

    /** Resolves either half to the canonical LEFT position. */
    public static BlockPos getMainPos(BlockPos pos, BlockState state) {
        return state.getValue(PART) == Part.LEFT
                ? pos
                : pos.relative(state.getValue(FACING).getCounterClockWise());
    }

    private boolean ensurePartner(Level level, BlockPos pos, BlockState state) {
        if (state.getValue(PART) != Part.LEFT) return true;
        BlockPos rightPos = getOtherHalfPos(pos, state);
        BlockState rightState = state.setValue(PART, Part.RIGHT);
        BlockState existing = level.getBlockState(rightPos);
        if (existing.is(this) && existing.getValue(PART) == Part.RIGHT
                && existing.getValue(FACING) == state.getValue(FACING)) return true;
        if (!existing.canBeReplaced()) return false;
        return level.setBlock(rightPos, rightState, 3);
    }

    @Override
    public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player,
                                 InteractionHand hand, BlockHitResult hit) {
        if (level.isClientSide) return InteractionResult.SUCCESS;

        BlockPos mainPos = getMainPos(pos, state);
        BlockState mainState = level.getBlockState(mainPos);
        if (!mainState.is(this) || mainState.getValue(PART) != Part.LEFT) {
            // A malformed orphan cannot open a different station's inventory.
            return InteractionResult.FAIL;
        }

        // Old one-block saves acquire their missing RIGHT half on first interaction.
        ensurePartner(level, mainPos, mainState);
        if (player instanceof ServerPlayer serverPlayer
                && level.getBlockEntity(mainPos) instanceof WeaponStationBlockEntity station) {
            NetworkHooks.openScreen(serverPlayer, station, mainPos);
            return InteractionResult.CONSUME;
        }
        return InteractionResult.FAIL;
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean isMoving) {
        if (!state.is(newState.getBlock()) && !REMOVING_PAIR.get()) {
            // Only LEFT owns inventory, so its normal removal path drops contents once,
            // regardless of which half the player actually broke.
            BlockPos partnerPos = getOtherHalfPos(pos, state);
            BlockState partner = level.getBlockState(partnerPos);
            if (partner.is(this) && partner.getValue(PART) != state.getValue(PART)) {
                REMOVING_PAIR.set(true);
                try {
                    level.setBlock(partnerPos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 35);
                } finally {
                    REMOVING_PAIR.set(false);
                }
            }
        }

        if (!state.is(newState.getBlock())
                && state.getValue(PART) == Part.LEFT
                && level.getBlockEntity(pos) instanceof WeaponStationBlockEntity station) {
            net.minecraft.world.Containers.dropContents(level, pos, station.getInventoryForDrops());
        }
        super.onRemove(state, level, pos, newState, isMoving);
    }
}
