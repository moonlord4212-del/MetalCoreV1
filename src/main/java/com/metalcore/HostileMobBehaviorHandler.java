package com.metalcore;

import java.util.EnumSet;
import java.util.UUID;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.monster.AbstractSkeleton;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.sounds.SoundEvents;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.living.MobSpawnEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID)
public final class HostileMobBehaviorHandler {
    private static final String PURSUIT = "ArconRunnerPursuitTicks";
    private static final String VAULT_COOLDOWN = "ArconRunnerVaultCooldown";
    private static final UUID SLOW_ID = UUID.fromString("6e06a3f2-4c44-4f2c-9c2a-0f65f17d01b1");
    private static final UUID FAST_ID = UUID.fromString("d3470f5c-c8d8-4d57-bfcb-31c29c06a30c");
    private static final AttributeModifier SLOW = new AttributeModifier(SLOW_ID, "Arcon runner slow start", -0.20D, AttributeModifier.Operation.MULTIPLY_TOTAL);
    private static final AttributeModifier FAST = new AttributeModifier(FAST_ID, "Arcon runner pursuit burst", 0.15D, AttributeModifier.Operation.MULTIPLY_TOTAL);

    private HostileMobBehaviorHandler() {}

    @SubscribeEvent
    public static void onFinalizeSpawn(MobSpawnEvent.FinalizeSpawn event) {
        if (!(event.getEntity() instanceof Zombie zombie) || zombie instanceof ArconRunnerZombie) return;
        if (event.getSpawnType() != MobSpawnType.NATURAL || zombie.level().isClientSide()) return;
        if (zombie.getRandom().nextFloat() >= 0.20F) return;

        ArconRunnerZombie runner = ModEntities.RUNNER_ZOMBIE.get().create(zombie.level());
        if (runner == null) return;
        runner.moveTo(zombie.getX(), zombie.getY(), zombie.getZ(), zombie.getYRot(), zombie.getXRot());
        runner.finalizeSpawn(event.getLevel(), event.getDifficulty(), event.getSpawnType(),
                event.getSpawnData(), event.getSpawnTag());
        runner.setBaby(zombie.isBaby());
        if (zombie.hasCustomName()) runner.setCustomName(zombie.getCustomName());
        runner.setCustomNameVisible(zombie.isCustomNameVisible());
        if (zombie.isPersistenceRequired()) runner.setPersistenceRequired();
        runner.setNoAi(zombie.isNoAi());
        runner.setSilent(zombie.isSilent());
        runner.setInvulnerable(zombie.isInvulnerable());
        // finalizeSpawn above equips the replacement using the same spawn difficulty.
        if (zombie.level().addFreshEntity(runner)) {
            event.setSpawnCancelled(true);
        }
    }

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide()) return;
        Entity entity = event.getEntity();
        if (entity instanceof ArconRunnerZombie runner) {
            AttributeInstance speed = runner.getAttribute(Attributes.MOVEMENT_SPEED);
            if (speed != null && !speed.hasModifier(SLOW) && !speed.hasModifier(FAST)) {
                speed.addTransientModifier(SLOW);
            }
        }
        if (entity instanceof AbstractSkeleton skeleton) skeleton.goalSelector.addGoal(2, new KickGoal(skeleton));
    }

    @SubscribeEvent
    public static void onLivingHurt(LivingHurtEvent event) {
        Entity attacker = event.getSource().getEntity();
        if (event.getEntity() instanceof Monster
                && attacker instanceof Monster
                && attacker != event.getEntity()) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        LivingEntity living = event.getEntity();
        if (living.level().isClientSide() || !(living instanceof ArconRunnerZombie runner)) return;
        AttributeInstance speed = runner.getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) return;
        LivingEntity target = runner.getTarget();
        if (target instanceof Player && target.isAlive()) {
            int ticks = runner.getPersistentData().getInt(PURSUIT) + 1;
            runner.getPersistentData().putInt(PURSUIT, ticks);
            if (ticks >= 50) {
                if (speed.hasModifier(SLOW)) speed.removeModifier(SLOW);
                if (!speed.hasModifier(FAST)) speed.addTransientModifier(FAST);
                int vaultCooldown = runner.getPersistentData().getInt(VAULT_COOLDOWN);
                if (vaultCooldown > 0) {
                    runner.getPersistentData().putInt(VAULT_COOLDOWN, vaultCooldown - 1);
                } else if (runner.horizontalCollision && Math.abs(runner.getDeltaMovement().y) < 0.05D) {
                    runner.setDeltaMovement(runner.getDeltaMovement().x, 0.92D, runner.getDeltaMovement().z);
                    runner.getPersistentData().putInt(VAULT_COOLDOWN, 20);
                    runner.hasImpulse = true;
                }
            }
        } else {
            runner.getPersistentData().putInt(PURSUIT, 0);
            if (speed.hasModifier(FAST)) speed.removeModifier(FAST);
            if (!speed.hasModifier(SLOW)) speed.addTransientModifier(SLOW);
        }
    }

    private static final class KickGoal extends Goal {
        private final AbstractSkeleton mob;
        private int cooldown;

        private KickGoal(AbstractSkeleton mob) {
            this.mob = mob;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override public boolean canUse() {
            LivingEntity target = mob.getTarget();
            return target != null && target.isAlive() && mob.distanceToSqr(target) < 16.0D;
        }

        @Override public boolean canContinueToUse() {
            LivingEntity target = mob.getTarget();
            return target != null && target.isAlive() && mob.distanceToSqr(target) < 16.0D;
        }

        @Override public void start() { cooldown = 0; }

        @Override public void tick() {
            LivingEntity target = mob.getTarget();
            if (target == null) return;
            mob.getLookControl().setLookAt(target, 30.0F, 30.0F);
            mob.getNavigation().moveTo(target, 1.15D);
            if (cooldown > 0) cooldown--;
            if (mob.distanceToSqr(target) <= 2.25D && cooldown == 0) {
                mob.swing(InteractionHand.MAIN_HAND, true);
                mob.doHurtTarget(target);
                mob.playSound(SoundEvents.SKELETON_HURT, 0.65F, 0.65F);
                cooldown = 20;
            }
        }

        @Override public void stop() { mob.getNavigation().stop(); }
    }
}
