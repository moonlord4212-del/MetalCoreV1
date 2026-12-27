# Arcon — flexible architecture foundation

Status: design baseline for incremental implementation. This document is a target architecture, not a claim that the current code already conforms to it.

## 1. Product and scale assumptions

Arcon is a personal, long-lived Minecraft Forge 1.20.1 mega-project and a creative workshop. Its primary goal is to support the user's own years-long play and ongoing creation, not to optimize for broad audience appeal.

Planning assumptions (estimates, not quotas):
- Tens of thousands of logical gameplay content definitions over time.
- A very large collection of interconnected mechanics that may be revised repeatedly.
- Approximately 2,000–4,000 vehicle and vehicle-like visual assets as an early planning estimate: cars, military vehicles, ships, submarines, aircraft, helicopters, tanks, construction and work equipment, and original designs. The count may change.
- The number of visual models must not be confused with the number of unique gameplay implementations. Many distinct vehicles can reuse a smaller set of movement, storage, interaction, damage, and control systems.
- Runtime optimization is a later measured phase. The architecture must provide boundaries and instrumentation points now, but no performance target is considered achieved without profiling on the actual Forge target.

## 2. Core changeability requirement

A user must be able to revise content without triggering an unrelated rewrite:
- Rename an item, machine, material, vehicle, recipe, or category.
- Replace a texture, model, animation, sound, or other visual asset.
- Change numerical parameters and recipe composition.
- Replace or substantially redesign a mechanic.
- Add a new content family or asset variant.

These changes have different risk levels and must be treated differently.

### 2.1 Identity is not presentation

Every persistent gameplay object has a stable technical identity (namespaced ID). Display names, descriptions, translations, icons, textures, models, and other presentation data are separate.

- Changing a display name must not change the technical ID.
- Replacing the bytes behind an existing texture/model resource path should not require gameplay code changes.
- Renaming or replacing a technical ID is a migration, not a cosmetic rename. Old IDs may exist in saved inventories, block entities, recipes, tags, or world data. Any ID migration must define aliases/remapping where supported, update references, and include compatibility tests.
- Never derive persistent IDs from mutable display names.

### 2.2 Data versus behavior

Use data/configuration for values and relationships that do not require new executable logic:
- names and localization keys;
- material composition and tags;
- recipe ingredients, outputs, durations and processing parameters;
- machine capacities, rates, accepted inputs/outputs and supported modes;
- asset references and visual variants;
- categories, discovery metadata and other catalogue descriptors.

Use code for genuinely new algorithms or interactions. Keep behavior in small replaceable components/services with explicit contracts. Do not build a giant universal scripting engine or a generic framework without a demonstrated need.

A mechanic change may still require code. The goal is to isolate that code behind a narrow contract so replacing one implementation does not force changes to every caller.

## 3. Target architectural layers

Dependency direction is inward: outer integration layers may call domain contracts, but domain rules must not depend on Minecraft screens, rendering classes, or concrete implementations of unrelated systems.

1. **Content definitions** — canonical machine-readable definitions for materials, items, blocks, recipes, machines, vehicles, equipment, entities and other content families.
2. **Domain contracts and shared types** — stable IDs, tags, capabilities/contracts, value types, events only where useful, and validation rules shared across systems.
3. **Gameplay systems** — energy, item/fluid/gas transport, processing, storage, combat, vehicles, AI, world generation, progression and other mechanics. Each system owns its rules and exposes a small API.
4. **Content implementations** — specific machines, weapons, vehicles and entities assembled from reusable behavior components and configuration.
5. **Forge/platform integration** — registrations, BlockEntities, Items, capabilities, networking, lifecycle hooks, persistence adapters and data generation.
6. **Client/presentation integration** — screens, menus, renderers, models, textures, animations, sounds, tooltips and creative inventory presentation.
7. **Tooling and verification** — catalogue validation, generators, asset import/export, compatibility checks, tests, build, packaged-JAR inspection and profiling.

