"""Arivus (White) Russian voice over Old Hoxton: paths and the BeardLib text renderers.

Everything in this module is Arivus's own: his takes live in the ledger's Hoxton
rows, his source archives, and the main.xml / mod.txt / README / lifecycle-hook
text of his pack. The BeardLib backend in `vo.beardlib` does the trimming and
packaging from `CONFIG` without knowing whose voice it is.
"""
from __future__ import annotations

import xml.sax.saxutils as saxutils
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from .config import BeardlibMod  # noqa: E402

SOURCE_ZIP = ROOT / "references/voice/ARIVUS VOICE (PAYDAY 2).zip"
SOURCE_7Z = ROOT / "references/voice/Arivus 2026.12.12.7z"
SOURCE_7Z_2 = ROOT / "references/voice/Arivus 2026.12.12 2.7z"
LEDGER = ROOT / "voice_lines_vox/big_table_hoxton.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.zip"

MOD_FOLDER = "Arivus VO over Old Hoxton"
MOD_NAME = "Arivus VO over Old Hoxton"
ZIP_EPOCH = (2020, 1, 1, 0, 0, 0)


def render_sound_fix_lua() -> str:
    """Return `hooks/beardlib_sound_fix.lua` fixing BeardLib 5.2.0's <Sounds> lifecycle."""
    return r"""-- Arivus VO over Old Hoxton: BeardLib 5.2.0 <Sounds> lifecycle fix.
-- Same four-bug lifecycle fix used by the other BeardLib VO packs.

local function ensure_xaudio()
	if blt and blt.xaudio and blt.xaudio.setup then
		if not blt.xaudio.issetup or not blt.xaudio.issetup() then
			blt.xaudio.setup()
		end
	end
	return XAudio ~= nil
end

local function ensure_mixed_sound_source()
	if not XAudio then
		return false
	end
	if not MixedSoundSource and BeardLib and BeardLib.ModPath then
		local base = BeardLib.ModPath
		local mss_path = (Path and Path.Combine and Path:Combine(base, "Classes/MixedSoundSource.lua"))
			or (base .. "Classes/MixedSoundSource.lua")
		local exists = (FileIO and FileIO.Exists and FileIO:Exists(mss_path))
			or (SystemFS and SystemFS.exists and SystemFS:exists(mss_path))
		if exists then
			dofile(mss_path)
		end
	end
	if MixedSoundSource and not MixedSoundSource._um_stop_patched then
		MixedSoundSource._um_stop_patched = true
		local orig_init = MixedSoundSource.init
		function MixedSoundSource:init(sound_id, queue, engine_source, clbk, cookie)
			orig_init(self, sound_id, queue, engine_source, clbk, cookie)
			if engine_source then
				if engine_source.is_relative and engine_source:is_relative() then
					self:set_relative(true)
				elseif engine_source.get_position then
					local pos = engine_source:get_position()
					if pos then
						self:set_position(pos)
					end
				end
			end
		end
		function MixedSoundSource:stop()
			self._queue = {}
			if not self:is_closed() then
				MixedSoundSource.super.stop(self)
				self:close()
			end
		end
	end
	return MixedSoundSource ~= nil
end

local function spec_key(data)
	return table.concat({
		tostring(data.id or ""),
		tostring(data.prefix or ""),
		tostring(data.prefixes_strict and "1" or "0"),
		tostring(data.full_path or ""),
	}, "\0")
end

local function apply_beardlib_sound_fix()
	if not BeardLib or not BeardLib.Managers or not BeardLib.Managers.Sound then
		return
	end
	local sm = BeardLib.Managers.Sound
	local has_xaudio = ensure_xaudio()
	ensure_mixed_sound_source()
	if has_xaudio then
		sm.Closed = false
	end
	if sm._um_sound_fix_v1 then
		return
	end
	sm._um_sound_fix_v1 = true
	sm._um_persistent_map = sm._um_persistent_map or {}
	sm._um_persistent_list = sm._um_persistent_list or {}
	local orig_add_buffer = sm.AddBuffer
	function sm:AddBuffer(data, force)
		if ensure_xaudio() then
			ensure_mixed_sound_source()
			self.Closed = false
		end
		if type(data) == "table" and data.full_path and not data.unload then
			local k = spec_key(data)
			if data.close_previous then
				for i = #self._um_persistent_list, 1, -1 do
					local prev = self._um_persistent_list[i]
					if prev.id == data.id and self:ComparePrefixes(prev, data.id, data.prefixes) then
						self._um_persistent_map[spec_key(prev)] = nil
						table.remove(self._um_persistent_list, i)
					end
				end
			end
			if not self._um_persistent_map[k] then
				self._um_persistent_map[k] = data
				table.insert(self._um_persistent_list, data)
			else
				self._um_persistent_map[k] = data
			end
		end
		return orig_add_buffer(self, data, force)
	end
	local orig_open = sm.Open
	function sm:Open()
		if ensure_xaudio() then
			ensure_mixed_sound_source()
			self.Closed = false
			for _, spec in ipairs(self._um_persistent_list) do
				if not self:GetLoadedBuffer(spec.id, spec.prefixes, true) then
					if not spec.load_on_play then
						local buffer = XAudio.Buffer:new(spec.full_path)
						buffer.data = spec
						table.insert(self.buffers, buffer)
					else
						table.insert(self.buffers, spec)
					end
					if not self:GetSound(spec.id, spec.prefixes) then
						self:AddSoundID(spec)
					end
				end
			end
			if SoundDevice then
				for _, redirect in ipairs(self.redirects) do
					if redirect.id then
						self:StoreFloat(redirect.id)
					end
				end
			end
		end
		if not self._um_open_hooked and XAudio and SoundSource and Unit then
			self._um_open_hooked = true
			return orig_open(self)
		end
	end
end

apply_beardlib_sound_fix()
"""


