"""
radar_widget.py - Cinematic ship-radar visualization widget
"""

import math
from typing import List

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from models import WiFiNetwork


class RadarWidget(QWidget):
    """Cinematic ship radar visualization with real sweep, glow trails, and ping rings"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(500, 500)
        self.setMaximumSize(800, 800)

        self.angle = 0.0
        self.networks: List[WiFiNetwork] = []
        self.blips: List[dict] = []
        self.ping_rings: List[dict] = []  # Expanding rings when a blip first appears
        self.scan_pulse = 0.0             # Radial pulse during active scan
        self.is_scanning = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_radar)
        self.timer.start(16)  # ~60 FPS

        self.speed = 1.5  # degrees per frame

        self.GREEN      = QColor(0, 255, 65)
        self.GREEN_DIM  = QColor(0, 160, 40)
        self.GREEN_DARK = QColor(0, 60, 15)
        self.BG         = QColor(2, 14, 4)
        self.SWEEP_GLOW = QColor(0, 255, 65)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_scanning(self, scanning: bool):
        self.is_scanning = scanning

    def set_networks(self, networks: List[WiFiNetwork]):
        known_bssids = {b["bssid"] for b in self.blips}
        self.networks = networks
        self.speed = 1.5 + min(len(networks) * 0.12, 2.5)

        for net in networks:
            if net.bssid not in known_bssids:
                blip_angle = self.angle
                # Stronger signal → closer to centre
                distance = 0.95 - (net.signal / 100) * 0.65
                self.blips.append({
                    "bssid":    net.bssid,
                    "network":  net,
                    "angle":    blip_angle,
                    "distance": distance,
                    "life":     1.0,
                    "born":     True,
                })
                self.ping_rings.append({
                    "angle":    blip_angle,
                    "distance": distance,
                    "radius":   0.0,
                    "alpha":    1.0,
                })

        # Remove blips for networks that disappeared
        live_bssids = {n.bssid for n in networks}
        self.blips = [b for b in self.blips if b["bssid"] in live_bssids]

    # ------------------------------------------------------------------
    # Animation loop
    # ------------------------------------------------------------------

    def update_radar(self):
        if not self.is_scanning:
            return

        self.angle = (self.angle + self.speed) % 360

        for blip in self.blips:
            blip["life"] *= 0.98
        self.blips = [b for b in self.blips if b["life"] > 0.01]

        for ring in self.ping_rings[:]:
            ring["radius"] += 0.02
            ring["alpha"]  *= 0.95
            if ring["alpha"] < 0.01:
                self.ping_rings.remove(ring)

        self.scan_pulse = (self.scan_pulse + 0.05) % 1.0

        self.update()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _polar_to_xy(self, angle: float, distance: float,
                     cx: int, cy: int, radius: int) -> tuple[int, int]:
        rad = math.radians(angle)
        return int(cx + distance * radius * math.cos(rad)), \
               int(cy + distance * radius * math.sin(rad))

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        radius = min(w, h) // 2 - 20

        painter.fillRect(0, 0, w, h, QColor(0, 20, 0))

        self._draw_grid(painter, cx, cy, radius)
        self._draw_sweep_trail(painter, cx, cy, radius)
        self._draw_ping_rings(painter, cx, cy, radius)
        self._draw_blips(painter, cx, cy, radius)
        self._draw_center(painter, cx, cy)

        painter.end()

    def _draw_grid(self, painter, cx, cy, radius):
        """Concentric circles and crosshairs"""
        for i in range(1, 5):
            r = (radius / 4) * i
            painter.setPen(QPen(QColor(0, 255, 65, 30), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(int(cx - r - 1), int(cy - r - 1), int(r * 2 + 2), int(r * 2 + 2))

            painter.setPen(QPen(self.GREEN, 1))
            painter.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))

        painter.setPen(QPen(self.GREEN, 1))
        painter.drawLine(cx - radius, cy, cx + radius, cy)
        painter.drawLine(cx, cy - radius, cx, cy + radius)

        for angle in range(0, 360, 30):
            x1, y1 = self._polar_to_xy(angle, 0.9, cx, cy, radius)
            x2, y2 = self._polar_to_xy(angle, 1.0, cx, cy, radius)
            painter.drawLine(x1, y1, x2, y2)

    def _draw_sweep_trail(self, painter, cx, cy, radius):
        """Rotating sweep line with fading trail"""
        trail_length = 60
        for i in range(trail_length):
            trail_angle = (self.angle - i) % 360
            alpha = int(255 * (1 - i / trail_length) * (0.3 + 0.7 * self.scan_pulse))
            painter.setPen(QPen(QColor(0, 255, 65, alpha), max(1, 4 - i // 15)))
            x_end, y_end = self._polar_to_xy(trail_angle, 1.0, cx, cy, radius)
            painter.drawLine(cx, cy, x_end, y_end)

    def _draw_ping_rings(self, painter, cx, cy, radius):
        """Expanding contact rings when a new blip appears"""
        for ring in self.ping_rings:
            alpha = int(255 * ring["alpha"])
            painter.setPen(QPen(QColor(0, 255, 65, alpha), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            r = ring["radius"] * radius
            painter.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))

    def _draw_blips(self, painter, cx, cy, radius):
        """Network contact blips with optional glow and label"""
        for blip in self.blips:
            alpha = int(255 * blip["life"])
            color = QColor(0, 255, 65, alpha)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)

            x, y = self._polar_to_xy(blip["angle"], blip["distance"], cx, cy, radius)
            size = 6 + int(blip["network"].signal / 15)
            painter.drawEllipse(x - size // 2, y - size // 2, size, size)

            if blip["network"].signal > 70:
                painter.setPen(QPen(QColor(0, 255, 65, int(100 * blip["life"])), 3))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(x - size // 2 - 2, y - size // 2 - 2, size + 4, size + 4)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color))

            if blip["life"] > 0.7:
                painter.setPen(QColor(0, 255, 65, alpha))
                painter.setFont(QFont("Monospace", 8))
                painter.drawText(x + 8, y - 8, blip["network"].ssid[:10])

    def _draw_center(self, painter, cx, cy):
        """Glowing centre dot"""
        painter.setPen(QPen(QColor(0, 255, 65, 100), 3))
        painter.setBrush(QBrush(self.GREEN))
        painter.drawEllipse(cx - 4, cy - 4, 8, 8)