These are responsibility boundaries, not a demand to create one Java package per bullet immediately. Package and module boundaries should follow verified dependencies and evolve incrementally.

## 4. Contracts and communication

Systems communicate through stable, purpose-specific contracts, not by inspecting concrete classes or reaching into each other's fields.

Examples:
- Energy network discovers any object implementing the energy producer/consumer contract.
- Processing asks an inventory/recipe contract for valid inputs and outputs; it does not know a specific machine screen.
- Transport asks endpoint contracts what they accept and expose; it does not contain a growing list of machine-class checks.
- Vehicle controls call a movement/control contract; the specific vehicle model is presentation data and is not the source of vehicle behavior.
- Rendering resolves an asset reference for a content ID; gameplay does not import renderer classes.

Contracts must describe the minimum capability needed. Avoid one oversized interface that every object must implement. Prefer small contracts composed when an object supports multiple capabilities.

## 5. Content catalogue and generation

The existing catalogue generator is valuable and remains the current source-of-truth pipeline until a replacement is proven. Do not create a competing catalogue or manually duplicate generated resources.

Target evolution:
- Move embedded rosters and definitions into validated, human-editable data files in stages.
- Split parsing, schema validation, domain modelling, code/resource generation and output verification into focused modules.
- Generate deterministic IDs, localization references, recipes, tags, models, loot, blockstates and registrations from canonical definitions where appropriate.
- Validate missing references, duplicate IDs, invalid compositions, orphan assets, incomplete localization and incompatible recipe graphs before packaging.
- Keep generated output reproducible; generated files must be clearly distinguishable from authored source.
- Make content-family templates reusable without forcing every family into the same representation.

Do not assume that tens of thousands of logical definitions should become tens of thousands of heavyweight Forge registry objects. Evaluate the correct representation per family, then test rendering, stack identity, recipes, save/load, registry sync and compatibility before changing registrations.

## 6. Asset pipeline and creator workflow

Authored source assets and game-ready exports are separate concerns.

- Preserve editable Blender source projects and original 2D artwork as source assets; do not make a Minecraft-exported model the only surviving copy.
- Export/import steps should be repeatable and documented, with predictable naming, scale/origin conventions, texture references and validation.
- Keep platform-specific exports separate: Minecraft/Forge assets and future Unreal Engine packs may be generated from shared authored sources, but may need different materials, rigs, collision, LODs, animation formats or licensing metadata.
- Every asset should have traceable ownership/source, license status, version and intended use before public or commercial distribution.
- A visual model can be replaced without changing gameplay identity or behavior.
- A single reusable vehicle behavior implementation may support many distinct visual vehicle assets; unique behavior is added only when a vehicle actually needs it.

Do not decide the final storage location or repository split for large Blender source files until asset volume, collaboration and backup requirements are evaluated.

## 7. Persistence, IDs and safe rewrites

Saved worlds are a compatibility boundary.

- Stable IDs are the default. Cosmetic edits must not alter them.
- Schema changes to saved machine/entity data must carry an explicit version and a migration/defaulting strategy.
- ID changes require a reference inventory: recipes, tags, loot, saved inventories, block entities, entities, advancements and external integrations where applicable.
- For a mechanic redesign, document what old saved state means under the new mechanic and whether it can be migrated, reset safely, or requires a deliberate compatibility break.
- Add fixtures/tests for representative old save data before changing persistent formats.
- Never silently delete or repurpose an existing ID.

## 8. Testing and performance strategy

Tests should follow the architecture boundaries:
- schema and catalogue tests for definitions;
- generator determinism and generated-resource integrity tests;
- contract tests for cross-system behavior;
- focused unit tests for pure gameplay rules;
- Forge integration tests for registration, capabilities, persistence and lifecycle;
- packaged-JAR checks;
- dedicated-server startup checks;
- separate Minecraft client/world QA for visible and interactive behavior.

