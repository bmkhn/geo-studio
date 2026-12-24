"""Geometry in normalized Web Mercator. Keep only the selected region in memory."""

import gzip
from pathlib import Path

import shapely as geo
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath, QPolygonF


class Boundary:
    def __init__(self, name):
        if name not in ("Palawan", "Philippines"):
            raise ValueError("Unknown map region")
        self.name = name
        path = Path(__file__).with_name(name + ".wkb.gz")
        self.geometry = geo.from_wkb(gzip.decompress(path.read_bytes()))
        geo.prepare(self.geometry)
        a, b, c, d = self.geometry.bounds
        self.bounds = QRectF(a, b, c - a, d - b)
        self.tree = geo.STRtree(geo.get_parts(self.geometry))
        self.key = None
        self.path = None

    def contains(self, point):
        return bool(geo.intersects_xy(self.geometry, point.x(), point.y()))

    def overlaps(self, rect):
        if rect.isEmpty():
            return False
        return bool(
            len(self.tree.query(geo.box(*rect.getCoords()), predicate="intersects"))
        )

    def tiles(self, extent, z):
        import math

        n = 2**z
        for x in range(int(extent.left() * n), math.ceil(extent.right() * n)):
            for y in range(int(extent.top() * n), math.ceil(extent.bottom() * n)):
                rect = QRectF(x / n, y / n, 1 / n, 1 / n)
                if self.overlaps(rect.intersected(extent)):
                    yield x, y

    def clip(self, extent, tr):
        from PySide6.QtGui import QTransform

        scale = tr.m11()
        if (
            self.key is not None
            and self.key[0] == scale
            and self.key[1].contains(extent)
        ):
            return QTransform.fromTranslate(
                tr.dx() - self.key[2], tr.dy() - self.key[3]
            ).map(self.path)
        margin = 128 / scale
        extent = extent.adjusted(-margin, -margin, margin, margin)
        key = (scale, extent, tr.dx(), tr.dy())
        path = QPainterPath()
        if self.overlaps(extent):
            if len(
                self.tree.query(geo.box(*extent.getCoords()), predicate="covered_by")
            ):
                path.addRect(tr.mapRect(extent))
            else:
                view = geo.clip_by_rect(self.geometry, *extent.getCoords())
                # Subpixel simplification only for painting. Tile queries use the full mask.
                if tr.m11() < 1e7:
                    view = view.simplify(0.15 / tr.m11(), preserve_topology=False)
                for part in geo.get_parts(view):
                    if part.geom_type != "Polygon":
                        continue
                    for ring in (part.exterior, *part.interiors):
                        path.addPolygon(
                            tr.map(QPolygonF([QPointF(x, y) for x, y in ring.coords]))
                        )
                        path.closeSubpath()
        self.key, self.path = key, path
        return path
