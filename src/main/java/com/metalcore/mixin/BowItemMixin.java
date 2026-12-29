package com.metalcore.mixin;

import com.metalcore.ArconBowEnchantments;
import java.util.function.Consumer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(net.minecraft.world.item.BowItem.class)
public abstract class BowItemMixin {
    @Redirect(method="releaseUsing",at=@At(value="INVOKE",
            target="Lnet/minecraft/world/item/ItemStack;hurtAndBreak(ILnet/minecraft/world/entity/LivingEntity;Ljava/util/function/Consumer;)V"))
    private void arcon$preserveBowDurability(ItemStack bow,int amount,LivingEntity user,Consumer<LivingEntity> onBroken) {
        if(!ArconBowEnchantments.shouldSaveDurability(bow,user)) bow.hurtAndBreak(amount,user,onBroken);
    }
}
