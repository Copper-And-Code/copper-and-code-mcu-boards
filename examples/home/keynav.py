# SPDX-License-Identifier: MIT
# A Bluetooth keyboard and gamepad on LVGL screens, next to the touch screen. They come from a
# Copper and Code Link companion through its module cclink (frozen in the V13LINK firmware of
# the STM32H7_CORE V1.3); without it start() returns False and nothing here does anything.
#
#   arrows, D-pad, left stick     move the focus to the nearest widget that way; a slider, a
#                                 roller, a text area... get the arrows they use
#   Enter, Space, A, Start        press the focused widget
#   Esc, B                        on_back(), else Esc to the widget (a dropdown closes)
#   Tab, Shift+Tab, R, L          the next or the previous widget
#   F12, the gamepad's Home       on_home()
#
# The focus moves among the widgets of the screen shown (those LVGL puts in a group, and the
# images, labels and containers that react to a click), with an amber outline. In a text area the
# keyboard types (US layout).
#
# The keyboard is also the board's console (V13LINK): its text goes to the REPL. While console()
# says the console is not on the screen, the companion is asked for keys only, so that what is
# typed in an app or a menu does not reach a REPL nobody sees. An app that asks cclink for the
# gamepad itself (the Gamepad block of Copper and Code Studio calls input.enable) has it alone
# after app_started(): only F12 and Home are still read here.
import time

import lvgl as lv

try:
    from cclink import input as _input
except ImportError:
    _input = None

PERIOD_MS = 20
REPEAT_DELAY_MS = 400  # an arrow held this long moves the focus again
REPEAT_MS = 120  # and again at this pace
STICK_ON, STICK_OFF = 200, 150  # of about 512: the left stick is an arrow past STICK_ON

on_home = None  # f(): F12 or the gamepad's Home
on_back = None  # f() -> True when it did something: Esc or B; else Esc goes to the widget
console = None  # f() -> True while the console (the shell's terminal) is on the screen; None: never
skip = []  # objects never focused (the home button over every screen)
presses = [0]  # keys and buttons pressed so far

# HID usages of a keyboard
_USAGES = {0x52: "up", 0x51: "down", 0x50: "left", 0x4F: "right", 0x28: "enter", 0x58: "enter",
           0x29: "esc", 0x2B: "tab", 0x2A: "backspace", 0x4C: "del", 0x4A: "line_start", 0x4D: "line_end",
           0x45: "home"}
_SHIFTS = 0x22  # left and right Shift
_CHARS = {0x2C: " ", 0x2D: "-_", 0x2E: "=+", 0x2F: "[{", 0x30: "]}", 0x31: "\\|", 0x33: ";:",
          0x34: "'\"", 0x35: "`~", 0x36: ",<", 0x37: ".>", 0x38: "/?"}
_DIGITS = "1234567890", "!@#$%^&*()"
# Bluepad32's bits (docs/link.md of the companion, event PAD)
_DPAD = ((0x01, "up"), (0x02, "down"), (0x04, "right"), (0x08, "left"))
_BUTTONS = ((0x0001, "enter"), (0x0002, "esc"), (0x0010, "prev"), (0x0020, "next"))
_MISC = ((0x01, "home"), (0x04, "enter"))
_ARROWS = ("up", "down", "left", "right")
_LV = {"enter": lv.KEY.ENTER, "esc": lv.KEY.ESC, "next": lv.KEY.NEXT, "prev": lv.KEY.PREV,
       "backspace": lv.KEY.BACKSPACE, "del": lv.KEY.DEL, "line_start": lv.KEY.HOME, "line_end": lv.KEY.END,
       "up": lv.KEY.UP, "down": lv.KEY.DOWN, "left": lv.KEY.LEFT, "right": lv.KEY.RIGHT}

_events = []  # (name, pressed), from the link's callbacks to the LVGL timer
_held = [set(), set()]  # names held on the keyboard, on the gamepad
_stick = [None, None]  # the arrow of the left stick, x and y
_to_lvgl = []  # (key, pressed) for the keypad input device
_sent = {}  # name -> LVGL key of a press given to LVGL, for its release
_members = []  # the widgets of the group, of the screen shown
FOCUS_COLOR = 0xFFB000  # amber: seen on dark and light screens alike
_style = None
_state = {"group": None, "passive": False, "text": None, "boot": 0, "arrow": None, "next": 0}


def available():
    return _input is not None


