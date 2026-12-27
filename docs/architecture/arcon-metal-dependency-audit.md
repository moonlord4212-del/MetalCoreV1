# Arcon — remaining metal dependency audit

Date: 2026-12-28  
Status: read-only source audit on the PR #78 compatibility baseline. No runtime, catalogue, registry, recipe, texture, world-generation, or balance changes are made here.

Inspected baseline: `refactor/arcon-machine-save-compatibility`, commit `87c78bd1a5b70eec41751e4e3c42363ea8e1b700` (PR #78 head). This document records current source relationships and risks; it does not authorize a catalogue migration or gameplay changes.

## 1. Executive summary

The equipment-stat hash dependency was removed by PR #77, and the duplicate Java/Python metal harvest-tier ID sets were replaced by one explicit equipment-profile source. That part of the metal identity problem is materially improved.

The remaining metal catalogue is not yet independent of row order. `METAL_ROWS` still contains only each metal's technical ID, Russian name, English name, and a legacy world column. Important gameplay and content values are calculated from the row index. The same row order also feeds procedural alloy identity and composition.

There are also two cross-boundary issues:
- Russian display names are used as lookup keys when external alloy textures are mapped to generated alloy IDs. A cosmetic translation edit can therefore break texture generation.
- Equipment repair ingredients are looked up as Arcon items for all metals, but Arcon deliberately does not register duplicate iron, copper, or gold ingots. The source therefore has no valid lookup for those three repair materials.

No fixes are included in this audit. Each issue is separated below so it can be handled in its own verified block.

## 2. Current metal data ownership

### 2.1 Base roster

The canonical 99-metal roster is still the pipe-delimited `METAL_ROWS` string in `scripts/generate_catalog.py`. Each row has four columns: technical ID, Russian display name, English display name, and a legacy world value.

In `make_catalog()`, the fourth column is read into `_old_world` and ignored. Every metal is assigned the Overworld biome tag, host tag and Y range directly from `WORLD["overworld"]`. The current Overworld-only behavior is therefore real, but the row's world column is not an active source of truth.

Source: `scripts/generate_catalog.py`, `METAL_ROWS` near lines 31–130 and `make_catalog()` near lines 1190–1205.

### 2.2 Values still derived from row position

For each metal at index `i`, the generator currently assigns:

| Property | Current expression | What a row reorder can change |
|---|---|---|
| Color | `colour(i, 0.42, 0.86)` | Item/ore/block procedural colors and generated catalogue data |
| Ore attempts | `8 + i % 5` | How often the metal ore is placed |
| Ore rarity | `2 + i % 9` | The rarity filter used by world generation |
| Ore hardness | `2.2 + (i % 7) * 0.35` | Mining time |
| Ore resistance | `3.0 + (i % 7) * 0.5` | Explosion resistance |

These are not merely display defaults. Four of the five values affect gameplay or world generation; color also changes generated visual resources. The current generator has no metal-level authored field that keeps these values attached to a stable metal ID.

Source: `scripts/generate_catalog.py`, `make_catalog()` near lines 1194–1205; `colour()` near lines 578–581; worldgen writer near lines 615–629.

### 2.3 Plate cost is a second-order dependency

Plate cost is assigned after the ore values are calculated. Metals are sorted by descending `attempts / rarity`, with the technical ID as a deterministic tie-breaker. The first 33 receive a 9-ingot press recipe, the next 33 receive 6 ingots, and the remaining 33 receive 3 ingots.

This is an intentional progression rule, not random behavior. However, because attempts and rarity currently depend on row index, changing roster order can change a metal's plate cost even if its own row and ID remain unchanged.

The accepted 9/6/3 rule is documented in the repository's historical 0.5.7 product notes and current contributor guidance. The audit does not propose changing it.

Source: `scripts/generate_catalog.py`, `make_catalog()` near lines 1204–1212; `tests/test_catalogue.py`, plate-cost test near lines 99–117; `AGENTS.md`, historical 0.5.7 press notes.

## 3. Alloy generation is coupled to metal roster order

The active alloy source is procedural code in `make_catalog()`; the old `ALLOY_ROWS` string is declared but not consumed by the active generation path.

Current behavior:

1. Only the first 90 metals in the roster are candidates for first-tier alloys.
2. A deterministic modular-index algorithm selects 100 distinct metal pairs.
3. The selected numeric pairs are sorted and then translated back into metals using the current roster positions.
4. Alloy family, composition ratio, display name and color are assigned from the resulting pair index.
5. The 150 second-tier alloys are selected from overlapping pairs among the first-tier alloy list. Their IDs are composed from the first-tier alloy IDs; their family and composition ratios also depend on iteration order.

Consequences:
- Reordering `METAL_ROWS` can change which metals are combined.
- It can change tier-one alloy IDs, compositions, names and colors.
- It can cascade into tier-two alloy IDs, compositions and recipes.
- A metal's position also determines whether it is eligible for the first 90-metal alloy pool.

This is the highest-risk remaining order dependency because alloy IDs are used for registered items, recipe resource paths, models, textures and localization. It is not safe to extract the metal roster into JSON while leaving this behavior undocumented or untested.

The existing test suite explicitly expects first-tier alloys to use the first 90 roster entries. It does not establish that alloy identities and compositions survive a metal-roster reorder.

Source: `scripts/generate_catalog.py`, alloy generation near lines 1235–1275 and following tier-two selection; `tests/test_catalogue.py`, first-tier roster assertion near lines 80–95.

## 4. Localization is not fully cosmetic yet

### 4.1 Russian grammar is stored outside the metal record

The genitive form and adjective form are held in two separate dictionaries keyed by technical metal ID:
- `METAL_GENITIVE_RU`
- `METAL_ADJECTIVE_RU`

The adjective helper then derives Russian gender/number endings for equipment names. Tests verify that both dictionaries contain exactly the current metal roster and check representative generated names.

This is better than deriving Russian grammar from English or from a technical ID, but it means adding a metal requires synchronized edits in at least three places: `METAL_ROWS`, the genitive dictionary, and the adjective dictionary. The equipment profile catalogue also requires a matching assignment.

Source: `scripts/generate_catalog.py`, dictionaries near lines 172–375 and `adjective_form_ru()`; `tests/test_catalogue.py`, localization checks near lines 29–55; `scripts/generate_catalog.py`, `load_metal_equipment_catalogue()` near lines 436–505.

### 4.2 External alloy texture mapping depends on Russian names

`scripts/texture_overlays.py` builds `metal_name_to_id` from each metal's Russian display name. It parses the supplied alloy texture archive's `spisok.txt` labels and resolves their component names through that dictionary before matching a composition to a generated alloy ID.

Therefore a Russian display-name correction can cause the texture overlay stage to reject a previously valid alloy label, even though no registry ID or alloy composition changed. This conflicts with the intended rule that localization text is replaceable presentation data.

The future fix should make the source mapping use stable IDs or a dedicated, versioned alias manifest. It must not silently guess from localized labels.

Source: `scripts/texture_overlays.py`, `_build_alloy_mapping()` near lines 57–112; `tests/test_texture_overlays.py`.

## 5. Equipment profile extraction: what is already fixed and what remains coupled

PR #77 moved all equipment progression values into `src/main/resources/data/metalcore/catalog/metal_equipment.json`. The file contains explicit profiles and a per-metal ID-to-profile assignment. The loader validates complete coverage of the current metal roster, and the tests compare all 99 profiles with a test-only transcription of the old Java behavior.

The Java `MetalEquipment` class is now an adapter over generated profile data. It no longer derives stats from `String.hashCode()`, and the duplicated `STONE_TOOL_METALS` / `DIAMOND_TOOL_METALS` sets are gone.

This is a successful extraction boundary and should be preserved.

One deliberate coupling remains: metal ore `tool_tier` is derived from the equipment profile's `harvest_level` through the shared mapping 1 → stone, 2 → iron, 3 → diamond. `tests/test_equipment.py` explicitly asserts that the ore requirement matches the corresponding pickaxe harvest level. Treat this as the current shared progression rule, not an accidental duplicate. If ore mining requirements ever need to diverge from tool progression, that must become a separately approved data field and balance change.

Source: `metal_equipment.json`; `scripts/generate_catalog.py`, `make_catalog()` near lines 1191–1205; `src/main/java/com/metalcore/MetalEquipment.java`; `tests/test_metal_equipment_catalogue.py`; `tests/test_equipment.py`.

## 6. Repair-material registry mismatch for vanilla base metals

The current registration path deliberately avoids duplicate Arcon raw chunks, ingots and nuggets for iron, copper and gold. `ModItems` still registers their Arcon plates and equipment, but skips the three duplicate ingot IDs.

Both `MetalEquipment.armor()` and `MetalEquipment.tool()` implement `getRepairIngredient()` by calling:

```java
ModItems.get(metal + "_ingot").get()
```

For iron, copper and gold, those IDs are not inserted into `ModItems.BY_ID`. The lookup therefore has no matching Arcon item and the current method can throw `IllegalArgumentException` when Minecraft asks the armor material or tool tier for its repair ingredient.

This is a source-level defect candidate, not an in-game reproduction. The safe correction is likely a small explicit repair-material mapping: vanilla `Items.IRON_INGOT`, `Items.COPPER_INGOT`, and `Items.GOLD_INGOT` for the three vanilla base metals; Arcon ingots for the remaining metals. Before changing it, add a focused test that exercises the actual repair-ingredient resolution path, then run Forge build/server checks and verify repair in a Minecraft client.

Source: `src/main/java/com/metalcore/ModItems.java`, metal registration loop; `src/main/java/com/metalcore/MetalEquipment.java`, both `getRepairIngredient()` implementations; `scripts/generate_catalog.py`, `VANILLA_BASE_METALS` and generated recipe handling.

## 7. Stable-ID conventions that are expected, not defects

Several systems intentionally derive resource paths from the stable metal ID plus a fixed semantic suffix:
- `ModItems`: `<metal>_plate`, equipment forms, dust and other registered item forms.
- `ModBlocks`: `<metal>_ore` and `<metal>_block`.
- Generated recipes, localization keys, models, texture paths and loot/worldgen resources.
- Texture archive validators: archive filenames are checked against the exact metal-ID roster.

These conventions are acceptable only while the metal ID is treated as permanent. They are not a reason to make the ID depend on a display name, list position, color or texture filename. If a registry ID ever changes, the full reference inventory and old-world migration policy from the catalogue identity document apply.

## 8. Current test coverage and missing guarantees

Existing checks cover:
- exact 99-metal roster membership;
- Russian genitive/adjective dictionary coverage and representative names;
- all metals having dust and current Overworld placement;
- current 9/6/3 plate-cost ranking and generated press recipe counts;
- the first-tier alloy roster using the first 90 metals;
- all 99 explicit equipment-profile assignments and legacy stat preservation;
- equipment profile assignment reordering;
- a metal-ID rename with an updated explicit equipment assignment preserving that metal's equipment profile;
- generated texture archive roster integrity.

Missing guarantees:
1. Reordering metal source records must leave every per-metal authored property attached to the same stable ID.
2. Reordering metal source records must not change alloy IDs, compositions, recipes or texture mappings.
3. Changing only a Russian or English display name must not change registry IDs, alloy composition, recipes or texture resource destinations.
4. A metal-ID rename must fail clearly unless every dependent registry, asset, recipe, alloy and migration reference is intentionally updated.
5. Repair ingredients must resolve correctly for all 99 metals, including the three vanilla-base metals.

The audit did not run CI because it changes documentation only; the PR workflow will provide the normal documentation-branch verification.

## 9. Recommended next work, in safe order

1. **Fix and test repair-material resolution** as a small isolated correctness change. It is independent of the catalogue migration and has a concrete source-level failure path.
2. **Design the complete metal record** before moving `METAL_ROWS`: stable ID, RU/EN names, Russian genitive/adjective forms, color, current world assignment, attempts, rarity, hardness, resistance, plate cost and an explicit equipment-profile reference. Keep the current ore/tool-tier relationship documented rather than duplicating it.
3. **Decouple alloy identity from metal row position.** Choose and document whether alloys become explicit authored records or remain generated from a stable, ID-sorted policy with explicit exceptions. Preserve the current 250 outputs until a separately approved content decision changes them.
4. **Replace Russian-name texture matching** with stable-ID mapping or an explicit alias manifest. Prove that a localization-only edit leaves the texture overlay output unchanged.
5. Only after these guarantees exist, extract the metal roster into a versioned catalogue file and compare generated Java/resources against the current baseline.

Do not combine all five items into one PR. Each should have its own tests and verification report. No gameplay balance, names, registry IDs, alloy compositions, recipes, textures or world-generation values are changed by this audit.
