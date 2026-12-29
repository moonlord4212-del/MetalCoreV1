# Arcon — repository and source-of-truth map

Status: repository inventory, not a redesign or claim of conformance. Inspected 2026-12-27 on `architecture/arcon-flexible-foundation`, commit `f1fae73506d0449ace130f8eec8e1ebef004fab6`.

## 1. Repository snapshot

The inspected Git tree contains 194 entries, including 57 Java source files, 18 Python test files, 7 build/tooling scripts, 7 workflow/documentation files under `.github` and `workflows`, and the authored assets and data listed below.

Fixed platform target:
- Minecraft 1.20.1
- Forge 47.2.0
- Java 17
- Gradle 8.1.1 in CI
- mod ID `metalcore`
- Java root package `com.metalcore`
- project/artifact version `0.6.1`
- no Gradle Wrapper is present

This map describes the repository at the inspected commit. It does not assert that every historical note in the repository is current.

## 2. Source-of-truth map

| Concern | Current authored source | Generated/runtime destination | Current owner |
|---|---|---|---|
| Metals, minerals, crystals and alloy roster | Embedded row strings and tables in `scripts/generate_catalog.py` | `GeneratedCatalog.java` and generated data/resources under `build/generated/**` | Catalogue generator |
| Enchantment definitions | `src/main/resources/data/metalcore/catalog/enchantments.json` | Forge enchantment registrations at startup; localization generated into resources | `ModEnchantments`, `ArconEnchantment` |
| Weapon attachment layout data | `src/main/resources/data/metalcore/weapon_attachments/*.json` | Loaded into `WeaponAttachmentLayout` objects at startup | `WeaponAttachmentLayouts` |
| Machine recipes | Generated from catalogue rules in `scripts/generate_catalog.py` | Generated press recipe JSON; loaded by Minecraft's recipe manager | Generator, `PressRecipe`, serializer |
| Localization, item/block models, blockstates, loot and world generation | Generator rules and embedded data in `scripts/generate_catalog.py` | Generated resource tree under `build/generated/resources/catalog` | Catalogue generator |
| Original reference textures and model | `assets/reference/**` | Copied/overlaid into generated or packaged resources | Generator and overlay scripts |
| Texture archives | ZIPs in `assets/texture_packs/**`; armor archive in `assets/claude_armor/**` | Validated and overlaid into generated resources / JAR | Texture intake and overlay scripts |
| Java gameplay and Forge integration | `src/main/java/com/metalcore/**` | Compiled mod classes in the JAR | Java source |
| Tests | `tests/test_*.py` | CI assertions over source, generated outputs and packaged JAR | Python unittest suite |
| Build and release verification | `build.gradle`, `requirements-build.txt`, `.github/workflows/build.yml`, `scripts/validate_mod.py` | Forge JAR, validation report, server smoke test, checksum and CI artifact | Gradle + GitHub Actions |
| Architecture and implementation notes | `docs/**`, `AGENTS.md`, `README.md` | Human-facing development record | Documentation |

Important distinction: `build/generated/**` is output, not the canonical place to edit content. The current generator deletes and recreates its generated resource output during generation. Manual edits there are disposable.

## 3. Content generation pipeline

The current pipeline is:

1. Authored inputs: embedded catalogue rows and generation rules in `scripts/generate_catalog.py`; enchantment JSON; source images and texture archives.
2. Generator validation: duplicate IDs, ore/world-generation constraints, plate costs, alloy composition/tier constraints and other catalogue rules.
3. Java catalogue generation: `build/generated/sources/catalog/java/com/metalcore/GeneratedCatalog.java`.
4. Resource generation: recipes, localization, models, blockstates, loot tables, world-generation data, tags and procedural textures under `build/generated/resources/catalog`.
5. Texture overlays: approved archive textures and user-supplied overlays are applied as part of the generation pipeline.
6. Gradle compiles generated Java and packages generated resources into the mod JAR.
7. `scripts/validate_mod.py` checks the packaged JAR, including generated catalogues, expected resource coverage, manifests, texture hashes/dimensions and approved content invariants.

Observed scale of current authored catalogues:
- 99 metals
- 24 natural mineral-dust materials
- 24 crystals
- 250 alloys are required by the generator's validation rules (100 tier 1 and 150 tier 2)
- 295 enchantment definitions in the version-1 JSON catalogue

