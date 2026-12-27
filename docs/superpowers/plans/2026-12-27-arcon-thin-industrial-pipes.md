# Arcon Thin Industrial Pipes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace full-cube industrial wires and pipes with the supplied thin models and directional connection states.

**Architecture:** Keep `EnergyCableBlock` specialized for rear-only generator connections. Add one reusable `TransportPipeBlock` for fluid, gas and item pipes, with matching Forge capability checks and a gas opt-in interface. Generate the archive-derived models and blockstates through the existing catalogue generator, rewriting the namespace to `metalcore`.

**Tech Stack:** Minecraft 1.20.1, Forge 47.2.0, Java 17, Python unittest, generated JSON resources.

**Spec:** `docs/superpowers/specs/2026-12-27-arcon-thin-industrial-pipes-design.md`

## Global Constraints
- Mod ID remains `metalcore`; Java package remains `com.metalcore`.
- Do not add transport mechanics or connect non-energy pipes to the coal generator.
- Keep generated assets reproducible through `scripts/generate_catalog.py`.
- Do not merge the PR without explicit user approval.

## Review Focus
- Removing a pipe or machine must clear the neighbor's matching directional property.
- A pipe must not connect to a different pipe type.
- Fluid and item pipes must not connect to machines lacking the matching capability.
- Gas pipes connect only to an explicit gas-capable machine.
- The coal generator remains connected only through the rear-facing energy cable.

---

### Task 1: Archive-derived models, directional pipe blocks, and regression tests

**Files:**
- Modify: `src/main/java/com/metalcore/EnergyCableBlock.java`
- Create: `src/main/java/com/metalcore/TransportPipeBlock.java`
- Modify: `src/main/java/com/metalcore/ModBlocks.java`
- Modify: `scripts/generate_catalog.py`
- Modify: `tests/test_industrial_blocks.py`
- Add source textures: `assets/reference/industrial/*_joint.png`

**Interfaces:**
- `TransportPipeBlock(String networkId)` creates a pipe block for one of `fluid_pipe`, `gas_pipe`, `item_pipe`.
- `TransportPipeBlock.GasPipeConnectable` is the opt-in contract for gas-capable machine block entities.
- Each connection state is true only for the same pipe type or a neighbor block entity exposing the corresponding capability.

- [ ] Write the regression tests for archive-derived resources, directional state, collision geometry and machine capability matching.
- [ ] Run `python -m unittest tests.test_industrial_blocks -v`; expected: fail because the generated pipe models and generic pipe block do not exist yet.
- [ ] Implement the minimal Java and catalogue-generator changes. Use 4×4-pixel cable geometry and 6×6-pixel pipe geometry, centered at y=8.
- [ ] Run `python -m unittest discover -s tests -v`; expected: all tests pass.
- [ ] Run `python scripts/generate_catalog.py`; expected: resource generation completes and emits all four model/state sets.
- [ ] Run the Forge CI build, packaged-JAR validation and dedicated-server smoke test.
- [ ] Commit and open a draft PR; do not merge.

## Completion Criteria
- All 4 network blockstates contain the six directional multipart entries.
- All 4 core/arm/item models are present in generated resources and reference only `metalcore:`.
- All 4 joint textures are copied from the supplied source images.
- Energy cable keeps rear-only coal-generator connectivity.
- Pipes have six directional properties, thin collision/selection shapes, `noOcclusion()`, same-type network connections and capability-gated machine connections.
- CI tests, Forge build, JAR validation and dedicated server smoke test pass. Client-side appearance remains explicitly unverified until tested in Minecraft.
