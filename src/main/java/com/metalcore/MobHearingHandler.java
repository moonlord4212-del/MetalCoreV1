package com.metalcore;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.PlayLevelSoundEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraft.sounds.SoundSource;

/** Server-side sound investigation. Mobs navigate to sound positions without acquiring a through-wall combat target. */
@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID)
public final class MobHearingHandler {
    private static final double MAX_HEARING_RADIUS = 32.0D;
    private static final double HEARING_MULTIPLIER = 1.5D;
    private static final long STIMULUS_LIFETIME_TICKS = 100L;
    private static final long MOB_STIMULUS_COOLDOWN_TICKS = 12L;
    private static final Map<UUID, Stimulus> STIMULI = new ConcurrentHashMap<>();
    private static final Map<UUID, Long> LAST_STIMULUS = new ConcurrentHashMap<>();

    private MobHearingHandler() {}

    @SubscribeEvent
    public static void onMobJoin(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide() || !(event.getEntity() instanceof Monster mob)) return;
        mob.goalSelector.addGoal(8, new InvestigateSoundGoal(mob));
    }

    @SubscribeEvent
    public static void onPlayerSound(PlayLevelSoundEvent.AtEntity event) {
        if (!(event.getEntity() instanceof Player player)) return;
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        if (player.isSpectator() || (player.isCreative() && player.isInvulnerable())) return;
        recordSound(level, player.position(), event.getOriginalVolume());
    }

    @SubscribeEvent
    public static void onBlockSound(PlayLevelSoundEvent.AtPosition event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        if (event.getSource() != SoundSource.BLOCKS) return;
        recordSound(level, event.getPosition(), event.getOriginalVolume());
    }

    private static void recordSound(ServerLevel level, Vec3 position, double volume) {
        if (volume < 0.05D) return;
        long now = level.getGameTime();
        BlockPos soundPos = BlockPos.containing(position);
        AABB search = new AABB(position, position).inflate(MAX_HEARING_RADIUS);
        for (Monster mob : level.getEntitiesOfClass(Monster.class, search,
                candidate -> candidate.isAlive() && candidate.getTarget() == null)) {
            double visualRange = mob.getAttributeValue(Attributes.FOLLOW_RANGE);
            double hearingRange = Math.min(MAX_HEARING_RADIUS, visualRange * HEARING_MULTIPLIER * Math.min(1.0D, volume));
            if (mob.distanceToSqr(position) > hearingRange * hearingRange) continue;
            Long last = LAST_STIMULUS.get(mob.getUUID());
            if (last != null && now - last < MOB_STIMULUS_COOLDOWN_TICKS) continue;
            LAST_STIMULUS.put(mob.getUUID(), now);
            STIMULI.put(mob.getUUID(), new Stimulus(soundPos, now + STIMULUS_LIFETIME_TICKS));
        }

        if (LAST_STIMULUS.size() > 4096) {
            LAST_STIMULUS.entrySet().removeIf(entry -> now - entry.getValue() > 1200L);
        }
        if (STIMULI.size() > 4096) {
            STIMULI.entrySet().removeIf(entry -> entry.getValue().expiresAt() < now);
        }
    }

    private record Stimulus(BlockPos position, long expiresAt) {}

    private static final class InvestigateSoundGoal extends Goal {
        private final Monster mob;
        private int repathCooldown;

        private InvestigateSoundGoal(Monster mob) {
            this.mob = mob;
            setFlags(java.util.EnumSet.of(Flag.MOVE));
        }

        @Override public boolean canUse() {
            Stimulus stimulus = STIMULI.get(mob.getUUID());
            return mob.isAlive() && mob.getTarget() == null
                    && stimulus != null && stimulus.expiresAt() >= mob.level().getGameTime();
        }

        @Override public boolean canContinueToUse() {
            Stimulus stimulus = STIMULI.get(mob.getUUID());
            return mob.isAlive() && mob.getTarget() == null
                    && stimulus != null && stimulus.expiresAt() >= mob.level().getGameTime()
                    && mob.distanceToSqr(Vec3.atCenterOf(stimulus.position())) > 2.25D;
        }

        @Override public void tick() {
            Stimulus stimulus = STIMULI.get(mob.getUUID());
            if (stimulus == null || mob.getTarget() != null) {
                mob.getNavigation().stop();
                return;
            }
            if (repathCooldown > 0) repathCooldown--;
            if (repathCooldown == 0 || mob.getNavigation().isDone()) {
                mob.getNavigation().moveTo(stimulus.position().getX() + 0.5D,
                        stimulus.position().getY(), stimulus.position().getZ() + 0.5D, 1.0D);
                repathCooldown = 10;
            }
            if (mob.distanceToSqr(Vec3.atCenterOf(stimulus.position())) <= 2.25D
                    || stimulus.expiresAt() < mob.level().getGameTime()) {
                STIMULI.remove(mob.getUUID());
                mob.getNavigation().stop();
            }
        }

        @Override public void stop() {
            Stimulus stimulus = STIMULI.get(mob.getUUID());
            if (stimulus == null || mob.getTarget() != null
                    || mob.distanceToSqr(Vec3.atCenterOf(stimulus.position())) <= 2.25D
                    || stimulus.expiresAt() < mob.level().getGameTime()) {
                STIMULI.remove(mob.getUUID());
            }
            mob.getNavigation().stop();
        }
    }
}
