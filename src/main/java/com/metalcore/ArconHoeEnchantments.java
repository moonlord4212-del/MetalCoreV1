package com.metalcore;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.ToolActions;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.eventbus.api.Event;
import net.minecraftforge.registries.ForgeRegistries;

/** Runtime effects for the approved hoe enchantments. */
public final class ArconHoeEnchantments {
    private ArconHoeEnchantments() {}

    public static boolean hasArconHoeEnchantments(ItemStack tool) {
        return !tool.isEmpty() && tool.getItem() instanceof HoeItem
                && EnchantmentHelper.getEnchantments(tool).keySet().stream()
                        .anyMatch(enchantment -> enchantment instanceof ArconEnchantment arcon
                                && arcon.spec().category().equals("hoe"));
    }

    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        ItemStack tool = event.getItemStack();
        if (!hasArconHoeEnchantments(tool)) return;
        if (event.getLevel().isClientSide) {
            event.setCanceled(true);
            event.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
            return;
        }
        if (!(event.getLevel() instanceof net.minecraft.server.level.ServerLevel level)
                || !(event.getEntity() instanceof net.minecraft.server.level.ServerPlayer player)) return;

        int width = Math.max(1, Math.min(10, (int) Math.round(value(tool, "till_area"))));
        if (value(tool, "till_area") <= 0.0D) width = 1;
        int greenThumbLevel = level(tool, "crop_growth");
        Direction face = event.getFace() == null ? Direction.UP : event.getFace();
        int offset = (width - 1) / 2;
        int tilled = 0;
        for (int x = -offset; x < width - offset; x++) {
            for (int z = -offset; z < width - offset; z++) {
                BlockPos pos = event.getPos().offset(x, 0, z);
                if (!level.hasChunkAt(pos)) continue;
                BlockState state = level.getBlockState(pos);
                BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(pos), face, pos, false);
                var context = new net.minecraft.world.item.context.UseOnContext(player, event.getHand(), hit);
                BlockState modified = state.getToolModifiedState(context, ToolActions.HOE_TILL, false);
                if (modified == null || modified == state) continue;
                if (level.setBlock(pos, modified, 11)) {
                    tilled++;
                    if (greenThumbLevel > 0) ArconHoeData.mark(level, pos, greenThumbLevel);
                    tool.hurtAndBreak(1, player, entity -> entity.broadcastBreakEvent(event.getHand()));
                    if (tool.isEmpty()) break;
                }
            }
            if (tool.isEmpty()) break;
        }
        if (tilled > 0) {
            event.setCanceled(true);
            event.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
        }
    }

    public static void onCropBreak(BlockEvent.BreakEvent event) {
        if (!(event.getPlayer() instanceof net.minecraft.server.level.ServerPlayer player)
                || !(player.level() instanceof net.minecraft.server.level.ServerLevel level)) return;
        ItemStack tool = player.getMainHandItem();
        if (tool.isEmpty() || !(tool.getItem() instanceof HoeItem)
                || !(event.getState().getBlock() instanceof CropBlock crop)
                || !crop.isMaxAge(event.getState())) return;

        int area = Math.max(1, Math.min(10, (int) Math.round(value(tool, "harvest_area"))));
        if (value(tool, "harvest_area") <= 0.0D) area = 1;
        int offset = (area - 1) / 2;
        int harvested = 0;
        for (int x = -offset; x < area - offset; x++) {
            for (int z = -offset; z < area - offset; z++) {
                BlockPos pos = event.getPos().offset(x, 0, z);
                if (!level.hasChunkAt(pos)) continue;
                BlockState state = level.getBlockState(pos);
                if (!(state.getBlock() instanceof CropBlock targetCrop) || !targetCrop.isMaxAge(state)) continue;
                harvestOne(level, player, tool, pos, state, targetCrop);
                harvested++;
                if (tool.isEmpty()) break;
            }
            if (tool.isEmpty()) break;
        }
        if (harvested > 0) event.setCanceled(true);
    }

    private static void harvestOne(net.minecraft.server.level.ServerLevel level,
                                   net.minecraft.server.level.ServerPlayer player,
                                   ItemStack tool, BlockPos pos, BlockState state, CropBlock crop) {
        LootParams.Builder loot = new LootParams.Builder(level)
                .withParameter(LootContextParams.BLOCK_STATE, state)
                .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                .withParameter(LootContextParams.TOOL, tool)
                .withOptionalParameter(LootContextParams.BLOCK_ENTITY, level.getBlockEntity(pos))
                .withOptionalParameter(LootContextParams.THIS_ENTITY, player);
        List<ItemStack> drops = state.getDrops(loot);
        List<ItemStack> bonus = new ArrayList<>();
        double fertility = value(tool, "crop_yield");
        double seeds = value(tool, "seed_yield");
        for (ItemStack drop : drops) {
            if (drop.isEmpty()) continue;
            double percent = isSeed(drop) ? seeds : fertility;
            int extra = bonusCount(drop.getCount(), percent, level);
            if (extra > 0) bonus.add(drop.copyWithCount(extra));
        }
        for (ItemStack drop : drops) Block.popResource(level, pos, drop);
        for (ItemStack drop : bonus) Block.popResource(level, pos, drop);

        double replantChance = Math.max(0.0D, Math.min(100.0D, value(tool, "replant") * 10.0D));
        if (level.random.nextDouble() < replantChance / 100.0D) {
            level.setBlock(pos, state.setValue(CropBlock.AGE, 0), 3);
        } else {
            level.destroyBlock(pos, false, player);
        }
        tool.hurtAndBreak(1, player, entity -> entity.broadcastBreakEvent(InteractionHand.MAIN_HAND));
    }

    public static void onCropGrow(BlockEvent.CropGrowEvent.Post event) {
        if (!(event.getLevel() instanceof net.minecraft.server.level.ServerLevel level)
                || !(event.getState().getBlock() instanceof CropBlock crop)) return;
        int enchantmentLevel = ArconHoeData.getLevel(level, event.getPos());
        if (enchantmentLevel <= 0) return;
        var holder = ModEnchantments.get("green_thumb");
        if (holder == null || !(holder.get() instanceof ArconEnchantment arcon)) return;
        double chance = Math.max(0.0D, Math.min(100.0D, arcon.spec().value(enchantmentLevel)));
        if (level.random.nextDouble() >= chance / 100.0D) return;
        BlockPos pos = event.getPos();
        BlockState current = level.getBlockState(pos);
        if (!current.is(crop) || !current.hasProperty(CropBlock.AGE)) return;
        int age = current.getValue(CropBlock.AGE);
        if (age < crop.getMaxAge()) level.setBlock(pos, current.setValue(CropBlock.AGE, Math.min(crop.getMaxAge(), age + 1)), 3);
    }

    private static boolean isSeed(ItemStack stack) {
        var key = ForgeRegistries.ITEMS.getKey(stack.getItem());
        return key != null && (key.getPath().endsWith("_seeds") || key.getPath().equals("wheat_seeds"));
    }

    private static int bonusCount(int count, double percent, net.minecraft.world.level.Level level) {
        double expected = count * Math.max(0.0D, Math.min(200.0D, percent)) / 100.0D;
        int whole = (int) expected;
        if (level.random.nextDouble() < expected - whole) whole++;
        return whole;
    }

    private static int level(ItemStack tool, String effect) {
        int result = 0;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("hoe") && arcon.spec().effect().equals(effect))
                result = Math.max(result, entry.getValue());
        }
        return result;
    }

    private static double value(ItemStack tool, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(tool).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("hoe") && arcon.spec().effect().equals(effect))
                total += arcon.spec().value(entry.getValue());
        }
        return total;
    }
}
