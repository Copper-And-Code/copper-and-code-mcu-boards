# The port's boards/manifest.py, without its _boot.py: the board has its own (the port's
# plus the LVGL guard), and two frozen _boot.py do not build.
module("apa106.py", base_path="$(PORT_DIR)/modules")
module("espnow.py", base_path="$(PORT_DIR)/modules")
module("flashbdev.py", base_path="$(PORT_DIR)/modules")
module("inisetup.py", base_path="$(PORT_DIR)/modules")
module("machine.py", base_path="$(PORT_DIR)/modules")
include("$(MPY_DIR)/extmod/asyncio")
require("bundle-networking")
require("aioespnow")
require("dht")
require("ds18x20")
require("neopixel")
require("onewire")
require("umqtt.robust")
require("umqtt.simple")
require("upysh")

module("_boot.py", base_path="$(BOARD_DIR)")
module("gt911.py", base_path="$(BOARD_DIR)/../../../python")
module("panels.py", base_path="$(BOARD_DIR)/../../../python")
module("display_driver.py", base_path="$(BOARD_DIR)/../../../python/esp32")
module("audio.py", base_path="$(BOARD_DIR)/../../../python/esp32")
module("jc1060_audio.py", base_path="$(BOARD_DIR)/../../../python/esp32")
module("ui.py", base_path="$(BOARD_DIR)/../../../python")
module("buzzer.py", base_path="$(BOARD_DIR)/../../../python")
module("rx8025t.py", base_path="$(BOARD_DIR)/../../../python")
module("jc1060.py", base_path="$(BOARD_DIR)/../../../python/esp32")

# A BLE mouse, keyboard or gamepad straight on the board (Copper and Code Link, path B): blehid
# and the LVGL pointer, frozen from that repo (CCLINK_DIR; by default copper-and-code-link next
# to this repository; CCLINK_DIR=none builds without it, as the releases are built,
# docs/decisions.md). A build without it has no BLE input and display_driver goes on without.
import os
import sys

# A manifest runs in its own directory, boards/esp32/JC1060P470: four levels up is the
# directory that holds this repository.
_cc = os.environ.get("CCLINK_DIR") or "../../../../copper-and-code-link"
_cc = _cc if _cc == "none" else os.path.abspath(_cc)
if _cc != "none" and os.path.isdir(_cc + "/host/blehid") and os.path.isfile(_cc + "/host/cclink/pointer.py"):
    package("blehid", base_path=_cc + "/host")
    package("cclink", files=("__init__.py", "pointer.py"), base_path=_cc + "/host")
else:
    # On stderr: the build reads the manifest's stdout for c_module() lines (py/manifest.cmake).
    print("built without Copper and Code Link: no BLE input ("
          + ("CCLINK_DIR=none" if _cc == "none" else _cc + " not found") + ")", file=sys.stderr)