The alloy row block currently contains a smaller seed roster; the generator expands/builds the final alloy set and validates the required tier totals. Do not treat the number of literal seed rows as the final registered alloy count.

The generator is currently a single 1,211-line, approximately 65 KB Python file. It owns embedded data, validation, Java source generation, resource generation, texture generation and orchestration. This is a real concentration of responsibilities, but not proof that the generator is currently broken. Preserve its output and behavior while separating responsibilities in future work.

## 4. Runtime registration and object creation

### Startup

`MetalCore` is the Forge entry point. Its constructor registers entity types, blocks, block entities, items, enchantments, mob effects, creative tabs, menu types and recipe serializers on the mod event bus. It also loads weapon attachment layouts and registers the network channel.

### Registries

- `ModItems` creates item registrations by iterating the generated metal, dust, mineral, crystal and alloy lists. It also maintains a string-ID-to-`RegistryObject` lookup map.
- `ModBlocks` creates ore/storage blocks from the generated catalogue and registers the corresponding block items through `ModItems`. It also registers the generator, press, energy cable and three pipe blocks.
- `ModBlockEntities` registers the generator, press and energy-cable block entities.
- `ModEntities` registers the runner zombie and Arcon bolt entity.
- `ModEnchantments` reads the enchantment JSON and creates one Forge enchantment registration per definition.
- `ModCreativeTabs` reads generated lists and item lookups directly to populate tabs.

Current coupling to watch:
- Registry construction and cross-registry lookup are concentrated in static registration classes.
- `ModBlocks` calls back into `ModItems` to create block items.
- Creative tab population directly knows catalogue groupings and naming suffixes.
- A content-family expansion can therefore affect generator output, registry construction, localization/assets and creative presentation together.

These are dependency edges to document and test, not instructions to replace all registries with a generic item system.

## 5. Gameplay systems and their current boundaries

### Industrial energy and processing

- `CoalGeneratorBlockEntity` owns fuel inventory, burn/heat/ramp/shutdown state, output calculation, energy capability, menu data and NBT persistence. It has an explicit generator logic version and legacy-state conversion.
- `EnergyCableBlockEntity` is the Forge energy capability adapter for the cable.
- `EnergyNetworkManager` performs loaded-chunk-only cable traversal, discovers producer/consumer contracts and allocates a per-tick energy budget.
- `IEnergyNetworkProducer` and `IEnergyNetworkConsumer` are the current cross-machine contracts.
- `PressBlockEntity` owns press input inventory, local energy buffer, recipe processing/progress, menu data, persistence and cable interaction.
- `PressRecipe` and `PressRecipeSerializer` implement the dedicated press recipe type.
- `PressMenu`, `PressScreen`, `CoalGeneratorMenu` and `CoalGeneratorScreen` are the menu/client presentation boundary.
- `TransportPipeBlock` currently represents the fluid, gas and item pipe blocks; do not infer that their transport mechanics are implemented merely because the blocks are registered.

The energy producer/consumer contract is a proven architectural example in this repository. The machine block entities still combine multiple concerns, making them candidates for later composition pilots after their behavior is characterized.

### Enchantments and combat

- The 295-entry JSON file contains enchantment identity, display names, category, effect key, value curve, maximum level and negative/curse metadata.
- `ArconEnchantment` wraps each definition as a Forge enchantment and handles eligibility, compatibility and some generic effect behavior.
- `ArconEnchantmentEvents` contains event-driven gameplay behavior and a switch over effect keys.
- Specialized helpers include bow, crossbow, pickaxe and shears enchantment classes.
- `ArconDamageOverTimeEffect`, `ArconMobEffects`, bolt entity/renderer, and the Mixin package support additional combat interactions.

This is partially data-driven, not fully behavior-data-driven: values and labels are data, while many effect algorithms remain Java branches or specialized helpers. A new effect may still need code and tests.

### Weapons and attachments

- AK-47 item registration and model/texture resources are separate from the weapon attachment layout data.
- `WeaponAttachmentLayouts` loads JSON layout definitions and validates them into domain objects.
- The current bundled layout list explicitly loads the AK-47 layout.
- `assets/reference/ak47/ak47.bbmodel` is an editable Blockbench source model.
- The repository does not yet contain a general Blender-to-Minecraft or Blender-to-Unreal asset pipeline.

### Mobs and perception

