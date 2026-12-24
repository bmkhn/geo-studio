"""Render the selected map extent and page furniture separately."""

from datetime import date
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
)

from studio_core import atomic
from viewport import INK, TEAL, font, scale_bar
from widgets import button, combo, label, panel, row

SIZES = [
    (1085, 740),
    (1920, 1080),
    (1080, 1350),
    (1080, 1080),
    (3508, 2480),
    (4961, 3508),
    (3300, 2550),
]


def dimensions(w, h):
    side = round(w * (0.34 if w < h else 0.29))
    return w - side, side


def render(m, w, h, fields, only):
    mw, side = dimensions(w, h)
    image = QImage(w, h, QImage.Format_RGB32)
    image.fill(Qt.white)
    image.setDotsPerMeterX(11811)
    image.setDotsPerMeterY(11811)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    try:
        r = m.frame
        ratio = mw / r.width()
        p.save()
        p.scale(ratio, ratio)
        p.translate(-r.topLeft())
        m.draw(p, r, True, only)
        p.restore()
        if m.missing:
            raise ValueError(
                "Coverage incomplete. Keep the frame inside map bounds. Wait for map tiles or use offline outlines."
            )
        if not m.online and not m.loaded:
            raise ValueError("Wait for regional outlines to load.")
        u = min(side / 310, h / 660)
        rect = QRectF(0, 0, mw, h)
        scale_bar(p, rect, m.metres(r.center()) / ratio, u)
        p.save()
        p.translate(45 * u, 52 * u)
        p.scale(u, u)
        p.setPen(Qt.NoPen)
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(), 28, 38)
        p.setPen(QColor(INK))
        p.setFont(font(13, True))
        p.drawText(QRectF(-15, -32, 30, 16), Qt.AlignCenter, "N")
        for sign, color in [(1, INK), (-1, TEAL)]:
            p.setBrush(QColor(color))
            p.setPen(Qt.NoPen)
            p.drawPolygon(
                QPolygonF([QPointF(0, -12), QPointF(sign * 13, 23), QPointF(0, 15)])
            )
        p.restore()
        p.setFont(font(11 * u))
        source = m.credit()
        if m.satellite:
            source = (
                "© ESA WorldCover project 2021 / Contains modified Copernicus\n"
                "Sentinel data (2021) processed by ESA WorldCover consortium\n"
                "CC BY 4.0 · Regional fallback: Natural Earth"
            )
        source = "\n".join([source, *m.extra_credit()])
        width = (
            max(p.fontMetrics().horizontalAdvance(line) for line in source.splitlines())
            + 16 * u
        )
        ch = (7 + 15 * len(source.splitlines())) * u
        credit = QRectF(mw - width, h - ch, width, ch)
        p.fillRect(credit, Qt.white)
        p.setPen(QColor(INK))
        p.drawText(credit, Qt.AlignCenter, source)
        p.fillRect(QRectF(mw, 0, side, h), QColor("#fbfaf6"))
        p.fillRect(QRectF(mw, 0, side, 8 * u), QColor(TEAL))
        p.fillRect(QRectF(mw, 0, 1 * u, h), QColor("#80999c"))
        margin = 25 * u
        x = mw + margin
        width = side - margin * 2

        def line(y):
            p.fillRect(QRectF(x, y, width, 1 * u), QColor("#bccfce"))

        def text(y, value, size=14, bold=False, color=INK, rows=1):
            p.setPen(QColor(color))
            p.setFont(font(size * u, bold))
            box = QRectF(x, y, width, rows * size * 1.5 * u)
            flags = Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap
            b = p.boundingRect(box, flags, value)
            if b.width() > width + 1 or b.height() > box.height() + 2:
                raise ValueError(
                    "Shorten the information panel text to fit this sheet."
                )
            p.drawText(box, flags, value)

        title, location, notes, author, stamp = fields
        text(30 * u, "V I C I N I T Y    /    M A P", 12, True, TEAL)
        text(65 * u, title, 29, True, INK, 3)
        text((204 if len(title) > 25 else 160) * u, location, 16, False, INK, 2)
        line(270 * u)
        lon, lat = m.coord(r.center())
        text(292 * u, "MAP CENTRE   /   WGS 84", 11, True, TEAL)
        text(317 * u, f"{lat:.6f}°,  {lon:.6f}°", 16, True)
        if notes:
            text(377 * u, "NOTES", 11, True, TEAL)
            text(402 * u, notes, 14, False, INK, 5)
        line(h - 124 * u)
        if author:
            text(h - 103 * u, author, 15, True, INK, 2)
        text(h - 49 * u, stamp, 13, False, TEAL)
    finally:
        p.end()
    return image


