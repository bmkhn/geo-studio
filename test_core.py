import tempfile
import unittest
from pathlib import Path

from studio_core import (
    GEOD,
    ZONES,
    Drawing,
    adjust,
    candidates,
    check,
    convert,
    export,
    inside,
    place,
    read,
)


class Conversion(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.path = self.folder / "survey.dxf"
        import ezdxf

        d = ezdxf.new("R2018", units=6)
        m = d.modelspace()
        m.add_point((500000, 0, 5))
        m.add_lwpolyline(
            [(500000, 1600000), (500010, 1600000), (500005, 1600010)], close=True
        )
        m.add_circle((500000, 1600000), 5)
        m.add_arc((500001, 1600001), 2, 10, 90)
        m.add_text("Station A").set_placement((500000, 1600000))
        m.add_solid([(0, 0), (0, 1), (1, 0)])
        d.saveas(self.path)
        self.data = read(self.path)
        self.items = place(self.data, 32651)

    def test_appearance(self):
        shape = self.items[1]
        shape.description = "Field note & control"
        shape.fill = "#37cfa5"
        shape.alpha = 153
        shape.width = 4.5
        for ext in ["kml", "kmz"]:
            out = self.folder / ("style." + ext)
            export(out, [shape])
            loaded = read(out).shapes[0]
            for prop in ["description", "fill", "alpha", "width"]:
                self.assertEqual(getattr(shape, prop), getattr(loaded, prop))

    def test_control(self):
        x, y, z = self.items[0].pts[0]
        self.assertAlmostEqual(x, 123, places=9)
        self.assertAlmostEqual(y, 0)
        self.assertEqual(z, 5)
        for code in ZONES:
            pts = convert([(121, 14, 9)], 4326, code)
            a, b, _ = convert(pts, code, 4326)[0]
            self.assertLess(GEOD.inv(121, 14, a, b)[2], 0.05, code)

    def test_ambiguous(self):
        choices = candidates(Drawing(self.data.shapes[1:]))
        self.assertIn(3123, choices)
        self.assertIn(25393, choices)
        self.assertIn(32651, choices)
        self.assertFalse(inside(0, 0))

    def test_local(self):
        shapes = place(Drawing(self.data.shapes[1:2]), None, 1, (121, 14))
        shape = shapes[0]
        before = shape.pts
        after = adjust(shapes, 20, -10, 90, 2)[0]
        self.assertEqual(shape.original, before)
        self.assertAlmostEqual(GEOD.inv(*after[0][:2], *after[1][:2])[2], 20, places=4)
        self.assertGreater(after[1][1], after[0][1])

    def test_roundtrip(self):
        self.assertEqual(len(self.items), 5, self.data.issues)
        self.assertTrue(any("Solid" in w for w in self.data.issues))
        self.assertEqual(
            [s.kind for s in self.items],
            ["POINT", "POLYGON", "POLYGON", "LINE", "TEXT"],
        )
        self.items[1].pts = adjust(self.items[1:2], 30, 10, 3, 1.1)[0]
        current = self.items
        for ext in ["kmz", "kml", "dxf"]:
            out = self.folder / ("edited." + ext)
            export(out, current)
            data = read(out)
            current = place(data, 32651) if ext == "dxf" else data.shapes
            self.assertEqual(len(current), 5, data.issues)
            for a, b in zip(self.items, current):
                self.assertEqual(len(a.pts), len(b.pts))
                for p, q in zip(a.pts, b.pts):
                    self.assertLess(GEOD.inv(*p[:2], *q[:2])[2], 0.001)
                    self.assertEqual(p[2], q[2])

    def test_protection(self):
        with self.assertRaises(ValueError):
            export(self.path, self.items)
        with self.assertRaises(ValueError):
            check([(400, 3, 4)])
        with self.assertRaises(ValueError):
            read(self.folder / "demo.dwg")
