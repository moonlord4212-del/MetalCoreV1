# Arcon enchantment target tags

Arcon enchantment applicability is defined by item tags, not by requiring an item to extend a particular vanilla item class.

The shared contract is implemented by `ArconEnchantmentTargets`. Both `ArconEnchantment.canEnchant` / enchanting-table eligibility and the runtime handlers use the same category tags.

## Categories

| Tag | Enchantment category | Vanilla items included |
|---|---|---|
| `metalcore:enchantable/armor` | `armor` | Leather, chainmail, iron, golden, diamond and netherite armor; turtle helmet |
| `metalcore:enchantable/shield` | `shield` | Shield |
| `metalcore:enchantable/melee` | `melee` | Vanilla swords, axes and trident |
| `metalcore:enchantable/pickaxe` | `pickaxe` | Vanilla pickaxes |
| `metalcore:enchantable/axe` | `axe` | Vanilla axes |
| `metalcore:enchantable/shovel` | `shovel` | Vanilla shovels |
| `metalcore:enchantable/hoe` | `hoe` | Vanilla hoes |
| `metalcore:enchantable/shears` | `shears` | Shears |
| `metalcore:enchantable/fishing_rod` | `fishing_rod` | Fishing rod |

All authored category tag files use `replace: false`, so additional data packs can extend them without replacing the vanilla entries. Existing Arcon metal equipment is added automatically by the catalogue generator to separate `metalcore:enchantable/arcon/<category>` tags.

## Adding an item from another mod

An add-on data pack can extend a category tag by placing a file at the matching path, for example:

`data/metalcore/tags/items/enchantable/pickaxe.json`

```json
{
  "replace": false,
  "values": [
    "examplemod:reinforced_drill"
  ]
}
```

The item then becomes eligible for Arcon pickaxe-category enchantments and their tag-aware runtime checks. It does not need to inherit from Minecraft's `PickaxeItem`. Existing Arcon metal pickaxes, axes, swords, armor, shovels and hoes are included automatically from the metal catalogue; they do not need a manually maintained list.

Choose categories deliberately. A firearm is not a melee weapon by default, and a drill is not automatically a pickaxe. New categories and their gameplay hooks require a separate design block.

## Compatibility notes

- Enchanting-table eligibility and runtime applicability must use `ArconEnchantmentTargets.matches`.
- Adding an item to a tag opts it into every existing enchantment in that category; it does not guarantee that every effect is meaningful for that item. Category-specific effect semantics must be reviewed when new content is introduced.
- Registry IDs and item tags are compatibility contracts. Cosmetic changes must not change them.
