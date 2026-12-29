package com.metalcore;

import java.util.Map;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.ProjectileImpactEvent;
import net.minecraftforge.event.entity.living.LivingExperienceDropEvent;
import net.minecraftforge.event.entity.living.LivingKnockBackEvent;

/** Runtime mechanics for the Arcon crossbow category. */
public final class ArconCrossbowEnchantments {
    private static final String ARROW_PREFIX = "arcon_enchantment_";
    private static final String PROJECTILE = "arcon_crossbow_projectile";
    private static final UUID RELOAD_MOVE = UUID.fromString("c8b5e1b4-9f4b-4b72-a5e3-1e7a0a4b3001");
    private static final String SHOT_DELAY_APPLIED = "arcon_crossbow_shot_delay_applied";

    private ArconCrossbowEnchantments() {}

    private static double itemValue(ItemStack stack, String effect) {
        double total = 0.0D;
        for (Map.Entry<Enchantment, Integer> entry : EnchantmentHelper.getEnchantments(stack).entrySet()) {
            if (entry.getKey() instanceof ArconEnchantment arcon
                    && (arcon.spec().category().equals("crossbow") || arcon.spec().category().equals("ranged"))
                    && arcon.spec().effect().equals(effect)) {
                total += arcon.spec().value(entry.getValue());
            }
        }
        return total;
    }

    private static int arrowLevel(AbstractArrow arrow, String effect) {
        int maximum = 0;
        for (var registered : ModEnchantments.ALL) {
            if (!(registered.get() instanceof ArconEnchantment arcon)
                    || !(arcon.spec().category().equals("crossbow") || arcon.spec().category().equals("ranged"))
                    || !arcon.spec().effect().equals(effect)) continue;
            maximum = Math.max(maximum, arrow.getPersistentData().getInt(ARROW_PREFIX + arcon.spec().id()));
        }
        return maximum;
    }

    private static double arrowValue(AbstractArrow arrow, String effect) {
        double total = 0.0D;
        for (var registered : ModEnchantments.ALL) {
            if (!(registered.get() instanceof ArconEnchantment arcon)
                    || !(arcon.spec().category().equals("crossbow") || arcon.spec().category().equals("ranged"))
                    || !arcon.spec().effect().equals(effect)) continue;
            int enchantmentLevel = arrow.getPersistentData().getInt(ARROW_PREFIX + arcon.spec().id());
            if (enchantmentLevel > 0) total += arcon.spec().value(enchantmentLevel);
        }
        return total;
    }

    public static int modifyChargeDuration(ItemStack crossbow, int baseTicks) {
        double reduction = Math.min(50.0D, itemValue(crossbow, "reload_speed")) / 100.0D;
        return reduction <= 0.0D ? baseTicks : Math.max(1, (int) Math.floor(baseTicks * (1.0D - reduction)));
    }

    public static boolean shouldCreateInfiniteBolt(LivingEntity shooter, ItemStack crossbow) {
        return crossbow.getItem() instanceof CrossbowItem && itemValue(crossbow, "infinity") > 0.0D
                && !CrossbowItem.isCharged(crossbow);
    }

    public static void addInfiniteBolt(ItemStack crossbow) {
        if (crossbow.isEmpty() || !(crossbow.getItem() instanceof CrossbowItem)) return;
        ListTag projectiles = new ListTag();
        projectiles.add(new ItemStack(ModItems.get("bolt").get()).save(new CompoundTag()));
        crossbow.getOrCreateTag().put("ChargedProjectiles", projectiles);
        CrossbowItem.setCharged(crossbow, true);
    }

    public static boolean shouldDamageCrossbow(ItemStack crossbow, LivingEntity user) {
        double save = Math.min(95.0D, itemValue(crossbow, "durability_save"));
        return save <= 0.0D || user.getRandom().nextDouble() >= save / 100.0D;
    }

    public static void onShot(net.minecraft.world.level.Level level, LivingEntity shooter, ItemStack crossbow) {
        if (level.isClientSide || crossbow.isEmpty()) return;
        crossbow.getOrCreateTag().remove(SHOT_DELAY_APPLIED);
        if (shooter instanceof Player player) {
            int recovery = delayTicks(itemValue(crossbow, "recovery_speed"));
            if (recovery > 0) player.getCooldowns().addCooldown(crossbow.getItem(), recovery);
        }
    }

