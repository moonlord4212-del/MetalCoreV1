package com.metalcore;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

public record WeaponAttachmentLayout(
        ResourceLocation weaponId,
        String coordinateSpace,
        Vec3 origin,
        List<AttachmentMountPoint> mountPoints,
        Map<AttachmentFamily, Integer> familyLimits
) {
    public WeaponAttachmentLayout {
        Objects.requireNonNull(weaponId, "weaponId");
        if (coordinateSpace == null || coordinateSpace.isBlank()) {
            throw new IllegalArgumentException("Weapon attachment coordinate space must not be blank");
        }
        Objects.requireNonNull(origin, "origin");
        requireFinite(origin, "origin");
        mountPoints = List.copyOf(mountPoints);
        familyLimits = Map.copyOf(familyLimits);

        Set<String> ids = new HashSet<>();
        for (AttachmentMountPoint point : mountPoints) {
            if (!ids.add(point.id())) {
                throw new IllegalArgumentException("Duplicate attachment mount point id: " + point.id());
            }
            for (AttachmentFamily family : point.acceptedFamilies()) {
                if (!familyLimits.containsKey(family)) {
                    throw new IllegalArgumentException("Missing family limit for " + family + " on " + point.id());
                }
            }
        }
        for (Map.Entry<AttachmentFamily, Integer> entry : familyLimits.entrySet()) {
            if (entry.getValue() == null || entry.getValue() < 1) {
                throw new IllegalArgumentException("Attachment family limit must be positive: " + entry.getKey());
            }
        }
    }

    public AttachmentMountPoint mountPoint(String id) {
        return mountPoints.stream()
                .filter(point -> point.id().equals(id))
                .findFirst()
                .orElse(null);
    }

    public boolean canInstall(
            String mountPointId,
            AttachmentFamily family,
            Map<String, AttachmentFamily> installedByMount
    ) {
        Objects.requireNonNull(family, "family");
        Objects.requireNonNull(installedByMount, "installedByMount");
        AttachmentMountPoint point = mountPoint(mountPointId);
        if (point == null || !point.accepts(family) || installedByMount.containsKey(mountPointId)) {
            return false;
        }
        long installedFamilyCount = installedByMount.values().stream()
                .filter(family::equals)
                .count();
        return installedFamilyCount < familyLimits.getOrDefault(family, 1);
    }

    private static void requireFinite(Vec3 vector, String field) {
        if (!Double.isFinite(vector.x) || !Double.isFinite(vector.y) || !Double.isFinite(vector.z)) {
            throw new IllegalArgumentException("Weapon attachment layout has non-finite " + field);
        }
    }
}
