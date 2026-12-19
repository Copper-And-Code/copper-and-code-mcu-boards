#!/usr/bin/env bash
# Build MicroPython + LVGL firmware for an ESP32 board of this repo.
#
#   scripts/build_esp32.sh <BOARD> [VARIANT]   # the board lives in boards/esp32/<BOARD>;
#                                              # VARIANT: its mpconfigvariant_<VARIANT>.cmake
#
# Separate from scripts/build.sh: these boards use omnipython-lvgl, the successor of
# the archived lvgl-micropython, and ESP-IDF instead of the arm toolchain.
#
# Environment:
#   WORK_DIR   where the sources live (default: .work/esp32 in this repo)
#   IDF_PATH   an ESP-IDF checkout at the board's version (IDF_VER below, or the board's
#              idf_version file), with its tools installed (required)
#   PATCH_ESP_IDF  1 lets the build apply the patches of patches/esp-nimble/ to that checkout,
#              in place; without it the build stops if they are not there yet, and says which
#   CCLINK_DIR the copper-and-code-link repository, for blehid and the BLE pointer (default:
#              copper-and-code-link next to this repository); without it the image has no BLE
#              input. "none": without it even if it is there, as the releases are built
#              (docs/decisions.md, docs/programming.md)
#   IDF_TOOLS_PATH  passed to ESP-IDF if set
#   JOBS       parallel jobs (default: nproc)
#   LVMP_POOLS "none" builds without LVGL's memory pools (modules/esp32_usermods.cmake),
#              for comparisons, in its own build directory, output name -nopool.
#
# Output: dist/<BOARD>[-<VARIANT>][-nopool]-<this repo commit>.bin, to write at offset 0, and its .sha256.
set -euo pipefail

# --- pins (bump together, then re-run the hardware tests: docs/) ---
MPY_URL=https://github.com/micropython/micropython.git
MPY_REF=v1.29.0
MPY_SHA=0fd6c573ea815774668bbb16b8e197c8822368b2
OPL_URL=https://github.com/Copper-And-Code/omnipython-lvgl.git  # the fork of PyDevices/omnipython-lvgl
OPL_SHA=2e14f26b860c3f8660f2924a470fd683816837a5  # v9.6.3-cac.1: 9.6.3 (LVGL 9.6) with the fix of a NULL from a constructor
IDF_VER=5.5.2  # the default; a board may need another: boards/esp32/<BOARD>/idf_version

