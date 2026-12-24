"""Windows vertex, map menu and region checks."""

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit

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
pts = [(118.72, 9.74, 5), (118.73, 9.74, 6), (118.73, 9.75, 7)]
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

assert "Edit vertices" in opened
e = w.editor
e.toggle.click()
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
w.history(False)
assert m.items[0].pts == before


def rename():
    d = next(d for d in w.findChildren(QDialog) if d.isVisible())
    d.findChild(QLineEdit).setText("Edited")
    d.accept()


QTimer.singleShot(50, rename)
e.properties()
assert m.items[0].name == "Edited"
print(
    "Palawan, right-click, insert/remove, multi-drag, transform, undo and properties passed"
)
