# SPDX-License-Identifier: MIT
# Host test of the home over the shell's terminal (examples/home/home.py): a tap on the terminal
# opens the menu, or, with "terminal_tap" false in cac_settings.json, only the home button does.
# Runs on the unix port with LVGL, each case in a process of its own (the home hooks ansiterm):
#   cd tests/host && for c in none true false; do micropython-lvgl -X heapsize=16M test_home_tap.py $c; done
import os
import sys

sys.path.insert(0, os.getcwd() + "/../../examples/shell")
sys.path.insert(0, os.getcwd() + "/../../examples/home")
import display_driver  # the stand-in in this folder
import lvgl as lv

case = sys.argv[1]


class Settings:
    def language(self):
        return "en"

    def section(self, name):
        if name == "home" and case != "none":
            return {"start": "", "terminal_tap": case == "true"}
        return {"start": ""} if name == "home" else {}


class Shell:
    def main(self):
        import ansiterm

        ansiterm.term = ansiterm.Terminal()
        ansiterm.term.show()


sys.modules["cac_settings"], sys.modules["shell"] = Settings(), Shell()
display_driver.backlight = lambda level: None
import ansiterm  # noqa: E402
import home  # noqa: E402

home.main()
terminal = ansiterm.term.screen
assert lv.screen_active() == terminal


def serve(ms):
    for _ in range(ms // 10):
        lv.tick_inc(10)
        lv.timer_handler()


# The keyboard's text goes to the terminal while it is shown, or while it wants keys (Quick
# waiting for a key over a program's own screen)
assert home._terminal_shown()
own = lv.obj()
lv.screen_load(own)
assert not home._terminal_shown()
ansiterm.term.wants_keys = True
assert home._terminal_shown()
ansiterm.term.wants_keys = False
lv.screen_load(terminal)
own.delete()

terminal.send_event(lv.EVENT.CLICKED, None)
serve(50)
opened = lv.screen_active() != terminal
if case == "false":
    assert not opened, "a tap on the terminal still opens the menu"
    assert home._home is not None and home._touch is None
    home._home.send_event(lv.EVENT.CLICKED, None)
    serve(50)
    assert lv.screen_active() != terminal, "the home button does not open the menu"
    home._terminal()  # the Shell tile
    assert lv.screen_active() == terminal
else:
    assert opened and home._home is None, "a tap on the terminal opens the menu, as always"
print("test_home_tap %s: OK" % case)
