import base64

from PySide6.QtCore import QThreadPool

import layers
from boundary import Boundary

"""North-up Web Mercator viewport. Metric editing lives in studio_core."""

import math
import time
from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPixmap,
    QPolygonF,
    QTransform,
)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import QWidget

from studio_core import GEOD, adjust, bounds

CREDIT = "© OpenStreetMap contributors · openstreetmap.org/copyright"
LAND = "NAMRIA / PSA / OCHA · geoBoundaries"
INK = "#142f40"
TEAL = "#007b72"


def world(x, y, *_):
    return QPointF(
        (x + 180) / 360,
        (1 - math.asinh(math.tan(math.radians(max(-85.051, min(85.051, y))))) / math.pi)
        / 2,
    )


def degrees(p):
    return p.x() * 360 - 180, math.degrees(
        math.atan(math.sinh(math.pi * (1 - 2 * min(1, max(0, p.y())))))
    )


def font(size, bold=False):
    f = QFont("Segoe UI")
    f.setPixelSize(round(size))
    f.setBold(bold)
    return f


def badge(p, x, y, text, bg="white", fg=INK):
    p.setFont(font(12, True))
    r = QRectF(x, y, p.fontMetrics().horizontalAdvance(text) + 20, 26)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(bg))
    p.drawRoundedRect(r, 5, 5)
    p.setPen(QColor(fg))
    p.drawText(r, Qt.AlignCenter, text)


def scale_bar(p, rect, metres, u=1):
    target = min(rect.width() * 0.26, 160 * u) * metres
    base = 10 ** math.floor(math.log10(target))
    n = max(i * base for i in (1, 2, 5) if i * base <= target)
    w = n / metres
    x, y = rect.left() + 18 * u, rect.bottom() - 22 * u
    p.fillRect(
        QRectF(x - 8 * u, y - 26 * u, max(w, 62 * u) + 16 * u, 36 * u),
        QColor(255, 255, 255, 230),
    )
    p.setFont(font(12 * u, True))
    p.setPen(QColor(INK))
    p.drawText(QPointF(x, y - 7 * u), f"{n / 1000:g} km" if n >= 1000 else f"{n:g} m")
    p.fillRect(QRectF(x, y, w, 4 * u), QColor(INK))
    p.fillRect(QRectF(x + w / 2, y, w / 2, 4 * u), QColor(TEAL))


SAT = "ESA WorldCover 2021 · Sentinel-2 · CC BY 4.0"


def tile_url(key):
    if key.startswith("sat_"):
        z, x, y = key[4:-4].split("_")
        return f"https://wmts.terrascope.be/?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=esa-worldcover-s2rgbnir-10m-2021-v2_tcc&STYLE=default&FORMAT=image/png&TILEMATRIXSET=EPSG:3857&TIME=2021-01-01&TILEMATRIX={z}&TILECOL={x}&TILEROW={y}"
    return "https://tile.openstreetmap.org/" + key.replace("_", "/")


