"""Windows vertex, map menu and region checks."""

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from studio import Studio
from studio_core import Shape
from viewport import world

app = QApplication([])
app.setOrganizationName("GeoStudioQA")
app.setApplicationName("Vertex")
w = Studio()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.back.setCurrentIndex(1)
w.show()
app.processEvents()
m = w.map
m.region = "Palawan"
m.at = world(125, 15)
m.constrain()
assert m.limits().contains(m.at)
pts = [(118.74, 9.77, 5), (118.75, 9.77, 6), (118.75, 9.78, 7)]
s = Shape("Demo", "L", "POLYGON", pts, pts=pts, original=pts, source="Map drawings")
m.items = [s]
w.rebuild()
m.fit([s])
app.processEvents()
m.grab()
opened = []


def close_menu():
    menu = app.activePopupWidget()
    if menu:
        opened.extend(a.text() for a in menu.actions())
        menu.close()


QTimer.singleShot(100, close_menu)
pos = m.projection().map(world(*pts[0])).toPoint()
assert m.hit(pos) == 0
QTest.mouseClick(m, Qt.RightButton, pos=pos)

assert "Properties…" in opened
e = w.editor
e.props.click()
s = e.shape
assert e.index == 0
a, b, c = [p.toPoint() for p in e.points()]
QTest.mouseClick(m, Qt.LeftButton, pos=(a + b) / 2)
assert len(s.pts) == 4 and 5 < s.pts[1][2] < 6
e.remove()
assert len(s.pts) == 3
QTest.mouseClick(m, Qt.LeftButton, pos=a)
QTest.mouseClick(m, Qt.LeftButton, Qt.ControlModifier, pos=b)
assert len(e.ids) == 2
QTest.mousePress(m, Qt.LeftButton, pos=a)
QTest.mouseMove(m, a + QPoint(5, 5))
QTest.mouseRelease(m, Qt.LeftButton, pos=a + QPoint(5, 5))
assert s.pts[0] != pts[0] and s.pts[2] == pts[2]
before = s.pts
w.transform(1, 1, 5, 1.01)
assert before != s.pts and s.pts[2] == pts[2]
e.history(False)
assert m.items[0].pts == before
e.name.setText("Discard")
e.width.setValue(7.5)
e.update_field("fill", "#123abc")
e.finish(False)
assert (
    m.items[0].pts == pts
    and m.items[0].name == "Demo"
    and m.items[0].width == 2.5
    and not m.items[0].fill
)
e.properties()
e.name.setText("Edited")
app.processEvents()
app.processEvents()
w.grab().save(".work/properties.png")
w.resize(1100, 680)
app.processEvents()
w.night()
app.processEvents()
w.grab().save(".work/small.png")
w.resize(1380, 860)
app.processEvents()
a, b, c = [p.toPoint() for p in e.points()]
QTest.mouseClick(m, Qt.LeftButton, pos=a)
QTest.mouseClick(m, Qt.LeftButton, pos=(a + b) / 2 + QPoint(0, 8))
assert len(e.shape.pts) == 4
original = list(pts)
QTest.mouseClick(m, Qt.RightButton, pos=QPoint(3, 3))
assert e.shape.pts == original
QTest.mouseClick(m, Qt.LeftButton, pos=a)
QTest.mouseClick(m, Qt.LeftButton, pos=(a + b) / 2 + QPoint(0, 8))
assert e.ids == {1}
QTest.mousePress(m, Qt.RightButton, pos=QPoint(50, 50))
QTest.mouseMove(m, QPoint(95, 50))
QTest.mouseMove(m, QPoint(50, 50))
QTest.mouseRelease(m, Qt.RightButton, pos=QPoint(50, 50))
assert len(e.shape.pts) == 4
QTest.mouseClick(m, Qt.RightButton, pos=e.points()[2].toPoint())
assert e.shape.pts == original
QTest.mouseClick(m, Qt.RightButton, pos=a)
print("Right-click anywhere, over another vertex, no selection and right-drag passed")
assert len(e.shape.pts) == 3
e.finish(True)
assert m.items[0].name == "Edited" and w.bar.isEnabled() and not e.active
e.properties()
e.name.setText("Rejected")
QTest.keyClick(m, Qt.Key_Escape)
assert m.items[0].name == "Edited" and not e.active
w.history(False)
assert m.items[0].name == "Demo"
print("Properties, drag, insert, delete, cancel, OK, undo passed")
