package com.metalcore;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.Map;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

public final class WeaponAttachmentLayouts {
    private static final Map<String, WeaponAttachmentLayout> LAYOUTS = loadLayouts();

    private WeaponAttachmentLayouts() {
    }

    public static WeaponAttachmentLayout get(String weaponPath) {
        WeaponAttachmentLayout layout = LAYOUTS.get(weaponPath);
        if (layout == null) {
            throw new IllegalArgumentException("Unknown weapon attachment layout: " + weaponPath);
        }
        return layout;
    }

    public static Map<String, WeaponAttachmentLayout> all() {
        return LAYOUTS;
    }

    private static Map<String, WeaponAttachmentLayout> loadLayouts() {
        Map<String, WeaponAttachmentLayout> layouts = new LinkedHashMap<>();
        layouts.put("ak47", load("ak47"));
        return Map.copyOf(layouts);
    }

    private static WeaponAttachmentLayout load(String weaponPath) {
        String resourcePath = "/data/metalcore/weapon_attachments/" + weaponPath + ".json";
        try (InputStream stream = WeaponAttachmentLayouts.class.getResourceAsStream(resourcePath)) {
            if (stream == null) {
                throw new IllegalStateException("Missing weapon attachment layout resource: " + resourcePath);
            }
            JsonObject root = JsonParser.parseReader(
                    new InputStreamReader(stream, StandardCharsets.UTF_8)
            ).getAsJsonObject();

            ResourceLocation weaponId = new ResourceLocation(root.get("weapon").getAsString());
            String coordinateSpace = root.get("coordinate_space").getAsString();
            Vec3 origin = vector(root.getAsJsonArray("origin"), "origin");

            var points = new java.util.ArrayList<AttachmentMountPoint>();
            for (JsonElement element : root.getAsJsonArray("mount_points")) {
                JsonObject point = element.getAsJsonObject();
                SetBuilder accepted = new SetBuilder();
                for (JsonElement family : point.getAsJsonArray("accepts")) {
                    accepted.add(AttachmentFamily.fromId(family.getAsString()));
                }
                points.add(new AttachmentMountPoint(
                        point.get("id").getAsString(),
                        AttachmentMountType.fromId(point.get("type").getAsString()),
                        accepted.build(),
                        vector(point.getAsJsonArray("position"), "position"),
                        vector(point.getAsJsonArray("rotation"), "rotation")
                ));
            }

            Map<AttachmentFamily, Integer> limits = new LinkedHashMap<>();
            JsonObject familyLimits = root.getAsJsonObject("family_limits");
            for (Map.Entry<String, JsonElement> entry : familyLimits.entrySet()) {
                limits.put(AttachmentFamily.fromId(entry.getKey()), entry.getValue().getAsInt());
            }
            return new WeaponAttachmentLayout(weaponId, coordinateSpace, origin, points, limits);
        } catch (IOException exception) {
            throw new IllegalStateException("Unable to read weapon attachment layout: " + resourcePath, exception);
        } catch (RuntimeException exception) {
            throw new IllegalStateException("Invalid weapon attachment layout: " + resourcePath, exception);
        }
    }

    private static Vec3 vector(JsonArray values, String field) {
        if (values == null || values.size() != 3) {
            throw new IllegalArgumentException("Attachment layout " + field + " must contain exactly three numbers");
        }
        return new Vec3(values.get(0).getAsDouble(), values.get(1).getAsDouble(), values.get(2).getAsDouble());
    }

    private static final class SetBuilder {
        private final LinkedHashSet<AttachmentFamily> values = new LinkedHashSet<>();

        void add(AttachmentFamily family) {
            if (!values.add(family)) {
                throw new IllegalArgumentException("Duplicate attachment family in mount point: " + family);
            }
        }

        java.util.Set<AttachmentFamily> build() {
            return java.util.Set.copyOf(values);
        }
    }
}