def start():
    """Keyboard and gamepad on the screens from now on. False without a companion's module."""
    if _input is None or _state["group"] is not None:
        return _state["group"] is not None
    _state["boot"] = _mode()[0]
    _set_text(True)
    _input.on_keys = _chain(_input.on_keys, _on_keys)
    _input.on_pad = _chain(_input.on_pad, _on_pad)
    global _style
    _style = lv.style_t()
    _style.init()
    _style.set_outline_width(3)
    _style.set_outline_color(lv.color_hex(FOCUS_COLOR))
    _style.set_outline_opa(255)
    _style.set_outline_pad(1)  # 4 px in all: inside the padding of most containers
    group = _state["group"] = lv.group_create()
    keypad = lv.indev_create()
    keypad.set_type(lv.INDEV_TYPE.KEYPAD)
    keypad.set_read_cb(_read)
    keypad.set_group(group)
    lv.timer_create(_tick, PERIOD_MS, None)
    return True


def pressed():
    """True when a key or a button was pressed since the last call. For the time before LVGL is
    served (its timer reads the link then): this reads it."""
    if _input is None:
        return False
    try:
        _input.poll()
    except Exception:
        pass
    hit = any(event[1] for event in _events)
    del _events[:]
    return hit


def app_started():
    """From now on an app that asks cclink for keys or the gamepad itself has them alone."""
    enable = getattr(_input, "enable", None)
    if enable is None:  # no companion's module, or one from before input.enable()
        return

    def enable_for_the_app(keys=False, pad=False, **more):
        if keys or pad:             # the mouse alone (mouse=True) leaves the keys to the home
            _state["passive"] = True
            _drop_focus()
        return enable(keys=keys, pad=pad, **more)

    _input.enable = enable_for_the_app


def _chain(before, after):
    if before is None:
        return after

    def both(*state):
        before(*state)
        after(*state)

    return both


def _mode():
    # cclink.input keeps the mode asked of the companion here: [flags, layout]
    return getattr(_input, "_mode", [0, 0])


def _set_text(on):
    # The console's text only while the console is on the screen; keys and gamepad always.
    if _state["text"] == on:
        return
    _state["text"] = on
    keep = _state["boot"] if on else _state["boot"] & ~(_input.F_TEXT | getattr(_input, "F_XTERM", 0))
    mode = _mode()
    mode[0] = keep | _input.F_KEYS | _input.F_PAD
    try:
        _input._send_mode()
    except Exception:  # the companion is not answering yet: the mode goes after its HELLO
        pass


def _changes(side, now, mods=0):
    held = _held[side]
    for name in now:
        if name not in held:
            _events.append((name, True, mods))
    for name in held:
        if name not in now:
            _events.append((name, False, mods))
    _held[side] = now
    del _events[:-32]  # never more than a few: the timer reads them every PERIOD_MS


def _on_keys(mods, usages):
    now = set()
    for usage in usages:
        name = _USAGES.get(usage)
        if name is None:
            name = _char(usage, mods & _SHIFTS)
        if name:
            now.add(name)
    _changes(0, now, mods)


def _char(usage, shift):
    if 0x04 <= usage <= 0x1D:
        return "ch:" + chr((0x41 if shift else 0x61) + usage - 0x04)
    if 0x1E <= usage <= 0x27:
        return "ch:" + _DIGITS[1 if shift else 0][usage - 0x1E]
    chars = _CHARS.get(usage)
    if chars:
        return "ch:" + chars[1 if shift and len(chars) > 1 else 0]
    return None


def _axis(index, value, low, high):
    arrow = _stick[index]
    if value >= STICK_ON or (arrow == high and value > STICK_OFF):
        arrow = high
    elif value <= -STICK_ON or (arrow == low and value < -STICK_OFF):
        arrow = low
    else:
        arrow = None
    _stick[index] = arrow
    return arrow


def _on_pad(state):
    dpad, buttons, misc, x, y = state[0], state[1], state[2], state[3], state[4]
    now = set(name for bit, name in _DPAD if dpad & bit)
    now.update(name for bit, name in _BUTTONS if buttons & bit)
    now.update(name for bit, name in _MISC if misc & bit)
    for arrow in (_axis(0, x, "left", "right"), _axis(1, y, "up", "down")):
        if arrow:
            now.add(arrow)
    _changes(1, now)


def _read(indev, data):
    if _to_lvgl:
        key, pressed = _to_lvgl.pop(0)
        data.key = key
        data.state = lv.INDEV_STATE.PRESSED if pressed else lv.INDEV_STATE.RELEASED
        data.continue_reading = bool(_to_lvgl)
    else:
        data.state = lv.INDEV_STATE.RELEASED


def _tick(timer):
    try:
        _input.poll()
    except Exception:
        pass
    _set_text(console is not None and bool(console()))
    while _events:
        name, pressed, mods = _events.pop(0)
        if pressed:
            presses[0] += 1
            _press(name, mods)
        else:
            _release(name)
    arrow = _state["arrow"]
    if arrow and time.ticks_diff(time.ticks_ms(), _state["next"]) >= 0:
        _state["next"] = time.ticks_add(time.ticks_ms(), REPEAT_MS)
        _move(arrow)


