package com.metalcore.mixin;

import java.util.List;
import com.metalcore.ArconPickaxeEnchantments;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Reuses vanilla loot calculation while allowing pickaxe enchantments to transform its result. */
@Mixin(Block.class)
public abstract class BlockDropResourcesMixin {
    @Redirect(
            method = "playerDestroy(Lnet/minecraft/world/level/Level;Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/block/entity/BlockEntity;Lnet/minecraft/world/item/ItemStack;)V",
            at = @At(value = "INVOKE",
                    target = "Lnet/minecraft/world/level/block/Block;dropResources(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/entity/BlockEntity;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/item/ItemStack;)V"))
    private static void arcon$modifyPickaxeDrops(
            BlockState state, Level level, BlockPos pos, BlockEntity blockEntity,
            Entity entity, ItemStack tool) {
        if (!(entity instanceof Player player) || !(level instanceof ServerLevel serverLevel)) {
            Block.dropResources(state, level, pos, blockEntity, entity, tool);
            return;
        }

        ItemStack activeTool = tool.isEmpty() ? player.getMainHandItem() : tool;
        if (!(activeTool.getItem() instanceof PickaxeItem)) {
            Block.dropResources(state, level, pos, blockEntity, entity, tool);
            return;
        }

        List<ItemStack> drops = Block.getDrops(state, serverLevel, pos, blockEntity, player, activeTool);
        boolean silkTouching = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.SILK_TOUCH, activeTool) > 0;
        ArconPickaxeEnchantments.modifyDrops(drops, player, state, pos, silkTouching);
        for (ItemStack drop : drops) {
            Block.popResource(level, pos, drop);
        }
        state.spawnAfterBreak(serverLevel, pos, activeTool, true);
    }
}
