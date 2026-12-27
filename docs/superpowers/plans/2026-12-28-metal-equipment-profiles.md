# Metal equipment profiles — implementation plan

> Keep the PR draft and unmerged. Work test-first; preserve every existing gameplay value.

## Task 1 — characterize current behavior and add RED tests

1. Add tests for the existing 99-metal roster and a test-only transcription of the current Java profile rules:
   - exact harvest levels from the current stone/iron/diamond sets;
   - aluminum profile;
   - six-metal advanced profile;
   - six-metal top profile;
   - Java `String.hashCode()` fallback values for all remaining metals.
2. Add tests for the new loader contract: exact schema/root fields, exact profile/assignment fields, stable unique IDs, all 99 metal assignments exactly once, known profile references, no unused profiles, numeric ranges and four defense values.
3. Add order-independence and reassignment tests proving that the assigned profile, not list position or the metal string hash, determines stats.
4. Run the focused tests before implementation and record the expected RED result.

## Task 2 — author the explicit profile source

1. Create `metal_equipment.json` schema v1 with shared named profiles and explicit assignments for all 99 current IDs.
2. Transcribe the existing Java behavior exactly; do not rebalance or infer new values.
3. Confirm each old metal resolves to the same full stat tuple and harvest level.

## Task 3 — connect the generator

1. Add `load_metal_equipment_catalogue(path=None)` with strict family-specific validation.
2. Replace Python's duplicated harvest-tier sets with the validated profile assignment's `harvest_level`.
3. Include resolved equipment profiles in the in-memory metal catalogue.
4. Generate a Java immutable lookup map keyed by metal ID, with typed fields for all armor/tool properties.
5. Keep all other generated outputs unchanged.

## Task 4 — simplify the Forge adapter

1. Replace the Java hash formula and special-case ID groups with a lookup in `GeneratedCatalog.METAL_EQUIPMENT`.
2. Preserve ArmorMaterial and Tier behavior, repair ingredients, armor names, and per-slot durability/defense.
3. Fail clearly if a registered metal has no generated profile; do not invent defaults.

## Final verification

- Focused tests and complete Python test suite.
- Full catalogue/resource generation.
- Forge Gradle build.
- Packaged JAR validation.
- Dedicated Forge server startup smoke test.
- Inspect generated Java and JAR to confirm all 99 mappings are present.
- Record exact branch, PR, commit and CI run.
- State separately that Minecraft client/world QA and performance profiling were not performed.
