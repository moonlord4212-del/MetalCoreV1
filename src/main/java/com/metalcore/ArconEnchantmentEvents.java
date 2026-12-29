package com.metalcore;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import java.util.UUID;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.EnchantedBookItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.ShieldItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.AnvilUpdateEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.ProjectileImpactEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.living.LivingExperienceDropEvent;
import net.minecraftforge.event.entity.living.ShieldBlockEvent;
import net.minecraftforge.event.entity.living.LivingKnockBackEvent;
import net.minecraftforge.event.entity.player.ItemTooltipEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.entity.player.ArrowLooseEvent;
import net.minecraftforge.event.entity.player.ArrowNockEvent;
import net.minecraftforge.event.enchanting.EnchantmentLevelSetEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.common.IForgeShearable;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.phys.Vec3;

@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID)
public final class ArconEnchantmentEvents {
    private static final ThreadLocal<Boolean> VEIN_GUARD = ThreadLocal.withInitial(() -> false);
    private static final String ARCON_ARROW_PREFIX = "arcon_enchantment_";
    private static final UUID SHIELD_MOVE_MODIFIER = UUID.fromString("a7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b1001");
    private static final UUID SHIELD_ATTACK_MODIFIER = UUID.fromString("a7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b1002");
    private static final UUID MELEE_SPEED_MODIFIER = UUID.fromString("a7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b1003");

    private ArconEnchantmentEvents() {}

    public static void applyPostAttack(ArconEnchantment enchantment, LivingEntity user, Entity target, int level) {
        if (!(target instanceof LivingEntity living) || !living.isAlive()) return;
        applyHitEffect(enchantment.spec(), user, living, level);
    }

    public static void applyPostHurt(ArconEnchantment enchantment, LivingEntity wearer, Entity attacker, int level) {
        String effect = enchantment.spec().effect();
        double value = enchantment.spec().value(level);
        if (!(attacker instanceof LivingEntity hostile) || !hostile.isAlive()) return;
        switch (effect) {
            case "reflect" -> hostile.hurt(wearer.damageSources().thorns(wearer), (float) (value / 100.0D * 4.0D));
            case "counterstrike" -> hostile.knockback(value / 10.0D, wearer.getX() - hostile.getX(), wearer.getZ() - hostile.getZ());
            case "guardian_pulse" -> slowNearby(wearer, value);
            case "bleed_on_hit" -> wearer.addEffect(new MobEffectInstance(MobEffects.WITHER, 40 + level * 10, 0));
            case "self_damage_on_hurt" -> wearer.hurt(wearer.damageSources().magic(), (float) value);
            default -> { }
        }
    }

