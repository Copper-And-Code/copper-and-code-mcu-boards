#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The license texts of a firmware image, as one zip next to it in dist/.

    scripts/licenses.py <port> <BOARD> <map> <out.zip> --mpy DIR --opl DIR
                        --mpy-ref v1.29.0 --opl-sha <sha> [--idf-ver 5.5.2]

Called by scripts/build.sh and scripts/build_esp32.sh after a build. The zip holds
LICENSES.md (licenses/<port>.md with the versions filled in: what the image links and the
file of each text) and the texts:

- licenses/common/ and licenses/<port>/ of this repository, unchanged: the source of these
  texts, also for the kits of Copper and Code Studio (docs/decisions.md, 2026-12-08). The first
  line of each says where it comes from; a first line that names a version of MicroPython, LVGL,
  ESP-IDF, omnipython-lvgl or the mdns component other than the one of the build stops the
  script, so that a bump of the pins makes someone read the texts again;
- read from the pinned sources of this build: MicroPython's LICENSE, LVGL's LICENCE.txt, this
  repository's LICENSE; on the rp2 port the Pico SDK's, TinyUSB's and Mbed TLS's; on the esp32
  port HomeDing's (modules/esp_rgb);
- libm.txt (rp2, stm32): the notices of the files of MicroPython's lib/libm and lib/libm_dbl
  that the linker's map shows in the image, each notice once, and lib/libm_dbl/README.

Every text that licenses/<port>.md names must be in the zip, and every file of the zip must
be named there: otherwise the script stops.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LICENSES = REPO / "licenses"

# The boards whose parts licenses/<port>.md lists. The STM32F769I-DISCO links the HAL and
# CMSIS of the STM32F7 and the OTM8009A driver, which licenses/stm32.md does not cover yet.
BOARDS = {
    "rp2": {"WAVESHARE_RP2350_TOUCH_LCD_4"},
    "stm32": {"STM32H7_CORE", "DEV190806042", "FK743M5-XIH6"},
    "esp32": {"ESP32_4848S040"},
}


def die(msg):
    sys.exit(f"licenses.py: {msg}")


def text(source_line, path):
    return f"Source: {source_line}\n\n" + Path(path).read_text(encoding="utf-8")


def leading_comment(path):
    """The comment blocks at the top of a C file, up to its first line of code."""
    out = []
    in_block = False
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if in_block:
            out.append(line)
            in_block = "*/" not in s
        elif s.startswith("/*"):
            out.append(line)
            in_block = "*/" not in s
        elif s.startswith("//"):
            out.append(line)
        elif s == "":
            if out:
                out.append("")
        else:
            break
    return "\n".join(out).strip()


def libm_text(map_text, mpy, mpy_ref):
    """The notices of the files of lib/libm and lib/libm_dbl that the map shows linked."""
    files = {}
    for folder in ("libm", "libm_dbl"):
        names = set(re.findall(r"lib/%s/([\w.]+?)\.c\.(?:o|obj)\b|lib/%s/([\w.]+?)\.o\b" % (folder, folder), map_text))
        for a, b in names:
            name = (a or b) + ".c"
            if (mpy / "lib" / folder / name).exists():
                files.setdefault(folder, set()).add(name)
    if not files:
        return None
    parts = [
        f"Source: MicroPython {mpy_ref}, "
        + " and ".join(f"lib/{f}" for f in sorted(files))
        + ": the maths library (fdlibm of Sun Microsystems, via newlib and musl). The notices"
        " of the files that the linker's map shows in this image, each notice once.",
    ]
    for folder in sorted(files):
        notices = {}
        for name in sorted(files[folder]):
            notices.setdefault(leading_comment(mpy / "lib" / folder / name), []).append(name)
        parts.append(f"---- lib/{folder}: {', '.join(sorted(files[folder]))} ----")
        for notice, names in notices.items():
            parts.append(f"-- {', '.join(names)} --\n\n{notice or '(no notice in the file)'}")
        readme = mpy / "lib" / folder / "README"
        if readme.exists():
            parts.append(f"-- lib/{folder}/README --\n\n" + readme.read_text(encoding="utf-8").strip())
    return "\n\n".join(parts) + "\n"


