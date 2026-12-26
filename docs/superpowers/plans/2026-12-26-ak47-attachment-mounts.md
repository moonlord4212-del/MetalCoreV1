# AK-47 Attachment Mount Points Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reusable weapon attachment layout API and data-driven mount points for the current AK-47 model.

**Architecture:** A typed Java API loads bundled per-weapon JSON layouts. The AK-47 layout stores mount transforms in the same Blockbench pixel coordinate space as the current model. This block does not implement attachment items or rendering.

**Tech Stack:** Java 17, Minecraft 1.20.1, Forge 47.2.0, Gson, Python unittest.

**Spec:** docs/superpowers/specs/2026-12-26-ak47-attachment-mounts-design.md

## Global Constraints
- Preserve the current AK-47 geometry, 32×32 texture, display transforms, and registry ID.
- Use Minecraft 1.20.1 / Forge 47.2.0 / Java 17.
- Keep all changes on feature/arcon-0.5.5-ak47-attachment-mounts; base is feature/arcon-0.5.5-ak47-display.
- Do not merge any pull request without explicit approval.
- Do not add attachment textures or visible model geometry in this block.

## Review Focus
- Unknown attachment family in JSON must fail clearly.
- Duplicate mount IDs must be rejected.
- Non-finite position or rotation values must be rejected.
- A side slot occupied by a laser must not block a flashlight on the other side.
- A second laser or second flashlight must be rejected even when another compatible side point remains free.

---

### Task 1: Shared layout API and AK-47 mount-point data

**Files:**
- Create: src/main/java/com/metalcore/AttachmentFamily.java
- Create: src/main/java/com/metalcore/AttachmentMountPoint.java
- Create: src/main/java/com/metalcore/WeaponAttachmentLayout.java
- Create: src/main/java/com/metalcore/WeaponAttachmentLayouts.java
- Create: src/main/resources/data/metalcore/weapon_attachments/ak47.json
- Create: tests/test_attachment_layouts.py
- Modify: scripts/validate_mod.py
- Modify: tests/test_validate_mod.py

**Interfaces:**
- AttachmentFamily: enum of supported module families.
- AttachmentMountPoint: immutable mount ID, accepted family set, position, and rotation.
- WeaponAttachmentLayout: immutable weapon ID and mount list; validates unique mount IDs and one installed module per family.
- WeaponAttachmentLayouts.get(String weaponId): returns the bundled typed layout or throws a descriptive exception.

**Steps:**
- [ ] Write Python tests for the AK-47 JSON layout, required mount IDs, coordinate shape, allowed families, and uniqueness rules.
- [ ] Run the focused tests and verify they fail because the layout resource/API is absent.
- [ ] Add the JSON layout using the approved eight mount IDs and model-space transforms.
- [ ] Implement the typed Java API and bundled layout loader.
- [ ] Extend packaged-JAR validation to require and parse the AK-47 layout resource.
- [ ] Run focused tests, the complete Python unittest suite, catalogue generation, Forge build, packaged-JAR validation, and dedicated-server smoke test.
- [ ] Commit this task and report branch/PR, CI evidence, artifact/checksum, and in-game QA boundary.

## Scope boundary
Do not add attachment items, attachment rendering, optics behavior, laser/flashlight effects, firing mechanics, suppressor sound logic, or bayonet attacks. Those are separate future blocks consuming this API.
