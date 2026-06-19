## NetScan

# Linux WiFi Scanner with Radar Visualization (PyQt6)

NetScan is a native Linux WiFi scanner that visualizes nearby networks using a real-time radar-style interface. It uses system tools like nmcli, iw, and iwlist to scan networks and renders them in a cinematic radar display.

# Features

* Real-time WiFi scanning
* Radar-style visualization (like a ship radar)
* Signal strength mapping (distance-based)
* Multiple scan backends:
* nmcli (preferred)
* iw
* iwlist
* Network list with:
* Signal bars
* Channel info
* Security type
* Continuous scanning mode
* Clean terminal-style UI

# 🧱 Project Structure

# netscan/

* │── main.py
* │
* ├── core/
* │   ├── models.py        # Data structures
* │   ├── scanner.py       # WiFi scanning logic
* │
* ├── ui/
* │   ├── main_window.py   # Main app controller
* │   ├── radar_widget.py  # Radar visualization
* │   ├── network_list.py  # Network list display

# ⚙️ Requirements

* Linux (tested on Kali / Ubuntu-based systems)
* Python 3.10+
* PyQt6
  
* System tools (at least one required):
* nmcli (recommended)
* iw
* iwlist

# 📦 Installation

1. Clone the repo
git clone https://github.com/yourusername/netscan.git
cd netscan
1. Install dependencies
pip install PyQt6
1. Install system tools (if missing)
Debian/Kali/Ubuntu:
sudo apt install network-manager iw wireless-tools

# ▶️ Usage

* Run the app:
* python main.py
* Controls
* START SCAN → Begin scanning networks
* STOP → Stop scanning
* CLEAR → Clear detected networks

# 🧠 How It Works

* The scanner tries multiple methods:
* nmcli → fastest, no sudo
* iw → modern Linux tool
* iwlist → fallback
* Networks are parsed into a shared data model (WiFiNetwork)
 
* The UI updates:
* Radar shows signal as distance
* List shows detailed info
* Scanning runs in a background thread to avoid freezing the UI

# ⚠️ Notes & Limitations

* Some scan methods may require root privileges
* Hidden networks may not display correctly
* Signal strength is an approximation
* Performance depends on your WiFi adapter

# 🧪 Future Improvements

* Replace threading with QThread
* Add packet sniffing mode
* Export scan results (JSON/CSV)
* Add network history tracking
* Plugin system for scan methods
* Web-based dashboard

# 🧨 Known Weaknesses

* Linear updates (not optimized for large scans)
* No persistent storage
* Limited error recovery
* UI tightly coupled to real-time updates

# 📜 License

* MIT License — do whatever you want, just don’t blame me if you break something.

# 💡 Why This Project Exists

* I wrote this code as part of my proramming learning jounrney, particularly Python. I learned more about libraries, programming concepts and OOP(Object Orientated Programming) with this project than I ever did with tutorials. 