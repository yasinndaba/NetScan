"""
main_window.py - Main application window, wires all components together
"""

import threading
import time
from typing import List

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                             QPushButton, QTextEdit, QVBoxLayout, QWidget)

from models import WiFiNetwork
from network_list import NetworkListWidget
from radar_widget import RadarWidget
from scanner import WiFiScanner


APP_STYLE = """
    QMainWindow { background-color: #000a00; }
    QWidget      { background-color: #000a00; }
    QPushButton {
        background-color: #001400;
        color: #00ff41;
        border: 2px solid #00ff41;
        padding: 10px 20px;
        font-family: Monospace;
        font-weight: bold;
        min-width: 100px;
    }
    QPushButton:hover    { background-color: #003300; }
    QPushButton:disabled { color: #004400; border-color: #002200; }
    QPushButton:pressed  { background-color: #00ff41; color: #000000; }
    QLabel    { color: #00ff41; font-family: Monospace; }
    QTextEdit {
        background-color: #001400;
        color: #00ff41;
        border: 1px solid #003300;
        font-family: Monospace;
    }
"""

MENU_STYLE = """
    QMenuBar { background-color: #001400; color: #00ff41; }
    QMenuBar::item:selected { background-color: #003300; }
    QMenu { background-color: #001400; color: #00ff41; border: 1px solid #00ff41; }
    QMenu::item:selected { background-color: #003300; }
"""


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NetScan")
        self.setMinimumSize(1000, 700)
        self.setStyleSheet(APP_STYLE)

        self._build_ui()
        self._setup_scanner()
        self._create_menu()
        self._check_interface()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        # ── Left panel ──────────────────────────────────────────────────
        left = QWidget()
        left_layout = QVBoxLayout(left)

        title = QLabel("NETSCAN")
        title.setFont(QFont("Monospace", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #84B585; padding: 10px;")
        left_layout.addWidget(title)

        self.radar = RadarWidget()
        left_layout.addWidget(self.radar, alignment=Qt.AlignmentFlag.AlignCenter)

        # Buttons
        controls = QHBoxLayout()
        self.scan_btn = QPushButton("START SCAN")
        self.scan_btn.clicked.connect(self.start_scan)

        self.stop_btn = QPushButton("STOP")
        self.stop_btn.clicked.connect(self.stop_scan)
        self.stop_btn.setEnabled(False)

        self.clear_btn = QPushButton("CLEAR")
        self.clear_btn.clicked.connect(self.clear_networks)

        for btn in (self.scan_btn, self.stop_btn, self.clear_btn):
            controls.addWidget(btn)
        left_layout.addLayout(controls)

        # Status bar
        self.status_label = QLabel("Status: IDLE | Interface: None")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(
            "padding: 10px; border: 1px solid #003300; background-color: #001400;"
        )
        left_layout.addWidget(self.status_label)

        # Log
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(100)
        left_layout.addWidget(self.log_output)

        root.addWidget(left, 2)

        # ── Right panel ─────────────────────────────────────────────────
        self.network_list = NetworkListWidget()
        root.addWidget(self.network_list, 1)

    def _create_menu(self):
        menubar = self.menuBar()
        menubar.setStyleSheet(MENU_STYLE)

        file_menu = menubar.addMenu("File")
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("Help")
        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_scanner(self):
        self.scanner = WiFiScanner()
        self.scanner.networks_found.connect(self._on_networks_found)
        self.scanner.scan_error.connect(self._on_scan_error)

        self.scan_timer = QTimer(self)
        self.scan_timer.timeout.connect(self._perform_scan)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def start_scan(self):
        self.scan_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        interface = self.scanner.get_interface() or "None"
        self.status_label.setText(f"Status: SCANNING | Interface: {interface}")
        self.log("Starting network scan...")
        self.radar.set_scanning(True)
        self._perform_scan()
        self.scan_timer.start(5000)

    def stop_scan(self):
        self.scan_timer.stop()
        self.scan_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        interface = self.scanner.get_interface() or "None"
        self.status_label.setText(f"Status: STOPPED | Interface: {interface}")
        self.radar.set_scanning(False)
        self.log("Scan stopped.")

    def clear_networks(self):
        self.radar.set_networks([])
        self.network_list.update_networks([])
        self.log("Cleared all network data.")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _check_interface(self):
        interface = self.scanner.get_interface()
        if interface:
            self.status_label.setText(f"Status: READY | Interface: {interface}")
            self.log(f"Found wireless interface: {interface}")
        else:
            self.status_label.setText("Status: NO INTERFACE | Check WiFi adapter")
            self.log("WARNING: No wireless interface found. Check your WiFi adapter.")

    def _perform_scan(self):
        thread = threading.Thread(target=self.scanner.scan, daemon=True)
        thread.start()

    def log(self, message: str):
        timestamp = time.strftime("%H:%M:%S")
        self.log_output.append(f"[{timestamp}] {message}")

    def _on_networks_found(self, networks: List[WiFiNetwork]):
        self.log(f"Found {len(networks)} networks")
        self.radar.set_networks(networks)
        self.network_list.update_networks(networks)

    def _on_scan_error(self, error: str):
        self.log(f"ERROR: {error}")

    def _show_about(self):
        QMessageBox.about(
            self, "About",
            "Network Radar Scanner v1.0\n\n"
            "A Linux WiFi scanner with ship radar visualization.\n\n"
            "Uses iw/iwlist/nmcli to scan networks.\n"
            "Built with PyQt6.",
        )
