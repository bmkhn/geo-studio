"""Vertex gestures and shared map/explorer properties."""

import itertools
import math
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMenu,
)

from studio_core import GEOD, adjust, check, validate
from viewport import world
from widgets import button, label, number


class Editor:
    def __init__(self, w):
        self.w = w
        self.m = w.map
        self.m.editor = self
        self.index = None
        self.ids = set()
        self.toggle = button(
            "Vertices",
            self.start,
            "flat",
            tip="Select a path or polygon, then click to edit vertices",
        )
        self.toggle.setCheckable(True)
        w.sketch.bar.addWidget(self.toggle)
        self.props = button("Properties", self.properties, "flat")
        w.sketch.bar.addWidget(self.props)

    def stop(self):
        self.index = None
        self.ids.clear()
        self.toggle.setChecked(False)
        self.m.cancel()

    def sync(self):
        one = len(self.m.selected) == 1
        self.props.setEnabled(one)
        self.toggle.setEnabled(one and not self.w.chosen()[0].image)
        if self.index is not None and self.m.selected != {self.index}:
            self.stop()

    @property
    def shape(self):
        return self.m.items[self.index]

    def start(self):
        if self.index is not None:
            self.stop()
            self.w.sync()
            return
        self.w.set_move(False)
        self.index = next(iter(self.m.selected))
        self.toggle.setChecked(True)
        self.w.say(
            "Drag vertices · Ctrl-click to add · Click a segment to insert · Right-click for options"
        )
        self.status()

    def status(self):
        self.w.mode.setText(f"Vertices · {len(self.ids)} selected")
        self.m.update()

    def points(self):
        tr = self.m.projection()
        return [
            tr.map(world(*pt)) for pt in self.m.ghost.get(self.index, self.shape.pts)
        ]

    def paint(self, p):
        if self.index is None:
            return
        for i, pt in enumerate(self.points()):
            p.setPen(QPen(QColor("#044463"), 2))
            p.setBrush(QColor("#ffad24" if i in self.ids else "white"))
            p.drawEllipse(pt, 5, 5)

    def target(self, pos):
        pts = self.points()
        for i, pt in enumerate(pts):
            if (pos - pt).manhattanLength() < 13:
                return i, None
        best = 9
        edge = None
        for i, a in enumerate(pts):
            if i == len(pts) - 1 and self.shape.kind != "POLYGON":
                break
            d = pts[(i + 1) % len(pts)] - a
            t = max(
                0, min(1, d.dotProduct(pos - a, d) / max(1e-12, d.dotProduct(d, d)))
            )
            q = a + d * t
            distance = (q - pos).manhattanLength()
            if distance < best:
                best = distance
                edge = (i, q, t)
        return None, edge

    def insert(self, edge):
        i, q, t = edge
        pts = list(self.shape.pts)
        z = pts[i][2] * (1 - t) + pts[(i + 1) % len(pts)][2] * t
        pts.insert(i + 1, (*self.m.coord(q), z))
        if self.commit(pts):
            self.ids = {i + 1}
        self.status()

    def press(self, e):
        i, edge = self.target(e.position())
        if i is None:
            if edge:
                self.insert(edge)
            else:
                self.ids.clear()
            self.m.drag = None
        else:
            if e.modifiers() & Qt.ControlModifier:
                self.ids.symmetric_difference_update({i})
            elif i not in self.ids:
                self.ids = {i}
            self.m.drag = "vertex" if i in self.ids else None
        self.status()

    def transformed(self, *args):
        ids = sorted(self.ids)
        pts = list(self.shape.pts)
        subset = replace(self.shape, pts=[pts[i] for i in ids])
        moved = adjust([subset], *args)[0]
        for i, p in zip(ids, moved):
            pts[i] = p
        return pts

    def drag(self, pos):
        az, _, dist = GEOD.inv(*self.m.coord(self.m.start), *self.m.coord(pos))
        a = math.radians(az)
        try:
            self.m.ghost = {
                self.index: self.transformed(dist * math.sin(a), dist * math.cos(a))
            }
        except (ValueError, RuntimeError):
            self.m.ghost = {}
        self.w.say(f"Move vertices · {dist:.3f} m · Esc cancels")

    def commit(self, pts):
        try:
            check(pts)
            validate(self.shape.kind, [tuple(p) for p in pts])
            if self.shape.kind == "POLYGON":
                from shapely.geometry import Polygon

                if not Polygon(pts).is_valid:
                    raise ValueError("Boundary intersects itself or has no area.")
            if any(a[:2] == b[:2] for a, b in itertools.pairwise(pts)):
                raise ValueError("Adjacent vertices coincide.")
        except ValueError as exc:
            self.w.fail("Cannot apply this edit. " + str(exc))
            return False
        self.w.record()
        self.shape.pts = pts
        self.w.sync()
        self.status()
        return True

    def remove(self):
        if self.commit([p for i, p in enumerate(self.shape.pts) if i not in self.ids]):
            self.ids.clear()
            self.status()

    def exact(self):
        i = next(iter(self.ids))
        pts = list(self.shape.pts)
        x, y, z = pts[i]
        dlg = QDialog(self.w)
        dlg.setWindowTitle(f"Vertex {i + 1} · WGS 84")
        form = QFormLayout(dlg)
        fields = [
            number(-85.051, 85.051, y, 10),
            number(-180, 180, x, 10),
            number(-1e7, 1e7, z, 5),
        ]
        for name, f in zip(["Latitude", "Longitude", "Elevation (m)"], fields):
            form.addRow(name, f)
        if accept(dlg, form):
            pts[i] = (fields[1].value(), fields[0].value(), fields[2].value())
            self.commit(pts)

    def menu(self, pos):
        m = self.m
        menu = QMenu(self.w)
        if self.index is not None:
            i, edge = self.target(pos)
            if i is not None and i not in self.ids:
                self.ids = {i}
            self.status()
            if edge:
                menu.addAction("Insert vertex here", lambda: self.insert(edge))
            if len(self.ids) == 1:
                menu.addAction("Edit coordinates…", self.exact)
            if self.ids and self.shape.kind in ("LINE", "POLYGON"):
                menu.addAction("Delete selected vertices", self.remove)
            menu.addAction("Finish editing", self.start)
            menu.addAction("Properties…", self.properties)
        else:
            i = m.hit(pos)
            if i is None:
                return
            m.selected = {i}
            self.w.sync()
            self.actions(menu)
            menu.addAction("Move", lambda: self.w.set_move(True))
            menu.addAction("Fit geometry", self.w.fit_selected)
            menu.addAction("Hide", lambda: self.w.batch("visible", False))
            menu.addAction("Lock", lambda: self.w.batch("locked", True))
            menu.addAction("Reset geometry", self.w.reset)
        menu.exec(m.mapToGlobal(pos.toPoint()))

    def actions(self, menu):
        menu.addAction("Properties…", self.properties)
        if self.toggle.isEnabled():
            menu.addAction(
                "Finish editing" if self.index is not None else "Edit vertices",
                self.start,
            )

    def properties(self):
        s = self.w.chosen()[0]
        dlg = QDialog(self.w)
        dlg.setMinimumWidth(365)
        dlg.setWindowTitle("Object properties")
        form = QFormLayout(dlg)
        form.addRow(label(self.w.summary.text(), "muted", True))
        name = QLineEdit(s.name)
        layer = QLineEdit(s.layer)
        width = number(0.5, 12, s.width, 2)
        color = button(s.color, lambda: choose())

        def choose():
            c = QColorDialog.getColor(QColor(color.text()), dlg)
            if c.isValid():
                color.setText(c.name())

        form.addRow("Name", name)
        form.addRow("Layer", layer)
        if not s.image:
            form.addRow("Colour", color)
            form.addRow("Line width", width)
        if accept(dlg, form):
            self.w.record()
            s.name = name.text().strip() or s.name
            s.layer = layer.text().strip() or s.layer
            s.color = color.text()
            s.width = width.value()
            self.w.rebuild()


def accept(dlg, form):
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    form.addRow(buttons)
    return dlg.exec()
