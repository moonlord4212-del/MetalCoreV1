# Arcon — unified content pipeline design

Status: implementation authorized by the user on 2026-12-28. This design defines the first extensible foundation block; it does not claim that every future gameplay system is automatically implemented.

## Intent

The user should describe desired content in ordinary language and provide optional source assets. The build pipeline should turn those inputs into validated catalogue records, Forge registrations, recipes, localization, models and resource files without requiring the user to know repository paths or Java registration details.

Target experience: “Add N alloys with their required forms and processing recipes” or “Import these Blockbench models and connect them to these content IDs.” The agent handles file placement, references, validation, generation, packaging and reporting.

## Approaches considered

1. **One universal mega-schema and one universal generator.** Rejected: it would mix unrelated rules, become a monolith and make one family change dangerous to all others.
2. **Independent hand-written systems for every content family.** Rejected: it recreates the current friction, duplicates validation/registration/resource work and makes each new family a bespoke integration.
3. **Shared content contract and deterministic pipeline with typed processors.** Selected by the implementer as the best fit for the user's request. Shared identity, dependency resolution, validation, asset/recipe references, generation and diagnostics; specialized processors for materials, alloys, simple items, blocks, recipes, models, textures and future mechanics.

## Product behavior

- Requests may create content from declarative data or import user-supplied assets.
- Material families may declare a profile of forms (ore, raw chunk, nugget, ingot, storage block, dust, plate, alloy) and processing steps. Forms are explicit and optional; no assumption that every material requires every form.
- Recipes are explicit typed records with stable IDs, inputs, outputs, counts, station/type and optional processing properties. A request may ask for forms only, recipes only, or a full chain.
- Assets are independent from identity. Model/texture files are referenced by stable content IDs and can be replaced without changing registry IDs.
- External model imports preserve originals as source assets and separately identify generated Minecraft-ready resources. The manifest records source path, target content ID, asset role, format, license/provenance when known, version, scale, pivot/origin and material/texture dependencies. Missing critical metadata is diagnosed; it is not guessed silently.
- Candidate alloy generation and actual in-game content are distinct stages. A deterministic candidate pool can be reviewed or promoted by policy. Promotion produces finite registry entries for the selected build; never attempt runtime-infinite Forge registration.
- User-facing workflow should be request → inspect supplied files → resolve defaults → generate/update manifests → validate references and collisions → generate resources/Java descriptors → run tests/build/JAR/server validation → deliver artifact and exact QA boundary.

## Architecture contracts

1. **Stable identity:** logical IDs, Forge registry IDs, recipe IDs, localization keys and asset resource locations are separate. Existing published IDs and save compatibility remain frozen.
2. **Canonical authored sources:** one source of truth per family; generated output is disposable. No list-position identity or localized-name-derived IDs.
3. **Shared envelope:** schema version, family/type, stable ID, display names, properties, registrations, asset references and dependency references are explicit where applicable.
4. **Typed processors:** each family validates its own domain rules while using common schema, ID, reference, dependency and diagnostics utilities. No universal inheritance hierarchy or monolithic function.
5. **Determinism:** source ordering does not alter IDs or outputs; sorting and tie-breaking are stable; repeated builds from identical inputs produce identical output manifests.
6. **Dependency graph:** every reference resolves to a declared source or supported vanilla resource; cycles and missing references fail with actionable paths.
7. **Registration boundary:** Forge registries are populated from a finite, generated descriptor list at mod initialization. Build-time generation handles large catalogues; runtime registration is not dynamic or infinite.
8. **Asset boundary:** model/texture source files are imported by manifest and validated. Existing generated sprites remain supported as a fallback only where the family explicitly permits it.
9. **Compatibility:** current 99 metals, 24 mineral dusts, 24 crystals, 250 alloys, all existing registry IDs, recipes, assets, colors, compositions, worldgen and balance remain unchanged unless separately approved.
10. **Diagnostics:** report the content ID, field, source file, failed reference and suggested correction. The user should not need to understand internal folder structure.

## First implementation slice

- Add a versioned generic content manifest for simple items and static blocks, with localized names, explicit Forge IDs, optional model/texture references, creative-tab placement and optional typed recipes.
- Add a shared loader/validator and deterministic named processor registry around the current catalogue generator. Each domain processor emits the same typed collections; the core merges and validates them once.
- Generate a deterministic descriptor consumed by Java registration and generate resource/localization files from the same source.
- Add an asset import manifest contract for externally supplied models/textures, with strict path/format/reference checks. Do not invent conversions for unsupported source formats.
- Preserve all current catalogue outputs byte-for-byte or by a complete deterministic path/hash manifest.
- Add tests for malformed schemas, duplicate IDs, missing dependencies, localization parity, deterministic order, optional assets, recipe references and existing-catalogue regression.
- Keep existing metal/alloy/mineral/crystal pipelines as specialized processors and migrate them incrementally, not by one risky rewrite.

## Non-goals for this block

- No new gameplay balance, recipe changes, item IDs, block IDs, worldgen changes or save migrations.
- No promise of literally infinite registered objects. Build-time catalogues can be very large; Forge still registers a finite set per launch.
- No automatic semantic invention of complex mechanics from a model file alone. New behavior requires a supported mechanic processor or code.
- No deletion or renaming of legacy catalogues or generated resources.

## Verification and release

- TDD for each behavior.
- Existing full Python test suite, generation, Gradle/Forge build, packaged-JAR validation and dedicated server startup.
- Inspect JAR entries and generated descriptors.
- Minecraft client/world QA remains a separate final gate. The code block is only complete when this is the sole remaining task.
- Work on a feature branch and keep the PR draft/unmerged until the user explicitly authorizes merge.
