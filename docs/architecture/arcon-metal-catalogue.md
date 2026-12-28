# Arcon metal catalogue

## Source of truth

`src/main/resources/data/metalcore/catalog/metals.json` is the authored source of truth for base-metal identity and properties. A metal is one record keyed by its stable `id`. The record owns:

- Russian and English display names, Russian genitive and adjective forms.
- Explicit colour and catalogue order.
- Whether Arcon adds dust and whether the material is a vanilla base material.
- Whether it has an Arcon ore-generation chain and its world-generation parameters.
- Ore hardness/resistance, plate ingot cost and equipment-profile reference.

The loader rejects unknown/missing fields, duplicate IDs/orders, invalid names, colours, flags, numeric values, worlds and equipment references. Physical JSON order is not authoritative: records are returned in `catalogue_order` order.

## Vanilla base materials

Iron, copper and gold remain material records because Arcon adds its own dust, pressed plates, equipment and alloy inputs for them. They are not removed from the catalogue.

For these records:

- `vanilla_base: true` tells item/block registration to use Minecraft's existing base-material forms rather than register duplicates.
- `ore_enabled: false` prevents Arcon ore blocks, ore worldgen and their ore textures.
- Arcon still generates its own dust and pressed plate, and its equipment uses the corresponding vanilla ingot as the repair/crafting material.

The generated `GeneratedCatalog.VANILLA_BASE_METALS` list is derived from these flags. Do not maintain a second handwritten list in Python or Java.

## Equipment profiles

`metal_equipment.json` contains reusable named stat profiles only. Each metal selects one with `equipment_profile`. Profile definitions must be referenced; unknown or unused profiles fail validation. This keeps the material roster and equipment-stat templates separate without duplicating a per-metal assignment table.

## Adding a new metal

For a normal Arcon metal, add one complete record to `metals.json`:

1. Choose a new stable lowercase ID.
2. Add RU/EN names, genitive and all three adjective forms.
3. Set a unique `catalogue_order` after the current final record. Keep existing orders stable.
4. Set an explicit colour, dust flag, world, attempts, rarity, hardness, resistance and plate cost.
5. Set `vanilla_base: false` and `ore_enabled: true`.
6. Select an existing equipment profile. Add a new reusable profile only if the metal genuinely needs different stats.

The generator derives registry entries, localization, recipes, worldgen, models and procedural textures from the record. Existing texture archives are optional overlays: when an archive has no complete artwork set for the new ID, the procedural textures remain in place. A new metal does not require editing Python/Java roster lists or modifying the old texture archives.

## Alloy boundary

The current 250 alloy definitions are intentionally preserved. Their generator still selects the first 90 metals in catalogue order as alloy inputs. Appending a new metal therefore does not silently rewrite existing alloy IDs, compositions or recipes, but it also does not automatically add that metal to alloy combinations. Expanding alloy participation is a separate content decision and must be handled without changing the existing 250 definitions unintentionally.

## Alloy texture source mapping

`alloy_texture_sources.json` is the canonical mapping from the 250 filenames in the pinned alloy texture archive to stable alloy registry IDs. Normal texture generation validates this mapping against the current alloy ID roster and the archive SHA-256; it does not parse localized labels from `spisok.txt`.

The archive's `spisok.txt` remains intact as source provenance, but changing Russian or English display names no longer changes texture destinations. If alloy registry IDs or the source archive intentionally change, update the mapping explicitly and verify all 250 destinations and source PNG bytes.

## Verification boundary

The automated pipeline covers catalogue validation, full resource generation, Forge compilation, packaged-JAR validation and dedicated-server startup. The end-to-end synthetic-metal test adds a temporary metal record and runs the full generation/overlay path. CI and dedicated-server startup do not replace Minecraft client/world QA.
