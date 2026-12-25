package com.metalcore;

/** Bounds the number of real bobbers requested by the fishing-rod enchantment catalogue. */
public final class FishingBobberCount {
    private FishingBobberCount() {}

    public static int clamp(int catalogueValue) {
        return Math.max(1, Math.min(14, catalogueValue));
    }
}
