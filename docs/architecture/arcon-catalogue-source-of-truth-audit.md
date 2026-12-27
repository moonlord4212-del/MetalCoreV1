# Arcon — catalogue-wide source-of-truth audit

Date: 2026-12-28  
Status: read-only architecture audit on the crystal-pilot branch. No runtime changes or content decisions are made here.

Inspected source baseline: crystal-pilot branch after the crystal catalogue extraction and documentation clarification. Key generator blob: `scripts/generate_catalog.py` SHA `6cf9987134cd82b3755ea841708f2b42c05bebe9`.

## 1. Purpose and boundary

The mineral and crystal pilots exposed an important difference: both are catalogues, but only one currently owns all of its per-entry properties. This audit maps where the data actually lives before choosing another migration.

The target is not one giant file and not one identical record shape for every content family. The target is one clear owner for each authored fact, with shared validation conventions and replaceable output generation.

This document is an inventory and recommendation only. It does not authorize changing balance, names, IDs, recipes, assets, runtime behavior, or save data.

## 2. Current source-of-truth map

| Family | Current authored source | What is explicit there | What is still derived or elsewhere | Main coupling/risk |
|---|---|---|---|---|
| Base metals (99) | `METAL_ROWS` inside `scripts/generate_catalog.py` | ID, RU name, EN name | Color, worldgen attempts/rarity, hardness/resistance derive from row index; tool tier from Python ID sets; RU genitive/adjective forms live in separate dictionaries; plate ingot cost is ranked from generated frequency; equipment stats live in Java | Reordering rows changes multiple properties. Tool-tier groups are duplicated in Python and Java. Changing a metal ID can change fallback equipment stats because Java uses `String.hashCode()`. |
| Natural mineral dusts (24) | `catalog/mineral_dusts.json` schema v1 | ID, RU name, EN name | Color, attempts, rarity, tool tier, hardness and resistance still derive from entry index; world is fixed to Overworld; biome/host/Y come from shared `WORLD`; vein size is shared 1–8 | Reordering entries can silently change visual/worldgen/mining properties. The first pilot deliberately moved only identity and names. |
| Crystals (24) | `catalog/crystals.json` schema v1 | ID, RU/EN names, world, color, attempts, rarity, tool tier, hardness, resistance | Biome tag, host tag and Y range derive from shared `WORLD`; vein size remains shared 1–8; resource layouts and registration suffixes remain generator rules | The best current example of explicit per-entry ownership. Tests cover invalid input, name-only edits, reordering by ID and a world reassignment. |
| Alloys (250 generated) | Algorithm inside `make_catalog()`; an old `ALLOY_ROWS` string is still declared | No active per-alloy authored record source in the current generator path | 100 tier-1 pairs are selected deterministically from the metal roster; 150 tier-2 combinations are selected from shared-metal tier-1 pairs; names, families, ratios and colors are assigned by algorithm/order | The declared `ALLOY_ROWS` is not referenced outside its declaration. Actual output is procedural, so hand-editing that old list would not change the catalogue. Algorithm and roster order are part of the effective content source. |
| Enchantments (295) | `catalog/enchantments.json` | Explicit IDs, names, category, effect key, level values, max level, polarity and descriptions | Effect algorithms and category-to-item checks are in Java; localization is generated from the same JSON; Java registers directly from the JSON. Root and per-entry metadata include overlapping max-level information; `scale` is present in JSON but is not part of the runtime `ArconEnchantment.Spec` passed by `ModEnchantments`. | This is already data-authored, but validation and behavior are split across Python tests, runtime parsing and Java event handlers. File metadata still says release 0.4.9; treat as historical metadata, not a schema version. |
| Metal equipment | Generated for every metal by generator; runtime stats in `MetalEquipment.java` | Metal ID is the input | Durability, speed, attack, armor, defense, toughness and enchantability are selected by Java special cases plus a hash-based fallback; harvest-tier ID sets are duplicated between Java and Python | Content balance is not editable in the metal source. A technical ID rename can alter fallback stats. This is a separate equipment-stat domain even though it is generated per metal. |

## 3. Shared rules and output pipeline

The existing generator is still the single output pipeline. It consumes catalogue data and creates:

- generated Java lists and ore records in `GeneratedCatalog.java`;
- item and block registrations through suffix conventions in `ModItems` and `ModBlocks`;
- localization keys and values;
- item/block models and generated textures;
- recipes, loot tables, mining tags and world-generation resources.

The generated `build/generated/**` tree is output, not an authoring location.

The shared `WORLD` map currently owns the mapping from a world key to biome tag, host block tag and Y bounds. That is a legitimate shared rule; it should not be copied into every entry as repeated constants unless a future requirement genuinely needs per-entry overrides.

## 4. Concrete findings

### A. The pilots are intentionally at different completeness levels