class Tiles:
    def __init__(self, view):
        self.view = view
        self.result = layers.Result(view)
        self.result.ready.connect(self.rendered)
        self.net = QNetworkAccessManager(view)
        self.cache = (
            Path(QStandardPaths.writableLocation(QStandardPaths.CacheLocation))
            / "streets"
        )
        self.cache.mkdir(parents=True, exist_ok=True)
        self.memory = OrderedDict()
        self.pending = set()
        self.requests = {}
        self.failed = {}
        self.active = set()
        self.timer = QTimer(view)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.fetch)

    def put(self, key, pix):
        self.memory[key] = pix
        if len(self.memory) > 256:
            self.memory.popitem(last=False)

    def rendered(self, key, image):
        self.pending.discard(key)
        if key not in self.active:
            self.fetch()
            return
        if image is not None:
            self.put(key, image if key.startswith("v") else QPixmap.fromImage(image))
        else:
            self.failed[key] = time.time() + 60
        self.view.update()
        self.fetch()

    def raw(self, key):
        return self.cache / (
            "osm_" + key.split("_", 1)[1] if key.startswith("v") else key
        )

    def get(self, key):
        if key in self.memory:
            self.memory.move_to_end(key)
            return self.memory[key]
        if key.startswith(("v", "relief")):
            return None
        path = self.cache / key
        if path.exists() and time.time() - path.stat().st_mtime < 7 * 86400:
            pix = QPixmap(str(path))
            if not pix.isNull():
                self.put(key, pix)
                return pix

    def fetch(self):
        for key in self.active:
            if len(self.pending) >= 4:
                break
            if (
                key in self.pending
                or key in self.memory
                or self.failed.get(key, 0) > time.time()
            ):
                continue
            overlay = key.startswith(("v", "relief"))
            if overlay:
                path = self.raw(key)
                if path.exists() and time.time() - path.stat().st_mtime < 604800:
                    self.pending.add(key)
                    QThreadPool.globalInstance().start(
                        layers.Render(key, path.read_bytes(), self.result)
                    )
                    continue
            req = QNetworkRequest(QUrl(layers.url(key) if overlay else tile_url(key)))
            req.setRawHeader(
                b"User-Agent",
                b"GeoStudio/0.1 (+https://github.com/bmkhn/geo-studio)",
            )
            req.setTransferTimeout(24000 if key.startswith("sat_") else 12000)
            self.pending.add(key)
            reply = self.net.get(req)
            self.requests[key] = reply
            reply.finished.connect(lambda k=key, r=reply: self.complete(k, r))

    def restrict(self, keys):
        self.active = keys
        for key, reply in list(self.requests.items()):
            if key not in keys:
                reply.abort()
        self.timer.start(180)

    def complete(self, key, reply):
        self.requests.pop(key, None)
        if key not in self.active:
            self.pending.discard(key)
            reply.deleteLater()
            return
        if key.startswith(("v", "relief")) and not reply.error().value:
            data = bytes(reply.readAll())
            reply.deleteLater()
            self.raw(key).write_bytes(data)
            QThreadPool.globalInstance().start(layers.Render(key, data, self.result))
            return
        self.pending.remove(key)
        pix = QPixmap()
        if pix.loadFromData(reply.readAll(), "PNG"):
            self.put(key, pix)
            pix.save(str(self.cache / key), "PNG")
        else:
            self.failed[key] = time.time() + 60
        reply.deleteLater()
        self.view.update()
        self.fetch()


