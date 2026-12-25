package com.metalcore.mixin;

import java.util.List;
import java.util.function.Consumer;
import com.metalcore.ArconShearsEnchantments;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.level.Level;
import net.minecraftforge.common.IForgeShearable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(ShearsItem.class)
public abstract class ShearsItemMixin {
    @Redirect(method = "useOn", at = @At(value = "INVOKE",
            target = "Lnet/minecraftforge/common/IForgeShearable;onSheared(Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;I)Ljava/util/List;"))
    private List<ItemStack> arcon$modifyBlockShearDrops(IForgeShearable target, Player player,
            ItemStack tool, Level level, BlockPos pos, int fortune) {
        List<ItemStack> drops = target.onSheared(player, tool, level, pos, fortune);
        return ArconShearsEnchantments.modifyDrops(target, player, tool, level, pos, drops);
    }

    @Redirect(method = "interactLivingEntity", at = @At(value = "INVOKE",
            target = "Lnet/minecraftforge/common/IForgeShearable;onSheared(Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;I)Ljava/util/List;"))
    private List<ItemStack> arcon$modifyEntityShearDrops(IForgeShearable target, Player player,
            ItemStack tool, Level level, BlockPos pos, int fortune) {
        List<ItemStack> drops = target.onSheared(player, tool, level, pos, fortune);
        return ArconShearsEnchantments.modifyDrops(target, player, tool, level, pos, drops);
    }

    @Redirect(method = {"useOn", "interactLivingEntity"}, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/ItemStack;hurtAndBreak(ILnet/minecraft/world/entity/LivingEntity;Ljava/util/function/Consumer;)V"))
    private void arcon$saveShearsDurability(ItemStack stack, int amount, LivingEntity user,
            Consumer<LivingEntity> onBroken) {
        if (ArconShearsEnchantments.shouldDamageShears(stack, user)) {
            stack.hurtAndBreak(amount, user, onBroken);
        }
    }
}
