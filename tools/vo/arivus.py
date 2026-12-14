"""Arivus (White) Russian voice over Old Hoxton: paths and the stream-pack text renderers.

Everything in this module is Arivus's own: his takes live in the ledger's Hoxton
rows, his source folder, and the main.xml / mod.txt / README / lifecycle-hook
text of his pack. The `.stream` backend in `vo.stream` does the cutting and
packaging from `CONFIG` without knowing whose voice it is.
"""
from __future__ import annotations

import xml.sax.saxutils as saxutils
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from . import ledger  # noqa: E402
from .config import ExtraStreamBank, StreamMod  # noqa: E402

#: the purpose-authored takes, loose under references/voice/Arivus (the recording
#: archives were unpacked here and deleted on 2026-12-13; one folder per character)
SOURCE_DIR = ROOT / "references/voice/Arivus"
LEDGER = ROOT / "voice_lines_vox/big_table_hoxton.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.zip"

INSTALL = "Arivus VO over Old Hoxton"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2020, 1, 1, 0, 0, 0)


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


def render_readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float,
                  n_removed: int, n_vanilla: int) -> str:
    """The README.txt inside the zip."""
    rows = ledger.read_ledger(CONFIG.ledger_csv)
    mission = [r for r in rows
               if r["bank"] == ledger.bank_of(CONFIG.extra_banks[0].bank)
               and r["kind"] == "id"] if CONFIG.extra_banks else []
    mis_written = sum(1 for r in mission if r.get("state") == "shipped (.stream, mission bank)")
    mis_vanilla = len(mission) - mis_written
    callouts = [r for r in rows if r["kind"] == "callout" and r.get("route") == "beardlib"]
    n_callouts = len(callouts)
    n_callout_groups = len({r["group_id"] for r in callouts})
    callout_events = len({ev for r in callouts for ev in (r.get("event_ids") or "").split("|") if ev})
    return f"""Arivus VO over Old Hoxton

WHAT IT IS
Old Hoxton's (rb5) voice lines, replaced by Arivus (White) Russian clips, one game file per line:
this pack writes {n_files} files into soundbanks/streamed/regular_vox/ under
Hoxton's own voice-line ids and {mis_written} files into
soundbanks/streamed/robbers_mission_gen/. The game plays a line by its id, so
the clip answers that line whether it comes from a bark event, a heist script
or a teammate callout.

REQUIRES
A working copy of PAYDAY 2 with SuperBLT (or any BLT build): the .stream file
replacements work with SuperBLT alone. BeardLib 5.x (with SuperBLT XAudio) is
optional and activates the bundled <Sounds prefix="rb5"> callout layer for the
{n_callout_groups} event-only callout groups ({n_callouts} Ogg takes, {callout_events} event redirects) that have no
stream id and cannot be delivered as .stream files.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole folder "Arivus VO over Old Hoxton" into
       ...\\Steam\\steamapps\\common\\PAYDAY 2\\mods\\
     Final check: PAYDAY 2\\mods\\Arivus VO over Old Hoxton\\main.xml must exist.
     Do not nest it twice (mods\\Arivus VO over Old Hoxton\\Arivus VO over Old Hoxton\\main.xml is wrong).
  3. Start the game and play a heist with Old Hoxton (or with him as an AI
     teammate). His barks are Arivus now.

UNINSTALL
Delete this folder, or untick it in the main-menu Mods list.

HOW IT REPLACES LINES
Every heister voice line is soundbanks/streamed/<bank>/<id>.stream. Replacing the
file under that id replaces the line. The clips are cut from the Arivus source
takes and encoded to IMA ADPCM (Wwise RIFF container). Event-only callouts that
have no stream id are shipped as a BeardLib <Sounds prefix="rb5"> redirect layer
(voicelines/*.ogg) in the same pack.

CONTENTS
  main.xml                                  mod marker + optional BeardLib <Sounds prefix="rb5"> callout layer
  mod.txt                                   BLT mod-list metadata
  hooks/beardlib_sound_fix.lua              idempotent BeardLib 5.2.0 XAudio lifecycle fix
  voicelines/                               {n_callouts} Ogg Vorbis takes for the {n_callout_groups} event-only callout groups
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files ({mis_vanilla} left vanilla)
  arivus_hoxton_stream_map.csv              regular_vox id -> slot -> source clip (build manifest)
  arivus_hoxton_mission_stream_map.csv      robbers_mission_gen id -> slot -> source clip (build manifest)

Source takes: references/voice/Arivus/ (unpacked per-character folder).
Mapping: the per-id ledger voice_lines_vox/big_table_hoxton.csv.
Nothing outside this folder is touched: music, radio, other heisters and all
vanilla files stay as they are.
"""


def mod_txt() -> str:
    return (
        "{\n"
        f'\t"name" : "Arivus VO over Old Hoxton",\n'
        '\t"description" : "Replaces Old Hoxton\'s (rb5) heister voice lines with Arivus (White) Russian clips across regular_vox and robbers_mission_gen (.stream + BeardLib callout layer).",\n'
        '\t"author" : "universal-modder",\n'
        '\t"version" : "1.0",\n'
        '\t"priority" : 0\n'
        "}\n"
    )


def main_xml() -> str:
    """A mod folder BLT loads. The soundbanks are overrides; callouts are added by the builder when present."""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name={saxutils.quoteattr(INSTALL)} version="1.0">\n'
        "  <!-- The soundbanks/ directory is the whole mod: BLT serves the files, the\n"
        "       game reads them by voice-line id. No hooks, no scripts. -->\n"
        "</mod>\n"
    )


def render_callout_main_xml(clips: list[dict[str, str]]) -> str:
    """Render BeardLib main.xml for event-only callout clips (no stream id)."""
    groups: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in clips:
        groups.setdefault(row["group_id"], []).append(row)

    lines = [
        f'<mod name={saxutils.quoteattr(INSTALL)} min_lib_ver="3.38" core_class="hooks/beardlib_sound_fix.lua">',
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


def load_ids() -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per `regular_vox` id — the backend reader (D145)."""
    from . import stream as stream_mod
    return stream_mod.load_ids(CONFIG)


def load_vorbis_ids() -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    from . import stream as stream_mod
    return stream_mod.load_vorbis_ids(CONFIG)


def load_vanilla_ids() -> dict[str, str]:
    """Ids the pack leaves vanilla although their slot ships: id -> the reason."""
    from . import stream as stream_mod
    return stream_mod.load_vanilla_ids(CONFIG)


def load_removed() -> dict[str, dict]:
    """Slots the pack does not answer (the ledger carries none)."""
    from . import stream as stream_mod
    return stream_mod.load_removed(CONFIG)


def load_picks(rows: list[dict[str, str]] | None = None) -> dict[str, list[dict]]:
    """This bank's take pools, read from the ledger; every row is a slot take."""
    rows = ledger.read_ledger(CONFIG.ledger_csv) if rows is None else rows
    return ledger.pools([r for r in rows if r["bank"] == ledger.bank_of(CONFIG.bank)])


CONFIG = StreamMod(
    name="arivus",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,  # D151: derived — the ledger is the only takes input
    out_zip=DEFAULT_OUT,
    source_dir=SOURCE_DIR,
    install=INSTALL,
    bank=BANK,
    id_column="hoxton_id",
    manifest_name="arivus_hoxton_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-1.5,
    removed_note="removed: no Arivus take recorded for this slot",
    vanilla_note="left vanilla",
    render_readme=render_readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    language="ru",
    render_lua=render_sound_fix_lua,
    afilter="acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=6dB",
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="arivus_hoxton_mission_stream_map.csv",
        ),
    ),
)