    private static int delayTicks(double reductionPercent) {
        return Math.max(0, (int) Math.floor(10.0D * (1.0D - Math.max(0.0D,
                Math.min(90.0D, reductionPercent)) / 100.0D)));
    }

    public static void onBoltSpawn(AbstractArrow arrow, Player shooter, ItemStack crossbow) {
        CompoundTag tag = arrow.getPersistentData();
        tag.putBoolean(PROJECTILE, true);
        tag.putDouble("arcon_crossbow_start_x", arrow.getX());
        tag.putDouble("arcon_crossbow_start_y", arrow.getY());
        tag.putDouble("arcon_crossbow_start_z", arrow.getZ());
        tag.putDouble("arcon_crossbow_last_x", arrow.getX());
        tag.putDouble("arcon_crossbow_last_y", arrow.getY());
        tag.putDouble("arcon_crossbow_last_z", arrow.getZ());
        tag.putDouble("arcon_crossbow_travel_distance", 0.0D);

        int stationaryTicks = shooter.getPersistentData().getInt("arcon_crossbow_stationary_ticks");
        double accuracy = itemValue(crossbow, "accuracy");
        if (stationaryTicks >= 30) {
            accuracy = combineAccuracy(accuracy, itemValue(crossbow, "stationary_accuracy"));
            double stationaryDamage = itemValue(crossbow, "stationary_damage");
            if (stationaryDamage > 0.0D) tag.putDouble("arcon_crossbow_stationary_damage", stationaryDamage);
        } else {
            accuracy = combineAccuracy(accuracy, itemValue(crossbow, "movement_accuracy"));
        }
        reduceDeviation(arrow, shooter, accuracy);

        int pierce = (int) Math.round(itemValue(crossbow, "pierce_targets"));
        if (pierce > 0) arrow.setPierceLevel((byte) Math.max(arrow.getPierceLevel(), Math.min(10, pierce)));

        double heavy = itemValue(crossbow, "heavy_bolt");
        if (heavy > 0.0D) {
            arrow.setDeltaMovement(arrow.getDeltaMovement().scale(1.0D - Math.min(30.0D, heavy) / 200.0D));
            tag.putDouble("arcon_crossbow_knockback_multiplier", 1.0D + heavy / 100.0D);
        }
    }

    private static double combineAccuracy(double first, double second) {
        double a = Math.max(0.0D, Math.min(90.0D, first)) / 100.0D;
        double b = Math.max(0.0D, Math.min(90.0D, second)) / 100.0D;
        return (1.0D - (1.0D - a) * (1.0D - b)) * 100.0D;
    }

    private static void reduceDeviation(AbstractArrow arrow, Player shooter, double reductionPercent) {
        double reduction = Math.max(0.0D, Math.min(90.0D, reductionPercent)) / 100.0D;
        Vec3 velocity = arrow.getDeltaMovement();
        double speedSqr = velocity.lengthSqr();
        if (reduction <= 0.0D || speedSqr < 1.0E-8D) return;
        Vec3 aim = shooter.getLookAngle().normalize();
        Vec3 shot = velocity.normalize();
        double dot = Math.max(-1.0D, Math.min(1.0D, aim.dot(shot)));
        double angle = Math.acos(dot);
        if (angle < 1.0E-7D) return;
        Vec3 axis = aim.cross(shot);
        if (axis.lengthSqr() < 1.0E-12D) {
            if (dot > 0.0D) return;
            Vec3 fallback = Math.abs(aim.y) < 0.99D
                    ? new Vec3(0.0D, 1.0D, 0.0D) : new Vec3(1.0D, 0.0D, 0.0D);
            axis = aim.cross(fallback).normalize();
        } else axis = axis.normalize();
        double correctedAngle = angle * (1.0D - reduction);
        Vec3 corrected = aim.scale(Math.cos(correctedAngle))
                .add(axis.cross(aim).scale(Math.sin(correctedAngle))).normalize();
        arrow.setDeltaMovement(corrected.scale(Math.sqrt(speedSqr)));
    }

