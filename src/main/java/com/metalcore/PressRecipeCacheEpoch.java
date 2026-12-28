package com.metalcore;

import java.util.concurrent.atomic.AtomicLong;

/**
 * Monotonic generation for runtime-only press recipe caches.
 * Server datapack reloads invalidate both positive and negative cache entries.
 */
public final class PressRecipeCacheEpoch {
    private static final AtomicLong GENERATION = new AtomicLong();

    private PressRecipeCacheEpoch() {
    }

    public static long current() {
        return GENERATION.get();
    }

    public static boolean isCurrent(long cachedGeneration) {
        return GENERATION.get() == cachedGeneration;
    }

    public static void invalidate() {
        GENERATION.incrementAndGet();
    }
}
