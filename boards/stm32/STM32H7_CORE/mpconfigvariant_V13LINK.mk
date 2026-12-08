# V1.3 with a Copper and Code Link companion on USART2: no built-in network/socket (they have
# no NIC on this board), so the frozen socket.py and network.py of the companion's host module
# are the ones applications import. The variant takes manifest_link.py by itself (the board's
# mpconfigboard.mk, included before this file, has set the default manifest); a FROZEN_MANIFEST
# given on the command line or in the environment still wins.
ifeq ($(FROZEN_MANIFEST),$(BOARD_DIR)/manifest.py)
FROZEN_MANIFEST = $(BOARD_DIR)/manifest_link.py
endif
CFLAGS += -DBOARD_V13 -DMICROPY_PY_NETWORK=0
# The keyboard console at every start, before /flash/boot.py (frozen, from manifest_link.py)
CFLAGS += -DMICROPY_BOARD_FROZEN_BOOT_FILE='"cclink_boot.py"'
