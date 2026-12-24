package com.metalcore;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/** Registers the complete Arcon 0.4.3 catalogue from the packaged JSON source. */
public final class ModEnchantments {
    public static final DeferredRegister<Enchantment> ENCHANTMENTS =
            DeferredRegister.create(ForgeRegistries.ENCHANTMENTS, MetalCore.MOD_ID);
    public static final List<RegistryObject<Enchantment>> ALL = new ArrayList<>();
    public static final Map<String, RegistryObject<Enchantment>> BY_ID = new LinkedHashMap<>();

    static {
        String resource = "/data/metalcore/catalog/enchantments.json";
        try (InputStream stream = ModEnchantments.class.getResourceAsStream(resource)) {
            if (stream == null) throw new IllegalStateException("Missing " + resource);
            JsonObject root = JsonParser.parseReader(new InputStreamReader(stream, StandardCharsets.UTF_8)).getAsJsonObject();
            JsonArray entries = root.getAsJsonArray("enchantments");
            for (JsonElement element : entries) {
                JsonObject item = element.getAsJsonObject();
                String id = item.get("id").getAsString();
                List<Double> values = new ArrayList<>();
                for (JsonElement value : item.getAsJsonArray("values")) values.add(value.getAsDouble());
                ArconEnchantment.Spec spec = new ArconEnchantment.Spec(
                        id,
                        item.get("ru").getAsString(),
                        item.get("en").getAsString(),
                        item.get("category").getAsString(),
                        item.get("effect").getAsString(),
                        List.copyOf(values),
                        item.get("max_level").getAsInt(),\n                        item.get("negative").getAsBoolean());
                RegistryObject<Enchantment> registered = ENCHANTMENTS.register(id, () -> new ArconEnchantment(spec));
                if (BY_ID.put(id, registered) != null) throw new IllegalStateException("Duplicate Arcon enchantment: " + id);
                ALL.add(registered);
            }
        } catch (Exception exception) {
            throw new ExceptionInInitializerError(exception);
        }
    }

    public static RegistryObject<Enchantment> get(String id) { return BY_ID.get(id); }

    private ModEnchantments() {}
}
