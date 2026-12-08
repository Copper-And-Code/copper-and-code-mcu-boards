#!/usr/bin/env bash
# Host test of the Copper and Code Link's build settings, without building:
# - BOARD_VARIANT=V13LINK of the STM32H7_CORE takes manifest_link.py by itself, the other
#   variants keep manifest.py, and a FROZEN_MANIFEST on make's command line still wins
#   (the files are included in the order of MicroPython's ports/stm32/Makefile);
# - manifest_link.py stops with a clear message without the copper-and-code-link repository;
# - the ESP32-4848S040's manifest goes on without it, and says so; CCLINK_DIR=none leaves it out.
#
#   tests/host/test_link_manifests.sh
set -uo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
B=$REPO/boards/stm32/STM32H7_CORE
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
pass=0 fail=0
check() {  # name, expected, got
    if [[ $3 == "$2" ]]; then
        echo "ok   $1"; ((pass++))
    else
        echo "FAIL $1: expected '$2', got '$3'"; ((fail++))
    fi
}

# ports/stm32/Makefile: include mpconfigboard.mk, then mpconfigvariant_$(BOARD_VARIANT).mk.
cat > "$T/Makefile" <<'EOF'
include $(BOARD_DIR)/mpconfigboard.mk
include $(BOARD_DIR)/mpconfigvariant_$(BOARD_VARIANT).mk
all: ; @echo $(FROZEN_MANIFEST)
EOF
manifest() { make -s -f "$T/Makefile" BOARD_DIR="$B" "$@" 2>/dev/null; }
check "V13LINK takes manifest_link.py" "$B/manifest_link.py" "$(manifest BOARD_VARIANT=V13LINK)"
for v in V13 V10 V10SAFE; do
    check "$v keeps manifest.py" "$B/manifest.py" "$(manifest BOARD_VARIANT=$v)"
done
check "V13LINK, FROZEN_MANIFEST on the command line wins" "/x/m.py" \
    "$(manifest BOARD_VARIANT=V13LINK FROZEN_MANIFEST=/x/m.py)"

# The manifests run as MicroPython's tools/manifestfile.py runs them: in their own directory,
# with include(), package(), module() and require() given.
run_manifest() {  # manifest file, CCLINK_DIR[, where stderr goes]; prints what it would freeze, or its message
    (cd "$(dirname "$1")" && CCLINK_DIR=$2 python3 -I - "$1" 2>"${3:-/dev/stdout}" <<'EOF'
import sys
def note(kind):
    return lambda *a, **k: print(kind, a[0] if a else "", k.get("base_path", ""))
g = {n: note(n) for n in ("include", "package", "module", "require")}
try:
    exec(open(sys.argv[1]).read(), g)
except SystemExit as e:
    print("stopped:", e)
EOF
    )
}
mkdir -p "$T/nolink"
out=$(run_manifest "$B/manifest_link.py" "$T/nolink")
check "V13LINK without the Link stops" "stopped: error: V13LINK needs the copper-and-code-link repository, not found in $T/nolink: put it next to this repository or set CCLINK_DIR" \
    "$(grep '^stopped' <<<"$out")"

# A stand-in for the Link's repository, with only the files the manifests look for.
L=$T/copper-and-code-link
mkdir -p "$L/host/boot" "$L/host/blehid" "$L/host/cclink"
touch "$L/host/boot/cclink_boot.py" "$L/host/cclink/pointer.py"
out=$(run_manifest "$B/manifest_link.py" "$L")
check "V13LINK with the Link freezes cclink_boot.py" "module cclink_boot.py $L/host/boot" \
    "$(grep '^module cclink_boot' <<<"$out")"

E=$REPO/boards/esp32/ESP32_4848S040/manifest.py
out=$(run_manifest "$E" "$T/nolink")
check "ESP32 without the Link goes on and says so" \
    "built without Copper and Code Link: no BLE input ($T/nolink not found)" \
    "$(grep '^built without' <<<"$out")"
check "ESP32 without the Link freezes no blehid" "" "$(grep '^package blehid' <<<"$out")"
out=$(run_manifest "$E" "$L")
check "ESP32 with the Link freezes blehid" "package blehid $L/host" "$(grep '^package blehid' <<<"$out")"

# CCLINK_DIR=none: without the Link even where it is (the releases, docs/decisions.md).
out=$(run_manifest "$E" none)
check "ESP32 with CCLINK_DIR=none says so" \
    "built without Copper and Code Link: no BLE input (CCLINK_DIR=none)" "$(grep '^built without' <<<"$out")"
check "ESP32 with CCLINK_DIR=none freezes no blehid" "" "$(grep '^package blehid' <<<"$out")"
# The message goes to stderr: MicroPython's cmake reads the manifest's stdout for c_module() lines.
check "ESP32 without the Link keeps stdout clean" "" "$(run_manifest "$E" none /dev/null | grep '^built without')"

# The default, with no CCLINK_DIR: the directory next to this repository.
out=$(run_manifest "$E" "")
want=$(cd "$REPO/.." && pwd)/copper-and-code-link
if [[ -d $want/host/blehid && -f $want/host/cclink/pointer.py ]]; then
    check "default CCLINK_DIR is next to the repository" "package blehid $want/host" "$(grep '^package blehid' <<<"$out")"
else
    check "default CCLINK_DIR is next to the repository" \
        "built without Copper and Code Link: no BLE input ($want not found)" "$(grep '^built without' <<<"$out")"
fi

echo "$pass/$((pass + fail)) passed"
((fail == 0))
