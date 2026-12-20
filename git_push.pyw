# -*- coding: utf-8 -*-
"""Compact 3D Glassmorphic Git Tool (Push / Pull / Init).

Run: pythonw git_push_modal.pyw [repo_dir]   (or python git_push_modal.pyw [repo_dir])

Requires: PySide6  (pip install PySide6)
"""
from functools import lru_cache
import math
import os
import random
import subprocess
import sys
import tempfile
import threading
import traceback

from PySide6.QtCore import (
    QByteArray,
    QEasingCurve,
    QObject,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QSyntaxHighlighter,
    QTextCharFormat,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "Git Tool"

ACCENT = "#8B5CF6"
ACCENT_2 = "#3B82F6"
CYAN = "#22D3EE"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
GREEN = "#34D399"
RED = "#F87171"
AMBER = "#FBBF24"

MONO_FAMILIES = ["Cascadia Mono", "Consolas", "JetBrains Mono", "Menlo", "monospace"]
UI_FAMILIES = [
    "Segoe UI Variable Text",
    "Segoe UI",
    "Inter",
    "SF Pro Text",
    "Helvetica Neue",
    "Arial",
]
DPR = 2

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#8B5CF6"/><stop offset="1" stop-color="#22D3EE"/></linearGradient>
<linearGradient id="s" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#FFFFFF" stop-opacity="0.45"/>
<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<rect x="2" y="2" width="60" height="60" rx="16" fill="url(#g)"/>
<path d="M2 18a16 16 0 0 1 16-16h28a16 16 0 0 1 16 16v12H2z" fill="url(#s)"/>
<line x1="22" y1="18" x2="22" y2="46" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>
<line x1="22" y1="40" x2="42" y2="29" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>
<line x1="42" y1="29" x2="42" y2="16" stroke="#34D399" stroke-width="4.5" stroke-linecap="round"/>
<path d="M36 22l6-7 6 7" fill="none" stroke="#34D399" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="22" cy="18" r="5" fill="#FFFFFF"/>
<circle cx="22" cy="46" r="5" fill="#FFFFFF"/>
</svg>"""

ICONS = {
    "upload": '<path d="M12 19V5"/><path d="m5 12 7-7 7 7"/><path d="M5 21h14"/>',
    "download": '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/><path d="M5 21h14"/>',
    "rocket": '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/>',
    "check": '<path d="M5 12l5 5L20 7"/>',
    "alert": '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16v.5"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.5"/>',
    "terminal": '<path d="M4 17l6-5-6-5"/><path d="M12 19h8"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
}


def _render_svg(svg: str, size: int, dpr: int = DPR) -> QPixmap:
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    renderer.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


@lru_cache(maxsize=256)
def svg_pixmap(name: str, color: str, size: int) -> QPixmap:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round">{ICONS[name]}</svg>'
    )
    return _render_svg(svg, size)


@lru_cache(maxsize=32)
def logo_pixmap(size: int, dpr: int = DPR) -> QPixmap:
    return _render_svg(LOGO_SVG, size, dpr)


def app_icon() -> QIcon:
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128):
        ic.addPixmap(logo_pixmap(s, 1))
    return ic


def make_label(text="", role=None, size=12, weight=QFont.Normal, mono=False, spacing=0.0) -> QLabel:
    lb = QLabel(text)
    f = QFont(QApplication.font())
    if mono:
        f.setFamilies(MONO_FAMILIES)
    f.setPixelSize(size)
    f.setWeight(weight)
    if spacing:
        f.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    lb.setFont(f)
    if role:
        lb.setProperty("role", role)
    return lb


STYLE = f"""
QLabel {{ background: transparent; color: {TEXT}; }}
QLabel[role="muted"] {{ color: {MUTED}; }}
QLabel[role="title"] {{ color: #F8FAFC; }}

QLineEdit {{
    background: rgba(15, 23, 42, 0.58);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px; padding: 0 11px; color: {TEXT};
    selection-background-color: rgba(139, 92, 246, 0.55); font-size: 12px;
}}
QLineEdit:hover {{ border-color: rgba(255, 255, 255, 0.28); }}
QLineEdit:focus {{ border: 1px solid {CYAN}; background: rgba(34, 211, 238, 0.08); }}

QPlainTextEdit#log {{
    background: rgba(5, 8, 18, 0.52);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px; padding: 8px; color: #CBD5E1;
    selection-background-color: rgba(139, 92, 246, 0.50);
}}

QScrollBar:vertical {{ background: transparent; width: 6px; margin: 3px 2px; }}
QScrollBar::handle:vertical {{ background: rgba(255, 255, 255, 0.18); border-radius: 3px; min-height: 22px; }}
QScrollBar::handle:vertical:hover {{ background: rgba(34, 211, 238, 0.45); }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background: rgba(15, 23, 42, 0.95); color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 0.15);
    padding: 5px 8px; border-radius: 7px;
}}
"""


class GlassCard(QFrame):
    def __init__(self, strength: float = 1.0, radius: float = 15.0, parent=None):
        super().__init__(parent)
        self.strength = strength
        self.radius = radius

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        s = self.strength

        fill = QLinearGradient(r.topLeft(), r.bottomRight())
        fill.setColorAt(0.0, QColor(30, 41, 59, int(115 * s)))
        fill.setColorAt(0.5, QColor(15, 23, 42, int(92 * s)))
        fill.setColorAt(1.0, QColor(15, 23, 42, int(132 * s)))
        p.fillPath(path, fill)

        sheen = QLinearGradient(r.topLeft(), QPointF(r.left(), r.top() + 40))
        sheen.setColorAt(0.0, QColor(255, 255, 255, int(24 * s)))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillPath(path, sheen)

        edge = QLinearGradient(r.topLeft(), r.bottomRight())
        edge.setColorAt(0.0, QColor(255, 255, 255, int(82 * s)))
        edge.setColorAt(0.5, QColor(139, 92, 246, int(48 * s)))
        edge.setColorAt(1.0, QColor(34, 211, 238, int(38 * s)))
        p.setPen(QPen(QBrush(edge), 1.0))
        p.drawPath(path)


class AnimButton(QPushButton):
    def __init__(self, text="", icon_name=None, variant="ghost", tooltip="", height=34):
        super().__init__(text)
        self.variant = variant
        self.icon_name = icon_name
        self._t = 0.0
        f = QFont(QApplication.font())
        f.setPixelSize(12)
        f.setWeight(QFont.DemiBold)
        self.setFont(f)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setFixedHeight(height)
        if tooltip:
            self.setToolTip(tooltip)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_t)

    def sizeHint(self):
        h = self.height()
        if not self.text():
            return QSize(h, h)
        w = self.fontMetrics().horizontalAdvance(self.text()) + 24
        if self.icon_name:
            w += 18
        return QSize(w, h)

    def _on_t(self, v):
        self._t = float(v)
        self.update()

    def _go(self, end):
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(end)
        self._anim.start()

    def enterEvent(self, e):
        self._go(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._go(0.0)
        super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isDown():
            r.translate(0, 1)
        t, en = self._t, self.isEnabled()
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)

        if en and self.variant == "primary":
            k = 100 + int(18 * t)
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0, QColor(ACCENT).lighter(k))
            g.setColorAt(1, QColor(CYAN).lighter(k - 8))
            p.fillPath(path, g)
            top = QLinearGradient(r.topLeft(), QPointF(r.left(), r.center().y()))
            top.setColorAt(0, QColor(255, 255, 255, int(65 + 30 * t)))
            top.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillPath(path, top)
            p.setPen(QPen(QColor(255, 255, 255, int(75 + 45 * t)), 1))
            p.drawPath(path)
            fg = QColor("#FFFFFF")
        elif en:
            p.fillPath(path, QColor(255, 255, 255, int(16 + 24 * t)))
            p.setPen(QPen(QColor(255, 255, 255, int(35 + 40 * t)), 1))
            p.drawPath(path)
            fg = QColor(TEXT)
        else:
            p.fillPath(path, QColor(255, 255, 255, 10))
            p.setPen(QPen(QColor(255, 255, 255, 20), 1))
            p.drawPath(path)
            fg = QColor("#64748B")

        if self.hasFocus():
            p.setPen(QPen(QColor(CYAN), 1.5))
            p.drawPath(path)

        text = self.text()
        ic_sz = 14
        iw = ic_sz if self.icon_name else 0
        gap = 6 if (self.icon_name and text) else 0
        tw = self.fontMetrics().horizontalAdvance(text) if text else 0
        x = r.center().x() - (iw + gap + tw) / 2.0
        if self.icon_name:
            pm = svg_pixmap(self.icon_name, fg.name(), ic_sz)
            p.drawPixmap(QPointF(x, r.center().y() - ic_sz / 2.0), pm)
        if text:
            p.setFont(self.font())
            p.setPen(fg)
            p.drawText(
                QRectF(x + iw + gap, r.top(), tw + 4, r.height()),
                Qt.AlignVCenter | Qt.AlignLeft,
                text,
            )


class GlassTabs(QWidget):
    """Animated 3-tab glass switcher."""

    changed = Signal(int)

    def __init__(self, labels=("Push", "Pull", "Init")):
        super().__init__()
        self.labels = list(labels)
        self.index = 0
        self._pos = 0.0
        self.setFixedHeight(34)
        self.setCursor(Qt.PointingHandCursor)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_pos)

    def _on_pos(self, v):
        self._pos = float(v)
        self.update()

    def set_index(self, idx: int):
        idx = max(0, min(len(self.labels) - 1, idx))
        if idx == self.index:
            return
        self.index = idx
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(float(idx))
        self._anim.start()
        self.changed.emit(idx)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            w = self.width() / len(self.labels)
            idx = int(e.position().x() // w)
            self.set_index(idx)
        super().mousePressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        outer = QPainterPath()
        outer.addRoundedRect(r, 11, 11)
        p.fillPath(outer, QColor(10, 15, 30, 150))
        p.setPen(QPen(QColor(255, 255, 255, 32), 1))
        p.drawPath(outer)

        n = len(self.labels)
        pad = 3.0
        tab_w = (r.width() - pad * 2) / n
        thumb = QRectF(r.left() + pad + self._pos * tab_w, r.top() + pad, tab_w, r.height() - pad * 2)
        tp = QPainterPath()
        tp.addRoundedRect(thumb, 9, 9)
        tg = QLinearGradient(thumb.topLeft(), thumb.bottomRight())
        tg.setColorAt(0.0, QColor(ACCENT).lighter(112))
        tg.setColorAt(1.0, QColor(CYAN).darker(115))
        p.fillPath(tp, tg)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.drawPath(tp)

        f = QFont(QApplication.font())
        f.setPixelSize(12)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        for i, label in enumerate(self.labels):
            tr = QRectF(r.left() + pad + i * tab_w, r.top(), tab_w, r.height())
            p.setPen(QColor("#FFFFFF") if i == self.index else QColor(MUTED))
            p.drawText(tr, Qt.AlignCenter, label)


class StatusPill(QWidget):
    COLORS = {"idle": MUTED, "running": CYAN, "done": GREEN, "error": RED}

    def __init__(self):
        super().__init__()
        self.kind, self.text = "idle", "Ready"
        self._phase = 0.0
        self.setFixedHeight(25)
        f = QFont(QApplication.font())
        f.setPixelSize(11)
        f.setWeight(QFont.DemiBold)
        self.setFont(f)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._pulse)
        self._fit()

    def _fit(self):
        self.setFixedWidth(self.fontMetrics().horizontalAdvance(self.text) + 36)

    def set_state(self, kind, text):
        self.kind, self.text = kind, text
        self._fit()
        if kind == "running":
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _pulse(self):
        self._phase = (self._phase + 0.1) % (2 * math.pi)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QColor(self.COLORS.get(self.kind, MUTED))
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, r.height() / 2, r.height() / 2)
        bg = QColor(c)
        bg.setAlpha(32)
        p.fillPath(path, bg)
        bd = QColor(c)
        bd.setAlpha(115)
        p.setPen(QPen(bd, 1))
        p.drawPath(path)
        cx, cy = 13.5, r.center().y()
        if self.kind == "running":
            k = (math.sin(self._phase) + 1) / 2
            halo = QColor(c)
            halo.setAlpha(int(95 * (1 - k)))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(cx, cy), 3.5 + 5.0 * k, 3.5 + 5.0 * k)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawEllipse(QPointF(cx, cy), 3.5, 3.5)
        p.setPen(QColor(TEXT))
        p.drawText(QRectF(23, 0, self.width() - 27, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text)


class PipelineBar3D(QWidget):
    STAGES = [("add", "Stage"), ("commit", "Commit"), ("push", "Push")]

    def __init__(self):
        super().__init__()
        self.setFixedHeight(36)
        self.states = {k: "idle" for k, _ in self.STAGES}
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    def _tick(self):
        self._phase = (self._phase + 1.1) % 32.0
        self.update()

    def set_step(self, key: str, state: str):
        self.states[key] = state
        if any(v == "run" for v in self.states.values()):
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def reset(self):
        for k in self.states:
            self.states[k] = "idle"
        self._timer.stop()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = len(self.STAGES)
        gap = 8.0
        pill_w = (w - gap * (n - 1)) / n
        pill_h = 30.0
        y = (h - pill_h) / 2.0

        palette = {
            "idle": (QColor(30, 41, 59, 130), QColor(255, 255, 255, 42), QColor(MUTED)),
            "run": (QColor(AMBER), QColor(255, 255, 255, 140), QColor("#1E1B08")),
            "ok": (QColor(GREEN), QColor(CYAN), QColor("#042419")),
            "err": (QColor(RED), QColor(255, 255, 255, 120), QColor("#2B050B")),
        }

        f = QFont(QApplication.font())
        f.setPixelSize(11)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)

        for i, (key, label) in enumerate(self.STAGES):
            r = QRectF(i * (pill_w + gap), y, pill_w, pill_h)
            path = QPainterPath()
            path.addRoundedRect(r, 9, 9)
            st = self.states[key]
            bg, border, fg = palette[st]
            p.fillPath(path, bg)
            if st == "run":
                p.save()
                p.setClipPath(path)
                p.setBrush(QColor(255, 255, 255, 45))
                p.setPen(Qt.NoPen)
                sx = -32 + self._phase
                while sx < r.right() + 32:
                    poly = QPainterPath()
                    poly.moveTo(sx, r.bottom())
                    poly.lineTo(sx + 10, r.bottom())
                    poly.lineTo(sx + 18, r.top())
                    poly.lineTo(sx + 8, r.top())
                    poly.closeSubpath()
                    p.drawPath(poly)
                    sx += 32
                p.restore()
            p.setPen(QPen(border, 1.0))
            p.drawPath(path)
            p.setPen(fg)
            prefix = "✓ " if st == "ok" else ("! " if st == "err" else f"{i + 1}. ")
            p.drawText(r, Qt.AlignCenter, f"{prefix}{label}")


class LogHighlighter(QSyntaxHighlighter):
    def __init__(self, doc):
        super().__init__(doc)
        self.f_cmd = QTextCharFormat()
        self.f_cmd.setForeground(QColor("#C4B5FD"))
        self.f_cmd.setFontWeight(QFont.DemiBold)
        self.f_ok = QTextCharFormat()
        self.f_ok.setForeground(QColor(GREEN))
        self.f_err = QTextCharFormat()
        self.f_err.setForeground(QColor(RED))

    def highlightBlock(self, text):
        low = text.lower()
        if text.lstrip().startswith("$"):
            self.setFormat(0, len(text), self.f_cmd)
        elif "complete" in low or "already up to date" in low:
            self.setFormat(0, len(text), self.f_ok)
        elif "error" in low or "failed" in low or "fatal" in low:
            self.setFormat(0, len(text), self.f_err)


class Toast(QWidget):
    COLORS = {"info": "#A78BFA", "success": GREEN, "error": RED}
    ICONS = {"info": "info", "success": "check", "error": "alert"}

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._kind = "info"
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 7, 14, 7)
        h.setSpacing(7)
        self.icon = QLabel()
        self.icon.setFixedSize(15, 15)
        self.msg = make_label("", None, 11, QFont.DemiBold)
        h.addWidget(self.icon)
        h.addWidget(self.msg)
        self.eff = QGraphicsOpacityEffect(self)
        self.eff.setOpacity(0.0)
        self.setGraphicsEffect(self.eff)
        self.anim = QPropertyAnimation(self.eff, b"opacity", self)
        self.anim.setDuration(190)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._after)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._fade_out)
        self.hide()

    def show_message(self, text, kind="info"):
        self._kind = kind if kind in self.COLORS else "info"
        col = self.COLORS[self._kind]
        self.icon.setPixmap(svg_pixmap(self.ICONS[self._kind], col, 15))
        self.msg.setText(text)
        self.adjustSize()
        self.reposition()
        self.raise_()
        self.show()
        self.anim.stop()
        self.anim.setStartValue(self.eff.opacity())
        self.anim.setEndValue(1.0)
        self.anim.start()
        self.timer.start(2800)
        self.update()

    def reposition(self):
        pw, ph = self.parent().width(), self.parent().height()
        self.move((pw - self.width()) // 2, ph - self.height() - 14)

    def _fade_out(self):
        self.anim.stop()
        self.anim.setStartValue(self.eff.opacity())
        self.anim.setEndValue(0.0)
        self.anim.start()

    def _after(self):
        if self.eff.opacity() < 0.01:
            self.hide()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)
        p.fillPath(path, QColor(15, 23, 42, 240))
        c = QColor(self.COLORS[self._kind])
        c.setAlpha(160)
        p.setPen(QPen(c, 1))
        p.drawPath(path)


class Scene3DBackground:
    def __init__(self):
        self.time = 0.0
        phi = (1.0 + math.sqrt(5.0)) / 2.0
        raw_v = [
            (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
            (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
            (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
        ]
        self.verts = []
        for x, y, z in raw_v:
            l = math.sqrt(x * x + y * y + z * z)
            self.verts.append((x / l, y / l, z / l))
        self.edges = []
        for i in range(len(self.verts)):
            for j in range(i + 1, len(self.verts)):
                dx = self.verts[i][0] - self.verts[j][0]
                dy = self.verts[i][1] - self.verts[j][1]
                dz = self.verts[i][2] - self.verts[j][2]
                if math.sqrt(dx * dx + dy * dy + dz * dz) < 1.15:
                    self.edges.append((i, j))
        rng = random.Random(42)
        self.stars = [
            [rng.uniform(-1.6, 1.6), rng.uniform(-1.2, 1.2), rng.uniform(0.6, 3.5), rng.uniform(1.0, 2.3)]
            for _ in range(30)
        ]

    def step(self, speed=1.0):
        self.time += 0.014 * speed
        for s in self.stars:
            s[2] -= 0.004 * speed
            if s[2] < 0.35:
                s[2] = 3.5

    def _rot(self, x, y, z, ax, ay):
        cy, sy = math.cos(ay), math.sin(ay)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        cx, sx = math.cos(ax), math.sin(ax)
        y2 = y * cx - z1 * sx
        z2 = y * sx + z1 * cx
        return x1, y2, z2

    def draw(self, p: QPainter, w: int, h: int, active: bool, done: bool):
        t = self.time
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor("#060913"))
        bg.setColorAt(0.5, QColor("#0B1020"))
        bg.setColorAt(1.0, QColor("#070B16"))
        p.fillRect(0, 0, w, h, bg)

        c_main = GREEN if done else ACCENT
        for fx, fy, fr, col, a in (
            (0.18 + 0.08 * math.sin(t * 0.7), 0.16 + 0.07 * math.cos(t * 0.5), 0.62, c_main, 80 if active else 50),
            (0.84 + 0.07 * math.cos(t * 0.8), 0.82 + 0.08 * math.sin(t * 0.6), 0.68, CYAN, 52 if active else 34),
        ):
            rg = QRadialGradient(fx * w, fy * h, fr * max(w, h))
            c = QColor(col)
            c.setAlpha(a)
            c0 = QColor(col)
            c0.setAlpha(0)
            rg.setColorAt(0, c)
            rg.setColorAt(1, c0)
            p.fillRect(0, 0, w, h, rg)

        p.save()
        grid_c = QColor(GREEN if done else CYAN)
        cols, rows = 12, 8
        horizon_y = h * 0.50
        for r in range(rows):
            z = 1.1 + r * 0.55 - ((t * 0.65) % 0.55)
            pts = []
            for c in range(cols):
                nx = (c / (cols - 1) - 0.5) * 3.8
                wave = 0.08 * math.sin(nx * 2.0 + t * 1.4) + 0.06 * math.cos(z * 1.8 - t)
                scale = 260.0 / z
                pts.append(QPointF(w * 0.5 + nx * scale, horizon_y + (0.95 + wave) * scale))
            grid_c.setAlpha(int(max(0, min(44, 48 - r * 5.5))))
            p.setPen(QPen(grid_c, 1.0))
            for i in range(len(pts) - 1):
                p.drawLine(pts[i], pts[i + 1])
        p.restore()

        p.setPen(Qt.NoPen)
        for sx0, sy0, sz, sr in self.stars:
            scale = 240.0 / sz
            px = w * 0.5 + sx0 * scale
            py = h * 0.5 + sy0 * scale
            if 0 <= px <= w and 0 <= py <= h:
                fade = max(0.0, min(1.0, 1.0 - (sz / 3.6)))
                sc = QColor(CYAN if sr > 1.7 else "#FFFFFF")
                sc.setAlpha(int(105 * fade))
                p.setBrush(sc)
                p.drawEllipse(QPointF(px, py), sr * (0.45 + 0.7 * fade), sr * (0.45 + 0.7 * fade))

        cx, cy = w * 0.80, h * 0.20
        rad_3d = min(w, h) * 0.22
        proj = []
        ax, ay = t * 0.48, t * 0.65
        for x, y, z in self.verts:
            rx, ry, rz = self._rot(x, y, z, ax, ay)
            f = 2.6 / (3.2 - rz)
            proj.append((cx + rx * rad_3d * f, cy + ry * rad_3d * f, rz))

        wire_col = QColor(GREEN if done else ACCENT)
        for i, j in self.edges:
            x1, y1, z1 = proj[i]
            x2, y2, z2 = proj[j]
            wire_col.setAlpha(int(max(12, min(90, 46 + (z1 + z2) * 0.5 * 36))))
            p.setPen(QPen(wire_col, 1.1 if active else 0.85))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        node_col = QColor(GREEN if done else CYAN)
        p.setPen(Qt.NoPen)
        for x, y, z in proj:
            node_col.setAlpha(int(max(25, min(155, 78 + z * 62))))
            p.setBrush(node_col)
            p.drawEllipse(QPointF(x, y), 2.0 + (z + 1.0) * 0.85, 2.0 + (z + 1.0) * 0.85)


class GitBridge(QObject):
    step_changed = Signal(str, str)
    log_appended = Signal(str)
    finished = Signal(bool, str, int)


class GitToolWindow(QWidget):
    def __init__(self, repo_dir: str):
        super().__init__()
        self.repo_dir = repo_dir
        self.is_running = False
        self.done = False
        self._shown_once = False
        self._scene = Scene3DBackground()
        self.settings = QSettings("CartoonShort", "GitToolGlass")

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.setMinimumSize(400, 410)
        self.resize(440, 480)

        root = QVBoxLayout(self)
        root.setContentsMargins(13, 12, 13, 13)
        root.setSpacing(10)

        # Header
        head = QHBoxLayout()
        head.setSpacing(9)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(28))
        logo.setFixedSize(28, 28)
        head.addWidget(logo)
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(make_label(APP_NAME, "title", 14, QFont.Bold))
        repo_name = os.path.basename(repo_dir) or repo_dir
        title_box.addWidget(make_label(repo_name.upper(), "muted", 9, QFont.DemiBold, spacing=1.0))
        head.addLayout(title_box)
        head.addStretch()
        self.pill = StatusPill()
        head.addWidget(self.pill)
        root.addLayout(head)

        # Tabs
        self.tabs = GlassTabs(("Push", "Pull", "Init"))
        self.tabs.changed.connect(self._on_tab_changed)
        root.addWidget(self.tabs)

        # Action card (3 stacked tabs)
        card = GlassCard(strength=0.92, radius=14)
        cv = QVBoxLayout(card)
        cv.setContentsMargins(12, 11, 12, 11)
        cv.setSpacing(8)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_push_tab())
        self.stack.addWidget(self._build_pull_tab())
        self.stack.addWidget(self._build_init_tab())
        cv.addWidget(self.stack)
        root.addWidget(card)

        # Log card
        log_card = GlassCard(strength=0.90, radius=14)
        lv = QVBoxLayout(log_card)
        lv.setContentsMargins(12, 10, 12, 10)
        lv.setSpacing(7)

        lhead = QHBoxLayout()
        lhead.setSpacing(6)
        ic = QLabel()
        ic.setPixmap(svg_pixmap("terminal", CYAN, 14))
        ic.setFixedSize(14, 14)
        lhead.addWidget(ic)
        lhead.addWidget(make_label("Output", "title", 12, QFont.DemiBold))
        lhead.addStretch()
        self.close_btn = AnimButton("Close", "x", "ghost", "Close window", height=24)
        self.close_btn.clicked.connect(self.close)
        lhead.addWidget(self.close_btn)
        lv.addLayout(lhead)

        self.log_box = QPlainTextEdit()
        self.log_box.setObjectName("log")
        self.log_box.setReadOnly(True)
        self.log_box.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log_box.setMaximumBlockCount(8000)
        mono = QFont()
        mono.setFamilies(MONO_FAMILIES)
        mono.setPixelSize(11)
        self.log_box.setFont(mono)
        self._hl = LogHighlighter(self.log_box.document())
        lv.addWidget(self.log_box, 1)

        path_lbl = make_label(
            repo_dir if len(repo_dir) <= 52 else "..." + repo_dir[-49:],
            "muted",
            10,
            mono=True,
        )
        path_lbl.setToolTip(repo_dir)
        lv.addWidget(path_lbl)
        root.addWidget(log_card, 1)

        self.toast = Toast(self)
        self.pill.set_state("idle", "Ready")

        geom = self.settings.value("win/geom")
        if geom:
            self.restoreGeometry(geom)

        self.bridge = GitBridge()
        self.bridge.step_changed.connect(self.pipeline.set_step)
        self.bridge.log_appended.connect(self._on_log)
        self.bridge.finished.connect(self._on_finished)

        self._bg = QTimer(self)
        self._bg.setInterval(33)
        self._bg.timeout.connect(self._animate_bg)
        self._bg.start()

        self.msg_entry.setFocus()

    def _build_push_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.msg_entry = QLineEdit()
        self.msg_entry.setPlaceholderText("Commit message…")
        self.msg_entry.setFixedHeight(34)
        self.msg_entry.returnPressed.connect(self.start_push)
        self.push_btn = AnimButton("Push", "upload", "primary", "Stage, commit, and push", height=34)
        self.push_btn.clicked.connect(self.start_push)
        row.addWidget(self.msg_entry, 1)
        row.addWidget(self.push_btn)
        v.addLayout(row)
        self.pipeline = PipelineBar3D()
        v.addWidget(self.pipeline)
        return w

    def _build_pull_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 2, 0, 2)
        v.setSpacing(8)
        self.pull_btn = AnimButton("Git Pull", "download", "primary", "Pull latest changes from remote", height=38)
        self.pull_btn.clicked.connect(self.start_pull)
        v.addWidget(self.pull_btn)
        v.addWidget(make_label("Runs git pull in the current repository.", "muted", 11))
        return w

    def _build_init_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.remote_entry = QLineEdit()
        self.remote_entry.setPlaceholderText("https://github.com/test/test.git")
        self.remote_entry.setFixedHeight(34)
        self.remote_entry.returnPressed.connect(self.start_init)
        self.init_btn = AnimButton("Init & Push", "rocket", "primary", "Initialize repo and push to main", height=34)
        self.init_btn.clicked.connect(self.start_init)
        row.addWidget(self.remote_entry, 1)
        row.addWidget(self.init_btn)
        v.addLayout(row)
        v.addWidget(
            make_label("init → add . → commit \"first commit\" → branch -M main → remote add → push -u", "muted", 10, mono=True)
        )
        return w

    def _on_tab_changed(self, idx: int):
        self.stack.setCurrentIndex(idx)
        if idx == 0:
            self.msg_entry.setFocus()
        elif idx == 2:
            self.remote_entry.setFocus()

    def _animate_bg(self):
        if self.isMinimized() or not self.isVisible():
            return
        self._scene.step(1.65 if self.is_running else 0.75)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._scene.draw(p, self.width(), self.height(), self.is_running, self.done)

    def _set_busy(self, busy: bool):
        self.is_running = busy
        for widget in (
            self.msg_entry,
            self.push_btn,
            self.pull_btn,
            self.remote_entry,
            self.init_btn,
            self.close_btn,
            self.tabs,
        ):
            widget.setEnabled(not busy)

    def _on_log(self, text: str):
        sb = self.log_box.verticalScrollBar()
        at_bottom = sb.value() >= sb.maximum() - 4
        self.log_box.appendPlainText(text.rstrip("\r\n"))
        if at_bottom:
            sb.setValue(sb.maximum())

    def _run_cmd(self, args: list[str]) -> int:
        self.bridge.log_appended.emit(f"$ {' '.join(args)}")
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        try:
            proc = subprocess.Popen(
                args,
                cwd=self.repo_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self.bridge.log_appended.emit(line)
            return proc.wait()
        except OSError as exc:
            self.bridge.log_appended.emit(f"Could not run git: {exc}")
            return -1

    # --- Push ---
    def start_push(self):
        if self.is_running:
            return
        comment = self.msg_entry.text().strip()
        self.log_box.clear()
        self.pipeline.reset()
        self.done = False
        if not comment:
            self.pill.set_state("error", "Message needed")
            self.toast.show_message("Enter a commit message first", "error")
            self.msg_entry.setFocus()
            return
        self._set_busy(True)
        self.pill.set_state("running", "Pushing")
        threading.Thread(target=self._push_worker, args=(comment,), daemon=True).start()

    def _push_worker(self, comment: str):
        for cmd in (["git", "add", "."], ["git", "commit", "-m", comment], ["git", "push"]):
            step = cmd[1]
            self.bridge.step_changed.emit(step, "run")
            code = self._run_cmd(cmd)
            if code != 0:
                self.bridge.step_changed.emit(step, "err")
                self.bridge.finished.emit(False, f"git {step}", code)
                return
            self.bridge.step_changed.emit(step, "ok")
        self.bridge.finished.emit(True, "Pushed", 0)

    # --- Pull ---
    def start_pull(self):
        if self.is_running:
            return
        self.log_box.clear()
        self.done = False
        self._set_busy(True)
        self.pill.set_state("running", "Pulling")
        threading.Thread(target=self._pull_worker, daemon=True).start()

    def _pull_worker(self):
        code = self._run_cmd(["git", "pull"])
        self.bridge.finished.emit(code == 0, "Pulled" if code == 0 else "git pull", code)

    # --- Init ---
    def start_init(self):
        if self.is_running:
            return
        remote = self.remote_entry.text().strip()
        self.log_box.clear()
        self.done = False
        if not remote:
            self.pill.set_state("error", "URL needed")
            self.toast.show_message("Enter a GitHub remote URL", "error")
            self.remote_entry.setFocus()
            return
        self._set_busy(True)
        self.pill.set_state("running", "Initializing")
        threading.Thread(target=self._init_worker, args=(remote,), daemon=True).start()

    def _init_worker(self, remote: str):
        cmds = (
            ["git", "init"],
            ["git", "add", "."],
            ["git", "commit", "-m", "first commit"],
            ["git", "branch", "-M", "main"],
            ["git", "remote", "add", "origin", remote],
            ["git", "push", "-u", "origin", "main"],
        )
        for cmd in cmds:
            code = self._run_cmd(cmd)
            if code != 0:
                self.bridge.finished.emit(False, " ".join(cmd[:2]), code)
                return
        self.bridge.finished.emit(True, "Initialized", 0)

    def _on_finished(self, ok: bool, label: str, code: int):
        self._set_busy(False)
        if ok:
            self.done = True
            if self.stack.currentIndex() == 0:
                self.msg_entry.clear()
            self.pill.set_state("done", label)
            self._on_log(f"{label} complete.")
            self.toast.show_message(f"{label} complete", "success")
        else:
            self.done = False
            self.pill.set_state("error", "Failed")
            self._on_log(f"{label} failed (exit code {code}).")
            self.toast.show_message(f"{label} failed ({code})", "error")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        if self._shown_once:
            return
        self._shown_once = True
        self._apply_native()
        self.setWindowOpacity(0.0)
        a = QPropertyAnimation(self, b"windowOpacity", self)
        a.setDuration(240)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.start(QPropertyAnimation.DeleteWhenStopped)

    def _apply_native(self):
        if os.name != "nt":
            return
        try:
            import ctypes

            hwnd = int(self.winId())
            dwm = ctypes.windll.dwmapi
            on = ctypes.c_int(1)
            dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), 4)
            col = ctypes.c_int(0x00130906)
            dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(col), 4)
        except Exception:
            pass

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.toast.isVisible():
            self.toast.reposition()

    def closeEvent(self, event):
        if self.is_running:
            self.toast.show_message("Operation in progress — wait before closing", "error")
            event.ignore()
            return
        self.settings.setValue("win/geom", self.saveGeometry())
        super().closeEvent(event)


def resolve_repo_dir() -> str:
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        return os.path.abspath(sys.argv[1])
    cwd = os.getcwd()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if not os.path.exists(os.path.join(cwd, ".git")) and os.path.exists(os.path.join(script_dir, ".git")):
        return script_dir
    return cwd


def report_crash(app_created: bool) -> None:
    details = traceback.format_exc()
    log = os.path.join(tempfile.gettempdir(), "git_push_error.log")
    try:
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"Python {sys.version}\n{details}")
    except OSError:
        pass
    if app_created:
        QMessageBox.critical(None, "Git Tool Error", f"{details[-1500:]}\nSaved to: {log}")


def main():
    app_created = False
    try:
        if os.name == "nt":
            try:
                import ctypes

                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    "cartoon3d.short.gittool.glass"
                )
            except Exception:
                pass
        app = QApplication(sys.argv)
        app_created = True
        app.setStyle("Fusion")
        base = QFont()
        base.setFamilies(UI_FAMILIES)
        base.setPixelSize(12)
        app.setFont(base)
        app.setStyleSheet(STYLE)
        app.setWindowIcon(app_icon())
        w = GitToolWindow(resolve_repo_dir())
        w.show()
        sys.exit(app.exec())
    except SystemExit:
        raise
    except Exception:
        report_crash(app_created)


if __name__ == "__main__":
    main()