package com.metalcore;

import java.util.Objects;
import java.util.Set;
import net.minecraft.world.phys.Vec3;

public record AttachmentMountPoint(
        String id,
        AttachmentMountType type,
        Set<AttachmentFamily> acceptedFamilies,
        Vec3 position,
        Vec3 rotation
) {
    public AttachmentMountPoint {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("Attachment mount point id must not be blank");
        }
        Objects.requireNonNull(type, "type");
        Objects.requireNonNull(position, "position");
        Objects.requireNonNull(rotation, "rotation");
        acceptedFamilies = Set.copyOf(acceptedFamilies);
        if (acceptedFamilies.isEmpty()) {
            throw new IllegalArgumentException("Mount point must accept at least one attachment family: " + id);
        }
        requireFinite(position, "position", id);
        requireFinite(rotation, "rotation", id);
    }

    private static void requireFinite(Vec3 vector, String field, String id) {
        if (!Double.isFinite(vector.x) || !Double.isFinite(vector.y) || !Double.isFinite(vector.z)) {
            throw new IllegalArgumentException("Mount point " + id + " has non-finite " + field);
        }
    }

    public boolean accepts(AttachmentFamily family) {
        return acceptedFamilies.contains(family);
    }
}
