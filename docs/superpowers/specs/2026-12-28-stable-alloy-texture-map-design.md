# Stable-ID alloy texture source map — Design

**Date:** 2026-12-28  
**Status:** Implemented in draft PR #86; automated verification passed on code head `6efe953283f1554d8f1829c98e9fe8c422df210c` (workflow run #890). Minecraft client/world QA remains pending.

## Intent

Make the 250 supplied alloy texture files resolve to Arcon alloy registry IDs without using Russian or English display names as lookup keys. A cosmetic localization edit must not break texture generation or redirect a texture to another registered alloy.

## Current behavior

`scripts/texture_overlays.py::_build_alloy_mapping()` reads `spisok.txt` from the pinned alloy texture archive. It resolves tier-one components through each metal's Russian display name and tier-two components through generated Russian alloy names. It then matches the resulting stable component IDs against the current alloy compositions.

This preserves the current texture bytes, but makes localization text part of the build-time identity contract. Renaming a metal or alloy can cause an otherwise valid archive to fail mapping.

## Approaches considered

1. **Keep the parser and add more aliases to catalogue entries.** This avoids changing the archive, but mixes legacy archive labels into material and alloy records and still requires maintaining aliases alongside content.
2. **Add a versioned explicit source-to-registry map.** Selected. Store the 250 source filenames and their exact existing alloy registry IDs in a separate catalogue file. Validate it strictly against the pinned archive and current alloy IDs. Runtime texture generation no longer interprets localized labels.
3. **Rename or rebuild the supplied texture archive.** Rejected because it would alter an approved source asset and its provenance when the required correction is only in the mapping layer.

## Design

Add `src/main/resources/data/metalcore/catalog/alloy_texture_sources.json` with schema version 1. Its root owns the pinned alloy archive SHA-256 and 250 entries; each entry contains only `source` (for example `alloy_001.png`) and `alloy_id` (the exact current registry ID).

The mapping is generated once from the existing, currently verified parser before that parser is removed from the runtime path. The extracted mapping must match all 250 existing mappings exactly. The manifest then becomes the canonical owner of the source-file-to-registry-ID relationship.

At build time, validate:
- exact root and entry fields, schema version and catalogue name;
- the declared archive SHA-256 equals the pinned archive SHA;
- exact source roster `alloy_001.png` through `alloy_250.png`, with no duplicates or omissions;
- every alloy ID exists exactly once in the current 250-entry catalogue;
- the mapped ID set equals the current alloy ID set.

Keep checking the archive's exact file roster and pinned bytes. `spisok.txt` remains inside the source archive for provenance, but its localized contents are no longer parsed during normal generation.

## Goals

- Preserve all 250 current source-file-to-registry-ID assignments exactly.
- Preserve all texture bytes and generated destinations.
- Make RU/EN display-name changes irrelevant to texture mapping.
- Fail clearly if the archive, manifest, or alloy registry roster drifts without an explicit update.
- Keep this isolated to the texture overlay pipeline.

## Non-goals

- No changes to alloy IDs, compositions, names, families, colors, tiers, recipes, registry registrations, or balance.
- No changes to the supplied ZIP archive or any PNG bytes.
- No change to metal or alloy catalogue schemas.
- No generator decomposition or texture redesign.
- No press, energy-network, machine, save-format, or runtime Java changes.

## Verification

TDD coverage will prove exact 250-entry mapping validation, localization independence, malformed-manifest rejection, exact archive roster checks, and byte-for-byte texture preservation. CI must pass unit tests, resource generation, Forge build, packaged-JAR validation and dedicated-server startup. Minecraft client/world QA remains separate.
