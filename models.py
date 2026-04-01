"""
models.py - Data models for NetScan
"""

from dataclasses import dataclass


@dataclass
class WiFiNetwork:
    ssid: str
    bssid: str
    signal: int  # 0-100
    frequency: str
    channel: int
    security: str
    quality: str = ""

    def __hash__(self):
        return hash(self.bssid)

    def __eq__(self, other):
        return isinstance(other, WiFiNetwork) and self.bssid == other.bssid
