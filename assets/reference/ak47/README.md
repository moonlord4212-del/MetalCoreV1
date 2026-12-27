# AK-47 Blockbench source

The editable source model was supplied by the user on 2026-12-26.

- Source: `ak47.bbmodel` (Blockbench 4.5, Java Block model format).
- Geometry: 31 elements.
- Texture: embedded 32×32 PNG, extracted unchanged to the mod texture path.
- Minecraft export: `src/main/resources/assets/metalcore/models/item/ak47.json`.
- Texture destination: `src/main/resources/assets/metalcore/textures/item/ak47.png`.

Keep the Blockbench source and Minecraft export synchronized when the model changes.


## Current held-display transforms (Arcon 0.5.9 QA)

The current Minecraft export and Blockbench source share these exact display transforms:

- Third-person right hand: rotation `[90, 0, 90]`, translation `[0, -5.628103136663823, 1.874953754865575]`, scale `[0.6, 0.6, 0.6]`.
- First-person right hand: rotation `[0, -55, 0]`, translation `[-3.2281473405437806, 1.874953754865575, -4.610272189867457]`, scale `[0.6, 0.6, 0.6]`.

The user-supplied first-person in-game reference from 2026-12-27 shows the intended forward three-quarter view; these first-person transforms are already in place and should not be changed without a new reference. The third-person transform turns the model off its flat side and points the muzzle down; automated transform math and grip-origin checks pass, but an in-game third-person screenshot is still required for visual confirmation.

The 31-element geometry and embedded 32×32 texture are unchanged. The Minecraft JSON and Blockbench display transforms are kept identical. Do not treat this as the final reusable weapon template until the user/Kent approves both views in-game.