def check_versions(name, first_line, pins):
    for label, pattern, want in (
        ("MicroPython", r"MicroPython (v\d+(?:\.\d+)*)", pins["mpy_ref"]),
        ("LVGL", r"LVGL (v\d+(?:\.\d+)*)", pins["lvgl"]),
        ("ESP-IDF", r"ESP-IDF (v\d+(?:\.\d+)*)", pins["idf"]),
        # MicroPython asks for "~1.3.0": the component manager takes the newest 1.3.x.
        ("espressif/mdns", r"espressif/mdns (v\d+(?:\.\d+)*)", pins["mdns"]),
        ("omnipython-lvgl", r"omnipython-lvgl at ([0-9a-f]{7})", pins["opl"]),
    ):
        m = re.search(pattern, first_line)
        if m and want and m.group(1) != want:
            die(f"{name} names {label} {m.group(1)}, the build has {want}: read the text again"
                f" against the new sources, then change its first line")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", choices=sorted(BOARDS))
    ap.add_argument("board")
    ap.add_argument("map")
    ap.add_argument("out")
    ap.add_argument("--mpy", required=True, type=Path)
    ap.add_argument("--opl", required=True, type=Path)
    ap.add_argument("--mpy-ref", required=True)
    ap.add_argument("--opl-sha", required=True)
    ap.add_argument("--idf-ver", default="")
    a = ap.parse_args()

    if a.board not in BOARDS[a.port]:
        print(f"licenses.py: no list of the parts of {a.board} yet (licenses/{a.port}.md): no zip")
        return
    m = re.search(r"#define LVGL_VERSION_MAJOR\s+(\d+).*?#define LVGL_VERSION_MINOR\s+(\d+).*?"
                  r"#define LVGL_VERSION_PATCH\s+(\d+)",
                  (a.opl / "lvgl" / "include" / "lvgl" / "lv_version.h").read_text(), re.S)
    lvgl = "v%s.%s.%s" % m.groups()
    pins = {"mpy_ref": a.mpy_ref, "lvgl": lvgl, "opl": a.opl_sha[:7],
            "idf": f"v{a.idf_ver}" if a.idf_ver else "", "mdns": ""}
    if a.port == "esp32":
        comp = a.mpy / "ports" / "esp32" / "managed_components" / "espressif__mdns" / "idf_component.yml"
        v = re.search(r"^version: *\"?([\d.]+)", comp.read_text(), re.M) if comp.exists() else None
        if not v:
            die(f"no version of espressif/mdns in {comp}")
        pins["mdns"] = "v" + v.group(1)
    map_text = Path(a.map).read_text(errors="replace")

    texts = {}  # name in the zip: content
    for group in ("common", a.port):
        for p in sorted((LICENSES / group).glob("*.txt")):
            first = p.read_text(encoding="utf-8").splitlines()[0]
            check_versions(f"licenses/{group}/{p.name}", first, pins)
            texts[p.name] = p.read_text(encoding="utf-8")
    texts["copper-and-code-mcu-boards.txt"] = text("copper-and-code-mcu-boards, LICENSE (MIT)", REPO / "LICENSE")
    texts["MicroPython.txt"] = text(f"MicroPython {a.mpy_ref}, LICENSE (MIT, with the third-party parts it lists)",
                                    a.mpy / "LICENSE")
    texts["LVGL.txt"] = text(f"LVGL {lvgl}, LICENCE.txt (MIT)", a.opl / "lvgl" / "LICENCE.txt")
    if a.port == "rp2":
        texts["pico-sdk.txt"] = text(f"MicroPython {a.mpy_ref}, lib/pico-sdk/LICENSE.TXT (BSD-3-Clause)",
                                     a.mpy / "lib/pico-sdk/LICENSE.TXT")
        texts["TinyUSB.txt"] = text(f"MicroPython {a.mpy_ref}, lib/tinyusb/LICENSE (MIT)", a.mpy / "lib/tinyusb/LICENSE")
        texts["MbedTLS.txt"] = text(f"MicroPython {a.mpy_ref}, lib/mbedtls/LICENSE (Apache-2.0 or GPL-2.0-or-later;"
                                    " used under Apache-2.0)", a.mpy / "lib/mbedtls/LICENSE")
    if a.port == "esp32":
        texts["HomeDing.txt"] = text("copper-and-code-mcu-boards, modules/esp_rgb/LICENSE-HomeDing.txt"
                                     " (BSD-3-Clause): the ST7701 init sequence", REPO / "modules/esp_rgb/LICENSE-HomeDing.txt")
    if a.port in ("rp2", "stm32"):
        libm = libm_text(map_text, a.mpy, a.mpy_ref)
        if libm is None:
            die(f"no file of lib/libm or lib/libm_dbl in {a.map}: is it the map of this build?")
        texts["libm.txt"] = libm

    readme = (LICENSES / f"{a.port}.md").read_text(encoding="utf-8")
    readme = (readme.replace("{BOARD}", a.board).replace("{IMAGE}", Path(a.out).name.removesuffix("-licenses.zip"))
              .replace("{MPY_REF}", a.mpy_ref).replace("{OPL_SHA}", a.opl_sha[:7]).replace("{LVGL}", lvgl)
              .replace("{IDF_VER}", a.idf_ver))
    named = set(re.findall(r"`([\w.+-]+\.txt)`", readme))
    if named - set(texts):
        die(f"licenses/{a.port}.md names texts this script does not make: {sorted(named - set(texts))}")
    if set(texts) - named:
        die(f"texts that licenses/{a.port}.md does not name: {sorted(set(texts) - named)}")

    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in [("LICENSES.md", readme)] + sorted(texts.items()):
            info = zipfile.ZipInfo(f"licenses/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, content)
    print(f"{a.out}: LICENSES.md and {len(texts)} texts")


if __name__ == "__main__":
    main()
