package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Runtime for the approved Prospector flint chance. */
public final class ArconShovelEnchantments {
    private ArconShovelEnchantments() {}

    public static List<ItemStack> modifyDrops(List<ItemStack> original, Player player,
                                               BlockState state, BlockPos pos,
                                               ItemStack tool, boolean silkTouching) {
        if (silkTouching || tool.isEmpty() || !(tool.getItem() instanceof ShovelItem)
                || !state.is(Blocks.GRAVEL) || player == null) return original;

        double chance = value(tool, "flint_chance");
        if (chance <= 0.0D || player.getRandom().nextDouble() * 100.0D >= chance) return original;

        // Prospector replaces the gravel result with flint; it never adds gravel or a second drop.
        return new ArrayList<>(List.of(new ItemStack(Items.FLINT)));
    }

    private static double value(ItemStack tool, String effect) {
        double result = 0.0D;
        for (var registered : ModEnchantments.ALL) {
            if (!(registered.get() instanceof ArconEnchantment arcon)
                    || !arcon.spec().category().equals("shovel")
                    || !arcon.spec().effect().equals(effect)) continue;
            int level = EnchantmentHelper.getItemEnchantmentLevel(registered.get(), tool);
            if (level > 0) result = Math.max(result, arcon.spec().value(level));
        }
        return result;
    }
}
