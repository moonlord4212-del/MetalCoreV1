# Arcon — unified content pipeline implementation plan

Spec: `docs/superpowers/specs/2026-12-28-arcon-unified-content-pipeline-design.md`

## Global constraints

- Preserve all existing registry IDs, recipe IDs, generated resources, asset bytes, compositions, colors, balance and save compatibility.
- Do not merge the PR.
- Keep the implementation incremental and test-first.
- Every task must end with a passing targeted test and the full relevant suite; final CI must include Forge build, JAR validation and dedicated-server startup.
- No client/world QA is available here; do not call the block complete until it is the only remaining task.

## Tasks

### Task 1 — Characterize the existing generation boundary
- Read current `AGENTS.md`, catalogue architecture docs and all affected generator/registration code.
- Add a deterministic baseline manifest test for existing generated resource paths and SHA-256 hashes, excluding known nondeterministic/volatile build metadata only when justified.
- Run the existing suite and generation to establish the baseline.
- Expected: existing tests pass and the manifest captures current resources without modifying source data.

### Task 2 — Shared content contract and loader
- Add versioned generic content source for simple items/static blocks and high-level metal/alloy profiles.
- Expand material forms, component composition, press/smelting recipes, optional ore worldgen and pixel textures into generic descriptors.
- Derive stable alloy IDs, RU/EN names and weighted colors from composition when omitted; verify component-order invariance and reject cycles.
- Add strict shared validation for schema, IDs, namespace/path, duplicate registry identities, supported content kinds, recipe dependencies and material forms.
- Add TDD cases for invalid schema, duplicate IDs, unresolved dependencies, unsupported kinds, deterministic source reordering and 7,000 alloy expansion.
- Expected: new tests fail before implementation and pass after; legacy loaders remain unchanged.

### Task 3 — Typed processors and deterministic generation
- Implement focused processors for generic item, static block, recipe and asset-manifest records.
- Resolve a dependency graph before writing resources; reject cycles and missing dependencies.
- Generate model/blockstate/localization/recipe resources and deterministic Java descriptors from the same canonical records.
- Generate standard pixel textures for declared material forms; imported user assets override generated fallbacks after the legacy texture packs are applied.
- Keep generated output paths stable and do not infer IDs from names or array positions.
- Expected: fixture content creates complete, internally consistent output; reordered input creates byte-identical output.

### Task 4 — Forge registration integration
- Consume the generated descriptor in `ModItems` and `ModBlocks` using existing DeferredRegister lifecycle.
- Keep specialized runtime classes and existing registrations intact.
- Ensure optional imported model assets can override generated fallback models without changing registry identity.
- Expected: Java compilation, registry-ID collision checks, and JAR validation pass; existing registrations are unchanged.

### Task 5 — Asset import contract
- Add manifest-driven import/copy for supported Minecraft JSON models and PNG textures.
- Validate source containment, file existence, extension, resource namespace/path, referenced texture existence and model JSON shape/PNG bytes.
- Preserve source asset files separately; do not rewrite user originals.
- Record provenance/license/version/scale/pivot where supplied; report unknown metadata rather than inventing it.
- Expected: fixture imports resolve, missing/corrupt assets fail clearly, originals remain byte-identical.

### Task 6 — Regression and scale verification
- Prove existing 99 metals, 24 minerals, 24 crystals and 250 alloys remain unchanged.
- Test deterministic processing with 7,000 generated alloy profiles (each producing an item and press recipe) without registering all of them in Minecraft during the test.
- Measure processor time and traced peak memory on repeatable synthetic input; record actual CI results, not estimates.
- Expected: bounded and deterministic processing; no legacy catalogue diffs.

### Task 7 — Final verification and delivery
- Run all Python tests, resource generation, Gradle Forge build, packaged-JAR validation, dedicated-server startup and artifact/checksum upload.
- Inspect final JAR for generated descriptors, recipes, models, textures and localization.
- Perform whole-branch review; fix Critical/Important findings with RED→GREEN tests.
- Open/update draft PR and record exact artifact, hashes and verification boundary.
- Expected: all automated checks green; only Minecraft client/world QA remains.
