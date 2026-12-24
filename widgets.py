from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

PATHS = {
    "edit": "M4 16L17 3l4 4L8 20l-5 1zM14 6l4 4M13 21h8",
    "import": "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
    "export": "M12 15V3m-5 5 5-5 5 5M4 15v5h16v-5",
    "undo": "M4 10h10a6 6 0 0 1 0 12h-4M9 5l-5 5 5 5",
    "redo": "M20 10H10a6 6 0 0 0 0 12h4M15 5l5 5-5 5",
    "map": "M2 5l7-3 6 3 7-3v17l-7 3-6-3-7 3zM9 2v17m6-14v17",
    "select": "M4 3l16 9-7 1 4 7-3 1-4-7-4 5z",
    "move": "M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3",
    "fit": "M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6M9 12h6m-3-3v6",
    "save": "M4 3h13l4 4v14H3V3zM8 3v6h8V3M8 21v-7h8v7",
    "open": "M3 19V5h7l2 3h9v3M3 19l3-8h16l-3 8z",
    "theme": "M21 14A9 9 0 1 1 10 3a9 9 0 0 0 11 11Z",
    "logo": "M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5",
    "left": "M3 4h18v16H3zM9 4v16",
    "right": "M3 4h18v16H3zM15 4v16",
    "plus": "M4 12h16M12 4v16",
    "minus": "M4 12h16",
}


def icon(name, color):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pix = QPixmap(40, 40)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    return QIcon(pix)


def theme(dark):
    bg, paper, txt, dim, border, hover, accent = (
        ("#111e2a", "#192936", "#edf4fc", "#b1c5d1", "#374c5c", "#284254", "#6edace")
        if dark
        else ("#eef3f6", "white", "#183344", "#577082", "#dbe4e9", "#e2f3f1", "#006d67")
    )
    app = QApplication.instance()
    app.setProperty("ink", txt)
    app.setStyleSheet(f"""
    QWidget {{color:{txt};font: 13px 'Segoe UI';}}
    QMainWindow,QDialog,QSplitter,QScrollArea {{background:{bg}}}
    QWidget#panel,QToolBar,QMenu,QTreeWidget,QStatusBar,QComboBox QAbstractItemView {{background:{paper};border:0}}
    QToolBar {{padding:6px;spacing:4px;border-bottom:1px solid {border}}}
    QToolBar::separator {{background:{border};width:1px;margin:4px 5px}}
    QSplitter::handle {{background:{border}}}
    QPushButton,QLineEdit,QComboBox,QDoubleSpinBox,QSpinBox,QPlainTextEdit {{
        background:{paper};border:1px solid {border};border-radius:5px;padding:6px;min-height:17px}}
    QPushButton {{font-weight:600;padding:6px 9px}}
    QPushButton#flat {{border-color:transparent}}
    QPushButton:hover,QMenu::item:selected,QTreeWidget::item:hover {{background:{hover}}}
    QPushButton:checked,QTreeWidget::item:selected {{background:{hover};color:{accent}}}
    QPushButton:checked {{border-color:{accent}}}
    QPushButton#primary {{background:#007b72;color:white;border-color:#007b72}}
    QPushButton#primary:hover {{background:#00605a}}
    QPushButton:disabled,QPushButton#primary:disabled {{color:{dim};background:{bg};border-color:{border}}}
    QLineEdit:focus,QComboBox:focus,QDoubleSpinBox:focus {{border:1px solid {accent}}}
    QLabel#head {{font:600 16px 'Segoe UI'}}
    QLabel#brand {{font:700 17px 'Segoe UI';color:{accent};padding:0 7px}}
    QLabel#muted {{color:{dim};font-size:12px}}
    QLabel#section {{font:700 11px 'Segoe UI';color:{accent};letter-spacing:1px;padding-top:7px}}
    QTreeWidget::item {{height:27px;border-radius:4px}}
    QMenu::item {{padding:6px 14px}}
    QStatusBar {{padding:2px 9px}}
    QToolTip {{background:#163341;color:white;border:0;padding:6px}}
    """)
    for w in app.allWidgets():
        if w.property("symbol"):
            w.setIcon(
                icon(
                    w.property("symbol"),
                    "white" if w.objectName() == "primary" else txt,
                )
            )


def label(text, style="muted", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(style)
    w.setWordWrap(wrap)
    return w


def button(text, fn, style="", symbol=None, tip=""):
    w = QPushButton(text)
    w.setObjectName(style)
    if symbol:
        w.setProperty("symbol", symbol)
        w.setIcon(
            icon(
                symbol,
                "white"
                if style == "primary"
                else QApplication.instance().property("ink"),
            )
        )
        w.setIconSize(QSize(18, 18))
    if tip:
        w.setToolTip(tip)
    w.clicked.connect(lambda: fn())
    return w


def row(*widgets):
    box = QHBoxLayout()
    box.setSpacing(5)
    for w in widgets:
        if w is None:
            box.addStretch()
        else:
            box.addWidget(w)
    return box


def panel():
    w = QWidget()
    w.setObjectName("panel")
    b = QVBoxLayout(w)
    b.setContentsMargins(13, 13, 13, 13)
    b.setSpacing(9)
    return w, b


def combo(entries):
    w = QComboBox()
    for text, data in entries:
        w.addItem(text, data)
    w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    w.setMinimumContentsLength(6)
    return w


def number(lo, hi, default=0, digits=3):
    w = QDoubleSpinBox()
    w.setDecimals(digits)
    w.setRange(lo, hi)
    w.setValue(default)
    w.setButtonSymbols(QAbstractSpinBox.NoButtons)
    return w
