package com.metalcore.mixin;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.world.entity.projectile.FishingHook;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(FishingHook.class)
public interface FishingHookAccessor {
    @Accessor("nibble")
    int arcon$getNibble();

    @Accessor("nibble")
    void arcon$setNibble(int value);

    @Accessor("DATA_BITING")
    static EntityDataAccessor<Boolean> arcon$getDataBiting() {
        throw new AssertionError();
    }
}
