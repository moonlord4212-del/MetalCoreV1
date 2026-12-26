package com.metalcore;

import java.util.Locale;

public enum AttachmentFamily {
    OPTIC,
    LASER,
    FLASHLIGHT,
    MAGAZINE,
    STOCK,
    BARREL,
    MUZZLE_DEVICE,
    FOREGRIP,
    BAYONET;

    public static AttachmentFamily fromId(String id) {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("Attachment family id must not be blank");
        }
        try {
            return valueOf(id.toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new IllegalArgumentException("Unknown attachment family: " + id, exception);
        }
    }
}
