# The board's manifest plus the host module of Copper and Code Link (decision D2: it lives in
# the companion's repo and is frozen from there). Selected by BOARD_VARIANT=V13LINK
# (mpconfigvariant_V13LINK.mk). CCLINK_DIR: that repo; by default copper-and-code-link next to
# this repository. Without it the build stops: this variant has no network without the Link.
import os

include("$(BOARD_DIR)/manifest.py")
# A manifest runs in its own directory, boards/stm32/STM32H7_CORE: four levels up is the
# directory that holds this repository.
_cc = os.path.abspath(os.environ.get("CCLINK_DIR") or "../../../../copper-and-code-link")
if not os.path.isfile(_cc + "/host/boot/cclink_boot.py"):
    raise SystemExit(
        "error: V13LINK needs the copper-and-code-link repository, not found in " + _cc
        + ": put it next to this repository or set CCLINK_DIR"
    )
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
