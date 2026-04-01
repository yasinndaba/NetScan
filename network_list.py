"""
network_list.py - Side panel showing detected WiFi networks as a sorted list
"""

from typing import List

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QGroupBox, QLabel, QListWidget, QListWidgetItem, QVBoxLayout

from models import WiFiNetwork


class NetworkListWidget(QGroupBox):
    """Displays detected networks sorted by signal strength"""

    STYLE = """
        QGroupBox {
            color: #00ff41;
            border: 2px solid #00ff41;
            margin-top: 10px;
            font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QListWidget {
            background-color: #001400;
            color: #00ff41;
            border: 1px solid #003300;
            font-family: Monospace;
        }
        QListWidget::item:selected {
            background-color: #003300;
        }
    """

    def __init__(self, parent=None):
        super().__init__("Detected Networks", parent)
        self.setStyleSheet(self.STYLE)

        layout = QVBoxLayout(self)

        self.list_widget = QListWidget()
        self.list_widget.setFont(QFont("Monospace", 10))
        layout.addWidget(self.list_widget)

        self.stats_label = QLabel("Networks: 0")
        self.stats_label.setFont(QFont("Monospace", 10))
        self.stats_label.setStyleSheet("color: #84B585; padding: 5px;")
        layout.addWidget(self.stats_label)

    def update_networks(self, networks: List[WiFiNetwork]):
        self.list_widget.clear()

        for net in sorted(networks, key=lambda x: x.signal, reverse=True):
            bars = "█" * (net.signal // 20) + "░" * (5 - net.signal // 20)
            text = f"{net.ssid[:20]:<20} | {bars} {net.signal}% | Ch{net.channel} | {net.security}"

            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, net)
            item.setToolTip(f"BSSID: {net.bssid}\nFrequency: {net.frequency}")
            self.list_widget.addItem(item)

        avg = sum(n.signal for n in networks) // len(networks) if networks else 0
        self.stats_label.setText(f"Networks: {len(networks)} | Signal: {avg}% avg")