    public static void tickArrow(AbstractArrow arrow, boolean inGround) {
        if (arrow.level().isClientSide || !arrow.getPersistentData().getBoolean(PROJECTILE)) return;
        CompoundTag tag = arrow.getPersistentData();
        Vec3 now = arrow.position();
        Vec3 last = new Vec3(tag.getDouble("arcon_crossbow_last_x"),
                tag.getDouble("arcon_crossbow_last_y"), tag.getDouble("arcon_crossbow_last_z"));
        if (tag.contains("arcon_crossbow_last_x")) {
            tag.putDouble("arcon_crossbow_travel_distance",
                    tag.getDouble("arcon_crossbow_travel_distance") + now.distanceTo(last));
        }
        tag.putDouble("arcon_crossbow_last_x", now.x);
        tag.putDouble("arcon_crossbow_last_y", now.y);
        tag.putDouble("arcon_crossbow_last_z", now.z);
        if (inGround) return;

        double gravityReduction = arrowValue(arrow, "gravity_reduction") / 100.0D;
        double zeroGravity = arrowValue(arrow, "zero_gravity") / 100.0D;
        double combined = 1.0D - (1.0D - gravityReduction) * (1.0D - zeroGravity);
        if (combined >= 0.999D) arrow.setNoGravity(true);
        else {
            if (arrow.isNoGravity()) arrow.setNoGravity(false);
            if (combined > 0.0D) arrow.setDeltaMovement(arrow.getDeltaMovement().add(0.0D, 0.05D * combined * 0.99D, 0.0D));
        }

        double range = arrowValue(arrow, "range") / 100.0D;
        if (range > 0.0D && !arrow.isInWater()) {
            double drag = 0.99D + 0.01D * Math.min(50.0D, range * 100.0D) / 100.0D;
            arrow.setDeltaMovement(arrow.getDeltaMovement().scale(drag / 0.99D));
        }
    }

    public static float modifyArrowDamage(AbstractArrow arrow, LivingEntity target, float amount) {
        if (!arrow.getPersistentData().getBoolean(PROJECTILE)) return amount;
        double travelled = arrow.getPersistentData().getDouble("arcon_crossbow_travel_distance");
        double perTenBlocks = arrowValue(arrow, "distance_damage");
        if (perTenBlocks > 0.0D && travelled > 0.0D) {
            amount *= (float) (1.0D + travelled / 10.0D * perTenBlocks / 100.0D);
        }
        double stationary = arrow.getPersistentData().getDouble("arcon_crossbow_stationary_damage");
        if (stationary > 0.0D) amount *= (float) (1.0D + stationary / 100.0D);
        double lucky = arrowValue(arrow, "lucky_shot");
        if (lucky > 0.0D && target.getRandom().nextDouble() < lucky / 100.0D) amount *= 1.25F;

        if (arrowLevel(arrow, "pierce_targets") > 0) {
            int hits = arrow.getPersistentData().getInt("arcon_crossbow_piercing_hits");
            if (hits > 0) amount *= (float) Math.max(0.1D, 1.0D - 0.1D * hits);
            arrow.getPersistentData().putInt("arcon_crossbow_piercing_hits", hits + 1);
        }
        return amount;
    }

