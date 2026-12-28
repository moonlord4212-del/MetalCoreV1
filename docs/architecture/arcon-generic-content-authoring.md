# Arcon generic content authoring contract

This is an internal source format for agents and the build pipeline. The user should not need to create this JSON or know its path. An agent receives a natural-language request and optional files, places/organizes those files in the repository, writes this manifest, runs validation and delivers the built mod.

Canonical source: `src/main/resources/data/metalcore/catalog/content.json`.

## What it can describe

- Simple registered items with RU/EN names, a Creative tab and generated or imported item model.
- Static cube-all blocks or blocks with an imported Minecraft block model.
- Shaped crafting, shapeless crafting and industrial press recipes.
- PNG textures, Minecraft JSON item/block models, and Blockbench `.bbmodel` projects imported from supplied files.
- Provenance, license, source version, model scale and pivot metadata when known.

It does not invent a new runtime mechanic from a model file. Complex behavior requires a supported gameplay processor and code.

## Identity rules

- Every logical entry has a stable snake_case `id`.
- Every item, block and recipe has an explicit `metalcore:<path>` registry/resource ID.
- Item and block registry namespaces are separate Forge registries; the same path can be used by a block and its BlockItem.
- Recipe IDs are in the recipe registry and must be unique there.
- Names, translations, textures, models and array positions are never identity.
- Published IDs are permanent. Renames of visible names or asset files do not change them.

## Minimal example

```json
{
  "schema_version": 1,
  "catalogue": "content",
  "materials": [
    {
      "id": "testium",
      "kind": "metal",
      "ru": "Тестиум",
      "en": "Testium",
      "color": "#91A7B8",
      "forms": ["ore", "raw_chunk", "ingot", "nugget", "storage_block", "dust", "plate"],
      "recipes": ["ore_smelting", "raw_chunk_smelting", "raw_chunk_blasting", "nugget_conversion", "storage_block_conversion", "dust", "plate"],
      "composition": null,
      "ore": {
        "world": "overworld",
        "attempts": 6,
        "rarity": 2,
        "tool_tier": "stone",
        "hardness": 3.0,
        "resistance": 3.0
      },
      "plate_input_count": 6,
      "component_plate_count": 3
    },
    {
      "id": "test_alloy",
      "kind": "alloy",
      "ru": "Тестовый сплав",
      "en": "Test Alloy",
      "color": "#A0B0C0",
      "forms": ["alloy", "alloy_plate"],
      "recipes": ["alloy", "alloy_plate"],
      "composition": [
        {"kind": "metal", "id": "tin", "parts": 2},
        {"kind": "metal", "id": "zinc", "parts": 1}
      ],
      "ore": null,
      "plate_input_count": 6,
      "component_plate_count": 3
    }
  ],
  "items": [
    {
      "id": "test_widget",
      "registry_id": "metalcore:test_widget",
      "ru": "Тестовый предмет",
      "en": "Test Widget",
      "creative_tab": "tools",
      "model": {
        "kind": "generated",
        "texture": "metalcore:item/test_widget"
      }
    }
  ],
  "blocks": [
    {
      "id": "test_block",
      "registry_id": "metalcore:test_block",
      "ru": "Тестовый блок",
      "en": "Test Block",
      "creative_tab": "blocks",
      "hardness": 2.0,
      "resistance": 3.0,
      "sound": "stone",
      "tool_tier": "iron",
      "model": {
        "kind": "cube_all",
        "texture": "metalcore:block/test_block"
      }
    }
  ],
  "recipes": [
    {
      "id": "test_widget_recipe",
      "registry_id": "metalcore:test_widget_recipe",
      "type": "shaped",
      "pattern": ["I"],
      "key": {"I": "minecraft:iron_ingot"},
      "ingredients": ["minecraft:iron_ingot"],
      "output": "metalcore:test_widget",
      "count": 1,
      "experience": null,
      "cookingtime": null
    },
    {
      "id": "test_block_press_recipe",
      "registry_id": "metalcore:test_block_press_recipe",
      "type": "press",
      "pattern": null,
      "key": null,
      "ingredients": ["metalcore:test_widget"],
      "output": "metalcore:test_block",
      "count": 1,
      "experience": null,
      "cookingtime": null
    }
  ],
  "assets": [
    {
      "id": "test_widget_texture",
      "target": "metalcore:test_widget",
      "role": "texture",
      "source": "assets/imports/test_widget.png",
      "resource": "metalcore:item/test_widget",
      "format": "png",
      "provenance": "Supplied by user",
      "license": null,
      "version": null,
      "scale": null,
      "pivot": null,
      "replace": false
    },
    {
      "id": "test_block_texture",
      "target": "metalcore:test_block",
      "role": "texture",
      "source": "assets/imports/test_block.png",
      "resource": "metalcore:block/test_block",
      "format": "png",
      "provenance": "Supplied by user",
      "license": null,
      "version": null,
      "scale": null,
      "pivot": null,
      "replace": false
    }
  ]
}
```

