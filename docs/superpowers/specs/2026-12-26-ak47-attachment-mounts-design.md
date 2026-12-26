# AK-47 Attachment Mount Points — Design

## Intent
Create the reusable, weapon-independent foundation for attachment mounting points, then define the physical mounting layout for the existing Arcon AK-47 model. This block prepares later attachment items and rendering without implementing installation UI or weapon behavior.

## Goals
- Represent a weapon layout as named mounting points with a type, model-space transform, and accepted attachment families.
- Keep the attachment API independent of AK-47-specific IDs so future weapons can reuse compatible modules.
- Define AK-47 mounting points against the current Blockbench/Minecraft model coordinate system.
- Allow one laser and one flashlight simultaneously on separate side rails; prevent duplicate modules of the same family.
- Cover optic, magazine, stock, barrel, muzzle, side utility and underbarrel/foregrip positions.

## Non-goals
- No attachment inventory items, custom 3D attachment models, textures, or custom renderer in this block.
- No install/remove interaction, firing, recoil, range, zoom, laser beam, flashlight illumination, suppressor sound attenuation, or bayonet melee behavior.
- No changes to the existing AK-47 geometry, texture, display transforms, or registry identity.

## Approaches
1. Add marker cubes to the AK-47 model. Rejected: it pollutes the visible geometry and binds the system to one model file.
2. Hardcode AK-47 coordinates in Java. Rejected: each future weapon would require code changes and layout tests would be brittle.
3. Use a shared Java layout API with a bundled JSON layout per weapon. Selected: weapon layouts are data; Java provides typed parsing/validation and later attachment code can consume the same interface.

## Coordinate and layout rules
- Mount positions use the existing Blockbench model-space pixel coordinates (same axes and origin as the current AK-47 Blockbench source and exported model); renderers will convert to Minecraft model units later.
- Mount transforms are position plus Euler rotation in degrees.
- AK-47 mount IDs: optic_top, side_left, side_right, magazine_well, stock_socket, barrel_socket, muzzle, underbarrel_rail.
- The two side rails accept laser and flashlight; a weapon configuration may contain at most one attachment from each family, so one laser plus one flashlight is valid but duplicates are not.
- Magazine, stock, barrel, muzzle and optic each have one dedicated point.
- The underbarrel point supports a foregrip only in this block. Do not assign a bayonet point to the AK-47 until its compatibility is explicitly decided.
- Camouflage remains a cosmetic finish, not a mounting point.

## Acceptance
- Layout JSON parses and validates.
- IDs are unique, transforms finite, accepted families known, and point count/required IDs match the approved AK-47 layout.
- Tests verify the laser/flashlight coexistence and same-family duplicate rejection rule.
- Forge compilation and packaged-JAR validation pass. Actual in-game attachment rendering is not claimed by this block.
