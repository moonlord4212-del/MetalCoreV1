package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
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

    /** Adds one item from the block's ordinary loot result; never invents an artifact. */
    public static List<ItemStack> modifyDrops(List<ItemStack> original, ItemStack tool,
                                               Player player, BlockState state) {
        if (player.level().isClientSide || tool.isEmpty()
                || !(tool.getItem() instanceof ShovelItem) || original.isEmpty()
                || !state.is(BlockTags.MINEABLE_WITH_SHOVEL)
                || EnchantmentHelper.getItemEnchantmentLevel(Enchantments.SILK_TOUCH, tool) > 0) {
            return original;
        }

        double archaeology = chanceValue(tool, "bonus_drop_chance");
        if (archaeology > 0.0D && player.getRandom().nextDouble() < archaeology / 100.0D) {
            int total = original.stream().mapToInt(ItemStack::getCount).sum();
            if (total > 0) {
                int selected = player.getRandom().nextInt(total);
                for (ItemStack drop : new ArrayList<>(original)) {
                    if (selected < drop.getCount()) {
                        original.add(drop.copyWithCount(1));
                        break;
                    }
                    selected -= drop.getCount();
                }
            }
        }
        return original;
    }

    private static boolean isLooseBlock(BlockState state) {
        return state.is(BlockTags.DIRT) || state.is(BlockTags.SAND)
                || state.is(BlockTags.SNOW) || state.is(Blocks.GRAVEL);
    }

    private static double chanceValue(ItemStack tool, String effect) {
        return Math.max(0.0D, Math.min(100.0D, value(tool, effect)));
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
