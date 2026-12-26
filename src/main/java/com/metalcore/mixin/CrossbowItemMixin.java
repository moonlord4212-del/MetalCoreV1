package com.metalcore.mixin;

import com.metalcore.ArconCrossbowEnchantments;
import java.util.function.Consumer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(CrossbowItem.class)
public abstract class CrossbowItemMixin {
    @Inject(method = "getChargeDuration", at = @At("RETURN"), cancellable = true)
    private static void arcon$quickReload(ItemStack crossbow, CallbackInfoReturnable<Integer> cir) {
        cir.setReturnValue(ArconCrossbowEnchantments.modifyChargeDuration(crossbow, cir.getReturnValue()));
    }

    @Inject(method = "tryLoadProjectiles", at = @At("HEAD"), cancellable = true)
    private static void arcon$infiniteBolts(LivingEntity shooter, ItemStack crossbow,
            CallbackInfoReturnable<Boolean> cir) {
        if (!ArconCrossbowEnchantments.shouldCreateInfiniteBolt(shooter, crossbow)) return;
        ArconCrossbowEnchantments.addInfiniteBolt(crossbow);
        cir.setReturnValue(true);
    }

    @Redirect(method = "shootProjectile", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/ItemStack;hurtAndBreak(ILnet/minecraft/world/entity/LivingEntity;Ljava/util/function/Consumer;)V"))
    private static void arcon$preserveCrossbowDurability(ItemStack crossbow, int amount,
            LivingEntity user, Consumer<LivingEntity> onBroken) {
        if (ArconCrossbowEnchantments.shouldDamageCrossbow(crossbow, user)) {
            crossbow.hurtAndBreak(amount, user, onBroken);
        }
    }

    @Inject(method = "performShooting", at = @At("TAIL"))
    private static void arcon$crossbowShot(Level level, LivingEntity shooter, InteractionHand hand,
            ItemStack crossbow, float velocity, float inaccuracy, CallbackInfo ci) {
        ArconCrossbowEnchantments.onShot(level, shooter, crossbow);
    }
}
