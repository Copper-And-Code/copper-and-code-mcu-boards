# The board's manifest plus the host module of Copper and Code Link (decision D2: it lives in
# the companion's repo and is frozen from there). CCLINK_DIR: that repo, by default next to
# this one.
import os

include("$(BOARD_DIR)/manifest.py")
_cc = os.environ.get("CCLINK_DIR", "/opt/devel/lvgl/copper-and-code-link")
package("cclink", base_path=_cc + "/host")
module("socket.py", base_path=_cc + "/host/app")
module("network.py", base_path=_cc + "/host/app")
# TLS on the companion (phase N4): ssl and tls give MicroPython's client API
module("ssl.py", base_path=_cc + "/host/app")
module("tls.py", base_path=_cc + "/host/app")
# The Bluetooth keyboard as a console from power-on (mpconfigvariant_V13LINK.mk names it)
module("cclink_boot.py", base_path=_cc + "/host/boot")
# The clock from the network (photo frame, HA panel): on other ports it comes with `network`
require("ntptime")
