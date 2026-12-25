package com.metalcore;

import java.util.Map;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Runtime effects for Arcon's explicit shovel enchantment category. */
public final class ArconShovelEnchantments {
    private ArconShovelEnchantments() {}

    public static float modifyBreakSpeed(ItemStack tool, BlockState state, float speed) {
        if (tool.isEmpty() || !(tool.getItem() instanceof ShovelItem) || !isLooseBlock(state)) return speed;
        double bonus = value(tool, "dig_speed");
        return (float) (speed * (1.0D + Math.max(0.0D, bonus) / 100.0D));
    }

    private static boolean isLooseBlock(BlockState state) {
        return state.is(BlockTags.DIRT) || state.is(BlockTags.SAND)
                || state.is(BlockTags.SNOW) || state.is(Blocks.GRAVEL);
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("shovel")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }
}
