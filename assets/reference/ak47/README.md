# AK-47 Blockbench source

The editable source model was supplied by the user on 2026-12-26.

- Source: `ak47.bbmodel` (Blockbench 4.5, Java Block model format).
- Geometry: 31 elements.
- Texture: embedded 32×32 PNG, extracted unchanged to the mod texture path.
- Minecraft export: `src/main/resources/assets/metalcore/models/item/ak47.json`.
- Texture destination: `src/main/resources/assets/metalcore/textures/item/ak47.png`.

Keep the Blockbench source and Minecraft export synchronized when the model changes.


## Arcon 0.5.5 held-display transforms

The current Minecraft export and this Blockbench source share these display transforms:

- Third-person right hand: rotation `[0, 0, 90]`, translation `[-1.87, -5.63, 0]`, scale `[0.6, 0.6, 0.6]`.
- First-person right hand: rotation `[0, 0, 0]`, translation `[-3.75, 1.25, 0]`, scale `[0.4, 0.4, 0.4]`.

The transforms align the pistol grip with the hand origin; third-person places the muzzle down and stock up, while first-person lays the rifle across the screen. The geometry and embedded texture are unchanged. These values passed automated tests and CI; actual Minecraft client visual confirmation is still pending. Do not treat this as the final reusable weapon template until user/Kent approves both views in-game.