def render_readme(num_clips: int, num_slots: int, num_events: int) -> str:
    return f"""{MOD_NAME} - PAYDAY 2 Voice Pack
====================================

Replaces Old Hoxton's (`rb5`) combat barks and callouts with Arivus (White) Russian
voice lines while leaving uncovered Hoxton lines as vanilla.

Prerequisites
-------------
  - SuperBLT (provides the `blt.xaudio` OpenAL API)
  - BeardLib 5.x (provides `<Sounds>` event redirection on `prefix=\"rb5\"`)

Install (pick ONE folder - do not install in both at once)
----------------------------------------------------------
  1. Extract `{MOD_FOLDER}` into `PAYDAY 2/assets/mod_overrides/` so that
     `PAYDAY 2/assets/mod_overrides/{MOD_FOLDER}/main.xml` exists.
     (Alternative: `PAYDAY 2/mods/{MOD_FOLDER}/main.xml`.)
  2. Start PAYDAY 2 and play a heist as Old Hoxton (or with Old Hoxton as an AI / co-op teammate).

Coverage ({num_clips} Russian Ogg Vorbis takes across {num_slots} shared bark slots + direct callouts; {num_events} event redirects)
-----------------------------------------------------------------------------------------------------------------------------------
  - Purpose-authored Arivus Russian takes from `ARIVUS VOICE (PAYDAY 2).zip`,
    `Arivus 2026.12.12.7z`, and `Arivus 2026.12.12 2.7z`.
  - `<random>` selects one member of each multi-take pool per trigger.
  - Uncovered Hoxton lines remain vanilla Hoxton audio.
  - Other heisters are untouched even when posting an event also redirected for Old Hoxton.

Uninstall
---------
Delete `{MOD_FOLDER}` from `assets/mod_overrides/` (or `mods/`).

Build
-----
`python3 tools/build_vo_mod.py --mod arivus` (requires the Arivus source archives in
`references/voice/`).
"""


def render_mod_txt(num_clips: int, num_intents: int, num_events: int) -> str:
    return (
        "{\n"
        f'  "name": "{MOD_NAME}",\n'
        '  "description": "Arivus (White) Russian voice pack over Old Hoxton (rb5): '
        f'{num_clips} Ogg Vorbis takes across {num_intents} intents ({num_events} bark events), '
        'with BeardLib 5.2.0 XAudio lifecycle fix. Uncovered lines stay vanilla.",\n'
        '  "author": "universal-modder",\n'
        '  "version": "1.0.0",\n'
        '  "blt_version": 2\n'
        "}\n"
    )


def render_main_xml(takes: list[dict[str, str]]) -> str:
    """Render BeardLib `main.xml` mirroring the other `<Sounds>` packs."""
    groups: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in takes:
        groups.setdefault(row["group_id"], []).append(row)

    lines = [
        f'<mod name={saxutils.quoteattr(MOD_NAME)} min_lib_ver="3.38" core_class="hooks/beardlib_sound_fix.lua">',
        '\t<Hooks directory="hooks">',
        '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
        "\t</Hooks>",
        '\t<Sounds directory="voicelines">',
    ]
    seen_redirects: set[tuple[str, str]] = set()
    for group_id, group_rows in groups.items():
        for row in group_rows:
            sid = saxutils.quoteattr(row["sound_id"])
            opath = saxutils.quoteattr(row["ogg_name"])
            lines.append(f"\t\t<sound id={sid} path={opath}/>")
        if len(group_rows) > 1:
            lines.append(f"\t\t<random id={saxutils.quoteattr(group_id)}>")
            for row in group_rows:
                lines.append(f"\t\t\t<sound id={saxutils.quoteattr(row['sound_id'])}/>")
            lines.append("\t\t</random>")
        prefix = group_rows[0]["prefix"]
        events = [e for e in group_rows[0]["event_ids"].split("|") if e]
        for ev in events:
            key = (ev, prefix)
            if key in seen_redirects:
                raise ValueError(f"duplicate redirect event {ev!r} for prefix {prefix!r}")
            seen_redirects.add(key)
            lines.append(
                f"\t\t<redirect id={saxutils.quoteattr(ev)} "
                f"to={saxutils.quoteattr(group_id)} "
                f"prefix={saxutils.quoteattr(prefix)}/>"
            )
    lines.append("\t</Sounds>")
    lines.append("</mod>")
    return "\n".join(lines) + "\n"


CONFIG = BeardlibMod(
    name="arivus",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,  # D151: derived
    out_zip=DEFAULT_OUT,
    source_zip=SOURCE_ZIP,
    zip_encoding="utf-8",
    mod_folder=MOD_FOLDER,
    mod_name=MOD_NAME,
    prefix="rb5",
    manifest_name="arivus_hoxton_vo_map.csv",
    zip_epoch=ZIP_EPOCH,
    target_peak_dbfs=-0.5,
    render_main_xml=render_main_xml,
    render_mod_txt=render_mod_txt,
    render_readme=render_readme,
    render_lua=render_sound_fix_lua,
    language="ru",
    afilter="acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=6dB",
    extra_source_archives=(SOURCE_7Z, SOURCE_7Z_2),
)
