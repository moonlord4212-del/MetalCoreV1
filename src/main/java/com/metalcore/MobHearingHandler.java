package com.metalcore;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.level.PlayLevelSoundEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Server-side hearing response for hostile mobs.
 * Sound stimuli are bounded by volume, radius and a per-mob cooldown.
 */
@Mod.EventBusSubscriber(modid = MetalCore.MOD_ID)
public final class MobHearingHandler {
    private static final double MAX_HEARING_RADIUS = 32.0D;
    private static final double VISUAL_BASE_RADIUS = 16.0D;
    private static final double HEARING_MULTIPLIER = 1.5D;
    private static final long MOB_STIMULUS_COOLDOWN_TICKS = 30L;
    private static final Map<UUID, Long> LAST_STIMULUS = new ConcurrentHashMap<>();

    private MobHearingHandler() {}

    @SubscribeEvent
    public static void onEntitySound(PlayLevelSoundEvent.AtEntity event) {
        if (!(event.getEntity() instanceof Player player)) return;
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        if (player.isSpectator() || player.isCreative() && player.isInvulnerable()) return;

        double volume = Math.max(0.0D, event.getOriginalVolume());
        if (volume < 0.05D) return;

        double radius = Math.min(MAX_HEARING_RADIUS,
                VISUAL_BASE_RADIUS * HEARING_MULTIPLIER * Math.min(1.0D, volume));
        if (radius < 1.0D) return;

        long now = level.getGameTime();
        AABB search = player.getBoundingBox().inflate(radius);
        for (Monster mob : level.getEntitiesOfClass(Monster.class, search,
                candidate -> candidate.isAlive() && candidate.getTarget() == null)) {
            if (mob.distanceToSqr(player) > radius * radius) continue;
            Long last = LAST_STIMULUS.get(mob.getUUID());
            if (last != null && now - last < MOB_STIMULUS_COOLDOWN_TICKS) continue;

            LAST_STIMULUS.put(mob.getUUID(), now);
            mob.setTarget(player);
        }

        if (LAST_STIMULUS.size() > 4096) {
            LAST_STIMULUS.entrySet().removeIf(entry -> now - entry.getValue() > 1200L);
        }
    }
}