    private static void applyHitEffect(ArconEnchantment.Spec spec, LivingEntity user, LivingEntity target, int level) {
        double value = spec.value(level);
        int seconds;
        switch (spec.effect()) {
            case "fire" -> target.setSecondsOnFire(Math.max(1, level));
            case "poison" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) target.addEffect(new MobEffectInstance(
                        ArconMobEffects.BOW_POISON.get(), Math.max(1, (int) Math.round(value * 20.0D)), 0));
                else {
                    seconds = (int) Math.round(20.0D + value * 20.0D);
                    target.addEffect(new MobEffectInstance(MobEffects.POISON, seconds, 0));
                }
            }
            case "wither" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) target.addEffect(new MobEffectInstance(
                        ArconMobEffects.BOW_WITHER.get(), Math.max(1, (int) Math.round(value * 20.0D)), 0));
                else {
                    seconds = (int) Math.round(20.0D + value * 20.0D);
                    target.addEffect(new MobEffectInstance(MobEffects.WITHER, seconds, 0));
                }
            }
            case "bleed" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) target.addEffect(new MobEffectInstance(
                        ArconMobEffects.BOW_BLEEDING.get(), Math.max(1, (int) Math.round(value * 20.0D)), 0));
                else target.addEffect(new MobEffectInstance(ArconMobEffects.BOW_BLEEDING.get(), Math.max(10, (int) Math.round(value * 20.0D)), 0));
            }
            case "acid" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) ArconBowEnchantments.applyAcid(target, value);
            }
            case "interrupt_dash" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) ArconBowEnchantments.interruptDash(target, value);
            }
            case "slow" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) ArconBowEnchantments.applySlow(target, value);
                else target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40,
                        Math.max(0, Math.min(4, (int) Math.ceil(value / 20.0D)))));
            }
            case "stun" -> {
                if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) ArconBowEnchantments.applyStun(target, value);
                else target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 10,
                        Math.max(0, Math.min(4, (int) Math.ceil(value / 20.0D)))));
            }
            case "lightning" -> {
                if (user.level() instanceof ServerLevel server && server.random.nextDouble() < value / 100.0D) {
                    LightningBolt bolt = net.minecraft.world.entity.EntityType.LIGHTNING_BOLT.create(server);
                    if (bolt != null) {
                        bolt.moveTo(target.getX(), target.getY(), target.getZ());
                        server.addFreshEntity(bolt);
                    }
                }
            }
            case "freeze" -> {
                if (user.level().random.nextDouble() < value / 100.0D) {
                    target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 4));
                    target.setTicksFrozen(Math.max(target.getTicksFrozen(), 40));
                    if (spec.category().equals("bow") || spec.category().equals("crossbow") || spec.category().equals("ranged")) ArconBowEnchantments.applySlow(target, 100.0D);
                }
            }
            case "knockback" -> {
                if (!spec.category().equals("bow"))
                    target.knockback(value / 100.0D, user.getX() - target.getX(), user.getZ() - target.getZ());
            }
            case "heavy_knockback", "shield_repulse" ->
                    target.knockback(value / 100.0D, user.getX() - target.getX(), user.getZ() - target.getZ());
            case "lifesteal" -> { /* Applied from final dealt damage in LivingDamageEvent. */ }
            case "disarm" -> {
                if (target.getRandom().nextDouble() < Math.max(0.0D, Math.min(100.0D, value)) / 100.0D) {
                    ItemStack held = target.getMainHandItem();
                    if (!held.isEmpty()) {
                        target.spawnAtLocation(held.copy());
                        target.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, ItemStack.EMPTY);
                    }
                }
            }
            case "magic_damage", "energy_wave" -> target.hurt(user.damageSources().magic(), (float) Math.max(0.5D, value / 5.0D));
            case "self_damage" -> user.hurt(user.damageSources().magic(), (float) value);
            case "self_poison" -> user.addEffect(new MobEffectInstance(MobEffects.POISON, 60, 0));
            case "self_wither" -> user.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0));
            case "self_slow" -> user.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 0));
            case "self_confusion" -> user.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 60, 0));
            default -> { }
        }
    }

    private static void slowNearby(LivingEntity center, double strength) {
        for (LivingEntity nearby : center.level().getEntitiesOfClass(LivingEntity.class, center.getBoundingBox().inflate(3.0D))) {
            if (nearby != center && nearby.isAlive()) {
                nearby.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40,
                        Math.max(0, Math.min(3, (int) (strength / 25.0D)))));
            }
        }
    }

    @SubscribeEvent
    public static void onEnchantmentBookTooltip(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        if (!stack.is(Items.ENCHANTED_BOOK)) return;

        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(stack).entrySet()) {
            if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
            ArconEnchantment.Spec spec = arcon.spec();
            event.getToolTip().add(Component.translatable(
                    "tooltip.metalcore.enchantment.description." + spec.id()));
            event.getToolTip().add(Component.translatable(
                    "tooltip.metalcore.enchantment.category",
                    Component.translatable("tooltip.metalcore.category." + spec.category())));
            event.getToolTip().add(Component.translatable(
                    "tooltip.metalcore.enchantment.polarity",
                    Component.translatable(spec.negative()
                            ? "tooltip.metalcore.enchantment.negative"
                            : "tooltip.metalcore.enchantment.positive")));
            event.getToolTip().add(Component.translatable(
                    "tooltip.metalcore.enchantment.value",
                    formatEnchantmentValue(spec.value(entry.getValue()))));
        }
    }

    private static String formatEnchantmentValue(double value) {
        String formatted = String.format(java.util.Locale.ROOT, "%.2f", value);
        while (formatted.endsWith("0")) formatted = formatted.substring(0, formatted.length() - 1);
        if (formatted.endsWith(".")) formatted = formatted.substring(0, formatted.length() - 1);
        return formatted;
    }

    @SubscribeEvent
    public static void onEnchantLevelSet(EnchantmentLevelSetEvent event) {
        // Rows 1/2/3 are allowed to reach higher power bands; custom enchantments
        // use overlapping low cost ranges so level X is a real table outcome.
        event.setEnchantLevel(Math.max(event.getEnchantLevel(), event.getEnchantRow() * 10));
    }

    @SubscribeEvent
    public static void onAnvilUpdate(AnvilUpdateEvent event) {
        ItemStack left = event.getLeft();
        ItemStack right = event.getRight();
        if (left.isEmpty() || right.isEmpty()) return;

        Map<Enchantment, Integer> leftEnchantments = EnchantmentHelper.getEnchantments(left);
        Map<Enchantment, Integer> rightEnchantments = EnchantmentHelper.getEnchantments(right);
        boolean hasArcon = leftEnchantments.keySet().stream().anyMatch(ArconEnchantment.class::isInstance)
                || rightEnchantments.keySet().stream().anyMatch(ArconEnchantment.class::isInstance);
        boolean leftIsBook = left.is(Items.ENCHANTED_BOOK);
        boolean rightIsBook = right.is(Items.ENCHANTED_BOOK);
        // An enchanted book may be the target only when combining it with another book.
        // This keeps repeated Arcon book upgrades on the same uncapped custom anvil path.
        if (!hasArcon || rightEnchantments.isEmpty() || (leftIsBook && !rightIsBook)) return;

        ItemStack output = left.copy();
        Map<Enchantment, Integer> combined = new HashMap<>(leftEnchantments);
        int levelsAdded = 0;
        for (Map.Entry<Enchantment, Integer> entry : rightEnchantments.entrySet()) {
            Enchantment incoming = entry.getKey();
            int incomingLevel = entry.getValue();
            if (incoming instanceof ArconEnchantment arcon && !leftIsBook && !arcon.canEnchant(left)) return;
            String incomingId = ForgeRegistries.ENCHANTMENTS.getKey(incoming) == null
                    ? "" : ForgeRegistries.ENCHANTMENTS.getKey(incoming).getPath();
            for (Enchantment existing : combined.keySet()) {
                String existingId = ForgeRegistries.ENCHANTMENTS.getKey(existing) == null
                        ? "" : ForgeRegistries.ENCHANTMENTS.getKey(existing).getPath();
                if ((incomingId.equals("smelter") && existingId.equals("silk_touch"))
                        || (incomingId.equals("silk_touch") && existingId.equals("smelter"))) return;
            }
            int oldLevel = combined.getOrDefault(incoming, 0);
            int nextLevel = oldLevel == incomingLevel ? oldLevel + 1 : Math.max(oldLevel, incomingLevel);
            int max = incoming.getMaxLevel();
            if (incoming instanceof ArconEnchantment arcon) max = arcon.getMaxLevel();
            nextLevel = Math.min(max, nextLevel);
            if (nextLevel > oldLevel) {
                combined.put(incoming, nextLevel);
                levelsAdded += nextLevel;
            }
        }
        if (combined.equals(leftEnchantments)) return;

        EnchantmentHelper.setEnchantments(combined, output);
        String rename = event.getName();
        if (rename != null && !rename.isBlank()) output.setHoverName(Component.literal(rename));
        // A fixed low XP cost avoids vanilla's cumulative prior-work rejection.
        // Combining remains unlimited; the operation never reaches "Too Expensive!".
        event.setOutput(output);
        event.setCost(Math.max(1, Math.min(39, 1 + levelsAdded / 2)));
        event.setMaterialCost(1);
    }

    @SubscribeEvent
    public static void onProjectileJoin(EntityJoinLevelEvent event) {
        if (!(event.getEntity() instanceof AbstractArrow arrow) || arrow.level().isClientSide
                || !(arrow.getOwner() instanceof Player player)) return;

        // Child bolts already carry a copy of the fired crossbow's enchantment payload.
        if (arrow.getPersistentData().getBoolean("arcon_shrapnel_child")) return;

        ItemStack weapon = player.getMainHandItem();
        if (!(weapon.getItem() instanceof BowItem) && !(weapon.getItem() instanceof CrossbowItem)) {
            weapon = player.getOffhandItem();
        }
        boolean crossbowShot = weapon.getItem() instanceof CrossbowItem;
        if (!(weapon.getItem() instanceof BowItem) && !crossbowShot) return;

        int shrapnelBolts = 0;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(weapon).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon) {
                int level = entry.getValue();
                arrow.getPersistentData().putInt(ARCON_ARROW_PREFIX + arcon.spec().id(), level);
                if (arcon.spec().effect().equals("damage_bonus")) {
                    arrow.setBaseDamage(arrow.getBaseDamage() + arcon.spec().value(level));
                }
                // Accuracy reduces only the random angular deviation of bow-fired arrows.
                if (!crossbowShot && (arcon.spec().category().equals("bow") || arcon.spec().category().equals("ranged"))
                        && arcon.spec().effect().equals("accuracy")) {
                    reduceArrowDeviation(arrow, player, arcon.spec().value(level));
                }
                // Impaler is a bow-only enchantment: its level is the maximum
                // number of additional entities the arrow can pierce.
                if (!crossbowShot && arcon.spec().category().equals("bow")
                        && arcon.spec().effect().equals("pierce_targets")) {
                    int pierceLevel = (int) Math.round(arcon.spec().value(level));
                    arrow.setPierceLevel((byte) Math.max(arrow.getPierceLevel(),
                            Math.min(10, Math.max(0, pierceLevel))));
                }
                if (crossbowShot && arcon.spec().id().equals("shrapnel")) shrapnelBolts = (int) arcon.spec().value(level);
            }
        }

        if (!crossbowShot) {
            ArconBowEnchantments.onArrowSpawn(arrow, player);
        } else {
            ArconCrossbowEnchantments.onBoltSpawn(arrow, player, weapon);
        }

        // Shrapnel replaces the one loaded bolt with a physical volley of independent bolts.
        if (crossbowShot && arrow instanceof ArconBoltEntity && shrapnelBolts > 0
                && arrow.level() instanceof ServerLevel server) {
            Vec3 velocity = arrow.getDeltaMovement();
            if (velocity.lengthSqr() < 1.0E-6D) return;

            int boltCount = shrapnelBolts;
            if (boltCount < 3 || boltCount > 12) return;

            event.setCanceled(true);
            Vec3 forward = velocity.normalize();
            Vec3 side = new Vec3(-forward.z, 0.0D, forward.x);
            if (side.lengthSqr() < 1.0E-6D) side = new Vec3(1.0D, 0.0D, 0.0D);
            else side = side.normalize();

            for (int i = 0; i < boltCount; i++) {
                ArconBoltEntity fragment = new ArconBoltEntity(server, player);
                fragment.setPos(arrow.getX(), arrow.getY(), arrow.getZ());
                fragment.setBaseDamage(arrow.getBaseDamage() * 0.5D);
                fragment.setCritArrow(arrow.isCritArrow());
                fragment.setKnockback(arrow.getKnockback());
                fragment.setPierceLevel(arrow.getPierceLevel());
                fragment.getPersistentData().merge(arrow.getPersistentData().copy());
                fragment.getPersistentData().putBoolean("arcon_shrapnel_child", true);

                double spread = (i - (boltCount - 1) / 2.0D) * 0.07D;
                Vec3 direction = forward.add(side.scale(spread)).normalize();
                fragment.shoot(direction.x, direction.y, direction.z, (float) velocity.length(), 0.0F);
                server.addFreshEntity(fragment);
            }
        }
    }

    /**
     * Rotates the fired arrow toward the shooter's aim by the requested fraction
     * of its random angular deviation, without changing its launch speed.
     */
    private static void reduceArrowDeviation(AbstractArrow arrow, Player shooter, double reductionPercent) {
        Vec3 velocity = arrow.getDeltaMovement();
        double speedSqr = velocity.lengthSqr();
        if (speedSqr < 1.0E-8D) return;

        double reduction = Math.max(0.0D, Math.min(50.0D, reductionPercent)) / 100.0D;
        if (reduction <= 0.0D) return;

        Vec3 aim = shooter.getLookAngle().normalize();
        Vec3 shot = velocity.normalize();
        double dot = Math.max(-1.0D, Math.min(1.0D, aim.dot(shot)));
        double angle = Math.acos(dot);
        if (angle < 1.0E-7D) return;

        Vec3 axis = aim.cross(shot);
        if (axis.lengthSqr() < 1.0E-12D) {
            if (dot > 0.0D) return;
            Vec3 fallback = Math.abs(aim.y) < 0.99D
                    ? new Vec3(0.0D, 1.0D, 0.0D)
                    : new Vec3(1.0D, 0.0D, 0.0D);
            axis = aim.cross(fallback).normalize();
        } else {
            axis = axis.normalize();
        }

        double correctedAngle = angle * (1.0D - reduction);
        Vec3 correctedDirection = aim.scale(Math.cos(correctedAngle))
                .add(axis.cross(aim).scale(Math.sin(correctedAngle)))
                .normalize();
        arrow.setDeltaMovement(correctedDirection.scale(Math.sqrt(speedSqr)));
    }

    @SubscribeEvent
    public static void onProjectileDamage(LivingHurtEvent event) {
        Entity direct = event.getSource().getDirectEntity();
        if (!(direct instanceof AbstractArrow arrow)) return;
        LivingEntity target = event.getEntity();
        float amount = event.getAmount();
        for (RegistryObject<Enchantment> holder : ModEnchantments.ALL) {
            if (!(holder.get() instanceof ArconEnchantment arcon)) continue;
            int level = arrow.getPersistentData().getInt(ARCON_ARROW_PREFIX + arcon.spec().id());
            if (level <= 0) continue;
            String effect = arcon.spec().effect();
            double value = arcon.spec().value(level);
            if (effect.equals("damage_full_health") && target.getHealth() >= target.getMaxHealth()) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("damage_armored") && target.getArmorValue() > 0) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("damage_low_health") && target.getHealth() <= target.getMaxHealth() * 0.25F) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("armor_penetration")) {
                if ((arcon.spec().category().equals("bow") || arcon.spec().category().equals("ranged")) && arrow.getPersistentData().getBoolean("arcon_bow_projectile"))
                    amount = ArconBowEnchantments.applyArmorPenetration(arrow, target, amount, value);
                else if ((arcon.spec().category().equals("crossbow") || arcon.spec().category().equals("ranged")) && arrow.getPersistentData().getBoolean("arcon_crossbow_projectile"))
                    amount = ArconCrossbowEnchantments.applyArmorPenetration(arrow, target, amount, value);
                else amount *= (float) (1.0D + value / 200.0D);
            }
            if (effect.equals("damage_distance")) {
                boolean beyond;
                if (arrow.getPersistentData().getBoolean("arcon_bow_projectile"))
                    beyond = ArconBowEnchantments.isBeyondStartDistance(arrow, target, 20.0D);
                else if (arrow.getPersistentData().getBoolean("arcon_crossbow_projectile"))
                    beyond = ArconCrossbowEnchantments.isBeyondStartDistance(arrow, target, 20.0D);
                else beyond = arrow.distanceTo(target) > 20.0D;
                if (beyond) amount *= (float) (1.0D + value / 100.0D);
            }
            if (effect.equals("heavy_bolt")) amount *= (float) (1.0D + value / 100.0D);
            applyHitEffect(arcon.spec(), arrow.getOwner() instanceof LivingEntity owner ? owner : target, target, level);
        }
        amount = ArconBowEnchantments.modifyArrowDamage(arrow, target, amount);
        amount = ArconCrossbowEnchantments.modifyArrowDamage(arrow, target, amount);
        event.setAmount(amount);
    }

    @SubscribeEvent
    public static void onBowLoose(ArrowLooseEvent event) {
        ArconBowEnchantments.onBowLoose(event);
    }

    @SubscribeEvent
    public static void onBowProjectileImpact(ProjectileImpactEvent event) {
        ArconBowEnchantments.onProjectileImpact(event);
        ArconCrossbowEnchantments.onProjectileImpact(event);
    }

    @SubscribeEvent
    public static void onCrossbowKnockback(LivingKnockBackEvent event) {
        ArconCrossbowEnchantments.onKnockback(event);
    }

    @SubscribeEvent
    public static void onMeleeLifesteal(net.minecraftforge.event.entity.living.LivingDamageEvent event) {
        if (event.getEntity().level().isClientSide
                || !(event.getSource().getEntity() instanceof LivingEntity attacker)) return;
        ItemStack weapon = attacker.getMainHandItem();
        if (weapon.isEmpty()) weapon = attacker.getOffhandItem();
        if (weapon.isEmpty()) return;
        double percent = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(weapon).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("melee")
                    && arcon.spec().effect().equals("lifesteal")) {
                percent += arcon.spec().value(entry.getValue());
            }
        }
        if (percent > 0.0D && event.getAmount() > 0.0F) {
            attacker.heal((float) (event.getAmount() * percent / 100.0D));
        }
    }

    @SubscribeEvent
    public static void onMeleeDamage(LivingHurtEvent event) {
        Entity source = event.getSource().getEntity();
        if (!(source instanceof LivingEntity attacker)) return;
        ItemStack weapon = attacker.getMainHandItem();
        if (weapon.isEmpty()) weapon = attacker.getOffhandItem();
        double counterblow = attacker.getPersistentData().getDouble("arcon_counterblow");
        if (counterblow > 0.0D) {
            event.setAmount((float) (event.getAmount() + counterblow));
            attacker.getPersistentData().remove("arcon_counterblow");
        }
        if (weapon.isEmpty()) return;
        float amount = event.getAmount();
        LivingEntity target = event.getEntity();
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(weapon).entrySet()) {
            if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
            String effect = arcon.spec().effect();
            double value = arcon.spec().value(entry.getValue());
            if (effect.equals("damage_full_health") && target.getHealth() >= target.getMaxHealth()) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("damage_low_health") && target.getHealth() <= target.getMaxHealth() * 0.25F) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("damage_armored") && target.getArmorValue() > 0) amount *= (float) (1.0D + value / 100.0D);
            if (effect.equals("armor_penetration")) amount *= (float) (1.0D + value / 200.0D);
            if (effect.equals("damage_penalty")) amount *= (float) Math.max(0.05D, 1.0D - value / 100.0D);
            if (effect.equals("outgoing_damage_penalty")) amount *= (float) Math.max(0.05D, 1.0D - value / 100.0D);
        }
        event.setAmount(amount);
    }

    @SubscribeEvent
    public static void onArmorDamage(LivingHurtEvent event) {
        LivingEntity wearer = event.getEntity();
        double reduction = 0.0D;
        double increase = 0.0D;
        for (ItemStack armor : wearer.getArmorSlots()) {
            if (!(armor.getItem() instanceof ArmorItem)) continue;
            for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(armor).entrySet()) {
                if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
                String effect = arcon.spec().effect();
                double value = arcon.spec().value(entry.getValue());
                if (effect.equals("damage_reduction")) reduction += value;
                if (effect.equals("incoming_damage_penalty")) increase += value;
                Entity attacker = event.getSource().getEntity();
                if (effect.equals("back_vulnerability") && attacker != null) {
                    Vec3 toward = attacker.position().subtract(wearer.position()).normalize();
                    Vec3 facing = wearer.getLookAngle();
                    if (facing.dot(toward) < -0.5D) increase += value;
                }
                if (effect.equals("evasion") && wearer.getRandom().nextDouble() < value / 100.0D) {
                    event.setAmount(0.0F);
                    return;
                }
            }
        }
        double multiplier = Math.max(0.0D, 1.0D - reduction / 100.0D + increase / 100.0D);
        event.setAmount((float) (event.getAmount() * multiplier));
    }

    @SubscribeEvent
    public static void onShieldBlock(ShieldBlockEvent event) {
        LivingEntity defender = event.getEntity();
        ItemStack shield = getBlockingShield(defender);
        if (shield.isEmpty()) return;

        Entity attacker = event.getDamageSource().getEntity();
        double minimumFacingDot = 0.0D;
        boolean projectile = event.getDamageSource().getDirectEntity() instanceof AbstractArrow;
        boolean axeHit = attacker instanceof LivingEntity living
                && living.getMainHandItem().getItem() instanceof AxeItem;
        boolean axeDisableSaved = false;
        int axeDisablePenaltyTicks = 0;
        int recoveryTicks = 20;
        boolean recoveryModified = false;
        double badBalanceSlowdown = 0.0D;

        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
            if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
            int level = entry.getValue();
            double value = arcon.spec().value(level);
            switch (arcon.spec().effect()) {
                case "shield_repulse" -> {
                    if (attacker instanceof LivingEntity living) living.knockback(value / 100.0D,
                            defender.getX() - living.getX(), defender.getZ() - living.getZ());
                }
                case "shield_shockwave" -> {
                    for (LivingEntity nearby : defender.level().getEntitiesOfClass(LivingEntity.class,
                            defender.getBoundingBox().inflate(2.5D))) {
                        if (nearby != defender && nearby != attacker) nearby.knockback(value / 100.0D,
                                defender.getX() - nearby.getX(), defender.getZ() - nearby.getZ());
                    }
                }
                case "shield_stop_sprint" -> {
                    if (attacker instanceof LivingEntity living && living.isSprinting()
                            && defender.getRandom().nextDouble() < value / 100.0D) living.setSprinting(false);
                }
                case "shield_sprint_lock" -> {
                    defender.setSprinting(false);
                    defender.getPersistentData().putInt("arcon_shield_sprint_lock_ticks",
                            Math.max(0, 100 - (int) (value * 20.0D)));
                }
                case "shield_counterblow" -> defender.getPersistentData().putDouble("arcon_counterblow",
                        Math.max(0.0D, value));
                case "shield_angle_penalty" -> minimumFacingDot = Math.max(minimumFacingDot,
                        Math.sin(Math.toRadians(value)));
                case "shield_side_angle_penalty" -> minimumFacingDot = Math.min(1.0D,
                        minimumFacingDot + Math.sin(Math.toRadians(value)));
                case "shield_projectile_durability" -> {
                    if (projectile && defender.getRandom().nextDouble() < value / 100.0D)
                        event.setShieldTakesDamage(false);
                }
                case "shield_melee_durability_save" -> {
                    if (!projectile && defender.getRandom().nextDouble() < value / 100.0D)
                        event.setShieldTakesDamage(false);
                }
                case "shield_axe_disable_save" -> {
                    if (axeHit && defender.getRandom().nextDouble() < value / 100.0D)
                        axeDisableSaved = true;
                }
                case "shield_axe_disable_penalty" -> {
                    if (axeHit) axeDisablePenaltyTicks = Math.max(axeDisablePenaltyTicks,
                            100 + (int) (value * 2.0D));
                }
                case "shield_recovery" -> {
                    recoveryTicks -= (int) value;
                    recoveryModified = true;
                }
                case "shield_recovery_penalty" -> {
                    recoveryTicks += (int) value;
                    recoveryModified = true;
                }
                case "shield_strong_hit_delay" -> {
                    if (event.getOriginalBlockedDamage() >= 6.0F) {
                        recoveryTicks += 10 + (int) value;
                        recoveryModified = true;
                    }
                }
                case "shield_drop" -> {
                    if (defender instanceof Player player && defender.getRandom().nextDouble() < value / 100.0D) {
                        net.minecraft.world.InteractionHand hand = player.getUsedItemHand();
                        ItemStack dropped = shield.copy();
                        player.setItemInHand(hand, ItemStack.EMPTY);
                        player.drop(dropped, true);
                        player.stopUsingItem();
                    }
                }
                case "shield_durability_penalty" -> {
                    if (defender.getRandom().nextDouble() < value / 100.0D)
                        damageShield(shield, defender, 1);
                }
                case "shield_cracks" -> {
                    if (event.getOriginalBlockedDamage() >= 6.0F
                            && defender.getRandom().nextDouble() < value / 100.0D)
                        damageShield(shield, defender, 1);
                }
                case "shield_projectile_penalty" -> {
                    if (projectile && defender.getRandom().nextDouble() < value / 100.0D)
                        damageShield(shield, defender, 1);
                }
                case "shield_attack_speed_penalty" -> {
                    defender.getPersistentData().putInt("arcon_shield_attack_slow_ticks", 20);
                    defender.getPersistentData().putDouble("arcon_shield_attack_slow_amount", value / 100.0D);
                }
                case "shield_turn_after_block" -> badBalanceSlowdown = Math.max(badBalanceSlowdown, value);
                default -> { }
            }
        }

        Vec3 sourcePosition = event.getDamageSource().getSourcePosition();
        if (sourcePosition != null && minimumFacingDot > 0.0D) {
            Vec3 towardAttacker = new Vec3(sourcePosition.x - defender.getX(), 0.0D,
                    sourcePosition.z - defender.getZ()).normalize();
            Vec3 facing = new Vec3(defender.getLookAngle().x, 0.0D, defender.getLookAngle().z).normalize();
            if (facing.dot(towardAttacker) < minimumFacingDot) {
                event.setBlockedDamage(0.0F);
                event.setShieldTakesDamage(false);
            }
        }
        if (defender instanceof Player player) {
            if (axeHit) {
                if (axeDisableSaved) player.getCooldowns().removeCooldown(Items.SHIELD);
                else if (axeDisablePenaltyTicks > 0)
                    player.getCooldowns().addCooldown(Items.SHIELD, axeDisablePenaltyTicks);
            }
            if (recoveryModified) player.getCooldowns().addCooldown(Items.SHIELD, Math.max(0, recoveryTicks));
        }
        if (defender instanceof ServerPlayer serverPlayer
                && event.getBlockedDamage() > 0.0F && badBalanceSlowdown > 0.0D) {
            ArconNetwork.sendTurnPenalty(serverPlayer, 20, badBalanceSlowdown);
        }
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void onWideShieldGuard(LivingHurtEvent event) {
        LivingEntity defender = event.getEntity();
        if (defender.level().isClientSide || !defender.isBlocking()) return;
        ItemStack shield = getBlockingShield(defender);
        if (shield.isEmpty()) return;
        Vec3 sourcePosition = event.getSource().getSourcePosition();
        if (sourcePosition == null) return;

        double extensionDegrees = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().effect().equals("shield_angle")) {
                extensionDegrees += arcon.spec().value(entry.getValue());
            }
        }
        if (extensionDegrees <= 0.0D) return;

        Vec3 towardAttacker = new Vec3(sourcePosition.x - defender.getX(), 0.0D,
                sourcePosition.z - defender.getZ()).normalize();
        Vec3 facing = new Vec3(defender.getLookAngle().x, 0.0D, defender.getLookAngle().z).normalize();
        double facingDot = facing.dot(towardAttacker);
        double minimumFacingDot = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
            if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
            double value = arcon.spec().value(entry.getValue());
            if (arcon.spec().effect().equals("shield_angle_penalty"))
                minimumFacingDot = Math.max(minimumFacingDot, Math.sin(Math.toRadians(value)));
            if (arcon.spec().effect().equals("shield_side_angle_penalty"))
                minimumFacingDot = Math.min(1.0D, minimumFacingDot + Math.sin(Math.toRadians(value)));
        }
        // Vanilla blocks the front-facing half-plane. Wide Guard extends it by its level value.
        double outerDot = -Math.sin(Math.toRadians(Math.min(45.0D, extensionDegrees)));
        if (facingDot <= 0.0D && facingDot >= outerDot && facingDot >= minimumFacingDot) {
            event.setCanceled(true);
            ShieldBlockEvent syntheticBlock = new ShieldBlockEvent(defender, event.getSource(), event.getAmount());
            MinecraftForge.EVENT_BUS.post(syntheticBlock);
            if (syntheticBlock.shieldTakesDamage() && syntheticBlock.getBlockedDamage() > 0.0F) {
                damageShield(shield, defender, Math.max(1, (int) Math.ceil(syntheticBlock.getBlockedDamage())));
            }
        }
    }

    private static void damageShield(ItemStack shield, LivingEntity defender, int amount) {
        if (defender.level().isClientSide || shield.isEmpty()) return;
        net.minecraft.world.InteractionHand hand = defender.getUsedItemHand();
        shield.hurtAndBreak(amount, defender, entity -> entity.broadcastBreakEvent(hand));
    }

    @SubscribeEvent
    public static void onShieldMovementAndRecovery(net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent event) {
        LivingEntity entity = event.getEntity();
        if (entity.level().isClientSide) return;

        ArconBowEnchantments.tickLiving(entity);
        ArconCrossbowEnchantments.tickLiving(entity);
        ArconArmorEnchantments.tick(entity);

        int sprintLock = entity.getPersistentData().getInt("arcon_shield_sprint_lock_ticks");
        if (sprintLock > 0) {
            entity.setSprinting(false);
            entity.getPersistentData().putInt("arcon_shield_sprint_lock_ticks", sprintLock - 1);
        }

        AttributeInstance movement = entity.getAttribute(Attributes.MOVEMENT_SPEED);
        if (movement != null) {
            movement.removeModifier(SHIELD_MOVE_MODIFIER);
            if (entity.isBlocking()) {
                ItemStack shield = getBlockingShield(entity);
                double modifier = 0.0D;
                for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
                    if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
                    double value = arcon.spec().value(entry.getValue()) / 100.0D;
                    if (arcon.spec().effect().equals("shield_slow_penalty")) modifier -= value;
                    if (arcon.spec().effect().equals("shield_slow_save")) modifier += value;
                }
                if (modifier != 0.0D) movement.addTransientModifier(new AttributeModifier(
                        SHIELD_MOVE_MODIFIER, "Arcon shield movement adjustment", modifier,
                        AttributeModifier.Operation.MULTIPLY_TOTAL));
            }
        }

        AttributeInstance attackSpeed = entity.getAttribute(Attributes.ATTACK_SPEED);
        int slowTicks = entity.getPersistentData().getInt("arcon_shield_attack_slow_ticks");
        if (attackSpeed != null) {
            double mastery = meleeAttackSpeedBonus(entity.getMainHandItem());
            double masteryAmount = mastery / 100.0D;
            AttributeModifier currentMastery = attackSpeed.getModifier(MELEE_SPEED_MODIFIER);
            if (mastery > 0.0D) {
                if (currentMastery == null || Math.abs(currentMastery.getAmount() - masteryAmount) > 1.0E-9D) {
                    attackSpeed.removeModifier(MELEE_SPEED_MODIFIER);
                    attackSpeed.addTransientModifier(new AttributeModifier(MELEE_SPEED_MODIFIER,
                            "Arcon melee mastery", masteryAmount,
                            AttributeModifier.Operation.MULTIPLY_TOTAL));
                }
            } else if (currentMastery != null) {
                attackSpeed.removeModifier(MELEE_SPEED_MODIFIER);
            }
            attackSpeed.removeModifier(SHIELD_ATTACK_MODIFIER);
            if (slowTicks > 0) {
                double amount = entity.getPersistentData().getDouble("arcon_shield_attack_slow_amount");
                attackSpeed.addTransientModifier(new AttributeModifier(SHIELD_ATTACK_MODIFIER,
                        "Arcon shield clumsiness", -Math.max(0.0D, amount),
                        AttributeModifier.Operation.MULTIPLY_TOTAL));
                entity.getPersistentData().putInt("arcon_shield_attack_slow_ticks", slowTicks - 1);
            }
        }
    }

    private static double meleeAttackSpeedBonus(ItemStack weapon) {
        if (weapon.isEmpty()) return 0.0D;
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(weapon).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && arcon.spec().category().equals("melee")
                    && arcon.spec().effect().equals("attack_speed")) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return Math.max(0.0D, total);
    }

    private static ItemStack getBlockingShield(LivingEntity entity) {
        ItemStack active = entity.getUseItem();
        if (active.getItem() instanceof ShieldItem) return active;
        if (entity.getOffhandItem().getItem() instanceof ShieldItem) return entity.getOffhandItem();
        if (entity.getMainHandItem().getItem() instanceof ShieldItem) return entity.getMainHandItem();
        return ItemStack.EMPTY;
    }

    @SubscribeEvent
    public static void onShieldKnockback(LivingKnockBackEvent event) {
        LivingEntity defender = event.getEntity();
        if (!defender.isBlocking()) return;
        ItemStack shield = getBlockingShield(defender);
        if (shield.isEmpty()) return;

        double resistance = 0.0D;
        double penalty = 0.0D;
        DamageSource recentDamage = defender.getLastDamageSource();
        boolean projectileKnockback = recentDamage != null
                && recentDamage.getDirectEntity() instanceof AbstractArrow;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(shield).entrySet()) {
            if (!(entry.getKey() instanceof ArconEnchantment arcon)) continue;
            double value = arcon.spec().value(entry.getValue());
            if (arcon.spec().effect().equals("shield_knockback_resist")) resistance += value;
            if (arcon.spec().effect().equals("shield_knockback_penalty")) penalty += value;
            if (arcon.spec().effect().equals("shield_projectile_knockback_save") && projectileKnockback)
                resistance += value;
        }
        double multiplier = Math.max(0.0D, 1.0D - resistance / 100.0D + penalty / 100.0D);
        event.setStrength((float) (event.getStrength() * multiplier));
    }


    @SubscribeEvent
    public static void onArmorEffectAdded(net.minecraftforge.event.entity.living.MobEffectEvent.Added event) {
        ArconArmorEnchantments.onEffectAdded(event);
    }

    @SubscribeEvent
    public static void onArmorJump(net.minecraftforge.event.entity.living.LivingEvent.LivingJumpEvent event) {
        ArconArmorEnchantments.onJump(event);
    }

    @SubscribeEvent
    public static void onHoeRightClickBlock(net.minecraftforge.event.entity.player.PlayerInteractEvent.RightClickBlock event) {
        ArconHoeEnchantments.onRightClickBlock(event);
    }

    @SubscribeEvent
    public static void onHoeCropBreak(BlockEvent.BreakEvent event) {
        ArconHoeEnchantments.onCropBreak(event);
    }

    @SubscribeEvent
    public static void onHoeCropGrow(BlockEvent.CropGrowEvent.Post event) {
        ArconHoeEnchantments.onCropGrow(event);
    }

    @SubscribeEvent
    public static void onPickaxeBreakSpeed(PlayerEvent.BreakSpeed event) {
        ItemStack tool = event.getEntity().getMainHandItem();
        if (!(tool.getItem() instanceof PickaxeItem)) return;
        BlockPos pos = event.getPosition().orElse(null);
        event.setNewSpeed(ArconPickaxeEnchantments.modifyBreakSpeed(
                tool, event.getEntity(), event.getNewSpeed()));
    }

    @SubscribeEvent
    public static void onShearsBreakSpeed(PlayerEvent.BreakSpeed event) {
        ItemStack tool = event.getEntity().getMainHandItem();
        if (tool.getItem() instanceof net.minecraft.world.item.ShearsItem) {
            event.setNewSpeed(ArconShearsEnchantments.modifyBreakSpeed(tool, event.getState(), event.getNewSpeed()));
        }
    }

    @SubscribeEvent
    public static void onShearsBlockBreak(BlockEvent.BreakEvent event) {
        if (!(event.getPlayer() instanceof ServerPlayer player)
                || !(player.level() instanceof ServerLevel level)) return;
        ItemStack tool = player.getMainHandItem();
        if (!ArconShearsEnchantments.isShears(tool)) return;
        BlockPos pos = event.getPos();
        BlockState state = event.getState();

        boolean forgeShearable = state.getBlock() instanceof IForgeShearable shearable
                && shearable.isShearable(tool, level, pos);
        boolean vegetation = state.is(net.minecraft.tags.BlockTags.LEAVES)
                || state.is(net.minecraft.tags.BlockTags.FLOWERS)
                || state.is(net.minecraft.tags.BlockTags.SAPLINGS)
                || state.is(net.minecraft.tags.BlockTags.CROPS);
        if (!forgeShearable && !vegetation && !state.is(net.minecraft.tags.BlockTags.WOOL)) return;

        if (ArconShearsEnchantments.hasBushCutter(tool) && state.is(net.minecraft.tags.BlockTags.LEAVES)
                && !ArconPlacedWoodData.isPlayerPlaced(level, pos)) {
            event.setCanceled(true);
            ArconShearsEnchantments.clearConnectedLeaves(level, pos, true);
            return;
        }
        if (ArconShearsEnchantments.hasBushCutter(tool)) {
            ArconShearsEnchantments.clearConnectedLeaves(level, pos, false);
        }

        LootParams.Builder loot = new LootParams.Builder(level)
                .withParameter(LootContextParams.BLOCK_STATE, state)
                .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                .withParameter(LootContextParams.TOOL, tool)
                .withOptionalParameter(LootContextParams.BLOCK_ENTITY, level.getBlockEntity(pos))
                .withOptionalParameter(LootContextParams.THIS_ENTITY, player);
        List<ItemStack> normalDrops = state.getDrops(loot);
        List<ItemStack> bonusDrops = ArconShearsEnchantments.bonusDrops(state, normalDrops, tool, level);
        for (ItemStack drop : bonusDrops) Block.popResource(level, pos, drop);
    }

    @SubscribeEvent
    public static void onPlayerPlaceWood(BlockEvent.EntityPlaceEvent event) {
        ArconPlacedWoodData.onBlockPlace(event);
        ArconPlacedDigData.onBlockPlace(event);
    }

    @SubscribeEvent
    public static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (VEIN_GUARD.get() || !(event.getPlayer() instanceof ServerPlayer player)) return;
        ArconPlacedDigData.breakConnected(event);
        ArconPlacedDigData.clearPlayerPlaced(player.level(), event.getPos());
        if (player.level() instanceof ServerLevel serverLevel) ArconHoeData.clear(serverLevel, event.getPos());
        ArconPlacedWoodData.fellConnectedTree(event);
        ArconPlacedWoodData.clearPlayerPlaced(player.level(), event.getPos());
        ItemStack tool = player.getMainHandItem();
        if (!(tool.getItem() instanceof PickaxeItem)) return;
        if (!ArconPickaxeEnchantments.hasVeinMining(tool)) return;
        BlockState origin = event.getState();
        var key = ForgeRegistries.BLOCKS.getKey(origin.getBlock());
        if (key == null || !key.getPath().endsWith("_ore")) return;

        Queue<BlockPos> queue = new ArrayDeque<>();
        Set<BlockPos> visited = new HashSet<>();
        BlockPos start = event.getPos().immutable();
        queue.add(start);
        visited.add(start);
        while (!queue.isEmpty() && visited.size() < 64) {
            BlockPos current = queue.remove();
            for (Direction direction : Direction.values()) {
                if (visited.size() >= 64) break;
                BlockPos next = current.relative(direction);
                if (visited.contains(next) || !player.level().hasChunkAt(next)) continue;
                if (player.level().getBlockState(next).getBlock() == origin.getBlock()) {
                    visited.add(next.immutable());
                    queue.add(next.immutable());
                }
            }
        }
        if (visited.size() <= 1) return;
        VEIN_GUARD.set(true);
        try {
            for (BlockPos pos : visited) {
                if (!pos.equals(start)) player.gameMode.destroyBlock(pos);
            }
        } finally {
            VEIN_GUARD.set(false);
        }
    }

    private static boolean isArcon(Enchantment enchantment) {
        return enchantment instanceof ArconEnchantment;
    }

    public static boolean hasArconEnchantment(ItemStack stack) {
        return EnchantmentHelper.getEnchantments(stack).keySet().stream().anyMatch(ArconEnchantmentEvents::isArcon);
    }
}