def _press(name, mods):
    if name == "home":
        if on_home is not None:
            on_home()
        return
    if _state["passive"]:
        return
    _sync()
    focused = _state["group"].get_focused()
    if name == "tab":
        name = "prev" if mods & _SHIFTS else "next"
    if name.startswith("ch:"):
        if focused is not None and focused.check_type(lv.textarea_class):
            _give(name, ord(name[3]))
        elif name == "ch: ":
            _give(name, lv.KEY.ENTER)
        return
    if name in _ARROWS:
        if focused is not None and _arrow_for_widget(focused, name):
            _give(name, _LV[name])
        else:
            _state["arrow"] = name
            _state["next"] = time.ticks_add(time.ticks_ms(), REPEAT_DELAY_MS)
            _move(name)
        return
    if name == "esc":
        is_open = focused is not None and focused.check_type(lv.dropdown_class) and focused.is_open()
        if not is_open and on_back is not None and on_back():
            return
    if name == "enter" and focused is None:
        _move("down")  # nothing focused yet: the first press shows where the focus is
        return
    _give(name, _LV.get(name))


def _release(name):
    if _state["arrow"] == name:
        _state["arrow"] = None
    key = _sent.pop(name, None)
    if key is not None:
        _to_lvgl.append((key, False))


def _give(name, key):
    if key is None:
        return
    _sent[name] = key
    _to_lvgl.append((key, True))


def _arrow_for_widget(widget, arrow):
    # The arrows a focused widget uses itself; the others move the focus.
    if widget.check_type(lv.dropdown_class):
        return widget.is_open() or arrow in ("up", "down")
    if widget.check_type(lv.roller_class):
        return arrow in ("up", "down")
    if any(widget.check_type(kind) for kind in (lv.slider_class, lv.arc_class, lv.textarea_class)):
        return arrow in ("left", "right")
    return widget.is_editable()  # a button matrix, a keyboard, a spinbox: all four


# The focus


def _reacts(obj):
    if obj.is_group_def():
        return True
    if not obj.has_flag(lv.obj.FLAG.CLICKABLE):
        return False
    # A container is clickable from the start: it counts when a handler was added to it
    return not obj.check_type(lv.obj_class) or obj.get_event_count() > 1


def _walk(obj, found):
    for i in range(obj.get_child_count()):
        child = obj.get_child(i)
        if child.has_flag(lv.obj.FLAG.HIDDEN) or any(child == other for other in skip):
            continue
        if _reacts(child):
            found.append(child)
        _walk(child, found)


def _sync():
    # The group holds the widgets of the screen shown and of the top layer (a message box)
    found = []
    _walk(lv.screen_active(), found)
    _walk(lv.layer_top(), found)
    if len(found) == len(_members) and all(a == b for a, b in zip(found, _members)):
        return
    group = _state["group"]
    focused = group.get_focused()
    group.remove_all_objs()
    for obj in found:
        group.add_obj(obj)
    _members[:] = found
    for obj in found:  # the outline of a focus from keys, thicker than the theme's
        obj.remove_style(_style, lv.STATE.FOCUS_KEY)
        obj.add_style(_style, lv.STATE.FOCUS_KEY)
    # add_obj focuses the first widget: the focus is only kept where the keys had put it
    again = None
    if focused is not None:
        for obj in found:
            if obj == focused:
                again = obj
    if again is not None:
        _focus(again)
    elif found:
        found[0].remove_state(lv.STATE.FOCUS_KEY)


def _drop_focus():
    group = _state["group"]
    if group is not None:
        group.remove_all_objs()
    _members[:] = []


_area = None


def _centre(obj):
    global _area
    if _area is None:
        _area = lv.area_t()
    obj.get_coords(_area)
    return (_area.x1 + _area.x2) // 2, (_area.y1 + _area.y2) // 2


def _move(arrow):
    focused = _state["group"].get_focused()
    if not _members:
        return
    if focused is None or not focused.has_state(lv.STATE.FOCUS_KEY):
        _focus(focused if focused is not None else _members[0])  # the first press shows the focus
        return
    fx, fy = _centre(focused)
    best, score = None, None
    for obj in _members:
        if obj == focused:
            continue
        x, y = _centre(obj)
        dx, dy = x - fx, y - fy
        ahead, aside = {"right": (dx, dy), "left": (-dx, dy), "down": (dy, dx), "up": (-dy, dx)}[arrow]
        if ahead <= 0:
            continue
        value = ahead + 3 * abs(aside)  # the same row or column first
        if score is None or value < score:
            best, score = obj, value
    if best is not None:
        _focus(best)


def _focus(obj):
    lv.group_focus_obj(obj)
    obj.add_state(lv.STATE.FOCUS_KEY)  # the outline of a focus from keys
    obj.scroll_to_view_recursive(True)  # animated
