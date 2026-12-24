"""Interactive drawing commands. Draft points are in WGS 84."""

import base64
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox, QToolBar

from studio_core import GEOD, Shape, check, validate
from viewport import badge, world
from widgets import button, flexible


class Sketch:
    def __init__(self, w):
        self.w = w
        self.m = w.map
        self.m.sketch = self
        self.points = []
        self.mode = ""
        self.file = None
        w.addToolBarBreak()
        self.bar = QToolBar()
        self.bar.setObjectName("tools")
        self.bar.setMovable(False)
        w.addToolBar(self.bar)
        self.bar.addWidget(w.select)
        self.bar.addSeparator()
        self.actions = {}
        for name in ("Placemark", "Path", "Polygon", "Image", "Measure"):
            b = button(
                name,
                lambda n=name: self.start(n),
                "flat",
                name,
                "Measure a route" if name == "Measure" else "Add " + name.lower(),
            )
            b.setCheckable(True)
            self.actions[name] = b
            self.bar.addWidget(b)
        self.bar.addSeparator()
        self.controls = []
        for text, fn in [
            ("Back one", self.back),
            ("Finish", self.finish),
            ("Cancel", self.stop),
        ]:
            self.controls.append(
                self.bar.addWidget(
                    button(text, fn, "primary" if text == "Finish" else "flat")
                )
            )
        self.fit = self.bar.addWidget(
            button("Fit selection", w.fit_selected, "flat", "fit")
        )
        self.bar.addWidget(flexible())
        self.bar.addWidget(
            button("", w.fit, "flat", "fit", "Fit all visible objects · F")
        )
        self.bar.addWidget(
            button("", lambda: w.map.zoom_by(-1), "flat", "minus", "Zoom out")
        )
        self.bar.addWidget(
            button("", lambda: w.map.zoom_by(1), "flat", "plus", "Zoom in")
        )
        self.stop()

    def stop(self):
        self.w.select.setChecked(True)
        self.mode = ""
        self.file = None
        self.points = []
        for b in self.actions.values():
            b.setChecked(False)
        for a in self.controls:
            a.setVisible(False)
        self.fit.setVisible(True)
        self.m.update()

    def start(self, mode):
        old = self.mode
        self.stop()
        if old == mode:
            return
        self.w.set_move(False)
        if mode == "Image":
            path = QFileDialog.getOpenFileName(
                self.w, "Add image overlay", "", "Images (*.png *.jpg *.jpeg)"
            )[0]
            if not path:
                return
            if Path(path).stat().st_size > 16000000 or QPixmap(path).isNull():
                return self.w.fail("Choose a valid PNG or JPEG under 16 MB.")
            self.file = Path(path)
        self.w.select.setChecked(False)
        self.mode = mode
        self.actions[mode].setChecked(True)
        self.fit.setVisible(False)
        for a in self.controls:
            a.setVisible(True)
        self.m.setFocus()
        self.hint()

    def hint(self):
        tip = {
            "Image": "Click two opposite corners to stretch the image over the map",
            "Placemark": "Click to place a marker",
            "Measure": "Click along the route · Finish to read distance",
        }.get(self.mode, "Click vertices · Finish to save")
        self.w.say(tip + "  ·  Right-drag to pan  ·  Esc cancels")

    def back(self):
        if self.points:
            self.points.pop()
        self.m.update()

    def click(self, pos):
        try:
            p = check([(*self.m.coord(pos), 0)])[0]
        except ValueError:
            return self.w.fail("Place points inside the world map.")
        if self.points and self.points[-1] == p:
            return
        self.points.append(p)
        if self.mode == "Placemark" or (self.mode == "Image" and len(self.points) == 2):
            self.finish()
        self.m.update()

    def distance(self, pts):
        if len(pts) < 2:
            return "0 m"
        x, y, _ = zip(*pts)
        d = GEOD.line_length(x, y)
        return f"{d:,.2f} m  /  {d / 1000:,.3f} km"

    def paint(self, p):
        if not self.points:
            return
        poly = self.m.projection().map(QPolygonF([world(*pt) for pt in self.points]))
        p.setPen(QPen(QColor("#f45216"), 3))
        p.setBrush(QColor(245, 90, 10, 60))
        if self.mode == "Polygon":
            p.drawPolygon(poly)
        else:
            p.drawPolyline(poly)
        p.setBrush(Qt.white)
        for pt in poly:
            p.drawEllipse(pt, 4, 4)
        if self.mode == "Measure":
            badge(p, 12, 55, self.distance(self.points))

    def finish(self):
        w = self.w
        pts = self.points.copy()
        mode = self.mode
        minimum = {"Placemark": 1, "Polygon": 3}.get(mode, 2)
        if len(pts) < minimum:
            return w.say(f"{mode} needs at least {minimum} points")
        if mode == "Measure":
            msg = "Total distance   " + self.distance(pts)
            self.stop()
            w.say(msg)
            return QMessageBox.information(w, "WGS 84 distance", msg)
        kind = {"Placemark": "POINT", "Path": "LINE"}.get(mode, "POLYGON")
        image = ""
        if self.file:
            (x, y, _), (a, b, _) = pts
            if x == a or y == b:
                self.back()
                return w.say("Choose another corner with both width and height")
            pts = [
                (min(x, a), max(y, b), 0),
                (max(x, a), max(y, b), 0),
                (max(x, a), min(y, b), 0),
                (min(x, a), min(y, b), 0),
            ]
            try:
                image = base64.b64encode(self.file.read_bytes()).decode()
            except OSError:
                return w.fail("Could not read image. Cancel and select the file again.")
        if kind == "POLYGON" and pts[0] == pts[-1]:
            pts.pop()
        try:
            validate(kind, pts)
        except ValueError:
            return w.say("Choose distinct vertices")
        name, ok = QInputDialog.getText(
            w, mode, "Name", text=self.file.stem if self.file else mode
        )
        if not ok:
            if mode in ("Placemark", "Image"):
                self.back()
            return
        s = Shape(
            name.strip() or mode,
            mode,
            kind,
            pts,
            pts=pts,
            original=pts,
            source="Map drawings",
            crs="EPSG:4326",
            image=image,
        )
        w.record()
        if self.file:
            w.sources.add(str(self.file))
        self.m.items.append(s)
        self.m.selected = {len(self.m.items) - 1}
        self.stop()
        w.rebuild()
        w.say("Added " + s.name + " · Ctrl+Z to undo")
