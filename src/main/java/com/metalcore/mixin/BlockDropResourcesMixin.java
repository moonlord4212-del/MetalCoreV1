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
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Applies pickaxe drop effects to the vanilla block-drop pipeline without replacing its loot logic. */
@Mixin(Block.class)
public abstract class BlockDropResourcesMixin {
    @Redirect(
            method = "dropResources(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/entity/BlockEntity;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/item/ItemStack;Z)V",
            at = @At(value = "INVOKE",
                    target = "Lnet/minecraft/world/level/block/Block;getDrops(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/entity/BlockEntity;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/item/ItemStack;)Ljava/util/List;"))
    private static List<ItemStack> arcon$modifyPickaxeDrops(
            BlockState state, ServerLevel level, BlockPos pos, BlockEntity blockEntity,
            Entity entity, ItemStack tool) {
        List<ItemStack> drops = Block.getDrops(state, level, pos, blockEntity, entity, tool);
        if (entity instanceof Player player) {
            ItemStack activeTool = tool.isEmpty() ? player.getMainHandItem() : tool;
            if (activeTool.getItem() instanceof PickaxeItem) {
                boolean silkTouching = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.SILK_TOUCH, activeTool) > 0;
                return ArconPickaxeEnchantments.modifyDrops(drops, player, state, pos, silkTouching);
            }
        }
        return drops;
    }
}
