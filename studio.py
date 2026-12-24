import json
import sys
import traceback
from dataclasses import asdict, replace
from pathlib import Path

from PySide6.QtCore import (
    QObject,
    QRunnable,
    QSettings,
    QSignalBlocker,
    Qt,
    QThreadPool,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QInputDialog,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

import dwg
import layers
import studio_core as core
from sketch import Sketch
from vertices import Editor
from viewport import Map, degrees, world
from widgets import button, combo, flexible, icon, label, number, panel, row, theme


def crs_options(codes):
    return [(f"{core.CRS(c).name}  ·  {c}", c) for c in codes]


class Worker(QObject):
    done = Signal(object, object)


class Task(QRunnable):
    def __init__(self, job, worker):
        super().__init__()
        self.job = job
        self.worker = worker

    def run(self):
        try:
            self.worker.done.emit(self.job(), None)
        except Exception as e:  # noqa: BLE001 - report third-party errors across the Qt worker boundary
            self.worker.done.emit(None, (str(e), traceback.format_exc()))


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Geo Studio   /   CAD & geographic conversion")
        self.setWindowIcon(icon("logo", "#007b72"))
        self.resize(1380, 860)
        self.settings = QSettings()
        self.dark = self.settings.value("night", False, type=bool)
        theme(self.dark)
        self.folders = []
        self.expanded = {}
        self.past = []
        self.future = []
        self.queue = []
        self.sources = set()
        self.reports = []
        self.dirty = False
        self.busy = False
        self.placing = None
        self.sheet_mode = False
        self.worker = Worker()
        self.worker.done.connect(self.finished)
        self.map = Map()
        self.map.online = self.settings.value("online", True, type=bool)
        self.map.changed.connect(self.sync)
        self.map.message.connect(self.say)
        self.split = QSplitter()
        self.split.setHandleWidth(2)
        self.setCentralWidget(self.split)
        self.left, l = panel()
        self.left.setMinimumWidth(184)
        self.split.addWidget(self.left)
        self.split.addWidget(self.map)
        self.side = QStackedWidget()
        self.side.setMinimumWidth(275)
        self.split.addWidget(self.side)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([265, 800, 315])
        self.split.setChildrenCollapsible(False)
        self.count = label("0", "count")
        l.addLayout(row(label("Objects", "head"), None, self.count))
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Find an object, file or layer")
        self.filter.setClearButtonEnabled(True)
        self.organize = button("Move to…", self.to_folder)
        l.addWidget(self.filter)
        l.addLayout(
            row(button("New folder", self.add_folder, "", "folder"), self.organize)
        )
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setExpandsOnDoubleClick(False)
        self.tree.setIndentation(14)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self.tree_selection)
        self.tree.itemChanged.connect(self.check_item)
        self.tree.itemDoubleClicked.connect(
            lambda node, _: self.map.fit([self.map.items[i] for i in node.ids])
        )
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.context)
        self.filter.textChanged.connect(self.filter_tree)
        self.empty = label("Add your first file", "head")
        self.help = label(
            "Drop a drawing on the map or choose Import. You can also draw with the tools above the map.",
            "muted",
            True,
        )
        self.welcome, blank = panel()
        blank.setContentsMargins(4, 20, 4, 4)
        blank.addWidget(self.empty)
        blank.addWidget(self.help)
        blank.addWidget(button("Import files…", self.browse, "", "import"))
        blank.addWidget(
            label(
                "DWG  /  DXF  /  KML  /  KMZ"
                if dwg.available()
                else "DXF  /  KML  /  KMZ",
                "muted",
            )
        )
        l.addWidget(self.welcome)
        l.addWidget(self.tree, 1)
        self.guide = label(
            "Double-click to zoom. Right-click for Properties. Use Ctrl to select multiple objects.",
            "guide",
            True,
        )
        l.addWidget(self.guide)
        self.all_visible = button("Show all", lambda: self.batch("visible", True, True))
        self.all_open = button("Unlock all", lambda: self.batch("locked", False, True))
        l.addLayout(row(self.all_visible, self.all_open))
        self.reports_btn = button("Import reports", self.report, "flat", "report")
        l.addWidget(self.reports_btn)
        self.props, p = panel()
        self.add_page(self.props)
        self.inspector = label("Selection", "head")
        p.addWidget(self.inspector)
        self.summary = label("", "muted", True)
        self.summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
        p.addWidget(self.summary)
        self.edit = QWidget()
        v = QVBoxLayout(self.edit)
        v.setContentsMargins(0, 0, 0, 0)
        v.addLayout(
            row(
                button("Zoom", self.fit_selected),
                button("Lock", lambda: self.batch("locked", True)),
                button("Hide", lambda: self.batch("visible", False)),
            )
        )
        self.adjustments = QWidget(self.props)
        self.adjustments.hide()
        v = QVBoxLayout(self.adjustments)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(label("ADJUST GEOMETRY", "section"))
        v.addWidget(
            label(
                "Metres · positive rotation is counterclockwise around the selection centre.",
                "muted",
                True,
            )
        )
        f = QFormLayout()
        self.dx = number(-1e7, 1e7)
        self.dy = number(-1e7, 1e7)
        self.angle = number(-360, 360)
        self.scale = number(0.00001, 1e5, 1, 5)
        for text, w in zip(
            ["East (m)", "North (m)", "Rotate (°)", "Scale ×"],
            [self.dx, self.dy, self.angle, self.scale],
        ):
            f.addRow(text, w)
        v.addLayout(f)
        v.addWidget(button("Apply adjustment", self.apply, "primary"))
        v.addWidget(button("Reset selected geometry", self.reset))
        p.addWidget(self.edit)
        p.addWidget(label("Map settings", "head"))
        self.back = combo(
            [
                ("Street  ·  OpenStreetMap", True),
                ("Offline  ·  Regional outline", False),
                ("Satellite · Sentinel-2", "sat"),
            ]
        )
        self.back.setCurrentIndex(0 if self.map.online else 1)
        self.back.currentIndexChanged.connect(self.basemap)
        layers.install(self, p)
        if self.settings.value("satellite", False, type=bool):
            self.back.setCurrentIndex(2)
        p.addWidget(label("GO TO COORDINATES", "section"))
        self.go = QLineEdit()
        self.go.setPlaceholderText("Latitude, longitude")
        self.go.returnPressed.connect(self.locate)
        p.addLayout(row(self.go, button("Go", self.locate)))
        p.addWidget(label("DISPLAY", "section"))
        for title, key in [
            ("Coordinate grid", "grid"),
            ("Show original outlines", "compare"),
        ]:
            cb = QCheckBox(title)
            cb.toggled.connect(lambda value, k=key: self.option(k, value))
            p.addWidget(cb)
        p.addStretch()
        p.addWidget(
            label(
                "For visual alignment. Verify positions against control points.",
                "muted",
                True,
            )
        )
        self.toolbar()
        self.sketch = Sketch(self)
        self.editor = Editor(self)
        self.status = label("")
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.coords = label("Latitude, longitude")
        self.mode = label("Select")
        self.statusBar().addWidget(self.status, 1)
        for w in [self.mode, self.coords, label("WGS 84  ·  ↑ N")]:
            self.statusBar().addPermanentWidget(w)
        self.coords.setMinimumWidth(202)
        self.map.cursorAt.connect(self.coords.setText)
        self.map.moved.connect(self.transform)
        self.setAcceptDrops(True)
        self.rebuild()
        self.say("Drag the map to pan  ·  Wheel to zoom  ·  Ctrl-click to add objects")

    def add_page(self, w):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(w)
        self.side.addWidget(scroll)

    def toolbar(self):
        bar = QToolBar()
        bar.setObjectName("mast")
        bar.setMovable(False)
        self.addToolBar(bar)
        self.bar = bar

        def tool(name, text, fn, tip, style="flat"):
            w = button(text, fn, style, name, tip)
            w.setProperty("mast", True)
            w.setIcon(icon(name, "#f4fbff"))
            bar.addWidget(w)
            return w

        logo = label("")
        logo.setPixmap(icon("logo", "#63dfc3").pixmap(27, 27))
        bar.addWidget(logo)
        bar.addWidget(label("Geo Studio", "brand"))
        tool("import", "Import", self.browse, "Import drawings  ·  Ctrl+I", "primary")
        self.out = tool(
            "export",
            "Export",
            self.export,
            "Convert all, visible or selected objects  ·  Ctrl+E",
        )
        tool("open", "Open", self.open_project, "Open workspace  ·  Ctrl+O")
        tool("save", "Save", self.save_project, "Save workspace as  ·  Ctrl+S")
        bar.addSeparator()
        self.undo = tool("undo", "", lambda: self.history(False), "Undo  ·  Ctrl+Z")
        self.redo = tool("redo", "", lambda: self.history(True), "Redo  ·  Ctrl+Y")
        bar.addSeparator()
        self.select = button(
            "Select",
            lambda: self.set_move(False),
            "flat",
            "select",
            "Select objects · V",
        )
        self.select.setCheckable(True)
        self.select.setChecked(True)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bar.addWidget(spacer)
        tool(
            "map",
            "Vicinity map",
            self.capture,
            "Frame and compose a map sheet",
            "flat",
        )
        tool(
            "left",
            "",
            lambda: self.left.setVisible(self.left.isHidden()),
            "Toggle object explorer",
        )
        tool(
            "right",
            "",
            lambda: self.side.setVisible(self.side.isHidden()),
            "Toggle inspector",
        )
        tool("theme", "", self.night, "Toggle light and dark themes")
        tool("help", "", self.help_dialog, "Keyboard shortcuts and map controls · F1")
        for key, redo in [("Ctrl+Z", False), ("Ctrl+Y", True)]:
            QShortcut(
                QKeySequence(key),
                self,
                activated=lambda r=redo: (
                    self.editor.history(r)
                    if self.editor.active
                    else self.shortcut(lambda: self.history(r))
                ),
            )
        for key, fn in [
            ("F1", self.help_dialog),
            ("Alt+Return", self.editor_open),
            ("Ctrl+I", self.browse),
            ("Ctrl+S", self.save_project),
            ("Ctrl+O", self.open_project),
            ("Ctrl+E", self.export),
            ("Ctrl+A", self.select_all),
            ("F", self.fit),
            ("M", lambda: self.set_move(True)),
            ("V", lambda: self.set_move(False)),
            ("Escape", self.escape),
        ]:
            QShortcut(QKeySequence(key), self, activated=lambda f=fn: self.shortcut(f))

    def help_dialog(self):
        QMessageBox.information(
            self,
            "Geo Studio controls",
            "WORKSPACE\nCtrl+I   Import files      Ctrl+E   Export geometry\nCtrl+O   Open workspace      Ctrl+S   Save as\nCtrl+Z   Undo      Ctrl+Y   Redo\n\n"
            "MAP\nWheel to zoom. Right-drag to pan in any tool.\nF   Fit visible objects      V   Select      Ctrl+A   Select all\nDouble-click an explorer entry to zoom to it.\n\n"
            "PROPERTIES\nRight-click an object or use Alt+Enter to edit.\nDrag a handle to move it. Click a vertex, then click\nwhere the next vertex should go. Right-click anywhere\nto delete it. Ctrl-click selects several handles.\nOK saves the edit. Esc discards it.",
        )

    def editor_open(self):
        self.editor.properties()

    def shortcut(self, fn):
        if self.editor.active:
            if fn == self.escape:
                self.editor.stop()
            return
        if (
            self.busy
            or self.placing
            or self.sheet_mode
            or isinstance(self.focusWidget(), (QLineEdit, QDoubleSpinBox))
        ):
            return
        fn()

    def escape(self):
        if self.editor.active:
            self.editor.stop()
            self.sync()
            return
        if self.sketch.mode:
            self.sketch.stop()
            self.say("Drawing cancelled")
            return
        self.map.cancel()
        self.map.selected.clear()
        self.sync()

    def say(self, text):
        self.status.setText(text)
        self.status.setToolTip(text)

    def fail(self, msg, detail=""):
        box = QMessageBox(QMessageBox.Warning, "Geo Studio", msg, parent=self)
        box.setTextFormat(Qt.PlainText)
        if detail:
            box.setDetailedText(detail)
        box.exec()

    def night(self):
        self.dark = not self.dark
        self.settings.setValue("night", self.dark)
        theme(self.dark)

    def option(self, k, value):
        setattr(self.map, k, value)
        self.map.update()

    def basemap(self):
        self.map.satellite = self.back.currentData() == "sat"
        self.settings.setValue("satellite", self.map.satellite)
        if self.map.satellite:
            self.map.zoom = max(8, self.map.zoom)
        self.option("online", bool(self.back.currentData()))
        self.settings.setValue("online", self.map.online)

    def locate(self):
        try:
            y, x = map(float, self.go.text().split(","))
            core.check([(x, y, 0)])
        except ValueError:
            return self.fail(
                "Enter latitude, then longitude. For example, 14.6, 120.98"
            )
        if not self.map.boundary.contains(world(x, y)):
            return self.fail("Coordinates outside " + self.map.region)
        self.map.at = world(x, y)
        self.map.zoom = 16
        self.map.update()

    def fit(self):
        self.map.fit([s for s in self.map.items if s.visible])

    def fit_selected(self):
        self.map.fit(self.chosen())

    def set_move(self, value):
        if value:
            return self.editor.properties(True)
        self.editor.stop()
        self.sketch.stop()
        self.map.move_mode = False
        self.select.setChecked(True)

        self.sync()
        self.say("Ctrl-click for multiple objects · Right-click for Properties")

    def chosen(self):
        return [self.map.items[i] for i in sorted(self.map.selected)]

    def select_all(self):
        self.map.selected = {
            i for i, s in enumerate(self.map.items) if s.visible and not s.locked
        }
        self.sync()

    def add_folder(self):
        name, ok = QInputDialog.getText(self, "Add folder", "Folder name")
        name = name.strip()
        if not ok or not name:
            return
        if name in self.folders:
            return self.fail("Choose a unique folder name.")
        self.record()
        self.folders.append(name)
        self.rebuild()
        self.say("Folder created · select objects and use Move to…")

    def to_folder(self):
        if not self.chosen():
            return self.fail("Select unlocked, visible objects first.")
        if not self.folders:
            return self.fail("Create a folder with + Folder first.")
        name, ok = QInputDialog.getItem(
            self,
            "Move objects",
            "Destination",
            ["Original file and layer", *self.folders],
            0,
            False,
        )
        if ok:
            self.batch("folder", name if name in self.folders else "")

    def snapshot(self):
        return (
            [replace(s) for s in self.map.items],
            self.map.selected.copy(),
            self.folders.copy(),
        )

    def record(self):
        self.past = (self.past + [self.snapshot()])[-40:]
        self.future.clear()
        self.dirty = True

    def history(self, forward):
        a, b = (self.future, self.past) if forward else (self.past, self.future)
        if a:
            b.append(self.snapshot())
            self.map.items, self.map.selected, self.folders = a.pop()
            self.rebuild()
            self.say("Redone" if forward else "Undone")

    def rebuild(self):
        self.editor.stop()
        with QSignalBlocker(self.tree):
            scroll = self.tree.verticalScrollBar().value()
            for key, node in getattr(self, "branches", {}).items():
                self.expanded[key] = node.isExpanded()
            self.tree.clear()
            self.nodes = []
            parents = self.branches = {}
            for folder in self.folders:
                key = ("folder", folder, None)
                node = QTreeWidgetItem(self.tree, [folder])
                node.ids = []
                node.setExpanded(self.expanded.get(key, True))
                parents[key] = node
            for i, s in enumerate(self.map.items):
                parent = self.tree
                hierarchy = [
                    (s.source, Path(s.source).name),
                    ((s.source, s.layer), s.layer),
                ]
                if s.folder:
                    hierarchy = [(("folder", s.folder, None), s.folder)]
                for key, text in hierarchy:
                    if key not in parents:
                        node = QTreeWidgetItem(parent, [text])
                        node.ids = []
                        node.setExpanded(self.expanded.get(key, True))
                        node.setToolTip(0, str(key))
                        parents[key] = node
                    parent = parents[key]
                    parent.ids.append(i)
                node = QTreeWidgetItem(parent, [("🔒 " if s.locked else "") + s.name])
                node.ids = [i]
                node.setToolTip(0, s.kind + " · " + s.crs + " · " + s.name)
                node.setCheckState(0, Qt.Checked if s.visible else Qt.Unchecked)
                pix = QPixmap(11, 11)
                pix.fill(QColor(s.color))
                node.setIcon(0, QIcon(pix))
                self.nodes.append(node)
            for n in parents.values():
                n.setText(0, n.text(0) + f"  ({len(n.ids)})")
                if not n.ids:
                    continue
                states = {self.map.items[i].visible for i in n.ids}
                n.setCheckState(
                    0,
                    Qt.PartiallyChecked
                    if len(states) > 1
                    else Qt.Checked
                    if True in states
                    else Qt.Unchecked,
                )
        self.filter_tree()
        self.tree.verticalScrollBar().setValue(scroll)
        self.map.geometry_cache.clear()
        self.map.images.clear()
        self.sync()

    def filter_tree(self):
        key = self.filter.text().lower()
        for i, node in enumerate(self.nodes):
            s = self.map.items[i]
            node.setHidden(
                key not in (s.name + s.layer + s.folder + Path(s.source).name).lower()
            )

    def check_item(self, node, _):
        state = node.checkState(0) == Qt.Checked
        self.record()
        for i in node.ids:
            self.map.items[i].visible = state
        QTimer.singleShot(0, self.rebuild)

    def tree_selection(self):
        self.map.selected = {i for n in self.tree.selectedItems() for i in n.ids}
        self.sync(False)

    def sync(self, from_map=True):
        m = self.map
        m.selected = {
            i for i in m.selected if m.items[i].visible and not m.items[i].locked
        }
        if from_map:
            with QSignalBlocker(self.tree):
                self.tree.clearSelection()
                for i in m.selected:
                    self.nodes[i].setSelected(True)

        self.sketch.fit.setEnabled(bool(m.selected))
        self.empty.setVisible(not m.items and not self.folders)
        self.help.setVisible(not m.items and not self.folders)
        self.count.setText(str(len(m.items)))
        self.undo.setEnabled(bool(self.past))
        self.redo.setEnabled(bool(self.future))
        self.out.setEnabled(bool(m.items))
        self.welcome.setVisible(not m.items and not self.folders)
        self.filter.setVisible(bool(m.items or self.folders))
        self.organize.setEnabled(bool(m.selected))
        self.guide.setVisible(bool(m.items))
        self.all_visible.setVisible(any(not s.visible for s in m.items))
        self.all_open.setVisible(any(s.locked for s in m.items))
        self.reports_btn.setVisible(bool(self.reports))
        self.summary.setVisible(bool(m.selected))
        self.inspector.setVisible(bool(m.selected))
        self.inspector.setText(
            "Selection" if len(m.selected) == 1 else f"{len(m.selected)} selected"
        )
        self.edit.setVisible(bool(m.selected))
        if m.selected and not self.editor.active:
            self.side.widget(0).verticalScrollBar().setValue(0)
        self.mode.setText(
            ("Move" if m.move_mode else "Select")
            + f"  ·  {len(m.selected)} selected    "
        )
        text = "Select an unlocked object on the map or in the explorer to inspect and adjust it."
        if m.selected:
            shapes = self.chosen()
            text = (
                f"{len(shapes)} objects  ·  {sum(len(s.pts) for s in shapes)} vertices"
            )
            if len(shapes) == 1:
                s = shapes[0]
                x, y, z = s.pts[0]
                text = (
                    f"{s.name}  ·  {s.kind.title()}\n{Path(s.source).name} / {s.layer}\n{s.crs}  ·  {len(s.pts)} vertices"
                    + (f"\n{y:.6f}, {x:.6f}  ·  Z {z:g}" if len(s.pts) == 1 else "")
                )
                if len(s.pts) > 1:
                    xs, ys, _ = zip(*s.pts)
                    if s.kind == "POLYGON":
                        a, d = core.GEOD.polygon_area_perimeter(xs, ys)
                        text += f"\n{abs(a):,.2f} m²  ·  {d:,.2f} m perimeter"
                    else:
                        text += f"\n{core.GEOD.line_length(xs, ys):,.2f} m length"
            self.summary.setToolTip(text)
        self.summary.setText(text)
        self.editor.sync()
        m.update()

    def batch(self, prop, value, all_items=False):
        items = self.map.items if all_items else self.chosen()
        if items:
            self.record()
            for s in items:
                setattr(s, prop, value)
            self.rebuild()

    def context(self, pos):
        n = self.tree.itemAt(pos)
        if not n:
            return
        menu = QMenu(self)
        if not n.ids:
            return
        if not set(n.ids).issubset(self.map.selected):
            self.map.selected = set(n.ids)
            self.sync()
        if self.chosen():
            self.editor.actions(menu)
        menu.addAction(
            "Zoom to objects", lambda: self.map.fit([self.map.items[i] for i in n.ids])
        )

        if self.chosen():
            menu.addAction("Select same type", self.similar)
            menu.addAction("Hide selected", lambda: self.batch("visible", False))
            menu.addAction("Lock selected", lambda: self.batch("locked", True))

        def unlock():
            self.record()
            for i in n.ids:
                self.map.items[i].locked = False
            self.rebuild()

        menu.addAction("Unlock this branch", unlock)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def similar(self):
        kinds = {s.kind for s in self.chosen()}
        self.map.selected = {i for i, s in enumerate(self.map.items) if s.kind in kinds}
        self.sync()

    def transform(self, x, y, angle=0, scale=1):
        if not self.map.selected or not self.editor.active:
            return
        if self.editor.index is not None and self.editor.ids:
            try:
                self.editor.commit(self.editor.transformed(x, y, angle, scale))
            except (RuntimeError, ValueError, ArithmeticError) as e:
                self.fail("Invalid vertex adjustment.", str(e))
            return
        shapes = self.chosen()
        try:
            pts = core.adjust(shapes, x, y, angle, scale)
        except (RuntimeError, ValueError, ArithmeticError) as e:
            return self.fail(
                "Adjustment exceeds the map limits. Try smaller values.", str(e)
            )
        self.editor.record()
        for s, p in zip(shapes, pts):
            s.pts = p
        self.sync()
        self.say("Preview updated · OK to save or Ctrl+Z to undo")

    def apply(self):
        if (
            self.scale.value() != 1
            and QMessageBox.question(
                self,
                "Scale geometry",
                f"Multiply actual horizontal dimensions by {self.scale.value():g}?",
            )
            != QMessageBox.Yes
        ):
            return
        self.transform(
            self.dx.value(), self.dy.value(), self.angle.value(), self.scale.value()
        )
        for w in [self.dx, self.dy, self.angle]:
            w.setValue(0)
        self.scale.setValue(1)

    def reset(self):
        if not self.editor.active:
            return
        self.editor.record()
        self.editor.ids.clear()
        for s in self.chosen():
            s.pts = s.original
        self.sync()
        self.fit_selected()

    def run(self, status, job, callback):
        self.busy = True
        self.bar.setEnabled(False)
        self.sketch.bar.setEnabled(False)
        self.split.setEnabled(False)
        self.say(status)
        self.callback = callback
        QThreadPool.globalInstance().start(Task(job, self.worker))

    def finished(self, result, error):
        self.busy = False
        self.bar.setEnabled(True)
        self.sketch.bar.setEnabled(True)
        self.split.setEnabled(True)
        if error:
            self.say("Operation stopped")
            self.fail(
                "Could not complete this operation. Check the file, format and destination.\n"
                + error[0][:300],
                error[1],
            )
            self.next_file()
        else:
            self.callback(result)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and not (
            self.busy or self.placing or self.sheet_mode or self.editor.active
        ):
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.queue.extend(
            u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()
        )
        self.next_file()

    def browse(self):
        self.queue.extend(
            QFileDialog.getOpenFileNames(
                self,
                "Import geometry",
                self.settings.value("dir", ""),
                "Geometry (*.dxf *.kml *.kmz *.dwg)"
                if dwg.available()
                else "Geometry (*.dxf *.kml *.kmz)",
            )[0]
        )
        self.next_file()

    def next_file(self):
        if not self.queue:
            return
        path = Path(self.queue.pop(0))
        self.settings.setValue("dir", str(path.parent))
        self.run("Reading " + path.name + "…", lambda: core.read(path), self.loaded)

    def loaded(self, d):
        if d.shapes[0].pts:
            self.accept_shapes(d, d.shapes)
            return
        self.placing = d
        self.previous = (self.map.at, self.map.zoom)
        self.start_panel()
        self.map.move_mode = False
        w, p = panel()
        p.addWidget(label("Locate drawing", "head"))
        a, b, c, y = core.bounds(pt for s in d.shapes for pt in s.raw)
        choices = core.candidates(d)
        hint = (
            f"GEODATA suggests EPSG:{d.hint}. Verify before use."
            if d.hint
            else f"{len(choices)} possible Philippine placements based on extent. None verified."
        )
        p.addWidget(
            label(
                f"{Path(d.shapes[0].source).name}\n{len(d.shapes)} objects  ·  {d.units}\nX {a:,.3f} to {c:,.3f}\nY {b:,.3f} to {y:,.3f}\n\n{hint}",
                "muted",
                True,
            )
        )
        p.addWidget(label("SOURCE COORDINATES", "section"))
        codes = list(
            dict.fromkeys(
                ([d.hint] if d.hint in core.ZONES else []) + choices + core.ZONES
            )
        )
        self.system = combo(
            [("Choose to preview…", None), ("Local · centre at map", 0)]
            + crs_options(codes)
        )
        p.addWidget(self.system)
        self.system.setToolTip(
            "EPSG codes ranked by drawing extent. Verify the drawing source."
        )
        self.chosen_code = label("", "muted", True)
        p.addWidget(self.chosen_code)
        self.factor = combo(
            [
                (f"Drawing units · {d.units} (×{d.factor:g})", d.factor),
                ("Metres", 1.0),
                ("Millimetres", 0.001),
                ("Feet", 0.3048),
                ("Centimetres", 0.01),
            ]
        )
        p.addWidget(self.factor)
        self.anchor = QLineEdit()
        self.anchor.hide()
        self.anchor.setPlaceholderText("Local centre · lat, lon")
        p.addWidget(self.anchor)
        self.anchor.returnPressed.connect(self.preview)
        self.refresh_local = button("Place at coordinates or map centre", self.preview)
        p.addWidget(self.refresh_local)
        self.refresh_local.hide()
        self.note = label(
            "Choose a source grid or select Local to position the drawing manually.",
            "guide",
            True,
        )
        p.addWidget(self.note)
        self.confirm = button("Confirm placement", self.confirm_dxf, "primary")
        self.confirm.setEnabled(False)
        self.task_bar(
            "Locate drawing",
            "Verify the preview before importing.",
            button("Skip drawing", self.skip),
            self.confirm,
        )
        p.addStretch()
        if not d.units or d.units.lower() in ("unitless", "none", "unspecified"):
            self.factor.setItemText(0, "Unspecified - assume metres")
        self.system.currentIndexChanged.connect(self.preview)
        self.factor.currentIndexChanged.connect(self.preview)
        self.anchor.textEdited.connect(lambda: self.confirm.setEnabled(False))
        self.add_page(w)
        self.side.setCurrentIndex(1)
        self.say("Choose how to interpret source coordinates")

    def task_bar(self, title, subtitle, cancel, done):
        self.task = QToolBar()
        self.task.setObjectName("tools")
        self.task.setMovable(False)
        self.insertToolBar(self.sketch.bar, self.task)
        for widget in [
            label(title + "   ", "head"),
            label(subtitle),
            flexible(),
            cancel,
            done,
        ]:
            self.task.addWidget(widget)
        self.task.show()

    def start_panel(self):
        self.editor.stop()
        self.sketch.stop()
        self.side.show()
        self.bar.setDisabled(True)
        self.sketch.bar.hide()
        self.left.setDisabled(True)

    def end_panel(self):
        if getattr(self, "task", None):
            self.removeToolBar(self.task)
            self.task.deleteLater()
            self.task = None
        child = self.side.widget(1)
        self.side.removeWidget(child)
        child.deleteLater()
        self.bar.setEnabled(True)
        self.sketch.bar.show()
        self.left.setEnabled(True)
        self.map.move_mode = False
        self.map.preview = []
        self.map.frame = None
        self.map.cancel()
        self.say("Ready")
        self.placing = None
        self.sheet_mode = False
        self.map.update()

    def preview(self):
        code = self.system.currentData()
        self.map.preview = []
        self.map.update()
        self.confirm.setEnabled(False)
        self.chosen_code.setText(self.system.currentText() if code else "")
        self.factor.setEnabled(code != 4326)
        self.anchor.setVisible(code == 0)
        self.refresh_local.setVisible(code == 0)
        self.factor.setVisible(code != 4326)
        if code is None:
            self.note.setText(
                "Choose a source grid or select Local to position the drawing manually."
            )
            return
        try:
            anchor = None
            if code == 0:
                anchor = degrees(self.map.at)
                if self.anchor.text().strip():
                    lat, lon = map(float, self.anchor.text().split(","))
                    core.check([(lon, lat, 0)])
                    anchor = (lon, lat)
            shapes = core.place(
                self.placing,
                code,
                1 if code == 4326 else self.factor.currentData(),
                anchor,
            )
            x, y = core.center(p for s in shapes for p in s.pts)
            region = (
                "Within Philippine bounds"
                if core.inside(x, y)
                else "Outside Philippine bounds"
            )
            self.note.setText(
                f"{region} · centre {y:.6f}, {x:.6f}\nVerify the zone and units. Local placement is approximate."
            )
            self.map.preview = shapes
            self.map.fit(shapes)
            self.confirm.setEnabled(True)
        except (RuntimeError, ValueError, ArithmeticError):
            self.note.setText(
                "Invalid placement. Check units, zone or local latitude and longitude."
            )

    def confirm_dxf(self):
        d, shapes = self.placing, self.map.preview
        self.end_panel()
        self.accept_shapes(d, shapes)

    def skip(self):
        self.map.at, self.map.zoom = self.previous
        self.end_panel()
        self.say("Skipped drawing")
        self.next_file()

    def accept_shapes(self, d, shapes):
        self.record()
        start = len(self.map.items)
        self.map.items.extend(shapes)
        self.map.selected = set(range(start, start + len(shapes)))
        self.sources.add(shapes[0].source)
        name = Path(shapes[0].source).name
        title = f"{name} · {len(shapes)} objects · {shapes[0].crs}"
        if any(not core.inside(*pt[:2]) for s in shapes for pt in s.pts):
            d.issues.append("Includes coordinates outside Philippine bounds.")
        self.reports.append("\n".join([title] + d.issues))
        self.rebuild()
        self.map.fit(shapes)
        if not any(
            self.map.boundary.contains(world(*pt)) for s in shapes for pt in s.pts
        ):
            title = "Outside " + self.map.region + " · " + title
        self.say(title + "  ·  See import reports")
        if len(d.issues) > 1:
            self.fail(
                title
                + "\n"
                + "\n".join(d.issues[:4])
                + "\nSee Import reports for details.",
                self.reports[-1],
            )
        self.next_file()

    def report(self):
        box = QDialog(self)
        box.setWindowTitle("Import reports")
        box.resize(620, 410)
        b = QVBoxLayout(box)
        t = QPlainTextEdit()
        t.setReadOnly(True)
        t.setPlainText("\n\n".join(self.reports) or "No imports yet.")
        b.addWidget(t)
        box.exec()

    def export(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Export geometry")
        dlg.setMinimumWidth(445)
        b = QVBoxLayout(dlg)
        b.setContentsMargins(21, 18, 21, 18)
        b.setSpacing(9)
        b.addWidget(label("Export geometry", "head"))
        scope = combo(
            [
                (f"All objects ({len(self.map.items)})", "all"),
                (
                    f"Visible objects ({sum(s.visible for s in self.map.items)})",
                    "visible",
                ),
                (f"Selected objects ({len(self.chosen())})", "selected"),
            ]
        )
        fmt = combo(
            [
                (s.upper(), s)
                for s in ["kmz", "kml", "dxf"] + (["dwg"] if dwg.available() else [])
            ]
        )
        fmt.setCurrentText(self.settings.value("format", "KMZ"))
        zone = combo(crs_options(core.ZONES[:-1]))
        zone.setCurrentIndex(
            max(0, zone.findData(self.settings.value("zone", 32651, type=int)))
        )
        for title, w in [
            ("INCLUDE", scope),
            ("FORMAT", fmt),
            ("CAD GRID · METRES", zone),
        ]:
            b.addWidget(label(title, "section"))
            b.addWidget(w)
        info = label("", "guide", True)
        info.setMinimumHeight(145)
        b.addWidget(info)

        def refresh():
            dxf = fmt.currentData() in ("dwg", "dxf")
            zone.setVisible(dxf)
            b.itemAt(b.indexOf(zone) - 1).widget().setVisible(dxf)
            info.setText(
                (
                    "CAD 2018 · verify the destination zone. DWG requires your installed AutoCAD 2021. Layer names may be sanitized. Names, folders, fills, widths, locks and visibility do not transfer. Record the grid separately."
                    if dxf
                    else "WGS 84 · Text becomes named points. Styles are simplified and nonzero heights treated as absolute metres."
                )
                + "\n\nCurves remain segmented. No vertical datum conversion. Check Import reports for omissions."
            )

        refresh()
        fmt.currentIndexChanged.connect(refresh)
        b.addLayout(
            row(
                button("Cancel", dlg.reject),
                button("Choose destination…", dlg.accept, "primary", "export"),
            )
        )
        if not dlg.exec():
            return
        items = self.map.items
        if scope.currentData() == "visible":
            items = [s for s in items if s.visible]
        if scope.currentData() == "selected":
            items = self.chosen()
        if not items:
            return self.fail("There are no objects in that selection.")
        if any(s.image for s in items):
            if (
                QMessageBox.question(
                    self,
                    "Image overlays",
                    "Geometry export omits images. Continue with vectors only?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
            items = [s for s in items if not s.image]
            if not items:
                return self.fail("Use Vicinity map to export images.")
        ext = fmt.currentData()
        code = zone.currentData()
        if ext in ("dwg", "dxf"):
            region = core.CRS(code).area_of_use
            outside = any(
                not (
                    region.west <= x <= region.east
                    and region.south <= y <= region.north
                )
                for item in items
                for x, y, _ in item.pts
            )
            if outside and (
                QMessageBox.question(
                    self,
                    "Outside destination grid",
                    f"Some objects fall outside the recommended extent of EPSG:{code}. Proceed with this grid?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        first = Path(items[0].source)
        path = QFileDialog.getSaveFileName(
            self,
            "Export",
            str(first.with_name(first.stem + "-converted." + ext)),
            f"{ext.upper()} (*.{ext})",
        )[0]
        if not path:
            return
        if Path(path).suffix.lower() != "." + ext:
            return self.fail("Use the selected file extension.")
        self.settings.setValue("format", fmt.currentText())
        self.settings.setValue("zone", code)
        crs = code if ext in ("dwg", "dxf") else 4326

        def done(_):
            self.say(f"Exported {len(items)} objects  ·  EPSG:{crs}  ·  {path}")
            QMessageBox.information(
                self,
                "Export complete",
                f"{len(items)} objects  ·  {ext.upper()}  ·  EPSG:{crs}\n{path}\n\n"
                + info.text(),
            )

        self.run(
            "Writing output…",
            lambda: core.export(path, items, code, self.sources),
            done,
        )

    def save_project(self):
        path = QFileDialog.getSaveFileName(
            self,
            "Save editable workspace",
            "Workspace.geostudio",
            "Workspace (*.geostudio)",
        )[0]
        if not path:
            return
        if Path(path).suffix.lower() != ".geostudio":
            return self.fail("Use the .geostudio extension.")
        m = self.map
        try:
            data = json.dumps(
                {
                    "version": 1,
                    "folders": self.folders,
                    "items": [asdict(s) for s in m.items],
                    "at": degrees(m.at),
                    "zoom": m.zoom,
                    "reports": self.reports,
                    "sources": list(self.sources),
                },
                allow_nan=False,
            )
            core.atomic(
                path, lambda tmp: tmp.write_text(data, encoding="utf8"), self.sources
            )
            self.dirty = False
            self.say("Saved " + path)
        except (OSError, ValueError, TypeError) as e:
            self.fail("Workspace could not be saved.", str(e))

    def discard(self):
        return (
            not self.dirty
            or QMessageBox.question(
                self,
                "Unsaved workspace",
                "Discard unsaved workspace changes?",
                QMessageBox.Discard | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            == QMessageBox.Discard
        )

    def open_project(self):
        path = QFileDialog.getOpenFileName(
            self, "Open workspace", "", "Workspace (*.geostudio)"
        )[0]
        if not path or not self.discard():
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf8"))
            if data["version"] != 1:
                raise ValueError("Unsupported version")
            items = [core.Shape(**s) for s in data["items"]]
            for s in items:
                if not (
                    isinstance(s.source, str)
                    and isinstance(s.name, str)
                    and isinstance(s.layer, str)
                    and isinstance(s.crs, str)
                    and s.kind in ("LINE", "POINT", "POLYGON", "TEXT")
                    and isinstance(s.color, str)
                    and len(s.color) == 7
                    and QColor(s.color).isValid()
                    and isinstance(s.alpha, int)
                    and 0 <= s.alpha <= 255
                    and isinstance(s.description, str)
                    and isinstance(s.fill, str)
                    and (not s.fill or QColor(s.fill).isValid())
                    and 0 < s.width <= 20
                ):
                    raise ValueError("Invalid workspace object")
                for pts in [s.original, s.pts]:
                    core.validate(s.kind, [tuple(p) for p in core.check(pts)])
            core.check([(*data["at"], 0)])
            at = world(*data["at"])
            zoom = min(24, max(1, float(data["zoom"])))
            sources = set(data["sources"]) | {s.source for s in items}
            reports = list(data["reports"])
            folders = data.get("folders", [])
            if not isinstance(folders, list) or any(
                not isinstance(f, str) for f in folders
            ):
                raise ValueError("Invalid folders")
            for shape in items:
                if shape.folder and shape.folder not in folders:
                    raise ValueError("Missing folder")
                if shape.image:
                    import base64

                    if not QPixmap().loadFromData(
                        base64.b64decode(shape.image, validate=True)
                    ):
                        raise ValueError("Invalid image")
        except (
            OSError,
            TypeError,
            KeyError,
            ValueError,
            IndexError,
            RecursionError,
            OverflowError,
        ) as e:
            return self.fail("Choose a valid Geo Studio workspace.", str(e))
        self.sources, self.reports = sources, reports
        self.sketch.stop()
        self.folders = folders
        self.map.items, self.map.at, self.map.zoom = items, at, zoom
        self.map.selected.clear()
        self.past.clear()
        self.future.clear()
        self.dirty = False
        self.rebuild()
        self.say("Opened " + path)

    def closeEvent(self, e):
        if self.editor.active:
            e.ignore()
            self.fail("Choose OK or Cancel in Properties before closing.")
            return
        if self.busy or not self.discard():
            e.ignore()

    def capture(self):
        from sheet import capture_panel

        self.sheet_mode = True
        self.start_panel()
        self.add_page(capture_panel(self))
        self.side.setCurrentIndex(1)


def main():
    app = QApplication(sys.argv)
    app.setOrganizationName("StandaloneTool")
    app.setApplicationName("Geo Studio")
    app.setStyle("Fusion")
    win = Studio()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
