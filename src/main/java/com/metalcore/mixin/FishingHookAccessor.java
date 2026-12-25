package com.metalcore.mixin;

import net.minecraft.network.syncher.EntityDataAccessor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
import net.minecraft.world.entity.projectile.FishingHook;

@Mixin(FishingHook.class)
public interface FishingHookAccessor {
    @Accessor("timeUntilLured")
    int arcon$getTimeUntilLured();

    @Accessor("timeUntilLured")
    void arcon$setTimeUntilLured(int value);

    @Accessor("timeUntilHooked")
    int arcon$getTimeUntilHooked();

    @Accessor("timeUntilHooked")
    void arcon$setTimeUntilHooked(int value);

    @Accessor("nibble")
    int arcon$getNibble();

    @Accessor("nibble")
    void arcon$setNibble(int value);

    @Accessor("biting")
    boolean arcon$isBiting();

    @Accessor("biting")
    void arcon$setBiting(boolean value);

    @Accessor("fishAngle")
    float arcon$getFishAngle();

    @Accessor("fishAngle")
    void arcon$setFishAngle(float value);

    @Accessor("currentState")
    Object arcon$getCurrentState();

    @Accessor("currentState")
    void arcon$setCurrentState(Object value);

    @Accessor("DATA_BITING")
    static EntityDataAccessor<Boolean> arcon$getDataBiting() {
        throw new AssertionError();
    }
}
