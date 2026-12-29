package com.metalcore.mixin;

import com.metalcore.ArconFishingRodEnchantments;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.FishingRodItem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(FishingHook.class)
public abstract class FishingHookMixin {
    @ModifyArg(
            method = "retrieve",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/entity/Entity;spawnAtLocation(Lnet/minecraft/world/item/ItemStack;)Lnet/minecraft/world/entity/item/ItemEntity;"
            ),
            index = 0
    )
    private ItemStack arcon$applyDoubleHook(ItemStack caught) {
        return ArconFishingRodEnchantments.modifyFishingCatch(
                arcon$getOwnerFishingRod(), caught);
    }

    @ModifyArg(
            method = "retrieve",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/entity/ExperienceOrb;<init>(Lnet/minecraft/world/level/Level;DDDI)V"
            ),
            index = 4
    )
    private int arcon$applyExperiencedFisherBonus(int baseExperience) {
        return ArconFishingRodEnchantments.modifyFishingExperience(
                arcon$getOwnerFishingRod(), baseExperience);
    }

    private ItemStack arcon$getOwnerFishingRod() {
        Player owner = ((FishingHook) (Object) this).getPlayerOwner();
        if (owner == null) return ItemStack.EMPTY;
        ItemStack mainHand = owner.getMainHandItem();
        if (mainHand.getItem() instanceof FishingRodItem) return mainHand;
        ItemStack offHand = owner.getOffhandItem();
        return offHand.getItem() instanceof FishingRodItem ? offHand : ItemStack.EMPTY;
    }

    @Inject(method = "tick", at = @At("TAIL"))
    private void arcon$synchronizeMultiBobberBite(CallbackInfo ci) {
        ArconFishingRodEnchantments.synchronizeBite((FishingHook) (Object) this);
    }

    @Inject(method = "remove", at = @At("TAIL"))
    private void arcon$restoreServerOwnerHook(Entity.RemovalReason reason, CallbackInfo ci) {
        ArconFishingRodEnchantments.onHookRemoved((FishingHook) (Object) this);
    }

    @Inject(method = "onClientRemoval", at = @At("TAIL"))
    private void arcon$restoreClientOwnerHook(CallbackInfo ci) {
        ArconFishingRodEnchantments.onHookRemoved((FishingHook) (Object) this);
    }
}
