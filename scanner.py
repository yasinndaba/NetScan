"""
scanner.py - WiFi scanning logic using Linux system tools (iw, iwlist, nmcli)
"""

import re
import subprocess
import time
from typing import Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from models import WiFiNetwork


class WiFiScanner(QObject):
    """Handles actual WiFi scanning using Linux system tools"""

    networks_found = pyqtSignal(list)  # List[WiFiNetwork]
    scan_error = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.interface = None
        self.scanning = False
        self._find_interface()

    def _find_interface(self) -> bool:
        """Find the first available wireless interface"""
        try:
            # Try using iw to find wireless interfaces
            result = subprocess.run(["iw", "dev"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                match = re.search(r"Interface\s+(\w+)", result.stdout)
                if match:
                    self.interface = match.group(1)
                    return True

            # Fallback to ip link
            result = subprocess.run(["ip", "link", "show"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if "wlan" in line or "wlp" in line or "wlx" in line:
                        match = re.search(r"(\w+):", line)
                        if match:
                            self.interface = match.group(1)
                            return True

            return False
        except Exception as e:
            self.scan_error.emit(f"Failed to find wireless interface: {str(e)}")
            return False

    def get_interface(self) -> Optional[str]:
        return self.interface

    def scan(self):
        """Perform WiFi scan using available tools, trying each in order of preference"""
        if not self.interface:
            if not self._find_interface():
                self.scan_error.emit("No wireless interface found. Check WiFi adapter.")
                return

        networks = []

        # nmcli first — doesn't require sudo
        methods = [
            self._scan_with_nmcli,
            self._scan_with_iw,
            self._scan_with_iwlist,
        ]

        for method in methods:
            try:
                networks = method()
                if networks:
                    break
            except Exception:
                continue

        if networks:
            self.networks_found.emit(networks)
        else:
            self.scan_error.emit(
                "No networks found. This could be because:\n"
                "• No WiFi networks in range\n"
                "• WiFi adapter not properly configured\n"
                "• Permission issues (try running with sudo)\n"
                "• WiFi scanning disabled in system settings"
            )

    # ------------------------------------------------------------------
    # Scan backends
    # ------------------------------------------------------------------

    def _scan_with_nmcli(self) -> List[WiFiNetwork]:
        """Scan using NetworkManager's nmcli (if available)"""
        networks = []

        subprocess.run(["nmcli", "dev", "wifi", "rescan"], capture_output=True, timeout=10)
        time.sleep(2)

        result = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,BSSID,SIGNAL,FREQ,CHAN,SECURITY", "dev", "wifi", "list"],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            return []

        for line in result.stdout.strip().split("\n"):
            if not line.strip():
                continue

            # nmcli -t output separates with ':', BSSIDs have escaped colons
            parts = line.split(":")
            fields = []
            i = 0
            while i < len(parts):
                field = parts[i]
                while i < len(parts) - 1 and field.endswith("\\"):
                    field = field[:-1] + ":" + parts[i + 1]
                    i += 1
                fields.append(field)
                i += 1

            if len(fields) >= 6:
                try:
                    ssid = fields[0] if fields[0] else "Hidden"
                    bssid = fields[1]
                    signal = int(fields[2]) if fields[2].isdigit() else 0
                    freq = fields[3]
                    channel = int(fields[4]) if fields[4].isdigit() else 0
                    security = fields[5] if fields[5] else "Open"

                    networks.append(
                        WiFiNetwork(
                            ssid=ssid,
                            bssid=bssid,
                            signal=signal,
                            frequency=freq,
                            channel=channel,
                            security=security,
                        )
                    )
                except Exception:
                    continue

        return networks

    def _scan_with_iw(self) -> List[WiFiNetwork]:
        """Scan using 'iw' command (modern, preferred for direct control)"""
        networks = []

        subprocess.run(["iw", "dev", self.interface, "scan"], capture_output=True, timeout=30)

        result = subprocess.run(
            ["iw", "dev", self.interface, "scan"],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            return []

        current_net: Dict = {}
        for line in result.stdout.split("\n"):
            line = line.strip()

            if line.startswith("BSS "):
                if current_net and "bssid" in current_net:
                    networks.append(self._create_network_from_dict(current_net))
                current_net = {"bssid": line.split()[1].strip("()")}

            elif "SSID:" in line and "bssid" in current_net:
                ssid = line.split("SSID:", 1)[1].strip()
                if ssid and ssid != "\x00" * len(ssid):
                    current_net["ssid"] = ssid

            elif "signal:" in line:
                match = re.search(r"signal:\s*([-\d.]+)", line)
                if match:
                    dbm = float(match.group(1))
                    current_net["signal"] = max(0, min(100, int((dbm + 90) * 100 / 60)))

            elif "freq:" in line:
                match = re.search(r"freq:\s*(\d+)", line)
                if match:
                    freq = int(match.group(1))
                    current_net["frequency"] = f"{freq} MHz"
                    if 2412 <= freq <= 2484:
                        current_net["channel"] = (freq - 2407) // 5
                    elif 5180 <= freq <= 5825:
                        current_net["channel"] = (freq - 5000) // 5
                    else:
                        current_net["channel"] = 0

            elif "RSN:" in line or "WPA:" in line:
                current_net["security"] = "WPA2"
            elif "WEP" in line:
                current_net["security"] = "WEP"

        if current_net and "bssid" in current_net:
            networks.append(self._create_network_from_dict(current_net))

        return [n for n in networks if n is not None]

    def _scan_with_iwlist(self) -> List[WiFiNetwork]:
        """Scan using 'iwlist' command (older but widely available)"""
        networks = []

        result = subprocess.run(
            ["iwlist", self.interface, "scan"],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            return []

        cells = result.stdout.split("Cell ")
        for cell in cells[1:]:
            try:
                lines = cell.split("\n")

                bssid_match = re.search(r"([0-9A-Fa-f:]{17})", lines[0])
                if not bssid_match:
                    continue
                bssid = bssid_match.group(1)

                ssid, signal, channel, frequency, security = "Hidden", 0, 0, "Unknown", "Open"

                for line in lines:
                    line = line.strip()

                    if "ESSID:" in line:
                        essid = line.split("ESSID:", 1)[1].strip('"')
                        if essid:
                            ssid = essid

                    elif "Quality=" in line:
                        quality_match = re.search(r"Quality=(\d+)/(\d+)", line)
                        if quality_match:
                            signal = int(int(quality_match.group(1)) / int(quality_match.group(2)) * 100)
                        signal_match = re.search(r"Signal level=(-?\d+)", line)
                        if signal_match:
                            signal = max(0, min(100, int((int(signal_match.group(1)) + 90) * 100 / 60)))

                    elif "Channel:" in line:
                        ch_match = re.search(r"Channel:(\d+)", line)
                        if ch_match:
                            channel = int(ch_match.group(1))

                    elif "Frequency:" in line:
                        freq_match = re.search(r"Frequency:([\d.]+)", line)
                        if freq_match:
                            frequency = f"{freq_match.group(1)} GHz"

                    elif "Encryption key:on" in line:
                        security = "WEP"
                    elif "IE: IEEE 802.11i/WPA2" in line:
                        security = "WPA2"
                    elif "IE: WPA Version 1" in line:
                        security = "WPA"

                networks.append(
                    WiFiNetwork(ssid=ssid, bssid=bssid, signal=signal,
                                frequency=frequency, channel=channel, security=security)
                )
            except Exception:
                continue

        return networks

    def _create_network_from_dict(self, data: Dict) -> Optional[WiFiNetwork]:
        """Create a WiFiNetwork from a parsed iw-scan dictionary"""
        try:
            return WiFiNetwork(
                ssid=data.get("ssid", "Hidden"),
                bssid=data["bssid"],
                signal=data.get("signal", 0),
                frequency=data.get("frequency", "Unknown"),
                channel=data.get("channel", 0),
                security=data.get("security", "Open"),
            )
        except Exception:
            return None
