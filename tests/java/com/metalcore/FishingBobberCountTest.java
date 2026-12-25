package com.metalcore;

/** Executable unit checks for the catalogue-driven fishing bobber count clamp. */
public final class FishingBobberCountTest {
    private FishingBobberCountTest() {}

    public static void main(String[] args) {
        expect(1, FishingBobberCount.clamp(0), "no enchantment");
        expect(1, FishingBobberCount.clamp(1), "one vanilla bobber");
        expect(2, FishingBobberCount.clamp(2), "level I");
        expect(10, FishingBobberCount.clamp(10), "level IX");
        expect(14, FishingBobberCount.clamp(14), "level X");
        expect(14, FishingBobberCount.clamp(99), "upper clamp");
    }

    private static void expect(int expected, int actual, String label) {
        if (expected != actual) {
            throw new AssertionError(label + ": expected " + expected + ", got " + actual);
        }
    }
}
