from PySide6.QtWidgets import QPlainTextEdit, QTabWidget

from widgets import label, panel, row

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
from widgets import button, number


class Editor:
    def __init__(self, w):
        self.w = w
        self.m = w.map
        self.m.editor = self
        self.index = None
        self.ids = set()
        self.originals = {}
        self.props = button(
            "Properties…",
            self.properties,
            "primary",
            "edit",
            "Edit shape and appearance · Alt+Enter",
        )
        w.edit.layout().insertWidget(0, self.props)

    @property
    def active(self):
        return bool(self.originals)

    @property
    def shape(self):
        return self.m.items[self.index]

    def sync(self):
        self.props.setEnabled(bool(self.m.selected))
        if self.active:
            self.status()

    def stop(self):
        if self.active:
            self.finish(False)

    def properties(self, move=False):
        w = self.w
        if self.active or not self.m.selected:
            return
        w.start_panel()
        self.originals = {i: self.m.items[i] for i in sorted(self.m.selected)}
        for i, s in self.originals.items():
            self.m.items[i] = replace(s)
        self.past = []
        self.future = []
        single = len(self.originals) == 1
        s = w.chosen()[0]
        page, p = panel()
        p.addLayout(
            row(
                label("Properties", "head"),
                None,
                button("Fit", w.fit_selected, "flat", "fit"),
            )
        )
        self.info = label("", "muted", True)
        p.addWidget(self.info)
        self.name = QLineEdit(s.name)
        self.layer = QLineEdit(s.layer)
        self.width = number(0.5, 12, s.width, 2)
        self.color = button(s.color, self.choose)
        self.swatch()
        if single:
            p.addWidget(label("NAME", "section"))
            p.addWidget(self.name)
            self.name.textChanged.connect(lambda v: self.update_field("name", v))
        tabs = QTabWidget()
        p.addWidget(tabs)
        shape, sp = panel()
        style, ap = panel()
        details, dp = panel()
        for box in [sp, ap, dp]:
            box.setContentsMargins(2, 10, 2, 0)
        tabs.addTab(shape, "Shape")
        if not all(o.image for o in w.chosen()):
            tabs.addTab(style, "Style")
            ap.addWidget(label("LINE AND POINT", "section"))
            form = QFormLayout()
            if len({o.color for o in w.chosen()}) > 1:
                self.color.setText("Mixed")
            form.addRow("Colour", self.color)
            self.width.setSuffix(" px")
            form.addRow("Width", self.width)
            self.width.valueChanged.connect(lambda v: self.update_field("width", v))
            ap.addLayout(form)
            if all(o.kind == "POLYGON" for o in w.chosen()):
                ap.addWidget(label("POLYGON FILL", "section"))
                self.fill = button(s.fill or s.color, self.pick_fill)
                self.fill.setStyleSheet(f"border-left: 14px solid {s.fill or s.color}")
                opacity = number(0, 100, s.alpha * 100 / 255, 0)
                opacity.setSuffix(" %")
                opacity.valueChanged.connect(
                    lambda v: self.update_field("alpha", round(v * 255 / 100))
                )
                f = QFormLayout()
                f.addRow("Colour", self.fill)
                f.addRow("Opacity", opacity)
                ap.addLayout(f)
            ap.addWidget(
                label("Check the result on the map before saving.", "guide", True)
            )
            ap.addStretch()
        if single:
            tabs.addTab(details, "Details")
            dp.addWidget(label("LAYER", "section"))
            dp.addWidget(self.layer)
            self.layer.textChanged.connect(lambda v: self.update_field("layer", v))
            dp.addWidget(label("DESCRIPTION", "section"))
            desc = QPlainTextEdit(s.description)
            desc.setPlaceholderText("Add notes for this object…")
            desc.setMaximumHeight(130)
            desc.textChanged.connect(
                lambda: self.update_field("description", desc.toPlainText())
            )
            dp.addWidget(desc)
            dp.addWidget(label("Saved in workspaces and KML / KMZ.", "muted", True))
            dp.addWidget(label("SOURCE", "section"))
            dp.addWidget(label(s.source + "\n" + s.crs, "muted", True))
            dp.addStretch()
        p = sp
        self.metrics = label("", "metric", True)
        p.addWidget(self.metrics)
        self.nodes = button("Vertices", lambda: self.mode(False))
        self.whole = button("Move", lambda: self.mode(True), "", "move")
        for b in [self.nodes, self.whole]:
            b.setCheckable(True)
        self.nodes.setEnabled(single and not s.image)
        p.addLayout(row(self.nodes, self.whole))
        self.hint = label(
            "Drag a handle to move it. Select a vertex and click to insert after it. Right-click anywhere to delete the selection.",
            "guide",
            True,
        )
        p.addWidget(self.hint)
        self.coord = button("Coordinates…", self.exact)
        self.delete = button("Delete", self.remove)
        p.addLayout(row(self.coord, self.delete))
        self.back = button("Undo", lambda: self.history(False), "flat", "undo")
        self.forward = button("Redo", lambda: self.history(True), "flat", "redo")
        p.addLayout(row(self.back, self.forward))
        w.adjustments.setVisible(False)
        expand = button(
            "Precise adjustments", lambda: w.adjustments.setVisible(expand.isChecked())
        )
        expand.setCheckable(True)
        p.addWidget(expand)
        p.addWidget(w.adjustments)
        p.addWidget(
            label(
                "Undo and redo apply to geometry. Cancel discards all changes.",
                "muted",
                True,
            )
        )
        p.addStretch()
        w.add_page(page)
        w.side.setCurrentIndex(1)
        w.task_bar(
            "Editing properties",
            "Changes are temporary until you choose OK.",
            button("Cancel", self.stop),
            button("OK", lambda: self.finish(True), "primary", "check"),
        )
        self.mode(move or not self.nodes.isEnabled())
        self.m.setFocus()

    def pick_fill(self):
        c = QColorDialog.getColor(QColor(self.fill.text()), self.w)
        if c.isValid():
            self.fill.setText(c.name())
            self.fill.setStyleSheet(f"border-left:14px solid {c.name()}")
            self.update_field("fill", c.name())

    def swatch(self):
        self.color.setStyleSheet(f"border-left: 16px solid {self.color.text()};")

    def update_field(self, key, value):
        if self.active:
            for s in self.w.chosen():
                setattr(s, key, value)
            self.m.update()

    def choose(self):
        c = QColorDialog.getColor(QColor(self.w.chosen()[0].color), self.w)
        if c.isValid():
            self.color.setText(c.name())
            for shape in self.w.chosen():
                if shape.kind == "POLYGON" and not shape.fill:
                    shape.fill = shape.color
            self.swatch()
            self.update_field("color", c.name())

    def mode(self, move):
        self.m.cancel()
        self.ids.clear()
        self.index = None if move else next(iter(self.originals))
        self.m.move_mode = move
        self.nodes.setChecked(not move)
        self.whole.setChecked(move)
        if not move and len(self.shape.pts) == 1:
            self.ids = {0}
        self.hint.setText(
            "Drag a selected object to move the selection."
            if move
            else "Drag the marker or enter its coordinates."
            if len(self.shape.pts) == 1
            else "Drag a handle to move it. Select a vertex and click to insert after it. Right-click anywhere to delete the selection."
        )
        self.hint.setFixedHeight(102 if not move and len(self.shape.pts) > 1 else 66)
        self.status()

    def status(self):
        if not self.active:
            return
        shapes = self.w.chosen()
        count = sum(len(s.pts) for s in shapes)
        if len(shapes) == 1:
            s = shapes[0]
            x, y, _ = zip(*s.pts)
            if s.kind == "POLYGON":
                area, length = GEOD.polygon_area_perimeter(x, y)
                self.metrics.setText(f"{abs(area):,.2f} m²  ·  {length:,.2f} m")
            elif len(x) > 1:
                self.metrics.setText(f"Length   {GEOD.line_length(x, y):,.2f} m")
            else:
                self.metrics.setText(f"{y[0]:.7f}, {x[0]:.7f}")
        else:
            self.metrics.setText("Move selection together")
        self.info.setText(
            f"{shapes[0].kind.title() if len(shapes) == 1 else str(len(shapes)) + ' objects'}  ·  {count} vertices  ·  {len(self.ids)} selected"
        )
        self.coord.setEnabled(len(self.ids) == 1)
        self.delete.setEnabled(
            bool(self.ids) and self.shape.kind in ("LINE", "POLYGON")
        )
        self.back.setEnabled(bool(self.past))
        self.forward.setEnabled(bool(self.future))
        if self.ids:
            self.info.setText(
                self.info.text()
                + " · "
                + (
                    "vertex " + str(next(iter(self.ids)) + 1)
                    if len(self.ids) == 1
                    else "multiple"
                )
            )
        self.w.mode.setText("Editing · " + ("Move" if self.m.move_mode else "Vertices"))
        self.w.say(
            "Right-drag to pan   ·   Esc cancels"
            if self.m.move_mode
            else "Ctrl-click to select vertices   ·   Right-drag to pan   ·   Esc cancels"
        )
        self.m.update()

    def snapshot(self):
        return {i: self.m.items[i].pts for i in self.originals}

    def record(self):
        self.past = (self.past + [self.snapshot()])[-60:]
        self.future.clear()

    def history(self, redo):
        a, b = (self.future, self.past) if redo else (self.past, self.future)
        if a:
            b.append(self.snapshot())
            for i, pts in a.pop().items():
                self.m.items[i].pts = pts
            self.ids.clear()
            self.status()

    def finish(self, save):
        if not self.active:
            return
        w = self.w
        if save and any(not s.name.strip() or not s.layer.strip() for s in w.chosen()):
            return w.fail("Enter a name and layer before saving.")
        draft = {i: self.m.items[i] for i in self.originals}
        for i, s in self.originals.items():
            self.m.items[i] = s
        if save and draft != self.originals:
            w.record()
            for i, s in draft.items():
                self.m.items[i] = s
        self.originals = {}
        self.index = None
        self.ids.clear()
        self.m.move_mode = False
        w.adjustments.hide()
        w.adjustments.setParent(w.props)
        for field in [w.dx, w.dy, w.angle]:
            field.setValue(0)
        w.scale.setValue(1)
        w.end_panel()
        w.rebuild()
        w.say("Properties saved · Ctrl+Z to undo" if save else "Changes discarded")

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
            if self.shape.kind in ("POLYGON", "LINE"):
                if len(self.ids) == 1 or not edge:
                    after = (
                        next(iter(self.ids))
                        if len(self.ids) == 1
                        else len(self.shape.pts) - 1
                    )
                    self.insert((after, e.position(), 0))
                else:
                    self.insert(edge)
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
        self.record()
        self.shape.pts = pts
        self.w.sync()
        self.status()
        return True

    def remove(self):
        if not self.ids or self.shape.kind not in ("POLYGON", "LINE"):
            return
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
        if self.active:
            if self.index is not None and self.shape.kind in ("LINE", "POLYGON"):
                if self.ids:
                    self.remove()
                else:
                    self.w.say(
                        "Select a vertex first, then right-click anywhere on the map."
                    )
            return
        i = m.hit(pos)
        if i is None:
            return
        if i not in m.selected:
            m.selected = {i}
        self.w.sync()
        self.actions(menu)
        menu.addSeparator()
        menu.addAction("Fit selection", self.w.fit_selected)
        menu.addAction("Move to folder…", self.w.to_folder)
        menu.addAction("Hide", lambda: self.w.batch("visible", False))
        menu.addAction("Lock", lambda: self.w.batch("locked", True))
        menu.exec(m.mapToGlobal(pos.toPoint()))

    def actions(self, menu):
        menu.addAction("Properties…", lambda: self.properties())


def accept(dlg, form):
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    form.addRow(buttons)
    return dlg.exec()
