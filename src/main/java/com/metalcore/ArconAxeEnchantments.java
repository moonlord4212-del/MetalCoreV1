package com.metalcore;

import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for Arcon axe enchantments. */
public final class ArconAxeEnchantments {
    private ArconAxeEnchantments() {}

    public static boolean hasForestFelling(ItemStack tool) {
        return isAxe(tool) && value(tool, "tree_fell") > 0.0D;
    }

    public static boolean isAxe(ItemStack tool) {
        return !tool.isEmpty() && tool.getItem() instanceof AxeItem;
    }

    /** Applies additional log resources and a data-driven extra leaf-loot roll. */
    public static List<ItemStack> modifyDrops(List<ItemStack> drops, ServerLevel level,
            BlockPos pos, BlockState state, Entity entity, ItemStack tool) {
        if (level.isClientSide || !isAxe(tool)) return drops;

        if (state.is(net.minecraft.tags.BlockTags.LOGS)) {
            Player player = entity instanceof Player p ? p : null;
            if (player == null) return drops;
            int cuttingLevel = level(tool, "wood_yield");
            if (cuttingLevel > 0 && chance(tool, "wood_yield", player)) {
                addBonus(drops, state, cuttingLevel, false, player);
            }
            int barkLevel = level(tool, "bark_yield");
            if (barkLevel > 0 && chance(tool, "bark_yield", player)) {
                addBonus(drops, state, barkLevel, true, player);
            }
        }

        if (state.is(net.minecraft.tags.BlockTags.LEAVES) && entity instanceof Player player) {
            int luckyLevel = level(tool, "leaf_bonus_chance");
            if (luckyLevel > 0 && chance(tool, "leaf_bonus_chance", player)) {
                LootParams.Builder builder = new LootParams.Builder(level)
                        .withParameter(LootContextParams.BLOCK_STATE, state)
                        .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                        .withParameter(LootContextParams.TOOL, tool)
                        .withOptionalParameter(LootContextParams.BLOCK_ENTITY, level.getBlockEntity(pos))
                        .withOptionalParameter(LootContextParams.THIS_ENTITY, entity);
                ResourceLocation tableId = state.getBlock().getLootTable();
                LootTable table = level.getServer().getLootData().getLootTable(tableId);
                drops.addAll(table.getRandomItems(builder.create(LootContextParamSets.BLOCK)));
            }
        }
        return drops;
    }

    private static void addBonus(List<ItemStack> drops, BlockState state, int level, boolean bark, Player player) {
        int count = level <= 2 ? 2 : 2 + player.getRandom().nextInt(level - 1);
        Item item = bark ? barkItem(state) : state.getBlock().asItem();
        if (item == null || item == net.minecraft.world.item.Items.AIR) return;
        int remaining = count;
        while (remaining > 0) {
            int amount = Math.min(remaining, item.getMaxStackSize());
            drops.add(new ItemStack(item, amount));
            remaining -= amount;
        }
    }

    private static Item barkItem(BlockState state) {
        ResourceLocation block = ForgeRegistries.BLOCKS.getKey(state.getBlock());
        if (block == null) return null;
        String path = block.getPath();
        if (path.startsWith("stripped_")) path = path.substring("stripped_".length());
        for (String suffix : List.of("_log", "_wood", "_stem", "_hyphae", "_roots", "_root")) {
            if (path.endsWith(suffix)) {
                path = path.substring(0, path.length() - suffix.length());
                break;
            }
        }
        String barkPath = path + "_bark";
        if (!block.getNamespace().equals("minecraft") && !block.getNamespace().equals(MetalCore.MOD_ID)) {
            barkPath = block.getNamespace() + "_" + barkPath;
        }
        ResourceLocation barkId = new ResourceLocation(MetalCore.MOD_ID, barkPath);
        Item item = ForgeRegistries.ITEMS.getValue(barkId);
        return item == null || item == net.minecraft.world.item.Items.AIR ? null : item;
    }

    private static boolean chance(ItemStack tool, String effect, Player player) {
        double percent = Math.max(0.0D, Math.min(100.0D, value(tool, effect)));
        return percent >= 100.0D || (percent > 0.0D && player.getRandom().nextFloat() < percent / 100.0D);
    }

    private static int level(ItemStack tool, String effect) {
        int result = 0;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("axe")
                    && arcon.spec().effect().equals(effect)) {
                result = Math.max(result, entry.getValue());
            }
        }
        return result;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("axe")
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }
}
