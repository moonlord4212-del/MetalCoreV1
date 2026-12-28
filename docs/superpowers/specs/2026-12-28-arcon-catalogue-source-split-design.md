# Arcon catalogue source split — design

## Intent
Separate reading and validation of authored JSON catalogues from the large resource generator. This makes source-data rules easier to understand and maintain without changing generated Minecraft resources.

## Goals
- Move catalogue source loaders and deterministic alloy-candidate selection into `scripts/catalogue_sources.py`.
- Keep the existing public functions and constants exposed by `scripts/generate_catalog.py` as compatibility wrappers.
- Preserve dynamic path overrides used by current tests and tooling.
- Keep generated catalogue values, ordering, JSON resources, recipes, models, textures, Java source, registry IDs, and gameplay behavior byte-for-byte or value-for-value unchanged.
- Verify equivalence with tests and the existing full CI pipeline.

## Non-goals
- Do not split resource/recipe/model/texture/Java generation in this block.
- Do not change catalogue schemas, validation rules, alloy composition, candidate rules, names, colors, balance, or assets.
- Do not rename or remove legacy functions from `generate_catalog.py`.

## Approaches
1. Move source loaders into a focused module and keep wrappers in the generator — selected. This creates a clear boundary while preserving current imports and monkeypatchable paths.
2. Move all generator functions at once — rejected because it creates a broad refactor with a larger regression surface.
3. Keep the current monolith and only rearrange functions — rejected because it does not separate responsibilities.

## Compatibility contract
- Existing calls such as `generate_catalog.load_metal_catalogue()` continue to work.
- Wrappers pass the current `generate_catalog` path constants, `WORLD`, and `ALLOY_PROPERTY_TAGS` at call time, so test overrides remain effective.
- The extracted module accepts those dependencies explicitly; it must not import or reach into `generate_catalog`.
- Existing output generation remains in `generate_catalog.py` for this stage.

## Verification
- New tests compare all extracted loader results and alloy candidate results with the legacy public entry points.
- Existing tests that patch `generate_catalog.*_CATALOGUE_FILE` remain green.
- Full Python test suite, resource generation, Forge build, packaged-JAR validation, and dedicated-server startup must pass in CI.
- Minecraft client/world QA remains separate and is not claimed by CI.
