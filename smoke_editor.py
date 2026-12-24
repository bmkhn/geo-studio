from studio import *
import tempfile
from PySide6.QtCore import QPoint

Path(".work").mkdir(exist_ok=True)
app = QApplication([])
app.setStyle("Fusion")
app.setOrganizationName("GeoStudioQA")
app.setApplicationName("Smoke")
QSettings().setValue("night", False)
QSettings().setValue("dimensions", 0)
w = Studio()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.back.setCurrentIndex(1)
w.show()
w.map.online = False
app.processEvents()
w.grab().save(".work/home.png")
print("loaded", len(w.map.land), w.size())
w.fail = lambda *a: print("notice", a[0][:120])
import ezdxf

with tempfile.TemporaryDirectory() as folder:
    doc = ezdxf.new("R2018", units=6)
    m = doc.modelspace()
    m.add_lwpolyline(
        [(500000, 1600000), (500130, 1600000), (500070, 1600100)], close=True
    )
    m.add_line((500010, 1600050), (500080, 1600050))
    path = Path(folder) / "example.dxf"
    doc.saveas(path)
    w.loaded(core.read(path))
    w.system.setCurrentIndex(w.system.findData(32651))
    assert len(w.map.preview) == 2
    w.confirm.click()
    app.processEvents()
    assert len(w.chosen()) == 2
    w.transform(10, 20, 15, 1.1)
    before = w.chosen()[0].original
    assert w.chosen()[0].pts != before
    w.undo.click()
    assert w.chosen()[0].pts == before
    w.redo.click()
    assert w.chosen()[0].pts != before
    w.grab().save(".work/edit.png")
    print("editor passed")
    from sheet import render, SIZES
    from PySide6.QtGui import QImage
    from PySide6.QtTest import QTest
    from unittest.mock import patch

    w.fit_selected()
    app.processEvents()
    w.set_move(True)
    p = w.map.hits[0].boundingRect().center().toPoint()
    old = w.chosen()[0].pts
    QTest.mousePress(w.map, Qt.LeftButton, pos=p)
    QTest.mouseMove(w.map, p + QPoint(15, 10))
    QTest.mouseRelease(w.map, Qt.LeftButton, pos=p + QPoint(15, 10))
    assert old != w.chosen()[0].pts
    print("drag passed")
    w.set_move(False)
    project = str(Path(folder) / "workspace.geostudio")
    with patch.object(QFileDialog, "getSaveFileName", return_value=(project, "")):
        w.save_project()
    with patch.object(QFileDialog, "getOpenFileName", return_value=(project, "")):
        w.open_project()
    assert len(w.map.items) == 2 and w.map.items[0].pts != w.map.items[0].original
    w.map.at = world(122, 12)
    w.map.zoom = 5.8
    w.capture()
    app.processEvents()
    sizes = w.side.currentWidget().findChild(QComboBox)
    for i, (width, height) in enumerate(SIZES):
        sizes.setCurrentIndex(i)
        app.processEvents()
        img = render(
            w.map,
            width,
            height,
            ["Reference area", "Philippines", "Test coverage", "Studio", "2026"],
            False,
        )
        assert img.width() == width and img.height() == height
        path = Path(folder) / "sheet.png"
        assert img.save(str(path))
        assert QImage(str(path)).size() == img.size()
        if i == 0:
            img.save(".work/sheet.png")
    print("workspace and 7 presets passed")
    w.end_panel()
    w.night()
    app.processEvents()
    w.grab().save(".work/dark.png")
