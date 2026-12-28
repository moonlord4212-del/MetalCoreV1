# Arcon generic content authoring contract

This is an internal source format for agents and the build pipeline. The user should not need to create this JSON or know its path. An agent receives a natural-language request and optional files, places/organizes those files in the repository, writes this manifest, runs validation and delivers the built mod.

Canonical source: `src/main/resources/data/metalcore/catalog/content.json`.

## What it can describe

- Simple registered items with RU/EN names, a Creative tab and generated or imported item model.
- Static cube-all blocks or blocks with an imported Minecraft block model.
- Shaped crafting, shapeless crafting and industrial press recipes.
- PNG textures and Minecraft JSON item/block models imported from supplied files.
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
      "count": 1
    },
    {
      "id": "test_block_press_recipe",
      "registry_id": "metalcore:test_block_press_recipe",
      "type": "press",
      "pattern": null,
      "key": null,
      "ingredients": ["metalcore:test_widget"],
      "output": "metalcore:test_block",
      "count": 1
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
      "pivot": null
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
      "pivot": null
    }
  ]
}
```

All top-level arrays are required, even when empty. Unknown/missing fields fail closed.

## Models and textures

- `generated` item models use Minecraft's generated-sprite display model and the declared texture resource.
- `cube_all` block models create the blockstate, block model and BlockItem model.
- `custom` item models require exactly one `item_model` asset at `metalcore:item/<registry path>`.
- `custom` block models require exactly one `block_model` asset at `metalcore:block/<registry path>`.
- Any declared Arcon texture resource must have a matching `texture` asset. Imported JSON models are checked for missing Arcon texture references after all assets are copied.
- Current import formats are PNG textures and Minecraft JSON models. A native Blockbench `.bbmodel` is a source project, not a Minecraft runtime model; it must be exported/converted to Minecraft JSON before it can be registered. Keep the original source separately when supplied.
- Asset `source` is a repository-relative path, must remain inside the repository, and must have the extension matching `format`. The agent, not the user, chooses and maintains the path.

## Recipes

- `shaped`: `pattern` and `key` describe the grid. `ingredients` lists the unique dependency IDs for validation. Output and ingredient references must resolve.
- `shapeless`: `pattern` and `key` are null; `ingredients` contains the inputs.
- `press`: `pattern` and `key` are null; `ingredients` contains the inputs and the generated recipe uses the Arcon press recipe type.
- Recipe IDs and output/ingredient IDs are explicit. The processor does not infer a recipe from item names or textures.

## Build behavior

The generator compiles the generic manifest into deterministic Java descriptors and resources. Forge registers the finite item/block descriptors through the existing DeferredRegister lifecycle. Creative-tab membership is applied from the descriptor. This is build-time expansion, not infinite or runtime registry mutation.

The generic manifest is an additive pipeline. Metals, alloys, crystals, mineral dusts and other existing catalogues remain on their specialized processors until migrated independently with equivalence tests. Do not copy their values into this generic file or change legacy IDs as part of this feature.
