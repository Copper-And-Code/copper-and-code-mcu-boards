# Quick with the keys of the Link companion, STM32H7_CORE V1.3 (365C33563033), 2026-12-23

Firmware V13LINK `v0.1.16-4-g39d3060`, files of `work/quick-windows` in RAM disks, Pico W companion on USART2: link up, ping 1.5 ms,
**no Bluetooth keyboard connected**. So everything but the radio and the real keyboard was tried:

1. **Host.** The companion's own encoder (`companion/src/repl_input.c`, `repl_key_x`, xterm forms) compiled on the PC: 51 keys that Quick
   uses (F1-F10, Shift+F5, Alt+letter, Ctrl+letter, arrows and their modifiers, Tab, Enter, Esc...), layouts US and IT; Quick's key reader
   gives the right name for 102 of 102.
2. **Board.** The same bytes given as events of `cclink` when the link is read, Ctrl-C also as a pulse on the handler of the
   attention wire. The demonstration of the plan: 194 keys, 40 ms apart, none lost; `b.get_width()` 77, then 78; `while True: pass` and
   `time.sleep(9)` stopped by Ctrl-C (`^C`) in about 30 ms; F1 on `lv.button` 602 names; Alt+F, F10, Esc, Ctrl-Q. 16.0 s.
3. **Board, with the home's gate** (`keynav.py`, `home._terminal_shown`): a program that loads a screen of its own, F5, a key, F4, a key, Ctrl-Q.

**Found and fixed.** The home gives the keyboard's text to the terminal only while the terminal is shown. With a program's own screen shown,
Quick waited for "press a key" and the keyboard could not give it (F5 and F4); a touch or a key of the serial port was needed. Now
`ansiterm.term.wants_keys` is true while Quick waits, and the home lets the text through. Before: 1 key of 5 arrived. After: 5 of 5.
Ctrl-C in a running program never depended on this: it has its own wire.

Mistakes of the test, not of Quick: an interrupt handler of the script that asked for memory left the board's software timers stopped
until a full restart (a soft reset was not enough); an Esc too many (in Quick Esc opens the menus) hid a Ctrl-Q.

## The same day, by hand with a real Bluetooth keyboard

A Bluetooth Classic keyboard paired with the companion, layout US, the owner typing for 15 minutes; Quick, `keynav.py` and `home.py` of this
branch in RAM disks, the home's gate in place. The HID keys were recorded on the board next to what Quick did with them:

- 383 key presses. Link: no gap in the event numbers, no byte dropped by the ring of the terminal.
- Used: letters and signs, Backspace, arrows (held too), Enter, Esc, F1, F4, F5, F6, F10, Alt+F, Ctrl-S, Ctrl-Q, Ctrl-C.
- `demo.py` typed, saved and run; its text in the RAM disk is the one typed.
- Ctrl-C on a busy program: 2 of 2 through the attention wire.
- A program with a screen of its own: F5, a letter, F4, a letter, Ctrl-Q, each taken the first time (the fix above).

Seen, not explained: twice the first letter after a pause (7 s, 22 s) is missing, from the recorded HID keys too, so before the board: not
pressed, or lost by the keyboard or the radio. After other pauses (10 s, 23 s) the word is whole.

Seen, about Quick: with a wrong quote in the text (`SyntaxError`), F5 was pressed 13 times in about six minutes before the program ran (read
from the recorded keys). An error brings the text back at once and its message is only in the status bar, in the bar's own colours: easy to miss.

**The window of an error (`e33adc3`), the same keyboard and board, files in RAM disks, by the owner:** two programs with an error ready in the
RAM disk. A wrong quote: F5, the window, its output opened with the button (Right, Enter), the quotes corrected, F5: it runs 66 s after the
first F5, with three F5 in all (13 in about six minutes before the window). An error while the program runs (`ZeroDivisionError` in a function): F5, the
window, F5, its output. 74 keys, no gap, no byte dropped. "The window is easy to read." F4 inside the window was not pressed: host tests only.

Not done: the home started from the card's files with this branch's `home.py`; the layout IT with a real keyboard; a Bluetooth LE keyboard.
