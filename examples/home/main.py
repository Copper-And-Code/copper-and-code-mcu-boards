# SPDX-License-Identifier: MIT
# The main.py of the home (examples/home): puts the home's lib first in sys.path and starts home.py
# from there. The home, its menu and the apps are in the flash on the ESP32-4848S040, whose flash
# has room for them (/lib, /apps, /home.json), and on the SD card on an STM32 board, whose flash is
# small (/sd/lib, /sd/apps, /sd/home.json). Without home.py there, the shell of the flash starts.
# On the ESP32 main.py mounts the card at /sd when there is one, for the photos; an STM32 board
# mounts its card itself at boot, and runs boot.py and main.py from the card when it has one, so
# there the same main.py goes on the card too. main.py does not run after a soft reset
# from the raw REPL, so Thonny, mpremote and Copper and Code Studio take the board as usual.
import os
import sys

home = None
try:
    import machine

    import display_driver  # the card's bus works only with the display started

    if sys.platform == "esp32" and "sd" not in os.listdir("/"):  # an STM32 mounts its card at boot
        try:
            os.mount(machine.SDCard(slot=2, sck=48, miso=41, mosi=47, cs=42, freq=10_000_000), "/sd")
        except OSError:
            pass  # no card: the home is in the flash all the same
    lib = ("/sd" if "flash" in os.listdir("/") else "") + "/lib"  # the card on an STM32, whose flash is /flash
    os.stat(lib + "/home.py")
    sys.path.insert(0, lib)
    import home
except OSError as e:  # no card on an STM32, or no home
    print("home: not found (%r), the shell of the flash starts" % e)
except Exception as e:
    sys.print_exception(e)
try:
    if home:
        home.main()
    else:
        import shell

        shell.main()
except Exception as e:
    sys.print_exception(e)
