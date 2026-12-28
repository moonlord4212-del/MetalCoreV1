# Arcon Catalogue Source Split Implementation Plan

> **For agentic workers:** Execute this plan task-by-task with the available GitHub branch and Actions workflow. Steps use checkbox syntax for tracking.

**Goal:** Extract JSON catalogue loading, validation orchestration, and deterministic alloy-candidate selection into a dedicated module without changing generator behavior.

**Architecture:** `catalogue_sources.py` owns source loaders and candidate selection. `generate_catalog.py` retains its existing public names as thin wrappers, passing paths and configuration from its own module at call time.

**Tech Stack:** Python 3, existing `catalogue_validation.py`, unittest/pytest suite, GitHub Actions Forge build.

**Spec:** `docs/superpowers/specs/2026-12-28-arcon-catalogue-source-split-design.md`

## Global Constraints
- Keep all catalogue schemas and validation semantics unchanged.
- Preserve public names in `generate_catalog.py`.
- Preserve monkeypatchable file paths and configuration.
- Do not modify generated assets, recipes, IDs, balance, or runtime Java behavior.
- Do not merge the PR.

## Review Focus
- Test path overrides on every wrapper path.
- Confirm world definitions and alloy tag vocabulary are passed explicitly, not captured as stale module globals.
- Confirm importing `catalogue_sources.py` does not import `generate_catalog.py` (no circular dependency).
- Confirm loader result ordering and returned structures remain unchanged.
- Confirm candidate pair ordering, rule ordering, and merged tags remain deterministic.

---

### Task 1: Extract source catalogue responsibilities

**Files:**
- Create: `scripts/catalogue_sources.py`
- Modify: `scripts/generate_catalog.py`
- Create: `tests/test_catalogue_sources_module.py`
- Create: `docs/superpowers/specs/2026-12-28-arcon-catalogue-source-split-design.md`
- Create: `docs/superpowers/plans/2026-12-28-arcon-catalogue-source-split.md`

**Interfaces:**
- `catalogue_sources.load_mineral_catalogue(path=None)`
- `catalogue_sources.load_crystal_catalogue(path=None, *, world_definitions)`
- `catalogue_sources.load_metal_equipment_catalogue(path=None)`
- `catalogue_sources.load_metal_catalogue(path=None, *, world_definitions, alloy_property_tags)`
- `catalogue_sources.load_alloy_compatibility_catalogue(path=None, *, alloy_property_tags)`
- `catalogue_sources.find_compatible_alloy_candidates(materials, rules)`
- `catalogue_sources.load_enchantment_catalogue(path=None)`
- `catalogue_sources.ENCHANTMENT_CATEGORIES`

- [x] **Step 1: Add a failing equivalence test** named `test_extracted_source_loaders_match_legacy_generator_entry_points`. It imports both modules and asserts equality for all six source loader results plus deterministic alloy candidates.
- [x] **Step 2: Run the targeted test** with `python -m pytest tests/test_catalogue_sources_module.py -q`. Expected: FAIL because `catalogue_sources.py` does not yet exist.
- [x] **Step 3: Extract implementations** into `catalogue_sources.py`. Pass world definitions and alloy tag vocabulary explicitly. Keep legacy wrappers in `generate_catalog.py`, and pass current module constants at call time.
- [x] **Step 4: Run targeted and compatibility tests** including `tests/test_catalogue_sources_module.py`, `tests/test_catalogue.py`, `tests/test_metal_catalogue_source.py`, `tests/test_crystal_catalogue_source.py`, `tests/test_metal_equipment_catalogue.py`, `tests/test_alloy_compatibility.py`, and `tests/test_enchantment_catalogue_validation.py`. Expected: all pass.
- [x] **Step 5: Run the full repository test/build workflow.** Expected: all Python tests, resource generation, Forge build, JAR validation, and dedicated Forge server startup pass.
- [x] **Step 6: Review the full diff and commit the implementation.** Keep PR draft and unmerged.

## Final verification — 2026-12-28

- Final head: `83e0f98ec15cc17a6b0227f776eeeabd1f918c09`.
- Workflow [#52267317995](https://github.com/moonlord4212-del/MetalCoreV1/actions/runs/52267317995), run #896, completed successfully: 290 unit tests, catalogue/resource generation, Gradle setup, Forge build, packaged-JAR validation, dedicated Forge server reaching `Done`, checksum generation and artifact upload.
- Final artifact: ID `18039615050`, `Arcon-0.5.9.zip`, 2,466,566 bytes; ZIP SHA-256 `abcf10ae4cfcafc53d6bf7fd27129f7e2f99cc391233e0b787dec55f3950ce26`.
- Manual whole-branch self-review found no Critical or Important issue. No independent reviewer tool was available; this is the author's self-review, not an independent review.
- Minecraft client/world QA has not been performed. The change is limited to Python catalogue-source loading and preserves the existing generator entry points; no gameplay or Java runtime behavior was changed.
