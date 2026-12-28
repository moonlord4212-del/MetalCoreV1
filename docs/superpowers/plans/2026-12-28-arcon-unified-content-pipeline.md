# Arcon Unified Content Pipeline Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Let an agent turn a natural-language request and optional asset files into validated Arcon items, blocks, material chains, recipes, models, textures, worldgen data and Forge registrations.

**Architecture:** A shared content contract owns stable identity, cross-family validation, reference resolution and deterministic output. Typed processors expand materials/alloys and import assets; generated descriptors feed the existing Forge DeferredRegister lifecycle. Existing catalogues remain compatibility-preserved and migrate incrementally.

**Tech Stack:** Python 3.12 catalogue generator, JSON authored sources, Pillow asset generation/validation, Java 17, Minecraft 1.20.1, Forge 47.2.0, Gradle 8.1.1.

**Spec:** `docs/superpowers/specs/2026-12-28-arcon-unified-content-pipeline-design.md`

## Global Constraints

- Minecraft 1.20.1; Forge 47.2.0; Java 17; Gradle 8.1.1 in CI.
- Mod ID `metalcore`; Java package `com.metalcore`; project version 0.5.9.
- Preserve all existing registry IDs, recipe IDs, generated resources, asset bytes, compositions, colors, balance and save compatibility.
- Generated files under `build/generated/**` are disposable; authored inputs remain canonical.
- Forge registries receive a finite generated set during mod initialization; runtime registration is not infinite.
- Keep the PR draft and unmerged until explicit user approval.
- A code block is complete only when automated verification passes and Minecraft client/world QA is the sole remaining task.

## Review Focus

- Repository-relative asset paths containing traversal, absolute paths or symlinks must fail before copying.
- A recipe referencing a vanilla or existing Arcon item must resolve; a missing Arcon dependency must fail with its ID.
- A generic item/block/recipe must never overwrite a legacy registry ID or generated resource path.
- Alloy composition must be order-independent, ratio-normalized, reject duplicates against both legacy and new catalogues, reject cycles, and require component plate forms.
- Generated ore loot must preserve the Arcon Silk Touch rule: intact ore with Silk Touch, raw chunk otherwise; intact ore smelts to one ingot.
- Recipe groups are opt-in: a material with an empty recipe list must add no generated recipes.
- Imported model JSON and PNG files must be structurally valid and every Arcon texture reference must resolve.

---

### Task 1: Shared content contract and generic registrations

**Files:**
- Create: `scripts/content_pipeline.py`
- Create: `src/main/resources/data/metalcore/catalog/content.json`
- Modify: `scripts/generate_catalog.py`
- Modify: `src/main/java/com/metalcore/ModItems.java`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Modify: `src/main/java/com/metalcore/ModCreativeTabs.java`
- Modify: `src/main/java/com/metalcore/MetalCore.java`
- Generated: `build/generated/sources/catalog/java/com/metalcore/GeneratedContentCatalog.java`
- Test: `tests/test_unified_content_pipeline.py`, `tests/test_generic_content_generation.py`

**Interfaces:**
- `load_content_catalogue(path=None, ...)->dict`
- `compile_content_catalogue(payload, ...)->dict`
- Output collections: `items`, `blocks`, `recipes`, `assets`, `materials`, `worldgen`.
- Java consumes generated `GeneratedContentCatalog.ITEMS` and `BLOCKS`.

- [x] Add tests for exact schema, duplicate registry IDs, unresolved recipe references and deterministic ordering.
- [x] Add strict loader/validator, deterministic named processor registry and canonical sorting.
- [x] Generate Java item/block descriptors and resources from the same source.
- [x] Chunk generated Java descriptor helpers and compile 14,000 item descriptors with javac.
- [x] Register through existing DeferredRegister and populate Creative tabs from declared tab IDs.
- [x] Reject collisions with legacy item, block and recipe resources.

### Task 2: High-level material and alloy processor

**Files:**
- Create: `scripts/material_pipeline.py`
- Modify: `scripts/content_pipeline.py`
- Modify: `scripts/generate_catalog.py`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Test: `tests/test_unified_content_pipeline.py`, `tests/test_generic_content_generation.py`

**Interfaces:**
- `expand_materials(materials, known_metal_ids, known_alloy_ids, known_material_names, known_material_colors, world_definitions)->dict`
- `stable_alloy_id(composition)->str`
- Material forms: ore, raw chunk, ingot, nugget, storage block, dust, plate, alloy, alloy plate.
- Alloy recipe components reference metal plates or alloy plates.

- [x] Add tests for complete metal forms, smelting/blasting, nugget/block conversions, press recipes and ore worldgen.
- [x] Add tests for alloy composition references, weighted color/name derivation, stable semantic IDs, ratio normalization, duplicate legacy compositions and cycle rejection.
- [x] Make recipe groups explicitly selectable, including a no-recipes mode.
- [x] Expand one material record into generic item/block/recipe descriptors.
- [x] Generate standard pixel textures from material colors.
- [x] Generate ore loot, tool tags and optional worldgen.
- [x] Stress-test 7,000 alloy profiles and reversed source order.

### Task 3: Manifest-driven asset import

**Files:**
- Modify: `scripts/content_pipeline.py`
- Modify: `scripts/generate_catalog.py`
- Create: `docs/architecture/arcon-generic-content-authoring.md`
- Test: `tests/test_unified_content_pipeline.py`, `tests/test_generic_content_generation.py`

- [x] Add explicit item-model, block-model and texture asset records with provenance/license/version/scale/pivot metadata.
- [x] Validate source containment, extension, resource namespace/path and target identity.
- [x] Import Minecraft JSON models and PNG textures without mutating supplied source files.
- [x] Validate model JSON shape, PNG bytes and Arcon texture references.
- [x] Ensure imported assets override generated fallback textures after legacy texture packs.

### Task 4: Compatibility, CI and final review

**Files:**
- Modify: `docs/superpowers/specs/2026-12-28-arcon-unified-content-pipeline-design.md`
- Modify: this plan
- Update: draft PR #88

- [ ] Verify existing 99 metals, 24 mineral dusts, 24 crystals and 250 alloys remain unchanged.
- [ ] Run the full Python suite, catalogue generation, Forge build, packaged-JAR validation and dedicated-server startup on the final head.
- [ ] Inspect final JAR for generated descriptors, recipes, models, textures, localization and worldgen.
- [ ] Review the whole branch for Critical/Important findings; fix with RED→GREEN tests.
- [ ] Record artifact ID, expiry, ZIP/JAR SHA-256 and exact QA boundary.
- [ ] Confirm Minecraft client/world QA is the only remaining task before handoff.

## Verification Commands

```bash
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
gradle --no-daemon build
python scripts/validate_mod.py build/libs/Arcon-0.5.9.jar
```

The CI workflow additionally starts a dedicated Forge server, creates a checksum and uploads the artifact. None of these steps replaces Minecraft client/world QA.