class Map(QWidget):
    cursorAt = Signal(str)
    changed = Signal()
    moved = Signal(float, float)
    message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(310, 300)
        self.setFocusPolicy(Qt.StrongFocus)
        self.layers = set()
        self.region = "Philippines"
        self.at = world(122, 12.7)
        self.zoom = 6.0
        self.tiles = Tiles(self)
        self.online = True
        self.satellite = False
        self.editor = None
        self.sketch = None
        self.images = {}
        self.grid = False
        self.compare = False
        self.items = []
        self.selected = set()
        self.preview = []
        self.move_mode = False
        self.drag = None
        self.ghost = {}
        self.frame = None
        self._boundary = None
        self.hits = {}
        self.missing = False
        self.geometry_cache = {}

    @property
    def boundary(self):
        if self._boundary is None or self._boundary.name != self.region:
            self.tiles.restrict(set())
            self.tiles.memory.clear()
            self._boundary = Boundary(self.region)
        return self._boundary

    def limits(self):
        return self.boundary.bounds

    def inside(self, pos):
        return self.boundary.contains(self.projection().inverted()[0].map(QPointF(pos)))

    def constrain(self):
        r = self.limits()
        self.zoom = max(
            self.zoom,
            math.log2(
                0.83 * min(self.width() / r.width(), self.height() / r.height()) / 256
            ),
        )
        self.at = QPointF(
            max(r.left(), min(r.right(), self.at.x())),
            max(r.top(), min(r.bottom(), self.at.y())),
        )

        if self.frame:
            f = self.frame
            self.zoom = max(
                self.zoom,
                math.log2(
                    1.03 * max(f.width() / r.width(), f.height() / r.height()) / 256
                ),
            )
            first = (f.topLeft() - self.middle()) / self.size_px
            last = (f.bottomRight() - self.middle()) / self.size_px
            self.at = QPointF(
                max(r.left() - first.x(), min(r.right() - last.x(), self.at.x())),
                max(r.top() - first.y(), min(r.bottom() - last.y(), self.at.y())),
            )

    def extra_credit(self):
        return (
            [CREDIT]
            if self.layers & {0, 1, 2} and (self.satellite or not self.online)
            else []
        ) + (["Relief · Mapzen / NASA SRTM / NOAA"] if 3 in self.layers else [])

    @property
    def size_px(self):
        return 256 * 2**self.zoom

    def middle(self):
        return QPointF(self.width() / 2, self.height() / 2)

    def coord(self, p):
        return degrees(self.at + (p - self.middle()) / self.size_px)

    def metres(self, p):
        return 40075016.686 * math.cos(math.radians(self.coord(p)[1])) / self.size_px

    def fit(self, items):
        if not items:
            self.message.emit("No objects in this view.")
            return
        a, b, c, d = bounds(p for s in items for p in s.pts)
        lo, hi = world(a, d), world(c, b)
        if not self.boundary.overlaps(
            QRectF(lo, hi).adjusted(-1e-9, -1e-9, 1e-9, 1e-9)
        ):
            self.message.emit("Outside " + self.region + " · check the grid or region")
            return
        self.at = (lo + hi) / 2
        r = self.frame or QRectF(self.rect())
        self.zoom = max(
            1,
            min(
                20,
                math.log2(
                    0.74
                    * min(
                        r.width() / max(1e-9, hi.x() - lo.x()),
                        r.height() / max(1e-9, hi.y() - lo.y()),
                    )
                    / 256
                ),
            ),
        )
        self.at -= (r.center() - self.middle()) / self.size_px
        self.update()

    def zoom_by(self, steps, pos=None):
        pos = pos or self.middle()
        delta = pos - self.middle()
        focus = self.at + delta / self.size_px
        self.zoom = max(1, min(24, self.zoom + steps))
        self.at = focus - delta / self.size_px
        self.update()

    def wheelEvent(self, e):
        self.zoom_by(e.angleDelta().y() / 240, e.position())

    def capture(self, ratio):
        w = min(self.width() * 0.76, self.height() * 0.74 * ratio)
        self.frame = QRectF(0, 0, w, w / ratio)
        self.frame.moveCenter(self.middle())
        r = self.limits()
        self.zoom = max(
            self.zoom,
            math.log2(1.03 * max(w / r.width(), w / ratio / r.height()) / 256),
        )
        self.update()

    def resizeEvent(self, event):
        if self.frame:
            self.capture(self.frame.width() / self.frame.height())

    def projection(self):
        s = self.size_px
        off = self.middle() - self.at * s
        return QTransform(s, 0, 0, s, off.x(), off.y())

    def credit(self):
        return SAT if self.satellite else CREDIT if self.online else LAND

    def background(self, p, region, sheet):
        tr = self.projection()
        extent = tr.inverted()[0].mapRect(region).intersected(self.limits())
        p.fillRect(region, QColor("#f3f1e6"))
        self.missing = False
        if sheet and not QRectF(0, 0, 1, 1).contains(extent):
            self.missing = True
        keys = set()
        if self.satellite and self.zoom < 8:
            self.missing = True
        elif self.online:
            z = min(14 if self.satellite else 19, int(self.zoom))
            n = 2**z
            for i, j in self.boundary.tiles(extent, z):
                key = ("sat_" if self.satellite else "") + f"{z}_{i}_{j}.png"
                keys.add(key)
                pix = self.tiles.get(key)
                if pix:
                    dest = tr.mapRect(QRectF(i / n, j / n, 1 / n, 1 / n))
                    p.drawPixmap(dest.adjusted(0, 0, 0.4, 0.4), pix, QRectF(pix.rect()))
                else:
                    self.missing = True
        layers.paint(self, p, extent, tr, keys)
        if not sheet and keys != self.tiles.active:
            self.tiles.restrict(keys)
        if self.grid:
            p.setPen(QPen(QColor(33, 83, 112, 58), 1))
            step = 2 ** math.floor(math.log2(170 / self.size_px)) * self.size_px
            off = tr.map(QPointF())
            for a in range(int(self.width() / step) + 1):
                x = off.x() % step + a * step
                p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            for a in range(int(self.height() / step) + 1):
                y = off.y() % step + a * step
                p.drawLine(QPointF(0, y), QPointF(self.width(), y))

    def shape(self, p, s, pts, selected=False, original=False):
        key = id(pts)
        if key not in self.geometry_cache:
            self.geometry_cache[key] = (pts, QPolygonF([world(*v) for v in pts]))
        poly = self.projection().map(self.geometry_cache[key][1])
        path = QPainterPath()
        if len(pts) == 1:
            path.addEllipse(poly[0], 5, 5)
        else:
            path.addPolygon(poly)
            if s.kind == "POLYGON":
                path.closeSubpath()
        if s.image and not original and len(poly) == 4:
            if s.image not in self.images:
                pix = QPixmap()
                pix.loadFromData(base64.b64decode(s.image))
                self.images[s.image] = pix
            pix = self.images[s.image]
            unit = QPolygonF(
                [QPointF(0, 0), QPointF(1, 0), QPointF(1, 1), QPointF(0, 1)]
            )
            tr = QTransform()
            if QTransform.quadToQuad(unit, poly, tr):
                p.save()
                p.setTransform(tr, True)
                p.setOpacity(0.83)
                p.drawPixmap(QRectF(0, 0, 1, 1), pix, QRectF(pix.rect()))
                p.restore()
            if not selected:
                return path
        color = QColor("#526473" if original else s.color)
        fill = QColor(s.fill if s.fill and s.kind == "POLYGON" else color)
        fill.setAlpha(
            0
            if original
            else (s.alpha if s.kind == "POLYGON" else 255 if len(pts) == 1 else 0)
        )
        p.setBrush(Qt.NoBrush)
        if not original:
            p.setPen(
                QPen(
                    QColor("#146ef0" if selected else "#99304655"),
                    s.width + (6 if selected else 2),
                )
            )
            p.drawPath(path)
        p.setPen(
            QPen(
                color,
                s.width,
                Qt.DashLine if original else Qt.SolidLine,
                Qt.RoundCap,
                Qt.RoundJoin,
            )
        )
        p.setBrush(fill)
        p.drawPath(path)
        if (
            s.kind == "TEXT" or (s.kind == "POINT" and s.source == "Map drawings")
        ) and not original:
            badge(p, poly[0].x() + 7, poly[0].y() - 14, s.name)
        return path

    def draw(self, p, region, sheet=False, only=False):
        p.save()
        self.constrain()
        area = self.projection().mapRect(self.limits())
        p.fillRect(region, QColor("#bcdce7"))
        extent = (
            self.projection().inverted()[0].mapRect(region).intersected(self.limits())
        )
        mask = self.boundary.clip(extent, self.projection())
        if mask.isEmpty() or not self.boundary.overlaps(extent):
            if not sheet:
                self.hits = {}
                self.tiles.restrict(set())
            self.empty_region = True
            self.missing = sheet
            p.restore()
            return
        self.empty_region = False
        p.setClipRect(region)
        p.setClipPath(mask, Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.background(p, region, sheet)
        if sheet and not area.adjusted(-0.01, -0.01, 0.01, 0.01).contains(region):
            self.missing = True
        if not sheet:
            self.hits = {}
        if len(self.geometry_cache) > len(self.items) * 3 + 100:
            self.geometry_cache.clear()
        for i, s in enumerate(self.items):
            if not s.visible or (only and i not in self.selected):
                continue
            if self.compare and not sheet and s.original != s.pts:
                self.shape(p, s, s.original, original=True)
            path = self.shape(
                p, s, self.ghost.get(i, s.pts), not sheet and i in self.selected
            )
            if not sheet and not s.locked:
                self.hits[i] = path
        if not sheet:
            if self.editor:
                self.editor.paint(p)
            if self.sketch:
                self.sketch.paint(p)
            for s in self.preview:
                self.shape(p, s, s.pts, True)
        p.restore()

    def paintEvent(self, e):
        p = QPainter(self)
        self.draw(p, QRectF(self.rect()))
        if self.frame:
            p.setBrush(QColor(12, 32, 48, 140))
            p.setPen(Qt.NoPen)
            path = QPainterPath()
            path.addRect(QRectF(self.rect()))
            path.addRect(self.frame)
            p.drawPath(path)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(Qt.white, 2))
            p.drawRect(self.frame)
            p.fillRect(
                QRectF(
                    self.frame.bottomRight() - QPointF(7, 7),
                    QPointF(self.frame.bottomRight() + QPointF(7, 7)),
                ),
                Qt.white,
            )
            badge(
                p,
                self.frame.left(),
                self.frame.top() - 29,
                "Drag frame  ·  Resize ↘  ·  Right-drag to pan",
                INK,
                "white",
            )
        scale_bar(p, QRectF(self.rect()), self.metres(self.middle()))
        p.setFont(font(11))
        credit = self.credit()
        w = p.fontMetrics().horizontalAdvance(credit) + 10
        p.fillRect(
            QRectF(self.width() - w, self.height() - 19, w, 19),
            QColor(255, 255, 255, 233),
        )
        p.setPen(QColor(INK))
        p.drawText(QPointF(self.width() - w + 5, self.height() - 5), credit)
        for idx, text in enumerate(self.extra_credit()):
            badge(
                p,
                self.width() - p.fontMetrics().horizontalAdvance(text) - 65,
                self.height() - 50 - idx * 28,
                text,
            )
        if 1 in self.layers and self.zoom < 14:
            badge(p, 12, 89, "Zoom to 14 for places of interest")
        if self.empty_region:
            badge(p, 12, 12, "Outside " + self.region + " · zoom out or use Home")
        elif self.missing:
            badge(
                p,
                12,
                12,
                "Zoom in to level 8 for satellite"
                if self.satellite and self.zoom < 8
                else "Tiles loading or unavailable · regional fallback",
                INK,
                "white",
            )
        elif not self.online and not self.layers:
            badge(p, 12, 12, "Regional outlines · no street detail")
        if self.satellite and not self.missing:
            badge(p, 12, 12, "2021 · 10 m · Gaps use regional outlines")
        if self.preview:
            badge(p, 12, 48, "Preview only · verify placement", TEAL, "white")
        p.end()

    def hit(self, pos):
        if not self.inside(pos):
            return None
        stroke = QPainterPathStroker()
        stroke.setWidth(13)
        for i, path in reversed(self.hits.items()):
            if not path.boundingRect().adjusted(-8, -8, 8, 8).contains(pos):
                continue
            if (
                self.items[i].kind != "LINE" and path.contains(pos)
            ) or stroke.createStroke(path).contains(pos):
                return i

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and self.editor and self.editor.active:
            self.editor.stop()
            e.accept()
            return
        if (
            self.editor
            and self.editor.active
            and e.key() in (Qt.Key_Delete, Qt.Key_Backspace)
        ):
            if self.editor.delete.isEnabled():
                self.editor.remove()
            return
        super().keyPressEvent(e)

    def mousePressEvent(self, e):
        pos = e.position()
        self.start = pos
        self.initial = self.at
        self.drag = "pan"
        if e.button() == Qt.RightButton:
            self.drag = "right"
            return
        if e.button() != Qt.LeftButton:
            return
        if self.preview:
            return
        if self.frame:
            self.before = QRectF(self.frame)
            if (pos - self.frame.bottomRight()).manhattanLength() < 20:
                self.drag = "size"
            elif self.frame.contains(pos):
                self.drag = "frame"
            return
        if not self.inside(pos):
            return
        if self.sketch and self.sketch.mode:
            self.drag = None
            self.sketch.click(pos)
            return
        if self.editor and self.editor.index is not None:
            self.editor.press(e)
            return
        i = self.hit(pos)
        if self.editor and self.editor.active:
            self.drag = "move" if i in self.selected else "pan"
            return
        if i is None:
            self.drag = "canvas"
            return
        if e.modifiers() & (Qt.ControlModifier | Qt.ShiftModifier):
            self.selected.symmetric_difference_update({i})
        elif i not in self.selected or not self.move_mode:
            self.selected = {i}
        self.changed.emit()
        self.update()
        self.drag = "move" if self.move_mode and i in self.selected else None

    def mouseMoveEvent(self, e):
        pos = e.position()
        x, y = self.coord(pos)
        self.cursorAt.emit(f"{y:.6f}°,  {x:.6f}°  ·  Z{int(self.zoom)}")
        if not self.drag:
            if self.frame:
                self.setCursor(
                    Qt.SizeFDiagCursor
                    if (pos - self.frame.bottomRight()).manhattanLength() < 20
                    else Qt.SizeAllCursor
                    if self.frame.contains(pos)
                    else Qt.OpenHandCursor
                )
            else:
                self.setCursor(Qt.SizeAllCursor if self.move_mode else Qt.ArrowCursor)
            return
        delta = pos - self.start
        if self.drag == "right":
            if delta.manhattanLength() < 5:
                return
            self.drag = "pan"
        if self.drag == "vertex":
            self.editor.drag(pos)
        elif self.drag == "move":
            az, _, dist = GEOD.inv(*self.coord(self.start), x, y)
            self.shift = (
                dist * math.sin(math.radians(az)),
                dist * math.cos(math.radians(az)),
            )
            ids = sorted(self.selected)
            try:
                self.ghost = dict(
                    zip(ids, adjust([self.items[i] for i in ids], *self.shift))
                )
                self.message.emit(
                    f"Move  •  East {self.shift[0]:.2f} m    North {self.shift[1]:.2f} m    Esc to cancel"
                )
            except (RuntimeError, ValueError, ArithmeticError):
                self.ghost = {}
                self.message.emit("Outside map limits")
            self.geometry_cache.clear()
        elif self.drag == "frame":
            r = self.before.translated(delta)
            r.moveLeft(max(0, min(self.width() - r.width(), r.left())))
            r.moveTop(max(0, min(self.height() - r.height(), r.top())))
            self.frame = r
        elif self.drag == "size":
            r = self.before
            ratio = r.width() / r.height()
            w = min(
                self.width() - r.left(),
                (self.height() - r.top()) * ratio,
                max(80, r.width() + delta.x()),
            )
            self.frame.setSize(QRectF(0, 0, w, w / ratio).size())
        else:
            self.at = self.initial - delta / self.size_px
        self.update()

    def mouseReleaseEvent(self, e):
        if (
            e.button() == Qt.RightButton
            and self.drag == "right"
            and (e.position() - self.start).manhattanLength() < 5
            and self.editor
            and (self.editor.active or self.inside(e.position()))
            and not (self.frame or self.preview or self.sketch.mode)
        ):
            self.cancel()
            self.editor.menu(e.position())
            return
        if self.drag == "vertex" and self.ghost:
            self.editor.commit(self.ghost[self.editor.index])
        elif self.drag == "move" and self.ghost:
            self.moved.emit(*self.shift)
        elif (
            self.drag == "canvas" and (e.position() - self.start).manhattanLength() < 3
        ):
            self.selected.clear()
            self.changed.emit()
        self.cancel()

    def cancel(self):
        self.ghost = {}
        self.drag = None
        self.update()