log() { printf '\n== %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

[[ $# -ge 1 && $# -le 2 ]] || die "usage: $0 <BOARD> [VARIANT]"
BOARD=$1
VARIANT=${2:-}
REPO=$(cd "$(dirname "$0")/.." && pwd)
BOARD_DIR=$REPO/boards/esp32/$BOARD
[[ -f $BOARD_DIR/mpconfigboard.cmake ]] || die "no board $BOARD_DIR"
[[ -z $VARIANT || -f $BOARD_DIR/mpconfigvariant_$VARIANT.cmake ]] || die "no variant $VARIANT of $BOARD"
# The JC1060P470's ESP32-P4 v3.2 needs ESP-IDF 5.5.5 (docs/jc1060p470.md).
if [[ -f $BOARD_DIR/idf_version ]]; then
    IDF_VER=$(tr -d '[:space:]' < "$BOARD_DIR/idf_version")
    [[ $IDF_VER =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "$BOARD_DIR/idf_version: not a version: $IDF_VER"
fi
WORK_DIR=$(mkdir -p "${WORK_DIR:-$REPO/.work/esp32}" && cd "${WORK_DIR:-$REPO/.work/esp32}" && pwd)
JOBS=${JOBS:-$(nproc)}
# An index that does not answer makes every pip install of ESP-IDF crawl.
export PIP_CONFIG_FILE=${PIP_CONFIG_FILE:-/dev/null}

# Clone $1 at commit $3 (reached through ref $2) into $4, or check that it is there.
checkout() {
    local url=$1 ref=$2 sha=$3 dir=$4 head
    if [[ ! -d $dir/.git ]]; then
        git init -q "$dir"
        git -C "$dir" remote add origin "$url"
        git -C "$dir" fetch -q --depth 1 origin "$ref"
        git -C "$dir" checkout -q FETCH_HEAD
    fi
    head=$(git -C "$dir" rev-parse HEAD)
    [[ $head == "$sha" ]] || die "$dir is at ${head:0:12}, expected ${sha:0:12}"
}

# apply_patches: scripts/patches.sh (MicroPython is pinned to the same commit as scripts/build.sh,
# so the same patches/micropython/ applies; the rp2 ones touch only ports/rp2)
# shellcheck source=scripts/patches.sh
. "$REPO/scripts/patches.sh"

log "sources in $WORK_DIR"
checkout "$MPY_URL" "refs/tags/$MPY_REF" "$MPY_SHA" "$WORK_DIR/micropython"
checkout "$OPL_URL" "$OPL_SHA" "$OPL_SHA" "$WORK_DIR/omnipython-lvgl"
git -C "$WORK_DIR/omnipython-lvgl" submodule update -q --init --depth 1 lvgl
[[ -z $(git -C "$WORK_DIR/omnipython-lvgl" status --porcelain --untracked-files=no) ]] ||
    die "$WORK_DIR/omnipython-lvgl has local changes"
log "patches"
apply_patches "$WORK_DIR/micropython" "$REPO/patches/micropython"

log "ESP-IDF"
[[ -n ${IDF_PATH:-} ]] || die "IDF_PATH is not set: install ESP-IDF v$IDF_VER and set IDF_PATH to it"
[[ -f $IDF_PATH/export.sh ]] || die "no ESP-IDF in $IDF_PATH: install v$IDF_VER, set IDF_PATH"
# shellcheck disable=SC1091
. "$IDF_PATH/export.sh" >/dev/null
[[ $(idf.py --version) == *"v$IDF_VER"* ]] || die "need ESP-IDF v$IDF_VER, found $(idf.py --version)"
idf.py --version
# patches/esp-nimble/ on ESP-IDF's NimBLE, a submodule of the ESP-IDF checkout. Applied in
# place, only with PATCH_ESP_IDF=1: every ESP32 build that uses this checkout gets them, and
# ESP-IDF then calls itself "-dirty". To take them out: git -C <that directory> checkout .
apply_patches "$IDF_PATH/components/bt/host/nimble/nimble" "$REPO/patches/esp-nimble" PATCH_ESP_IDF

# blehid and the BLE pointer come from the copper-and-code-link repository (manifest.py).
if [[ ${CCLINK_DIR:-} == none ]]; then
    echo "built without Copper and Code Link: no BLE input (CCLINK_DIR=none)"
else
    CCLINK_DIR=$(realpath -m "${CCLINK_DIR:-$REPO/../copper-and-code-link}")
    if [[ -d $CCLINK_DIR/host/blehid && -f $CCLINK_DIR/host/cclink/pointer.py ]]; then
        echo "Copper and Code Link: $CCLINK_DIR"
    else
        echo "built without Copper and Code Link: no BLE input ($CCLINK_DIR not found)"
    fi
fi
export CCLINK_DIR

MPY=$WORK_DIR/micropython
export OMNIPYTHON_LVGL_DIR=$WORK_DIR/omnipython-lvgl
case ${LVMP_POOLS:-} in
    "") NAME=$BOARD${VARIANT:+-$VARIANT} ;;
    none) NAME=$BOARD${VARIANT:+-$VARIANT}-nopool ;;
    *) die "LVMP_POOLS: empty or none, not $LVMP_POOLS" ;;
esac
export LVMP_POOLS=${LVMP_POOLS:-}
# With the patches of patches/micropython in place the tree is not the release: name it, as
# scripts/build.sh does, instead of MicroPython's automatic "<hash>-dirty".
if compgen -G "$REPO/patches/micropython/*.patch" >/dev/null; then
    export MICROPY_GIT_TAG="$MPY_REF-patched"
    MICROPY_GIT_HASH=$(git -C "$MPY" rev-parse --short=10 HEAD)
    export MICROPY_GIT_HASH
fi
MAKE_ARGS=(BOARD_DIR="$BOARD_DIR" BUILD="build-$NAME"
    USER_C_MODULES="$REPO/modules/esp32_usermods.cmake")
[[ -z $VARIANT ]] || MAKE_ARGS+=(BOARD_VARIANT="$VARIANT")
log "submodules"
make -C "$MPY/ports/esp32" "${MAKE_ARGS[@]}" submodules >/dev/null
log "mpy-cross"
make -C "$MPY/mpy-cross" -j"$JOBS" >/dev/null
log "firmware $NAME"
# MicroPython's makemanifest.py writes frozen_content.c again only when a frozen file is newer
# than it: a build with the Link after one without it would keep the old list. Made anew each time.
rm -f "$MPY/ports/esp32/build-$NAME/frozen_content.c"
lock=$BOARD_DIR/dependencies.lock
lock_before=$([[ ! -f $lock ]] || sha256sum < "$lock")
make -C "$MPY/ports/esp32" "${MAKE_ARGS[@]}" -j"$JOBS"
# The board's own lockfile (patches/micropython/0005): the component manager writes it again when
# it resolves other components than the ones in it.
[[ $lock_before == "$([[ ! -f $lock ]] || sha256sum < "$lock")" ]] ||
    die "the build changed $lock: other components than the committed ones (git diff)"

REV=$(git -C "$REPO" describe --always --dirty 2>/dev/null || echo unknown)
out=$NAME-$REV.bin
mkdir -p "$REPO/dist"
cp "$MPY/ports/esp32/build-$NAME/firmware.bin" "$REPO/dist/$out"
(cd "$REPO/dist" && sha256sum "$out" > "$out.sha256")
# The license texts of what the image links, next to it (scripts/licenses.py).
lic=$NAME-$REV-licenses.zip
python3 "$REPO/scripts/licenses.py" esp32 "$BOARD" "$MPY/ports/esp32/build-$NAME/micropython.map" \
    "$REPO/dist/$lic" --mpy "$MPY" --opl "$OMNIPYTHON_LVGL_DIR" \
    --mpy-ref "$MPY_REF" --opl-sha "$OPL_SHA" --idf-ver "$IDF_VER"
[[ ! -f $REPO/dist/$lic ]] || (cd "$REPO/dist" && sha256sum "$lic" > "$lic.sha256")
log "done"
echo "$REPO/dist/$out"
echo "  micropython $MPY_REF, omnipython-lvgl ${OPL_SHA:0:7}, ESP-IDF v$IDF_VER"
