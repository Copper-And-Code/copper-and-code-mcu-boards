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
module("ui.py", base_path="$(BOARD_DIR)/../../../python")
module("buzzer.py", base_path="$(BOARD_DIR)/../../../python")

# A BLE mouse, keyboard or gamepad straight on the board (Copper and Code Link, path B): blehid
# and the LVGL pointer, frozen from that repo (CCLINK_DIR, by default next to this one); a build
# without it has no BLE input and display_driver goes on without.
import os

_cc = os.environ.get("CCLINK_DIR", "/opt/devel/lvgl/copper-and-code-link")
if os.path.isdir(_cc + "/host/blehid"):
    package("blehid", base_path=_cc + "/host")
    package("cclink", files=("__init__.py", "pointer.py"), base_path=_cc + "/host")
