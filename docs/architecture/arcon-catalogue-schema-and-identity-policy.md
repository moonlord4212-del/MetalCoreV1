# Arcon — catalogue schema and identity policy

Status: design proposal for review. This document does not change runtime code, registry IDs, generated resources, recipes, assets, or save formats.

Inspected: 2026-12-27, starting from PR #69 head `cd48a72ac6a4a52b94c262e03d3a32aec1702486`.

## 1. Purpose

Move catalogue data out of the large generator gradually, without making names, textures, models, recipes, or mechanics depend on one another.

The catalogue is the factory's product card. Its stable identity is the inventory number; the display name is the label; the picture is the product photo; the recipe is the assembly instruction. Replacing a label or photo must not create a new product or invalidate saved worlds.

This is a proposed contract, not an instruction to rewrite every family at once.

## 2. Identity types must remain distinct

| Identity | Example | What it identifies | May it change? |
|---|---|---|---|
| Logical catalogue ID | `metals:tin` | One domain definition inside a family | No, once published |
| Forge registry ID | `metalcore:tin_plate` | A registered item/block/entity/enchantment | Treat as permanent after release |
| Recipe ID | `metalcore:tin_plate` (current press recipe resource path) | One recipe/unlockable recipe definition | Keep stable when practical; change only with reference review |
| Asset resource location | `metalcore:item/tin_plate` | A texture/model/sound resource | May change if the definition's asset reference is updated |
| Localization key/value | `item.metalcore.tin_plate` / localized text | Player-facing label or description | Text may change freely; keep key stable unless its consumers are migrated |
| Save-data field/schema | machine NBT key plus its data version | Persisted runtime state | Change only with explicit versioned migration |

A string that happens to look similar in two rows is not proof that the identities are interchangeable.

## 3. Stable ID rules

1. Every authored entry has an explicit, lowercase, ASCII logical ID scoped by its catalogue family. Proposed form: `family:id`, for example `metals:tin`, `alloys:tin_zinc`, `enchantments:vitality`.
2. IDs use `a-z`, `0-9`, and underscore for the path portion. No spaces, localized text, color, tier, model filename, or display name is allowed in an ID.
3. An ID is assigned once and is never automatically regenerated from a name. Correcting a Russian/English name, spelling, description, capitalization, or visual design does not change it.
4. Existing released Forge registry IDs are frozen. For current item forms, preserve the existing paths such as `tin_plate`, `tin_dust`, `tin_ingot`; for blocks preserve existing paths such as `tin_ore` and `tin_block`. This proposal does not authorize renaming any current ID.
5. Where a logical definition produces several registered forms, each form has a stable semantic role (for example `plate`, `dust`, `ore_block`) and a separately recorded Forge registry ID. The initial pilot may use explicit current IDs; do not assume every future family must use the same suffix convention.
6. IDs are unique within their identity scope. Validation must check logical IDs per family, Forge IDs per Forge registry type, recipe IDs per recipe registry, and asset references per resource namespace. An item and its corresponding BlockItem may intentionally share a path because they belong to different Forge registries.
7. Removed IDs become retired/tombstoned records and are never silently reused for a different meaning.

## 4. Proposed authored data shape

The following is illustrative. It is not yet a committed schema file or runtime format.

```json
{
  "schema_version": 1,
  "catalogue": "metals",
  "entries": [
    {
      "id": "tin",
      "display_name": {
        "ru": "Олово",
        "en": "Tin"
      },
      "description": {
        "ru": "Описание материала.",
        "en": "Material description."
      },
      "properties": {
        "color": "#AABBCD",
        "dust": true,
        "world": "overworld",
        "plate_ingot_cost": 6
      },
      "registrations": {
        "items": {
          "plate": "metalcore:tin_plate",
          "dust": "metalcore:tin_dust",
          "ingot": "metalcore:tin_ingot",
          "nugget": "metalcore:tin_nugget"
        },
        "blocks": {
          "ore": "metalcore:tin_ore",
          "storage": "metalcore:tin_block"
        }
      },
      "assets": {
        "items": {
          "plate": {
            "model": "metalcore:item/tin_plate",
            "texture": "metalcore:item/tin_plate"
          }
        }
      },
      "recipes": {
        "plate": "metalcore:tin_plate",
        "dust": "metalcore:tin_dust"
      }
    }
  ]
}
```

Design constraints:

- `id` is the permanent logical key; all other fields are replaceable data.
- `registrations` are explicit identity declarations, not generated from localized names or asset paths. A family may use a small documented template only where every generated registry ID is deterministic and already frozen by the current implementation.
- `assets` are references, not identity. An asset can be replaced or moved by changing its reference while preserving the logical and Forge IDs.
- `recipes` point to separately identified recipes. Ingredients, outputs, counts, processing time and machine requirements are recipe data, not inferred from a texture or translated name.
- `properties` contains domain data only. It must not contain renderer objects, screen coordinates, Java class names, or other platform implementation details.
- Keep genuinely new algorithms in code behind focused contracts. A data field may select an existing supported behavior; it must not pretend to create a new algorithm.
- Keep the first extracted family narrow. Do not copy every possible future field into the first pilot.

## 5. Schema versioning