    public static float applyArmorPenetration(AbstractArrow arrow, LivingEntity target, float damage, double percent) {
        if (!arrow.getPersistentData().getBoolean(PROJECTILE) || percent <= 0.0D) return damage;
        double armor = target.getArmorValue();
        double toughness = target.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR_TOUGHNESS);
        double divisor = 2.0D + toughness / 4.0D;
        double input = Math.max(0.0D, damage);
        double oldArmor = Math.min(20.0D, Math.max(armor * 0.2D, armor - input / divisor));
        double remaining = armor * (1.0D - Math.min(100.0D, percent) / 100.0D);
        double newArmor = Math.min(20.0D, Math.max(remaining * 0.2D, remaining - input / divisor));
        double oldMultiplier = Math.max(0.01D, 1.0D - oldArmor / 25.0D);
        double newMultiplier = Math.max(0.0D, 1.0D - newArmor / 25.0D);
        return (float) (damage * newMultiplier / oldMultiplier);
    }

    public static boolean isBeyondStartDistance(AbstractArrow arrow, LivingEntity target, double distance) {
        CompoundTag tag = arrow.getPersistentData();
        Vec3 start = new Vec3(tag.getDouble("arcon_crossbow_start_x"),
                tag.getDouble("arcon_crossbow_start_y"), tag.getDouble("arcon_crossbow_start_z"));
        return start.distanceTo(target.position()) > distance;
    }

    public static void onProjectileImpact(ProjectileImpactEvent event) {
        if (!(event.getProjectile() instanceof AbstractArrow arrow) || arrow.level().isClientSide
                || !arrow.getPersistentData().getBoolean(PROJECTILE)
                || !(arrow.level() instanceof ServerLevel server)) return;
        CompoundTag tag = arrow.getPersistentData();
        Vec3 impact = event.getRayTraceResult().getLocation();
        Entity owner = arrow.getOwner();

        double radius = arrowValue(arrow, "explosion");
        if (radius > 0.0D && !tag.getBoolean("arcon_crossbow_explosion_done")) {
            tag.putBoolean("arcon_crossbow_explosion_done", true);
            int level = arrowLevel(arrow, "explosion");
            double damagePercent = 10.0D + Math.max(0, level - 1) * 5.0D;
            float baseDamage = (float) (arrow.getBaseDamage() * damagePercent / 100.0D);
            AABB area = new AABB(impact.x, impact.y, impact.z, impact.x, impact.y, impact.z).inflate(radius);
            DamageSource source = server.damageSources().explosion(arrow, owner);
            for (LivingEntity nearby : server.getEntitiesOfClass(LivingEntity.class, area)) {
                if (nearby == owner) continue;
                double distance = nearby.position().distanceTo(impact);
                if (distance > radius) continue;
                double falloff = Math.max(0.1D, 1.0D - distance / Math.max(0.1D, radius));
                nearby.hurt(source, (float) (baseDamage * falloff));
                Vec3 away = nearby.position().subtract(impact);
                if (away.lengthSqr() > 1.0E-6D) nearby.knockback(0.35D * falloff, -away.x, -away.z);
            }
            server.sendParticles(ParticleTypes.EXPLOSION, impact.x, impact.y, impact.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
        }

        double shockwaveRadius = arrowValue(arrow, "shockwave");
        if (shockwaveRadius > 0.0D && !tag.getBoolean("arcon_crossbow_shockwave_done")) {
            tag.putBoolean("arcon_crossbow_shockwave_done", true);
            double strength = arrowLevel(arrow, "shockwave") * 0.1D;
            AABB area = new AABB(impact.x, impact.y, impact.z, impact.x, impact.y, impact.z).inflate(shockwaveRadius);
            for (LivingEntity nearby : server.getEntitiesOfClass(LivingEntity.class, area)) {
                if (nearby == owner) continue;
                double distance = nearby.position().distanceTo(impact);
                if (distance > shockwaveRadius) continue;
                Vec3 away = nearby.position().subtract(impact);
                if (away.lengthSqr() > 1.0E-6D) {
                    double falloff = Math.max(0.1D, 1.0D - distance / shockwaveRadius);
                    nearby.knockback(strength * falloff, -away.x, -away.z);
                }
            }
        }

        double pullRadius = arrowValue(arrow, "gravity_pull");
        if (pullRadius > 0.0D && !tag.getBoolean("arcon_crossbow_gravity_pull_done")) {
            tag.putBoolean("arcon_crossbow_gravity_pull_done", true);
            Vec3 anchor = impact;
            if (event.getRayTraceResult() instanceof EntityHitResult hit) anchor = hit.getEntity().position();
            AABB area = new AABB(anchor.x, anchor.y, anchor.z, anchor.x, anchor.y, anchor.z).inflate(pullRadius);
            for (Mob mob : server.getEntitiesOfClass(Mob.class, area)) {
                if (mob == owner || mob.position().distanceToSqr(anchor) > pullRadius * pullRadius) continue;
                CompoundTag data = mob.getPersistentData();
                data.putLong("arcon_crossbow_gravity_until", server.getGameTime() + 100L);
                data.putDouble("arcon_crossbow_gravity_x", anchor.x);
                data.putDouble("arcon_crossbow_gravity_y", anchor.y);
                data.putDouble("arcon_crossbow_gravity_z", anchor.z);
                data.putDouble("arcon_crossbow_gravity_strength", 0.08D);
            }
        }
    }

    public static void onExperienceDrop(LivingExperienceDropEvent event) {
        DamageSource source = event.getEntity().getLastDamageSource();
        if (source == null || !(source.getDirectEntity() instanceof AbstractArrow arrow)
                || !arrow.getPersistentData().getBoolean(PROJECTILE)) return;
        double bonus = arrowValue(arrow, "experience");
        if (bonus > 0.0D) event.setDroppedExperience(
                (int) Math.ceil(event.getDroppedExperience() * (1.0D + bonus / 100.0D)));
    }

    public static void onKnockback(LivingKnockBackEvent event) {
        DamageSource source = event.getEntity().getLastDamageSource();
        if (source == null || !(source.getDirectEntity() instanceof AbstractArrow arrow)
                || !arrow.getPersistentData().getBoolean(PROJECTILE)) return;
        double multiplier = arrow.getPersistentData().getDouble("arcon_crossbow_knockback_multiplier");
        if (multiplier > 0.0D) event.setStrength((float) (event.getStrength() * multiplier));
    }

    public static void tickLiving(LivingEntity entity) {
        if (entity.level().isClientSide) return;
        long now = entity.level().getGameTime();
        CompoundTag data = entity.getPersistentData();

        long gravityUntil = data.getLong("arcon_crossbow_gravity_until");
        if (gravityUntil > now) {
            Vec3 anchor = new Vec3(data.getDouble("arcon_crossbow_gravity_x"),
                    data.getDouble("arcon_crossbow_gravity_y"), data.getDouble("arcon_crossbow_gravity_z"));
            Vec3 toward = anchor.subtract(entity.position());
            if (toward.lengthSqr() > 0.04D) {
                entity.setDeltaMovement(entity.getDeltaMovement().add(
                        toward.normalize().scale(data.getDouble("arcon_crossbow_gravity_strength"))));
            }
        } else if (gravityUntil != 0L) {
            data.remove("arcon_crossbow_gravity_until");
            data.remove("arcon_crossbow_gravity_x");
            data.remove("arcon_crossbow_gravity_y");
            data.remove("arcon_crossbow_gravity_z");
            data.remove("arcon_crossbow_gravity_strength");
        }

        if (!(entity instanceof Player player)) return;
        updateStationaryTicks(player);
        ItemStack crossbow = heldCrossbow(player);
        var movement = player.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED);
        if (movement != null) {
            movement.removeModifier(RELOAD_MOVE);
            if (player.isUsingItem() && player.getUseItem().getItem() instanceof CrossbowItem) {
                double bonus = itemValue(player.getUseItem(), "reload_slowdown") / 100.0D;
                if (bonus > 0.0D) movement.addTransientModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(
                        RELOAD_MOVE, "Arcon crossbow reload handling", 4.0D * bonus,
                        net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.MULTIPLY_TOTAL));
            }
        }
        if (crossbow.isEmpty()) return;
        CompoundTag crossbowTag = crossbow.getOrCreateTag();
        if (CrossbowItem.isCharged(crossbow)) {
            if (!crossbowTag.getBoolean(SHOT_DELAY_APPLIED)) {
                int delay = delayTicks(itemValue(crossbow, "shot_delay"));
                if (delay > 0) player.getCooldowns().addCooldown(crossbow.getItem(), delay);
                crossbowTag.putBoolean(SHOT_DELAY_APPLIED, true);
            }
        } else crossbowTag.remove(SHOT_DELAY_APPLIED);
    }

    private static void updateStationaryTicks(Player player) {
        CompoundTag data = player.getPersistentData();
        double x = player.getX(), y = player.getY(), z = player.getZ();
        if (!data.contains("arcon_crossbow_last_player_x")) {
            data.putDouble("arcon_crossbow_last_player_x", x);
            data.putDouble("arcon_crossbow_last_player_y", y);
            data.putDouble("arcon_crossbow_last_player_z", z);
            data.putInt("arcon_crossbow_stationary_ticks", 0);
            return;
        }
        double dx = x - data.getDouble("arcon_crossbow_last_player_x");
        double dy = y - data.getDouble("arcon_crossbow_last_player_y");
        double dz = z - data.getDouble("arcon_crossbow_last_player_z");
        int ticks = dx * dx + dy * dy + dz * dz < 0.0004D
                ? data.getInt("arcon_crossbow_stationary_ticks") + 1 : 0;
        data.putInt("arcon_crossbow_stationary_ticks", Math.min(200, ticks));
        data.putDouble("arcon_crossbow_last_player_x", x);
        data.putDouble("arcon_crossbow_last_player_y", y);
        data.putDouble("arcon_crossbow_last_player_z", z);
    }

    private static ItemStack heldCrossbow(Player player) {
        if (player.getMainHandItem().getItem() instanceof CrossbowItem) return player.getMainHandItem();
        if (player.getOffhandItem().getItem() instanceof CrossbowItem) return player.getOffhandItem();
        return ItemStack.EMPTY;
    }
}
