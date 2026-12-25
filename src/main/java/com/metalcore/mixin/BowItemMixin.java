package com.metalcore.mixin;

import com.metalcore.ArconBowEnchantments;
import java.util.function.Consumer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(net.minecraft.world.item.BowItem.class)
public abstract class BowItemMixin {
    @Redirect(method="releaseUsing",at=@At(value="INVOKE",
            target="Lnet/minecraft/world/item/enchantment/EnchantmentHelper;getItemEnchantmentLevel(Lnet/minecraft/world/item/enchantment/Enchantment;Lnet/minecraft/world/item/ItemStack;)I"))
    private int arcon$includeCustomInfinity(Enchantment enchantment,ItemStack bow) {
        int vanilla=EnchantmentHelper.getItemEnchantmentLevel(enchantment,bow);
        return enchantment==Enchantments.INFINITY_ARROWS
                ?Math.max(vanilla,ArconBowEnchantments.level(bow,"infinity_arcon")):vanilla;
    }
    @Redirect(method="releaseUsing",at=@At(value="INVOKE",
            target="Lnet/minecraft/world/item/ItemStack;hurtAndBreak(ILnet/minecraft/world/entity/LivingEntity;Ljava/util/function/Consumer;)V"))
    private void arcon$preserveBowDurability(ItemStack bow,int amount,LivingEntity user,Consumer<LivingEntity> onBroken) {
        if(!ArconBowEnchantments.shouldSaveDurability(bow,user)) bow.hurtAndBreak(amount,user,onBroken);
    }
}
