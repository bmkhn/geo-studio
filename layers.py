"""On-demand Shortbread overlays and shaded relief from Terrarium DEM."""

import gzip
import math

from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPen, QPolygonF
from PySide6.QtWidgets import QCheckBox

from widgets import button, combo, label, row

AREAS = {"Philippines": (115, 4, 128, 22), "Palawan": (116.6, 6.8, 121.5, 12.65)}
OPTIONS = ["Borders and labels", "Places of interest", "Roads", "Terrain"]


def install(w, box):
    m = w.map
    area = combo([(name + " only", name) for name in AREAS])
    area.setCurrentIndex(int(w.settings.value("area", "Philippines") == "Palawan"))

    def home():
        m.region = area.currentData()
        w.settings.setValue("area", m.region)
        m.at = m.limits().center()
        m.zoom = 8 if m.satellite or m.region == "Palawan" else 6
        m.update()

    area.currentIndexChanged.connect(home)
    box.addWidget(label("REGION", "section"))
    home_btn = button("", home, "", "home", "Return to the regional overview")
    home_btn.setFixedWidth(40)
    box.addLayout(row(area, home_btn))
    home()
    box.addWidget(label("BASE MAP", "section"))
    box.addWidget(w.back)
    box.addWidget(label("OVERLAYS", "section"))

    def change(index, enabled):
        if enabled:
            m.layers.add(index)
        else:
            m.layers.discard(index)
        m.update()

    for i, title in enumerate(OPTIONS):
        cb = QCheckBox(title)
        cb.toggled.connect(lambda on, k=i: change(k, on))
        cb.setToolTip(
            "Online overlay · street basemap has built-in details. Use with Satellite or regional outlines."
        )
        box.addWidget(cb)
    box.addWidget(
        label(
            "Online layers. Zoom to level 14 for places. Street maps already include roads and labels.",
            "muted",
            True,
        )
    )


def url(key):
    kind, z, x, y = key.split("_")
    if kind == "relief":
        return (
            f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
        )
    return f"https://vector.openstreetmap.org/shortbread_v1/{z}/{x}/{y}.mvt"


def relief(data, z):
    import numpy as np

    im = QImage.fromData(data).convertToFormat(QImage.Format_RGBA8888)
    if im.isNull():
        raise ValueError("DEM unavailable")
    rgb = (
        np.frombuffer(im.bits(), dtype=np.uint8)
        .reshape(im.height(), im.width(), 4)
        .astype(float)
    )
    height = rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256 - 32768
    dy, dx = np.gradient(height, 152000 / (2**z))
    shade = np.clip((dx + dy) * 170, -120, 115)
    rgb[:, :, :3] = np.where(shade[:, :, None] > 0, 255, 0)
    rgb[:, :, 3] = abs(shade)
    return QImage(
        rgb.astype("uint8").tobytes(), im.width(), im.height(), QImage.Format_RGBA8888
    ).copy()


def vector(data, mask):
    from mapbox_vector_tile import decode
    from mapbox_vector_tile.Mapbox import vector_tile_pb2

    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    names = set()
    if mask & 1:
        names.update(("boundaries", "place_labels", "boundary_labels"))
    if mask & 2:
        names.add("pois")
    if mask & 4:
        names.add("streets")
    tile = vector_tile_pb2.tile.FromString(data)
    for i in reversed(range(len(tile.layers))):
        if tile.layers[i].name not in names:
            del tile.layers[i]
    layers = decode(tile.SerializeToString(), default_options={"y_coord_down": True})
    from PySide6.QtGui import QPainterPath

    paths = [QPainterPath() for _ in range(3)]
    labels = []
    for name in ("streets", "boundaries", "place_labels", "boundary_labels", "pois"):
        if name not in layers:
            continue
        k = 1 / layers[name]["extent"]
        for feature in layers[name]["features"]:
            props = feature["properties"]
            g = feature["geometry"]
            pts = g["coordinates"]
            if name in ("streets", "boundaries"):
                if props.get("rail"):
                    continue
                group = (
                    2
                    if name == "boundaries"
                    else int(
                        props.get("kind")
                        in ("motorway", "trunk", "primary", "secondary")
                    )
                )
                for line in [pts] if g["type"] == "LineString" else pts:
                    paths[group].addPolygon(
                        QPolygonF([QPointF(x * k, y * k) for x, y in line])
                    )
            elif g["type"] == "Point":
                text = props.get("name_en") or props.get("name")
                if text and 0 <= pts[0] * k < 1 and 0 <= pts[1] * k < 1:
                    labels.append((name == "pois", text, pts[0] * k, pts[1] * k))
    return paths, labels