- `ArconRunnerZombie` and `HostileMobBehaviorHandler` own custom hostile-mob behavior.
- `MobHearingHandler` records sound stimuli and attaches an investigation goal to monsters.
- The current hearing implementation is an event handler plus in-memory stimulus maps; it is not yet a general perception service for all future NPC/AI systems.

### Client, networking and compatibility

- Client-specific screens/rendering and client events are in the main package today.
- `ArconNetwork` defines the current Forge SimpleChannel and packet handling.
- Mixins are declared in `src/main/resources/metalcore.mixins.json`; client-only mixins are listed separately from common mixins.
- JEI integration is under `compat/jei`; JEI dependencies are `compileOnly`, so this is an optional integration rather than a required bundled library.

## 6. Asset and creator workflow

Current authored visual inputs are split between:
- `assets/reference/**`: individual reference PNGs and the AK-47 Blockbench model.
- `assets/texture_packs/**`: several source texture ZIP archives.
- `assets/claude_armor/**`: the armor overlay archive.
- `scripts/claude_armor.py`, `claude_texture_packs.py`, `claude_full_texture_pack.py`, and `texture_overlays.py`: archive inspection, intake and overlay logic.

The generated Minecraft assets are outputs. The original ZIPs and reference files are the inputs to preserve.

Not yet present as a general workflow:
- a standard asset manifest for every model/texture with source, author, license, version and target platforms;
- a repeatable export contract for Blender sources to Minecraft and Unreal;
- common scale, origin, pivot, material, animation, collision and LOD conventions;
- automated checks for missing model/texture references across large asset collections;
- a defined location/backup strategy for large editable `.blend` source projects.

The current tree has one `.bbmodel` source, not a reusable multi-platform 3D asset library.

## 7. Tests and verification

The repository has 18 Python unittest modules. They cover catalogue integrity, generated resources, creative inventory/tab contracts, equipment, enchantments, energy-network contracts, industrial blocks/press, mob behavior contracts, attachment layouts, texture overlays/archives, AK-47 display constraints and packaged-JAR validation.

The CI workflow runs:
1. Python dependency installation and archive inspection.
2. Python unit tests.
3. Catalogue/resource generation.
4. Gradle 8.1.1 setup and Forge build.
5. Packaged JAR validation.
6. Dedicated Forge server startup smoke test until the server reaches its ready state.
7. SHA-256 creation and artifact upload.

This pipeline does not automate Minecraft client visual QA or real in-world interaction tests. A server reaching the ready state proves startup, not that every GUI, recipe, model, transport system or mechanic behaves correctly in a client world.

There is no Gradle Wrapper in the inspected tree. Local build instructions must not assume `./gradlew` exists.

## 8. Documentation and workflow drift

The inspected files disagree about the current milestone:
- `build.gradle` and `.github/workflows/build.yml` identify version 0.6.1.
- `AGENTS.md` still describes an older 0.5.8 milestone and old active PR/branch state.
- `README.md` still identifies itself as Arcon 0.5.0 and points to an old artifact.

This is documentation drift, not a reason to silently rewrite historical notes. Reconcile it in a separate documentation-only task after checking which instructions remain valid and which should be retained as history.

The workflow's push trigger lists specific historical branches rather than every feature branch. Pull-request events are configured separately and are the expected CI path for newly named architecture branches. Confirm the actual PR workflow run before relying on it.

## 9. Dependency map — current observed direction

```text
Authored catalogue rows + enchantment JSON + source archives/reference assets
                           |
                           v
                Python generation / validation
                    |                 |
                    v                 v
          GeneratedCatalog.java   Generated resources
                    |                 |
                    +--------+--------+
                             |
                             v
                    Gradle / Forge build
                             |
                             v
                         Mod JAR

Forge startup
  -> Mod registries
       -> GeneratedCatalog lookups
       -> Items / Blocks / BlockEntities / Entities
       -> Enchantments / Menus / Recipe serializers / Creative tabs
  -> Attachment JSON loader
  -> Network channel

Energy gameplay
  Generator --producer contract--> EnergyNetworkManager
  Energy cable --network adapter--> EnergyNetworkManager
  Press --consumer contract-------> EnergyNetworkManager
  Press -> recipe + inventory + local energy buffer

Combat gameplay
  Enchantment JSON -> ModEnchantments -> ArconEnchantment
                                      -> ArconEnchantmentEvents
                                      -> specialized effect helpers / Mixins

Presentation
  Registry IDs + localization + model/texture resources
      -> Creative tabs / menus / screens / renderers / JEI
```