Performance:
- First make expensive work measurable: startup/registry time, memory, catalogue load, recipe indexing, save/load, creative inventory browsing, model/texture loading and machine-network tick cost.
- Establish staged baselines such as 1k and 10k logical definitions, then increase only when useful.
- Profile representative real workloads before introducing caches, batching, LOD, streaming or more complex optimizations.
- Any cache must have explicit invalidation rules and preserve loaded-chunk-only/no-player-side-effect constraints.
- Do not claim a scale target is supported until the actual Forge 1.20.1 environment has been measured.

## 9. Current evidence and known risks

Inspected on 2026-12-27 at architecture branch base `a14754c0c6315b774ceb8ed8a68233c66257a477`:
- `scripts/generate_catalog.py` is a large single generator with embedded catalogue rosters and multiple generation responsibilities.
- `ModItems.java` registers many material forms and equipment variants as individual Forge Items through loops over the generated catalogue.
- `ModCreativeTabs.java` directly enumerates generated lists, so future navigation/discovery needs deliberate design.
- `PressBlockEntity` currently combines inventory, energy storage, recipe processing/progress, menu data, persistence and rear-cable interaction.
- `EnergyNetworkManager` now uses producer/consumer interfaces, but performs a loaded-chunk cable BFS whenever the network is queried. This is a potential hotspot, not a measured performance failure.
- Existing energy contracts are a useful first example of dependency inversion, not a complete architecture.

The current `AGENTS.md` on the inspected branch contains historical milestone notes that are older than the active 0.5.9 PR chain. Treat the live repository state and the current Engineering Home as authoritative; reconcile stale contributor documentation in a separate, carefully scoped documentation block rather than silently rewriting it here.

## 10. Incremental implementation sequence

Each item is a separate reviewable block. Do not start the next until the current block's checks and report are complete.

0. **This architecture specification.** Agree on boundaries, principles, changeability and migration rules. No runtime code changes.
1. **Repository/source-of-truth map.** Inventory authored inputs, generated outputs, registrations, runtime systems, assets, persistence and tests; document actual dependency edges and ownership.
2. **Catalogue schema and data extraction design.** Draft policy is documented in [the catalogue schema and identity policy](arcon-catalogue-schema-and-identity-policy.md). Review the ID, registration, asset, recipe and migration boundaries before approving a data-extraction pilot. No catalogue family has been extracted yet; keep generated output unchanged until a pilot is separately scoped.
3. **Generator decomposition.** Separate data loading, validation and output generation without changing generated behavior. Add golden/regression checks.
4. **Identity and localization boundary.** Prove that display-name/localization edits do not change registry IDs. Define safe ID migration rules.
5. **Asset-source pipeline pilot.** Establish source/export metadata and validate one representative 2D or 3D asset family; do not move large asset collections wholesale.
6. **Machine composition pilot.** Separate one well-understood machine concern (for example the press energy buffer) behind a focused component while preserving behavior.
7. **System contract expansion.** Introduce or refine only the contracts required by real cross-system interactions.
8. **Compatibility and migration harness.** Add versioned persistence fixtures and safe migration tests before large mechanic rewrites.
9. **Measured scale and optimization phase.** Establish 1k/10k benchmarks and optimize measured bottlenecks.

This sequence may be adjusted when repository evidence reveals a better dependency order, but scope changes must be explained before implementation.

## 11. Non-goals and guardrails

- No big-bang rewrite, package rename or universal base-class hierarchy.
- No mass conversion of registry objects to generic items without a tested design.
- No premature performance optimization or unsupported performance promises.
- No changes to approved gameplay balance, recipe values, registry IDs, textures or user-approved behavior as part of architecture-only work.
- No automatic migration of old 0.3.x/4.0.0 catalogues into the current 0.5.x line.
- No PR merge, release, shared-space change or destructive repository operation without explicit user approval.
- Code, architecture specifications, implementation plans and asset pipeline instructions stay in GitHub. Durable decisions and status summaries stay in the private Notion Engineering Home.
