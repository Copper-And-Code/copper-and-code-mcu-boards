# Home: the shell and a touch menu of apps (ESP32-4848S040, STM32H7_CORE)

At power-on the [shell](../shell/) on the display, with the keyboard of the serial terminal. A tap on
the terminal opens a menu of apps; a tap on an app resets the board and starts that app alone, with
all the memory. The home button brings the menu back the same way. It is hidden while the app
runs, so that it covers nothing and takes none of the app's touches: a pull down from the top edge
of the screen shows it at the top centre for three seconds, with a thin bar along that edge. The
pull starts within a tenth of the screen from the edge (60 px at 600, 48 px at 480), so that a
finger finds it where the frame of a case covers the edge, and goes down at least 40 px. The
button and the bar show for the first three seconds of every app too, as a hint, counted from
when the app has drawn its screen, or from 15 seconds after the start for an app that draws
nothing. An entry of the menu can be a folder (such as "Games") with a menu of its own. The home, its menu and the apps
live in the flash on the ESP32-4848S040, whose 16 MB have room for them, so that it needs no SD card
(a card, when there is one, is mounted at `/sd` for the photos); on an STM32 board, whose flash is
small, they live on the SD card. Below, `HOME` is `/` on the ESP32 and `/sd/` on an STM32.

At power-on an app can start instead of the shell: the one chosen on the Start page of the Settings
app of Copper and Code Studio, or else the one that `home.json` names in `"start"`. For two seconds
the screen names it, and a touch then gives the shell instead: the way out of an app that does not
let the board be used. The home button of an app always goes to the menu, with no shell behind it:
its Shell tile starts the shell, after a reset as an app.

Ported from `mpy_home` of [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards).
Tested on the ESP32-4848S040 with firmware v0.1.7.

**On the STM32H7_CORE V1.0 and V1.3** (1024×600), not tried on a board yet: the firmware mounts
the card at boot and runs `boot.py` and `main.py` from the card when it has one, so `main.py` goes
on the card too (and in `/flash`, for a board without a card); the app to run across the reset is
kept in `/flash/home.next`, since `/` of an STM32 cannot be written. The menu's tiles grow with
the screen: five a row, in Montserrat 24, at 1024 px; at 480 px they are as before. Drawn in the
simulator of Copper and Code Studio at both sizes.

| File | On the board | |
|---|---|---|
| [main.py](main.py) | `/main.py`; on an STM32 `/sd/main.py` and `/flash/main.py` | mounts the card when there is one (the ESP32), starts `HOME/lib/home.py`; without it, the shell of the flash |
| [home.py](home.py) | `HOME/lib/home.py` | the home: shell, menus, start of the apps, home button |
| [keynav.py](keynav.py) | `HOME/lib/keynav.py` | a Bluetooth keyboard and gamepad on the screens, through a Copper and Code Link companion (below); does nothing without one |
| [home.json](home.json) | `HOME/home.json` | the menu: a name and a path for each app, or a name and `apps` for a folder, and a `"name_it"` for Italian; `"start"`, the path of the app of power-on |

Also there:

- `HOME/lib/`: `shell.py`, `ansiterm.py`, `ansifont.py` (and `OFL.txt`) from [examples/shell](../shell/);
- `HOME/bin/`: `vi.py`, `edit.py`, from the same folder;
- `HOME/apps/`: the games [snake.py](../snake.py),
  [bricks.py](../bricks.py), [paddles.py](../paddles.py), [repeat.py](../repeat.py),
  [tictactoe.py](../tictactoe.py).

## A Bluetooth keyboard and gamepad (STM32H7_CORE V1.3)

With the V13LINK firmware and a Copper and Code Link companion (a Pico W) on its USART2, the V1.3
has a Bluetooth keyboard and gamepad. The keyboard is the board's console from power-on (the shell
reads it); `keynav.py` makes both work on the screens too, next to the touch screen, in the home's
menus and in the apps:

| Keyboard | Gamepad | |
|---|---|---|
| arrows | D-pad, left stick | move the focus to the nearest widget that way (an amber outline); a slider, a roller, a text area get the arrows they use |
| Enter, Space | A, Start | press the focused widget |
| Esc | B | back: from a folder to the menu, from the menu to the shell behind it |
| Tab, Shift+Tab | R, L | the next or the previous widget |
| F12 | Home | from an app, the menu; over the shell, the menu |

At power-on a key, as a touch, gives the shell instead of the app of power-on. In a text area the
keyboard types, with the US layout. The keyboard's text goes to the shell only while the shell is
on the screen, or while Quick waits for a key over a program's own screen: what is typed in a menu or an app does not reach it. An app that reads the gamepad
itself, as with the Gamepad block of Copper and Code Studio, has it alone: only F12 and Home are
still the home's. Tried in the simulator with a stand-in for the companion; not on the board yet.
Without the companion's module `cclink` (the ESP32-4848S040, the V1.0) `keynav.py` does nothing.

## Copper and Code Studio's apps

`home.json` here lists apps made with
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio), each in a
folder of `HOME/apps` (this `home.json` is the one of the ESP32, in its flash): Settings, Forecast,
EIM-01, FTP Server and Photo Frame, and games in the Games folder. The Studio's
`tools/board_sd.py` fills the flash of an ESP32, or the card of an STM32, that way, with this home, the shell,
the games of `examples/` and those apps, and writes the menu for them; it brings them up to date
too, writing only what changed. An app uploaded from the Studio instead goes to `/lms_apps/` on the
flash: put its path in `home.json`. A missing app shows its error on the screen; the home button,
pulled down from the top edge, goes back.

The brightness and the Wi-Fi networks come from `cac_settings.py`, the shared settings of the
Studio's apps (`/cac_settings.json` on the flash, written by its Settings app). The home sets the
brightness at every start and, before an app, connects to the best saved network in range. Without
`cac_settings.py` on the board the home works all the same, without either. The Settings app also
keeps there the app of power-on, in the section `home`, and the language, in the section `general`:
the home and the games of `examples/` speak English or Italian with it. On a board used with a
keyboard, `"terminal_tap": false` in the section `home` keeps a tap by mistake on the terminal from
leaving an editor for the menu: `{"home": {"terminal_tap": false}}`. The menu then opens as in the
apps, with a pull down from the top edge and a tap on the home button. An app gets its own copy of
`cac_settings.py`, from its folder: the one `boot.py` imported from the flash may be older.

## How it starts an app

The app's path goes to `/home.next` in the flash, then the board resets; at the next start
`home.py` finds it, deletes it and runs the app. A reset gives every app a clean heap: the Studio's
apps share module names (`ui`, `app_events`) and could not run one after the other in the same
session.

The reset is a soft one when it can be. After an app or the menu is up, `main.py` waits in
`home.wait()`; a tap only asks for the next program, and `wait()` calls `machine.soft_reset()`. That
works only from the program's top level, not from the LVGL callback where the tap arrives. A soft
reset keeps the network connected: on the JC1060P470C-I-W-Y a switch takes about 3 s instead of
about 19, the time ESP-Hosted takes to reset the ESP32-C6 and the WiFi to connect again. Where
nothing waits, under the shell, in an app with a loop of its own or after a Ctrl-C, the tap calls
`machine.reset()`.

Thonny, `mpremote` and the Studio take the board as usual: two Ctrl-C on an empty line leave the
shell, and after a soft reset from the raw REPL `main.py` does not run.