def compose(win, w, h, only):
    m = win.map
    dlg = QDialog(win)
    dlg.setWindowTitle("Compose vicinity map")
    dlg.resize(min(win.width() - 40, 1240), min(win.height() - 60, 800))
    outer = QHBoxLayout(dlg)
    preview = QLabel()
    preview.setMinimumSize(320, 320)
    preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
    preview.setAlignment(Qt.AlignCenter)
    outer.addWidget(preview, 1)
    form, v = panel()
    form.setFixedWidth(300)
    outer.addWidget(form)
    v.addWidget(label("2  /  Sheet details", "head"))
    v.addWidget(label(f"{w} × {h} pixels   ·   300 dpi", "muted"))
    fields = []
    default = win.chosen()[0].name if len(win.chosen()) == 1 else "Vicinity map"
    for title, value in zip(
        ["Title", "Location", "Notes", "Prepared by", "Date"],
        [default, "", "", "", date.today().isoformat()],
    ):
        v.addWidget(label(title.upper(), "section"))
        entry = QLineEdit(value)
        entry.setPlaceholderText("Optional" if title != "Title" else "Map title")
        v.addWidget(entry)
        fields.append(entry)
    v.addStretch()
    warn = label("", "muted", True)
    v.addWidget(warn)

    def draw():
        return render(m, w, h, [field.text() for field in fields], only)

    def refresh():
        try:
            img = draw()
            preview.setPixmap(
                QPixmap.fromImage(img).scaled(
                    preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
            warn.setText(
                "Raster tiles retain the original screen detail."
                if m.online
                else "Regional coastlines only. No street detail."
            )
            save.setEnabled(True)
            copy.setEnabled(True)
        except ValueError as e:
            warn.setText(str(e))
            save.setEnabled(False)
            copy.setEnabled(False)

    def export():
        path = QFileDialog.getSaveFileName(
            dlg,
            "Save map sheet",
            "Vicinity map.png",
            "PNG (*.png);;JPEG (*.jpg *.jpeg)",
        )[0]
        if not path:
            return
        try:
            if Path(path).suffix.lower() not in [".png", ".jpeg", ".jpg"]:
                raise ValueError("Choose a PNG or JPEG filename.")
            img = draw()

            def write(tmp):
                if not img.save(str(tmp)):
                    raise ValueError("Cannot write image.")

            atomic(path, write, win.sources)
            win.say("Saved " + path)
            dlg.saved = path
            dlg.accept()
        except (OSError, ValueError, RuntimeError) as e:
            win.fail("Map could not be saved. Check the filename and folder.", str(e))

    def clipboard():
        try:
            QApplication.clipboard().setImage(draw())
        except ValueError as e:
            return win.fail(str(e))
        warn.setText("Sheet copied to clipboard.")

    save = button("Export image…", export, "primary")
    copy = button("Copy image", clipboard)
    v.addWidget(save)
    v.addLayout(row(button("Back to frame", dlg.reject), copy))
    timer = QTimer(dlg)
    timer.setSingleShot(True)
    timer.timeout.connect(refresh)
    for f in fields:
        f.textChanged.connect(lambda: timer.start(220))
    dlg.setAttribute(Qt.WA_DeleteOnClose, False)
    dlg.setModal(True)
    QTimer.singleShot(0, refresh)
    if dlg.exec():
        win.end_panel()
        win.say("Saved " + dlg.saved)
    dlg.deleteLater()


def capture_panel(win):
    m = win.map
    widget, b = panel()
    b.addWidget(label("1  /  Map coverage", "head"))
    b.addWidget(
        label(
            "Drag the frame to reposition it. Resize from the bottom right. Right-drag to pan and scroll to zoom.",
            "guide",
            True,
        )
    )
    b.addWidget(label("COMPLETE SHEET", "section"))
    names = ["", "", "", "", "A4 · ", "A3 · ", "Letter · "]
    sizes = combo(
        [(name + f"{w} × {h}", i) for i, ((w, h), name) in enumerate(zip(SIZES, names))]
    )
    sizes.setCurrentIndex(win.settings.value("dimensions", 0, type=int))
    b.addWidget(sizes)
    only = QCheckBox("Selected objects only")
    only.setEnabled(bool(m.selected))
    b.addWidget(only)
    b.addWidget(label("BASE MAP", "section"))
    backdrop = combo([(win.back.itemText(i), i) for i in range(win.back.count())])
    backdrop.setCurrentIndex(win.back.currentIndex())
    backdrop.currentIndexChanged.connect(win.back.setCurrentIndex)
    b.addWidget(backdrop)

    def frame():
        w, h = SIZES[sizes.currentIndex()]
        win.settings.setValue("dimensions", sizes.currentIndex())
        m.capture(dimensions(w, h)[0] / h)

    sizes.currentIndexChanged.connect(frame)
    QTimer.singleShot(0, frame)

    centre = button("Fit selected geometry", win.fit_selected)
    centre.setEnabled(bool(m.selected))
    centre.setToolTip(
        "Select objects before opening Vicinity map"
        if not m.selected
        else "Centre the capture frame on the selection"
    )
    b.addWidget(label("COVERAGE", "section"))
    b.addWidget(centre)
    b.addWidget(button("Fit visible geometry", win.fit))

    def confirm():
        if only.isChecked() and not m.selected:
            return win.fail("Select objects first or clear Selected objects only.")
        w, h = SIZES[sizes.currentIndex()]
        try:
            render(m, w, h, [""] * 5, only.isChecked())
        except ValueError as e:
            return win.fail(str(e))
        compose(win, w, h, only.isChecked())

    b.addSpacing(12)
    win.task_bar(
        "Vicinity map",
        "Position the frame, then compose your sheet.",
        button("Cancel", win.end_panel),
        button("Compose sheet", confirm, "primary", "map"),
    )
    b.addStretch()
    win.say("Frame coverage  ·  North up")
    return widget
