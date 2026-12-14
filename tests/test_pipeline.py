"""Run with python -m unittest discover -s tests. No Blender or media required."""
import ast
import contextlib
import io
import json
import math
from pathlib import Path
import re
import struct
import tempfile
import unittest

import run
from work import join

ROOT = Path(__file__).resolve().parents[1]


class Timeline(unittest.TestCase):
    def test_full_timeline(self):
        spans = list(run.slices(0, run.FRAMES))
        self.assertEqual(spans, [(0, 651, "base"), (651, 970, "pursuit"), (970, 1584, "")])
        self.assertEqual([i for a, b, _ in spans for i in range(a, b)], list(range(1584)))
        for _, _, take in spans:
            for module in ("stage", "develop", "timing", "remap"):
                self.assertTrue((ROOT / take / "src" / (module + ".py")).is_file())

    def test_edit_reels_and_take_boundaries(self):
        self.assertEqual(list(run.slices(650, 652)), [(650, 651, "base"), (651, 652, "pursuit")])
        self.assertEqual(list(run.slices(969, 971)), [(969, 970, "pursuit"), (970, 971, "")])
        self.assertEqual(list(run.slices(826, 828)), [(826, 828, "pursuit")])
        self.assertEqual([(a, b) for a, b, _ in join.PARTS.values()], [(0, 827), (827, 1584)])
        self.assertEqual(join.SIZE, (3168, 1440))
        self.assertEqual(join.MASTER, "Blue-Meridian-silent.mp4")

    def test_sampling_plan(self):
        # Reading just the literal avoids starting a Blender job on import.
        tree = ast.parse((ROOT / "work/renderqueue.py").read_text("utf-8"))
        plans = next(ast.literal_eval(node.value) for node in tree.body
                     if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "plans")
        self.assertEqual([i for a, b, *_ in plans for i in range(a, b)], list(range(21, 1581)))

    def test_cli_bounds(self):
        self.assertEqual(run.parse(["frames", "21", "1580", "--cpu"]).indices, [21, 1580])
        self.assertTrue(run.parse(["smoke", "--cpu"]).cpu)
        self.assertEqual(run.parse(["render", "--start", "0", "--end", "0"]).end, 0)
        for options in (["frames", "20"], ["frames", "1581"], ["frames"],
                        ["render", "--end", "1584"], ["post", "--start", "20", "--end", "19"]):
            with self.subTest(options=options), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as reject:
                    run.parse(options)
                self.assertEqual(reject.exception.code, 2)

    def test_orbit_camera(self):
        rail = json.loads((ROOT / "src/shotrail.json").read_text("utf-8"))
        self.assertEqual(set(map(int, rail)), set(range(969, 1585)))
        for f, row in rail.items():
            self.assertEqual(len(row), 10, f)
            self.assertTrue(all(map(math.isfinite, row)), f)
            self.assertAlmostEqual(math.hypot(*row[3:7]), 1.0, places=5, msg=f)
            self.assertGreater(min(row[7:]), 0, f)
        for f in range(1556, 1584):
            self.assertAlmostEqual(rail[str(f)][7], rail["1556"][7], places=5)


class Distribution(unittest.TestCase):
    def test_packaged_sky(self):
        for name, size in (("eclipse", (6144, 1024)), ("interstellar", (3072, 1536))):
            with (ROOT / "space" / (name + ".png")).open("rb") as stream:
                header = stream.read(26)
            self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">IIBB", header[16:26]), (*size, 8, 6))

    def test_release_manifest(self):
        rows = (ROOT / "SHA256SUMS.txt").read_text("ascii").splitlines()
        names = {join.MASTER, "PG60_Blue.blend", "Dawn_Hangar.blend", "Dawn_Orbit.blend"}
        self.assertEqual(len(rows), 4)
        for row in rows:
            digest, name = row.split("  ")
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            names.remove(name)
        self.assertFalse(names)

    def test_export_rejects_incomplete_frames(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            with self.assertRaises(FileNotFoundError):
                join.preflight(path, 0, 1)
            (path / "finish").mkdir()
            (path / "finish/00000.png").write_bytes(b"invalid")
            with self.assertRaises(RuntimeError):
                join.preflight(path, 0, 1)

    def test_local_documentation_links(self):
        docs = [ROOT / "README.md", ROOT / "NOTICE.md", ROOT / "model/README.md",
                ROOT / "work/camera/README.md", *(ROOT / "docs").glob("*.md")]
        for page in docs:
            for dest in re.findall(r"\]\(([^)]+)\)", page.read_text("utf-8")):
                if dest.startswith(("https://", "#")):
                    continue
                target = (page.parent / dest.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(), f"{page.name} -> {dest}")


if __name__ == "__main__":
    unittest.main()
