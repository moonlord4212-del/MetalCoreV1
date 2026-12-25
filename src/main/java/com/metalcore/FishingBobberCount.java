package com.metalcore;

import java.util.function.IntSupplier;

/** Bounds the number of real bobbers requested by the fishing-rod enchantment catalogue. */
public final class FishingBobberCount {
    private FishingBobberCount() {}

    public static int clamp(int catalogueValue) {
        return Math.max(1, Math.min(14, catalogueValue));
    }

    /** Invokes each active bobber's vanilla retrieval exactly once and sums its rod damage. */
    public static int retrieveAndSum(IntSupplier... retrievals) {
        int total = 0;
        for (IntSupplier retrieval : retrievals) {
            if (retrieval != null) total += retrieval.getAsInt();
        }
        return total;
    }
}
