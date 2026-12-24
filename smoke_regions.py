"""Check tile eligibility for each map source without sending network requests."""

import math
from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from viewport import Map, world

app = QApplication([])
m = Map()
m.resize(800, 750)


def paint():
    im = QImage(m.size(), QImage.Format_RGB32)
    p = QPainter(im)
    m.draw(p, QRectF(m.rect()))
    p.end()
    return im


for region, z in [("Philippines", 6), ("Palawan", 7)]:
    m.region = region
    m.at = m.limits().center()
    m.zoom = z
    m.satellite = False
    m.layers = set()
    m.online = True
    im = paint()
    rect = (
        m.projection().inverted()[0].mapRect(QRectF(m.rect())).intersected(m.limits())
    )
    n = 2**z
    total = (math.ceil(rect.right() * n) - int(rect.left() * n)) * (
        math.ceil(rect.bottom() * n) - int(rect.top() * n)
    )
    count = len(m.tiles.active)
    print(region, z, total, count)
    assert 0 < count < total
    assert m.boundary.contains(world(118.74, 9.77))
    assert not m.boundary.contains(world(116.9, 5.5))
    assert m.boundary.contains(world(120.99, 14.61)) == (region == "Philippines")
    assert m.boundary.contains(world(121.05, 11.1)) == False or region == "Philippines"
    Path(".work").mkdir(exist_ok=True)
    im.save(".work/" + region + ".png")
    for sat in [False, True]:
        m.satellite = sat
        m.layers = {0, 1, 2, 3}
        m.zoom = 10
        m.at = world(118.74, 9.77)
        paint()
        assert any(key.startswith("v") for key in m.tiles.active)
        assert any(key.startswith("relief") for key in m.tiles.active)
        for key in m.tiles.active:
            zoom, x, y = map(int, key.removesuffix(".png").split("_")[-3:])
            n = 2**zoom
            assert m.boundary.overlaps(QRectF(x / n, y / n, 1 / n, 1 / n))
        m.at = world(117, 11.6)
        m.zoom = 16
        paint()
        assert not m.tiles.active and m.empty_region
print("Region switch, coastlines, overlay filtering and empty views passed")
