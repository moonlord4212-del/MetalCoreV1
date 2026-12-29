package com.metalcore.mixin;

import java.util.List;
import com.metalcore.ArconPickaxeEnchantments;
import com.metalcore.ArconEnchantmentTargets;
import com.metalcore.ArconAxeEnchantments;
import com.metalcore.ArconShovelEnchantments;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Applies pickaxe effects to the vanilla entity/tool-aware block loot result. */
@Mixin(Block.class)
public abstract class BlockDropResourcesMixin {
    @Inject(
            method = "getDrops(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/entity/BlockEntity;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/item/ItemStack;)Ljava/util/List;",
            at = @At("RETURN"),
            cancellable = true)
    private static void arcon$modifyPickaxeDrops(
            BlockState state, ServerLevel level, BlockPos pos, BlockEntity blockEntity,
            Entity entity, ItemStack tool, CallbackInfoReturnable<List<ItemStack>> cir) {
        if (!(entity instanceof Player player)) return;
        ItemStack activeTool = tool.isEmpty() ? player.getMainHandItem() : tool;
        if (ArconEnchantmentTargets.matches(activeTool, "axe")) {
            cir.setReturnValue(ArconAxeEnchantments.modifyDrops(
                    cir.getReturnValue(), level, pos, state, entity, activeTool));
            return;
        }
        if (ArconEnchantmentTargets.matches(activeTool, "shovel")) {
            cir.setReturnValue(ArconShovelEnchantments.modifyDrops(
                    cir.getReturnValue(), level, state, activeTool));
            return;
        }
        if (!ArconEnchantmentTargets.matches(activeTool, "pickaxe")) return;

        boolean silkTouching = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.SILK_TOUCH, activeTool) > 0;
        List<ItemStack> drops = ArconPickaxeEnchantments.modifyDrops(
                cir.getReturnValue(), player, state, pos, silkTouching);
        cir.setReturnValue(drops);
    }
}
