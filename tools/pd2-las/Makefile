# pd2-las commands. From the repo root:  make -sC tools/pd2-las <target>
#
# Every target is one command with no arguments to remember: the scripts carry
# the defaults (the output paths). `make -n <target>`
# prints the command, to run by hand from the repo root where there is no make.
#
# Keep the -s. GNU make wraps the output of a bare `make -C` in "Entering
# directory" / "Leaving directory" lines, on stdout, and nothing inside a
# makefile can turn that off before make 4.4; with -s it does not print them,
# so `make -sC tools/pd2-las status` is one JSON object and nothing else.
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
# The venv interpreter: `.venv/bin/python` on POSIX, `.venv/Scripts/python.exe` on Windows
# (git-bash / MSYS make). `env` builds the POSIX venv with recover_env.sh; a Windows venv
# made by hand (see the README) is found the same way.
PY   := $(firstword $(wildcard .venv/bin/python .venv/Scripts/python.exe) .venv/bin/python)
# `status` and `help` run before a venv exists, so they take whatever Python is there.
SYS_PY := $(or $(wildcard .venv/bin/python),$(wildcard .venv/Scripts/python.exe),python3)
HERE := tools/pd2-las
LOGS := build/pd2-las

.DEFAULT_GOAL := help
.PHONY: help status env bunny heads_v2 xps_heads miranda_v2 miranda_v3 voices_stream voices_geralt head_icons voices_tables voices_sheets voices_master all fresh test green

# A build target prints the state of the packs it wrote and nothing else: `tracked`
# says the rebuild reproduced the committed bytes. What the builder printed is in
# build/pd2-las/<target>.log; when the builder fails, its last lines are shown.
define BUILD
@cd "$(ROOT)" && mkdir -p $(LOGS) && { $(PY) $(1) > $(LOGS)/$@.log 2>&1 \
	|| { tail -n 25 $(LOGS)/$@.log; echo "FAILED: $(1) (the whole log: $(LOGS)/$@.log)"; exit 1; }; } \
	&& $(SYS_PY) $(HERE)/status.py $@
endef

help:       ## list the targets
	@sed -n 's/^\([a-z0-9_]*\):.*## /\1\t/p' $(MAKEFILE_LIST)

status:     ## one JSON object: environment, all tracked packs, the next command (needs no venv)
	@cd "$(ROOT)" && $(SYS_PY) $(HERE)/status.py

env:        ## once per fresh clone or restarted sandbox: missing tracked files, pinned .venv; then status
	@cd "$(ROOT)" && bash $(HERE)/recover_env.sh

bunny:      ## OfficeSuite_over_Bunny: native mod_overrides replacement of Hop to It (bunny), body + FPS arms -> dist/Miranda/
	$(call BUILD,$(HERE)/build_bunny_body_mod.py)

heads_v2: ## Arivus_over_Hoxton_v2: the owner's re-sculpted head from references/arivus_v2/head_v2.json -> dist/Arivus/
	$(call BUILD,tools/build_arivus_v2_mod.py)

xps_heads:  ## Geralt_Armor_over_Rust: head-only replacement from the XPS scene -> dist/Geralt/
	$(call BUILD,tools/build_xps_head_mods.py)

miranda_v2: ## Miranda_over_Hila_v2: the owner's Blender-sculpted Miranda head from references/miranda_v2/head_v2.json -> dist/Miranda/
	$(call BUILD,tools/build_miranda_v2_mod.py)

miranda_v3: ## Miranda_over_Hila_v3: v2 Miranda head over Hila with HMF_HED_PROMiranda_Face_Norm.png face normals -> dist/Miranda/
	$(call BUILD,tools/build_miranda_v3_mod.py)

voices_stream:  ## Miranda_Lawson_VO_over_Hila_Stream: the same clips as one Wwise ADPCM .stream per Hila voice-line id, no BeardLib -> dist/Miranda/
	$(call BUILD,tools/build_vo_mod.py --mod hila)

voices_geralt:  ## Geralt_VO_over_Rust: 185 of 187 v2 Ogg Vorbis takes over Rust (prefix rb16; 2 event-less cop.drop rows retired by the 2026-12-10 phrase matrix) via BeardLib <Sounds> + XAudio lifecycle fix -> dist/Geralt/
	$(call BUILD,tools/build_vo_mod.py --mod geralt)

# Reads only the tracked reference archive (references/textures/Head_Menu_Icons_Edited.zip),
# so it needs no ordering beside the other builders.
head_icons:     ## Head_Menu_Icons: the owner-edited blackmarket menu icons of the three head packs as .dds -> dist/Icons/
	$(call BUILD,tools/build_head_menu_icons.py)

voices_tables:  ## the Rust stream tables (slot -> bank -> id) -> build/vo/ and voice_lines_vox/shared/
	@cd "$(ROOT)" && $(PY) tools/build_stream_tables.py

# Not a BUILD target either: an import is an input, not a pack, so `fresh`/`status` do not own it.
voices_sheets:  ## import a community voice-line sheet (id | who | what | note) -> voice_lines_vox/shared/sheets/ ; SHEET=references/sheets/<file>.csv WANT=Rust
	@cd "$(ROOT)" && test -n "$(SHEET)" || { echo "usage: make -sC tools/pd2-las voices_sheets SHEET=references/sheets/<file>.csv [WANT=Rust]"; exit 1; }
	@cd "$(ROOT)" && $(PY) tools/import_voiceline_sheet.py --sheet "$(SHEET)" $(if $(TAB),--tab "$(TAB)") $(if $(WANT),--who "$(WANT)") $(if $(LEADS),--keys)

# Not a BUILD target: the workbook is a tracked artifact, not a pack; `fresh`/`status` do not own it.
voices_master:  ## the VO source-of-truth workbook + per-tab CSVs -> voice_lines_vox/vo_master.xlsx, voice_lines_vox/vo_master/
	@cd "$(ROOT)" && $(PY) tools/build_vo_master.py

all: bunny heads_v2 xps_heads miranda_v2 miranda_v3 voices_stream voices_geralt head_icons  ## every tracked pack

fresh:      ## every tracked pack built again in a copy of the tree and compared with its tracked sha256, no tolerance
	cd "$(ROOT)" && $(PY) $(HERE)/fresh.py check

test:       ## the whole suite, offline
	cd "$(ROOT)" && $(PY) -m pytest -q tests

green:      ## everything the test workflow checks (lint, suite, um, knowledge base, publish check, all distribution ZIPs), one line each
	@cd "$(ROOT)" && $(PY) tools/pd2-port/check_all.py --full
