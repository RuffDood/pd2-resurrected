# Ground models for the mod's own items

D2R draws a dropped item from a 3D model, not from its icon. Before this contribution, 79 of the mod's items borrowed one of
D2R's models: every map dropped as a scroll, Lilith's Mirror as a key, the Horadrim Scarab as a chipped topaz. Each now has a
model that matches its own icon.

## Contents and attribution

| Asset | Location below `files/data/hd/` | Notes |
| --- | --- | --- |
| 40 map models (`m01`-`m40`) | `items/misc/pd2/cartoicon_<colour>_NN/` | One per map icon in use; the 20 spare icons have none |
| 39 other items | `items/misc/pd2/<icon name>/` | Orbs, shards, infusions, boss materials, boxes, Horadrim Scarab, Vial of Lightsong, Lilith's Mirror |
| Unit files | `items/misc/pd2/<icon name>.json` | One model each; no particles, lights or effects |
| Index entries | `model_lod_desc.bin`, `texture_desc_cache.json` | 79 and 237 added; existing entries unchanged |

Each folder holds one `_lod0.model` (up to 7,148 triangles for the Mirror, 1,500 or fewer for the others) and three textures.

Modelling and texturing: **RuffnecKk**, made with Blender and AI-assisted scripts.

What they are made from:

- **Shape and colour** come from the item icons already in this repository. They carry the origin of those icons, so they are
  not covered by the repository's MIT license.
- **The model files** use D2R's `mephisto_key` model as their container, with its mesh and texture links replaced. Its
  material settings and export metadata are still Blizzard's.
- **The unit files** are edited copies of D2R's own for dropped items, including its drop animations.

## Adding one

A new model needs its unit file, `_lod0.model` and textures, plus an entry in both indexes. Without the entries D2R loads the
model and draws nothing. `tools/tests/test_ground_models.py` checks all of it, and holds the expected number of models.