def draw_vectors(p, tiles):
    from PySide6.QtGui import QTransform

    p.save()
    p.setBrush(Qt.NoBrush)
    pens = [
        QPen(QColor("#df7847"), 1.1),
        QPen(QColor("#ffac25"), 2.7),
        QPen(QColor("#a23daa"), 2, Qt.DashLine),
    ]
    for r, (paths, _) in tiles:
        tr = QTransform(r.width(), 0, 0, r.height(), r.left(), r.top())
        p.save()
        p.setClipRect(r, Qt.IntersectClip)
        for path, pen in zip(paths, pens):
            p.setPen(pen)
            p.drawPath(tr.map(path))
        p.restore()
    taken = []
    f = QFont("Segoe UI")
    f.setPixelSize(11)
    f.setBold(True)
    p.setFont(f)
    clip = p.clipBoundingRect()
    for poi in [False, True]:
        for rect, (_, labels) in tiles:
            for ispoi, text, x, y in labels:
                if ispoi != poi:
                    continue
                pt = QPointF(
                    rect.left() + x * rect.width(), rect.top() + y * rect.height()
                )
                if not clip.contains(pt):
                    continue
                width = p.fontMetrics().horizontalAdvance(text) + 10
                r = QRectF(pt.x() - width / 2, pt.y() - 9, width, 18)
                if not clip.contains(r) or any(t.intersects(r) for t in taken):
                    continue
                taken.append(r.adjusted(-15, -12, 15, 12))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#dc006c68" if poi else "#df22374d"))
                p.drawRoundedRect(r, 4, 4)
                p.setPen(Qt.white)
                p.drawText(r, Qt.AlignCenter, text)
    p.restore()


class Result(QObject):
    ready = Signal(str, object)


class Render(QRunnable):
    def __init__(self, key, data, result):
        super().__init__()
        self.key, self.data, self.result = key, data, result

    def run(self):
        try:
            kind, z, _, _ = self.key.split("_")
            im = (
                relief(self.data, int(z))
                if kind == "relief"
                else vector(self.data, int(kind[1:]))
            )
        except Exception:  # noqa: BLE001 - invalid remote tile
            im = None
        from shiboken6 import isValid

        if isValid(self.result):
            self.result.ready.emit(self.key, im)


def paint(m, p, extent, tr, keys):
    tiles = []
    mask = sum(1 << i for i in m.layers if i < 3 and (i != 1 or m.zoom >= 14))
    for prefix, maximum in [
        ("relief" if 3 in m.layers else "", 12),
        (f"v{mask}" if mask else "", 14),
    ]:
        if not prefix:
            continue
        z = min(maximum, int(m.zoom))
        n = 2**z
        for i in range(int(extent.left() * n), math.ceil(extent.right() * n)):
            for j in range(int(extent.top() * n), math.ceil(extent.bottom() * n)):
                key = f"{prefix}_{z}_{i}_{j}"
                keys.add(key)
                pix = m.tiles.get(key)
                if pix is None:
                    m.missing = True
                elif prefix.startswith("v"):
                    tiles.append((tr.mapRect(QRectF(i / n, j / n, 1 / n, 1 / n)), pix))
                else:
                    p.drawPixmap(
                        tr.mapRect(QRectF(i / n, j / n, 1 / n, 1 / n)),
                        pix,
                        QRectF(pix.rect()),
                    )

    if tiles:
        draw_vectors(p, tiles)
