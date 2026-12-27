package com.metalcore;

import java.util.Locale;

public enum AttachmentMountType {
    OPTIC_RAIL,
    SIDE_RAIL,
    MAGAZINE_WELL,
    STOCK_SOCKET,
    BARREL_SOCKET,
    MUZZLE,
    UNDERBARREL_RAIL;

    public static AttachmentMountType fromId(String id) {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("Attachment mount type id must not be blank");
        }
        try {
            return valueOf(id.toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new IllegalArgumentException("Unknown attachment mount type: " + id, exception);
        }
    }
}