This diagram is a simplified map of the inspected code, not a complete runtime call graph.

## 10. Risks and opportunities (not yet defects)

1. **Generator concentration:** one large script owns data, validation, Java generation, JSON resources and textures. Split only behind output-equivalence tests.
2. **Registration multiplication:** one material fans out into many item registrations and associated assets. Evaluate representation per family; do not mass-convert registry objects without stack identity, recipe, save/load, rendering and compatibility tests.
3. **Presentation coupling:** creative tabs directly iterate catalogues and suffix conventions. Future discovery/search/navigation should not require every gameplay class to know UI organization.
4. **Machine responsibility concentration:** press and generator block entities combine several concerns. Pilot small composition boundaries without introducing a universal base class.
5. **Energy scan cost:** cable BFS occurs on network queries. This is a possible future profiling target, not a measured bottleneck; preserve loaded-chunk-only behavior.
6. **Effect-key branching:** enchantment values are data-driven but effect implementations are code-driven. New behavior should be isolated behind focused effect handlers/contracts only when a real need is established.
7. **Asset provenance and portability:** source ZIPs and one Blockbench model exist, but no general source-asset metadata/export pipeline exists.
8. **Persistence migration:** generator NBT already has a logic version and legacy conversion. This should become a reusable testing pattern before changing other machine save formats.
9. **Documentation drift:** README and AGENTS.md are aligned with the 0.6.1 project/workflow state.
10. **Verification boundary:** automated CI cannot replace client/world QA; keep those statuses separate in every handoff.

## 11. Recommended next implementation order

This map is the completed inventory block. It does not authorize or implement a runtime refactor.

1. Reconcile the current documentation instructions and milestone metadata in a separate small docs-only block, preserving historical records.
2. Define a catalogue data schema and migration/ID policy before extracting any roster from the generator.
3. Pilot extraction of one low-risk catalogue family into an authored data file; compare generated Java/resources byte-for-byte or through stable semantic snapshots.
4. Decompose the generator into loader, validator, domain model and output writers only after the pilot proves a safe boundary.
5. Add an identity/localization regression proving that display-name edits do not change registry IDs.
6. Establish an asset manifest and a single representative model/texture import-export pilot.
7. Use the press energy buffer as the first machine composition pilot after capturing its current behavior and persistence fixtures.

Do not start item 2 until this inventory is reviewed and the first block's documentation/verification is reported. No Java, gameplay, registry, recipe, texture or model content was changed by this map.


## 12. Snapshot validity and current branch boundary — 2026-12-29

The inventory above was originally inspected on 2026-12-27 on `architecture/arcon-flexible-foundation`. Its repository counts, source paths, and implementation descriptions are a historical baseline, not a verified inventory of the current enchantment branch. Do not use the historical counts as current facts or assume every path/status is unchanged.

Current verified branch context:
- Branch: `feature/arcon-axe-enchantments`.
- Draft PR: [#89](https://github.com/moonlord4212-del/MetalCoreV1/pull/89), based on `architecture/arcon-unified-content-pipeline`; keep open and unmerged until the user explicitly approves.
- Current code head before this documentation note: `260057092dc511fd732e4ae4fb46a7d862a79d0a`.
- The active Arcon enchantment catalogue has 36 entries. 34 have runtime implementations; `double_hook` and `sifting` remain intentionally data-only pending approved mechanics.
- Four reviewed melee effects — Berserk, Immobilization, Energy Wave, Thunder Blade — remain pending missing parameters. Do not invent values or activate them without approval.
- Bow/crossbow Arcon effects are deferred by the user. Their historical source records are retained, but they are excluded from active registration and active ranged mixin configuration. Vanilla bow/crossbow behavior must remain unchanged.
- The latest CI run for code head `260057092dc511fd732e4ae4fb46a7d862a79d0a` passed the Python suite, catalogue generation, Forge build, packaged-JAR validation and dedicated-server startup. This is not Minecraft client/world QA.

Before using this map to plan a structural refactor, re-inspect the current branch tree and update the inventory for the exact target commit. Keep historical snapshots labelled rather than silently rewriting their original inspection context.