- Each authored catalogue file has an integer `schema_version`. It versions the file format, not the mod release and not a Minecraft world.
- A schema change must state whether it is backward-compatible, provide a deterministic conversion/default for older files, and have tests.
- Reject missing required fields, invalid types, unknown enum values, duplicate IDs and broken references with an error that names the file and entry. Do not silently guess or repair identity.
- Unknown fields should fail validation during the first schema/pilot phase so typos cannot be silently ignored. If extension fields become necessary, define an explicit extension namespace rather than allowing arbitrary keys.
- The current enchantment JSON already has `schema_version: 1`; its `release: 0.4.9` field is historical metadata and must not be used as a schema version or identity. Do not update it as part of this design-only block.

## 6. Save and registry compatibility policy

### Cosmetic changes

Changing a display name, description, texture, model, animation, sound, category label, or tooltip text does not require a world migration, provided all stable registry IDs and persisted data keys remain unchanged.

### Recipe changes

Recipe IDs should remain stable when the recipe is merely rebalanced or its ingredients/output are adjusted. Recipe content may change independently. If a recipe ID must change, inspect recipe unlock/advancement references and compatibility expectations; do not assume it is equivalent to changing a label.

### Registry ID changes

Treat a published Forge registry ID as permanent. If a rename is genuinely unavoidable:

1. Inventory all references: registrations, blockstates, item/block models, recipes, tags, loot tables, world generation, advancements, menus, attachments, saved inventories, block entities, entities, and integrations.
2. Add an explicit old-ID-to-new-ID compatibility mapping using the Forge 1.20.1 registry remapping/missing-mapping mechanism where applicable.
3. Test old-world loading with fixtures containing the old item/block/entity IDs, including player/container inventories and placed blocks.
4. Verify the resulting saved world after load and save/reload; a clean new-world startup is not sufficient.
5. Keep the old ID reserved in a migration/tombstone record. Never assign it to unrelated content.

If a safe remap cannot be proven for a particular data type, preserve the old registry entry as a compatibility placeholder or require a deliberate, documented breaking migration. Never silently discard saved content.

### Persistent machine/entity data

Registry identity and NBT schema version are separate. Every machine/entity data format that evolves must have its own explicit data version and migration/defaulting behavior. The generator's existing logic-version conversion is a pattern to inspect and reuse; do not assume every block entity already has equivalent protection.

## 7. What the current repository actually does

Observed on the inspected PR #69 head:

- `scripts/generate_catalog.py` embeds metal, mineral, crystal and alloy seed rows as pipe-delimited strings. The rows combine stable-looking slugs and Russian/English display names in the same source line.
- The generator validates duplicate catalogue IDs and alloy/world-generation constraints, then uses those IDs to create item/block registry paths, localization keys, model/texture paths, recipe filenames, loot tables and world-generation identifiers.
- `ModItems` registers material forms and equipment by concatenating catalogue IDs with suffixes. `ModBlocks` similarly derives ore/storage block registrations from those IDs.
- `enchantments.json` is a useful existing partial example: it stores an explicit `id`, display names, category, effect key and level values separately. `ModEnchantments` uses the ID for Forge registration; effect behavior remains code-driven.
- The enchantment file's `schema_version` is 1, but its `release` metadata still says 0.4.9. This is a metadata cleanup candidate, not a reason to rewrite the file in this block.
- The generator currently creates output paths from IDs by convention. The future schema must make important registration and asset references explicit enough that changing one does not accidentally rename the others.

These observations are inventory, not defects. Existing IDs and generated outputs must be preserved during extraction.

## 8. Safe pilot recommendation

After this design is reviewed, use one low-risk family and prove output equivalence before expanding:

1. Choose a family whose source and generated outputs can be isolated cleanly; do not start with the entire metal catalogue or alloys.
2. Snapshot the current generated Java and resource outputs for that family before moving the source.
3. Move only that family's authored records into one versioned data file. Keep the current generator as the only generator and the only output pipeline.
4. Parse and validate the new file, but preserve existing logical IDs, Forge registry IDs, recipe IDs, localization keys, and generated resource paths exactly.
5. Compare the new output to the baseline byte-for-byte where practical; otherwise compare a deterministic manifest of paths and content hashes.
6. Add tests proving that changing only display names does not change registration IDs or resource paths, and changing only asset references does not change registration IDs.
7. Do not split the generator into multiple modules until this pilot demonstrates a safe boundary.

Candidate families should be compared by output surface and dependencies before selection. Enchantments are already JSON-authored but have behavior-code coupling; crystals and mineral dusts may be smaller candidates, but their output dependencies must be measured first.

## 9. Open decisions before implementation

- Which catalogue family is the smallest safe extraction pilot after a path/output inventory?
- Should future logical IDs be family-scoped in files only, or represented as full namespaced strings in generated domain objects?
- Which asset fields need explicit per-entry overrides in the first schema, versus deterministic legacy defaults?
- What minimum compatibility fixtures can be created for current 0.5.9 worlds without asking the user to supply an actual save file?

No runtime implementation is authorized by this document. The next implementation block should begin only after this design is reviewed and these open choices are resolved or explicitly recorded as deferred.