- Mineral dust extraction moved identity and names only. Its remaining properties still use list position.
- Crystal extraction moved every per-crystal authored property because the old implementation derived those values from list position.
- Therefore, the dust file is not yet a complete source of truth for dust behavior. It is only the canonical source for dust IDs and display names.

### B. Metals have several hidden sources

- The metal roster is a pipe-delimited string in the generator.
- Two separate Russian grammar dictionaries are keyed by the same metal IDs.
- Ore-generation values and colors depend on the metal's row index.
- Tool harvest tiers are represented by named ID sets in Python and duplicated in Java.
- Equipment statistics are not stored with the metal; Java contains named exceptions and a hash-based fallback.
- Plate cost is calculated after sorting metals by generated attempt/rarity ratio.

A future metal extraction must decide ownership for these fields before moving the roster. Simply copying `METAL_ROWS` into JSON would move the names but leave most meaningful properties scattered.

### C. Alloys are procedural, not a 250-row authored catalogue

The current active path generates tier-1 alloy pairs from the metal list, then creates tier-2 composites from selected pairs that share metals. Family, composition ratios, display names and colors depend on deterministic iteration/index rules.

The old `ALLOY_ROWS` declaration is currently unused. It should not be mistaken for the live source. Do not delete it in this audit: first determine whether it is historical reference data and preserve its provenance.

This is a larger design decision than a simple JSON extraction. We need to decide whether alloy identity/composition should be curated explicitly, generated from a declared recipe-generation policy, or support both authored exceptions and generated defaults.

### D. Enchantments are partly data-driven already

The JSON is used by both the Java registration path and the Python localization generator. The effect key selects behavior implemented in Java; it does not contain executable algorithms.

The runtime parser reads expected fields but does not apply the same strict, version-aware validation contract as the two new pilot loaders. Some metadata may be redundant or historical; do not remove or rewrite it until every consumer and intended meaning is verified.

### E. Equipment stats need their own ownership boundary

The 99 metal equipment sets are generated as content, but their gameplay statistics live in `MetalEquipment.java`. Some metals use named stat groups; the fallback derives variation from the technical string hash. That makes a technical ID participate in balance, which conflicts with the stable-identity principle.

A future equipment catalogue should own explicit stats or reference a named, versioned progression profile. The profile approach may reduce repetition while keeping each metal's chosen profile explicit and reviewable.

## 5. What should not be done

1. Do not move all families in one giant migration.
2. Do not create a second generator or hand-edit generated files.
3. Do not assume every catalogue needs identical fields.
4. Do not replace every Forge Item/Block registration with a generic object as part of this data audit.
5. Do not remove the unused alloy seed string or stale enchantment metadata without a separate provenance/consumer check.
6. Do not change any current gameplay values merely to make the data look cleaner.
7. Do not claim large-catalogue performance until it is measured on Forge 1.20.1.

## 6. Recommended sequence

1. **Complete the mineral dust records.** Add the existing color, attempts, rarity, tool tier, hardness and resistance as explicit per-entry values, preserving all current outputs. Add a reorder-by-ID test like the crystal pilot. Keep the shared Overworld mapping and 1–8 vein-size policy as shared rules.
2. **Compare the two pilot loaders.** Extract a small shared validation helper only if it reduces duplication without weakening family-specific validation. Keep each family schema explicit.
3. **Design the metal data boundary.** First inventory and assign ownership for ore properties, Russian name forms, plate cost, equipment progression profile and current Forge IDs. Do not migrate until output equivalence can be tested.
4. **Decide the alloy authoring model.** Treat the current pair-selection algorithm as a content-generation policy, not as a hidden authored list. Decide how hand-authored exceptions and stable alloy IDs should coexist before changing it.
5. **Harden enchantment validation separately.** Preserve the current JSON and effect behavior; add strict schema/reference checks after documenting every field consumer.
6. **Create a dedicated equipment-stat catalogue/profile model.** Remove hash-based identity coupling only in a separately tested balance-preserving migration.
7. **Only then split the large generator** into loaders, domain validation, domain models and output writers, with byte-for-byte output snapshots.

## 7. Recommended next bounded implementation block

The lowest-risk next step is a second, completion pass on the existing mineral-dust pilot: make the remaining authored mineral properties explicit and prove that reordering the file cannot change a mineral's properties. This directly closes the inconsistency between the first and second pilots without touching metals, alloys, enchantments, equipment, Java registrations or gameplay values.

Acceptance criteria for that block:

- all 24 current mineral IDs, names and property values are preserved exactly;
- changing only a mineral display name changes only localization output;
- reordering records does not change properties attached to each stable ID;
- changing one authored field affects only its documented output surface;
- generated Java, registry IDs, recipes, loot, textures and worldgen remain unchanged at baseline unless the specific field is intentionally changed;
- Python tests, resource generation, Forge build, JAR validation and dedicated-server startup pass;
- Minecraft client/world QA remains a separate, explicit status.

No runtime changes are made by this audit. The proposed next block is a recommendation based on current source coupling, not a gameplay/balance change.