All top-level arrays are required, even when empty. Unknown/missing fields fail closed.

## High-level material records

The `materials` array is the high-level entry point for production chains. The agent should create one material record rather than manually writing every generated item, block and recipe.

Supported forms are `ore`, `raw_chunk`, `ingot`, `nugget`, `storage_block`, `dust`, `plate`, `alloy` and `alloy_plate`. Forms are explicit and optional. The separate `recipes` array selects recipe groups; an empty array adds the forms without recipes, while `alloy` and `alloy_plate` enable their corresponding press recipes. Dependencies are validated: for example, ore requires a raw chunk and ingot; nuggets, dust, storage blocks and plates require an ingot; an alloy plate requires an alloy.

A metal record has `kind: "metal"` and `composition: null`; its primary material item is the ingot. An alloy record has `kind: "alloy"` and at least two composition components; its primary material item is the alloy. The same optional raw-chunk, ore, nugget, storage-block, dust and plate chain can therefore be used with either primary item. Each component has `kind` (`metal` or `alloy`), a referenced ID and positive integer `parts`. The alloy `id` may be null: the processor derives a stable hash-based ID from the canonical composition, independent of component order and display names. The `alloy` recipe group specifically means "craft this alloy from its component plates"; omit that group when the alloy should simply be registered without a production recipe. Component plate forms are required only when this recipe group is enabled. Alloy RU/EN names and color may also be null; they are deterministically generated from component names and a parts-weighted color mix. New alloy press recipes use the component plate form and multiply `component_plate_count` by each component's `parts`. The current nine-entry press limit means the sum of those multiplied parts must not exceed nine; lower `component_plate_count` when a higher ratio is needed. Alloy-to-alloy references are resolved through an iterative dependency graph, so deep chains do not depend on Python recursion depth; cycles and missing references fail. Generated nested display names are kept bounded instead of growing with the full ancestry. Component plate forms are required only when the component-press recipe group is enabled.

The material processor creates the forms, RU/EN names, model descriptors, pixel textures, selected smelting/blasting recipes, nugget/block conversions, press recipes, ore loot tables and optional world generation. Ore records include world, attempts, rarity, tool tier, hardness and resistance. Generated ore loot drops the intact ore block with Silk Touch; otherwise it drops the configured raw chunk. The intact ore block can be smelted into one ingot when the `ore_smelting` recipe group is selected. The processor's generated descriptors then pass through the same shared ID/reference validator and Forge registration pipeline as hand-authored items and blocks.

Specialized processors register under a unique stable name and return the same typed output contract: items, blocks, recipes, assets, materials and worldgen. The core runs them in deterministic name order, merges their outputs and validates the merged result once. A future weapon, vehicle, NPC or machine processor therefore supplies domain-specific expansion only; it does not create its own registration, ID, recipe-reference or resource-generation pipeline.

The seven-thousand-alloy stress test exercises the same high-level material processor. It is a build-time data expansion test; it does not attempt to load 7,000 new objects into a running Minecraft registry during the test.

## Models and textures

