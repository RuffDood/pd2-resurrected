"""The mod's own ground models (docs/contributions/ground-models.md): files, unit files and both index entries."""
import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import model_lod_records  # noqa: E402

HD = Path(__file__).resolve().parents[2] / "files/data/hd"


class GroundModelTests(unittest.TestCase):
    def test_own_ground_models_are_complete_and_indexed(self):
        """D2R draws nothing for a new model that lacks a file or an index entry; a drop's beam or glow is the loot filter's."""
        index = (HD / "model_lod_desc.bin").read_bytes()
        count, at = struct.unpack_from("<2i", index)
        models = {struct.unpack_from("<I", index, 4 + at + i * 44)[0] for i in range(count)}
        textures = {row["filename"] for row in json.loads((HD / "texture_desc_cache.json").read_bytes())}
        folders = [p for p in sorted((HD / "items/misc/pd2").iterdir()) if p.is_dir()]
        self.assertEqual(len(folders), 79)
        for folder in folders:
            name = folder.name
            path = f"data/hd/items/misc/pd2/{name}/{name}"
            with self.subTest(name):
                unit = json.loads((folder.parent / f"{name}.json").read_text("utf-8"))
                needs = unit["dependencies"]
                self.assertEqual(needs["models"], [{"path": path + ".model"}])
                self.assertEqual({t["path"] for t in needs["textures"]}, {f"{path}_{m}.texture" for m in ("alb", "nrm", "orm")})
                self.assertEqual(needs["particles"] + needs["objecteffects"], [])
                kinds = {c["type"] for e in unit["entities"] for c in e["components"]}
                self.assertEqual(kinds, {"UnitRootComponent", "SkeletonDefinitionComponent", "TransformDefinitionComponent",
                                         "ModelDefinitionComponent"})
                self.assertEqual({p.name for p in folder.iterdir()},
                                 {f"{name}_lod0.model"} | {f"{name}_{m}.texture" for m in ("alb", "nrm", "orm")})
                self.assertIn(model_lod_records.fnv1a(path + ".model"), models)
                self.assertLessEqual({t["path"] for t in needs["textures"]}, textures)


if __name__ == "__main__":
    unittest.main()
