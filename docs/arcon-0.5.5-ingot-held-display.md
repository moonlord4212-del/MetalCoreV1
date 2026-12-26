# Arcon 0.5.5 — ingot held-display correction

## Scope

This is block 1 of the user-approved 0.5.5 sequence. It changes only how generated ingot items are presented in first- and third-person views.

## Root cause

The catalogue generator emitted custom `firstperson_righthand`, `firstperson_lefthand`, and `thirdperson_righthand` display transforms for every ingot. Those explicit rotations overrode the vanilla `minecraft:item/generated` parent presentation and made the volumetric ingot appear edge-on in hand.

## Change

The generator no longer emits first-/third-person display overrides for ingots, allowing the vanilla item parent transforms to apply. Existing GUI, ground and fixed transforms remain unchanged. Texture, geometry, recipes, registry IDs and Creative-tab icon appearance are unchanged.

## Regression test

`test_ingot_held_views_inherit_vanilla_item_generated_transforms` checks that all four first-/third-person hand transforms are absent from the generated model and that the GUI rotation remains `[25, 0, 0]`.

- Test-first commit: `db8e7a131f0bfcc0db39e107fe469c9b9e259729`.
- The first CI run failed on the expected three existing hand-transform overrides, confirming the regression test detects the defect.
- Implementation commit: `5f1618bb70b4d6053550a787be8e71cd1ec6ee8a`.
- Final CI verification is pending; this block is not complete until the full suite, Forge build, packaged-JAR validation and dedicated-server smoke test pass. Minecraft client visual confirmation is still required.
