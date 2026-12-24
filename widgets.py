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
    "Placemark": "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
    "Path": "M4 16V8h10v8h6M2 16h4v4H2zM18 14h4v4h-4zM12 6h4v4h-4z",
    "Polygon": "M4 9l9-6 8 8-4 10-13-3zM2 7h4v4H2zM11 1h4v4h-4zM15 19h4v4h-4z",
    "Image": "M3 4h18v16H3zM3 17l5-6 4 4 3-3 6 6M17 8a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0",
    "Measure": "M2 16L16 2l6 6L8 22zM6 12l3 3M10 8l3 3M14 4l3 3",
    "folder": "M2 6h8l2 2h10v12H2zM12 11v6m-3-3h6",
    "check": "M4 13l5 5L20 6",
    "home": "M2 11l10-8 10 8M5 10v11h14V10M10 21v-7h4v7",
    "report": "M5 3h10l4 4v14H5zM9 9h3m-3 4h6m-6 4h6",
    "help": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9c0-4 6-4 6 0 0 2-3 2-3 5m0 3v.1",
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
    QToolBar#mast {{background:#102839;border:0;padding:8px 12px;spacing:5px}}
    QToolBar#mast QPushButton {{color:#f1f7fa;background:transparent;border-color:transparent;padding:7px 10px}}
    QToolBar#mast QPushButton:hover {{background:#274659}}
    QToolBar#mast QPushButton#primary {{background:#007e75;border:1px solid #259e93}}
    QToolBar#mast QPushButton#primary:hover {{background:#00675f}}
    QToolBar#mast QPushButton:disabled {{color:#91a7b5}}
    QToolBar#mast::separator {{background:#3a5566;margin:5px 7px}}
    QToolBar#mast QLabel {{color:white}}
    QToolBar#mast QLabel#brand {{font:700 18px 'Segoe UI';padding:0 14px 0 4px}}
    QToolBar#mast QLabel#muted {{color:#b5cbd6}}
    QToolBar#tools {{padding:6px 12px;spacing:4px}}
    QToolBar#tools QPushButton:checked {{background:{hover};border:1px solid {accent}}}
    QTreeWidget::item {{height:31px;padding:0 3px}}
    QTreeWidget::item:selected {{font-weight:600}}
    QCheckBox {{spacing:9px;padding:3px 0}}
    QCheckBox::indicator {{width:15px;height:15px;border-radius:4px;border:1px solid #8ba2af;background:{paper}}}
    QCheckBox::indicator:checked {{background:#007b72;border:3px solid {paper};outline:1px solid #007b72;width:11px;height:11px}}
    QLabel#guide {{background:{bg};color:{dim};border-radius:7px;padding:11px;font-size:12px}}
    QLabel#count {{border-radius:10px;background:{hover};color:{accent};padding:3px 9px;font-weight:600}}
    QLabel#metric {{color:{txt};font:600 14px 'Segoe UI'}}
    QLabel#sub {{font:600 13px 'Segoe UI';color:{txt}}}
    QLabel#section {{padding-top:9px;color:{dim};font:700 11px 'Segoe UI'}}
    QScrollBar:vertical {{width:8px;background:{bg}}}
    QScrollBar::handle:vertical {{background:#8199a5;border-radius:4px;min-height:30px}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0px}}
    QDialog {{background:{paper}}}
    QLineEdit,QComboBox,QDoubleSpinBox {{min-height:20px;padding:6px 8px}}
    QStatusBar {{border-top:1px solid {border}}}
    QTabWidget::pane {{border:0;border-top:1px solid {border};background:{paper}}}
    QTabBar::tab {{background:{paper};color:{dim};padding:8px 13px;border-bottom:2px solid transparent;font-weight:600}}
    QTabBar::tab:selected {{color:{accent};border-bottom-color:{accent}}}
    QTabBar::tab:hover {{background:{hover}}}
    QToolTip {{background:#163341;color:white;border:0;padding:6px}}
    """)
    for w in app.allWidgets():
        if w.property("symbol"):
            w.setIcon(
                icon(
                    w.property("symbol"),
                    "white"
                    if w.objectName() == "primary" or w.property("mast")
                    else txt,
                )
            )


def label(text, style="muted", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(style)
    w.setWordWrap(wrap)
    if wrap:
        w.setMinimumHeight(18)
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
        w.setAccessibleName(text or tip.split("·")[0].strip())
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


def flexible():
    from PySide6.QtWidgets import QSizePolicy

    w = QWidget()
    w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    return w
