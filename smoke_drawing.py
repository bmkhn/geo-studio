from viewport import world

"""Desktop smoke checks for drawing, folders and frame selection."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QMessageBox,
    QPushButton,
)

from studio import Studio

app = QApplication([])
app.setOrganizationName("GeoStudioQA")
app.setApplicationName("Drawing")
QSettings().setValue("satellite", False)
w = Studio()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.back.setCurrentIndex(1)
w.show()
app.processEvents()
m = w.map
m.at = world(120.99, 14.61)
m.zoom = 16
app.processEvents()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "overlay.png"
    m.grab().save(str(path))
    for mode, n in [
        ("Placemark", 1),
        ("Path", 2),
        ("Polygon", 3),
        ("Image", 2),
        ("Measure", 2),
    ]:
        with (
            patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")),
            patch.object(QInputDialog, "getText", return_value=(mode, True)),
            patch.object(QMessageBox, "information") as msg,
        ):
            w.sketch.actions[mode].click()
            assert w.sketch.mode == mode
            for pos in [QPoint(150, 160), QPoint(500, 400), QPoint(150, 450)][:n]:
                QTest.mouseClick(m, Qt.LeftButton, pos=pos)
            if w.sketch.mode:
                w.sketch.finish()
            if mode == "Measure":
                assert "km" in msg.call_args.args[2]
            app.processEvents()
            print(mode, len(m.items))
    assert len(m.items) == 4 and m.images
    with patch.object(QInputDialog, "getText", return_value=("Field", True)):
        w.add_folder()
    w.select_all()
    with patch.object(QInputDialog, "getItem", return_value=("Field", True)):
        w.to_folder()
    assert all(s.folder == "Field" for s in m.items)
    root = w.tree.topLevelItem(0)
    root.setExpanded(False)
    for state in [Qt.Unchecked, Qt.Checked]:
        root.setCheckState(0, state)
        app.processEvents()
        root = w.tree.topLevelItem(0)
        assert not root.isExpanded()
    w.select_all()
    w.capture()
    app.processEvents()
    next(
        b
        for b in w.side.currentWidget().findChildren(QPushButton)
        if b.text() == "Fit selected geometry"
    ).click()
    w.end_panel()
    proj = str(Path(folder) / "draw.geostudio")
    with patch.object(QFileDialog, "getSaveFileName", return_value=(proj, "")):
        w.save_project()
    w.folders = []
    with patch.object(QFileDialog, "getOpenFileName", return_value=(proj, "")):
        w.open_project()
    assert w.folders == ["Field"] and len(m.items) == 4 and m.items[-1].image
    print("Folders, visibility, fit, image persistence passed")