- `generated` item models use Minecraft's generated-sprite display model and the declared texture resource.
- `cube_all` block models create the blockstate, block model and BlockItem model.
- `custom` item models require exactly one `item_model` asset at `metalcore:item/<registry path>`.
- `custom` block models require exactly one `block_model` asset at `metalcore:block/<registry path>`.
- A Blockbench model with no elements still needs a texture: an empty item model uses `minecraft:item/generated`; an empty block model requires exactly one texture and binds it as `all` for `minecraft:block/cube_all`.
- Any declared Arcon texture resource must have a matching `texture` asset. Imported JSON models are checked for missing Arcon texture references and missing `metalcore:` parent models after all assets are copied. All generated Arcon model parent chains are also checked for cycles before resource generation completes. Every face texture slot (`#name`) must exist in the model texture map; texture aliases must resolve to a real resource and may not contain missing slots or cycles. Model element coordinates must stay within Minecraft 1.20.1 bounds `[-16, 32]`, and each `from` coordinate must not exceed its matching `to` coordinate. Raw Minecraft JSON model rotations must use exactly −45°, −22.5°, 0°, 22.5° or 45°; Blockbench rotations are normalized to these supported angles, and rotated elements require uniform asset scale. Item display transforms may use only the Minecraft 1.20.1 transform names, and each supplied rotation, translation or scale vector must contain three finite numbers. Item model overrides require a valid predicate map and model resource; Arcon override model targets must exist.
- Current import formats are PNG textures, Minecraft JSON models and Blockbench `.bbmodel` projects. Blockbench Java/free models are converted into Minecraft JSON during resource generation. UV coordinates are normalized from the project or per-texture UV resolution into Minecraft's 16-unit model UV space, so high-resolution textures (including 128×128) retain the intended mapping. Embedded PNG textures are extracted automatically. External textures resolve from Blockbench `relative_path` (preferred) or `path`, with the legacy `source` path accepted as a fallback; the resolved file must remain inside the repository and be a valid PNG. Unrotated group organization is accepted, and single-axis cube rotations at −45°, −22.5°, 0°, 22.5° or 45° are converted to Minecraft 1.20.1 model rotations. Rotated groups, multi-axis element rotations, and hidden or export-disabled groups/elements are rejected rather than silently imported with incorrect geometry. Keep the original Blockbench source in the repository as provenance.
- Asset `source` is a repository-relative path, must remain inside the repository, and must have the extension matching `format`. The agent, not the user, chooses and maintains the path.
- Asset `replace` is required. Keep it `false` by default. Set it to `true` only when intentionally replacing an existing Arcon model or texture (for example, importing a supplied model for an existing machine). Generated fallback textures for newly authored material forms may be overridden without this flag; unrelated existing resources may not.

## Recipes

- `shaped`: `pattern` and `key` describe the grid. `ingredients` lists the unique dependency IDs for validation. Output and ingredient references must resolve.
- `shapeless`: `pattern` and `key` are null; `ingredients` contains 1–9 inputs.
- `press`: `pattern` and `key` are null; `ingredients` contains 1–9 inputs and the generated recipe uses the Arcon press recipe type. Material expansion checks this before allocating the ingredient list and fails with a clear message if the selected component ratio and plate multiplier exceed it.
- Recipe output count is 1–64. Smelting and blasting recipes currently produce exactly one item, matching the Forge 1.20.1 recipe format used by Arcon.
- Recipe IDs and output/ingredient IDs are explicit. The processor does not infer a recipe from item names or textures.

## Build behavior

The generator compiles the generic manifest into deterministic Java descriptors and resources. Forge registers the finite item/block descriptors through the existing DeferredRegister lifecycle. Creative-tab membership is applied from the descriptor. This is build-time expansion, not infinite or runtime registry mutation.

The generic manifest is an additive pipeline. Metals, alloys, crystals, mineral dusts and other existing catalogues remain on their specialized processors until migrated independently with equivalence tests. Do not copy their values into this generic file or change legacy IDs as part of this feature.
