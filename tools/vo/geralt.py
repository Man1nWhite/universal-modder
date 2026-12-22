"""Geralt of Rivia's voice over Rust: paths and the BeardLib text renderers.

Everything in this module is Geralt's own: his takes table, his source folder,
and the main.xml / mod.txt / README / lifecycle-hook text of his pack. The
BeardLib backend in `vo.beardlib` does the trimming and packaging from `CONFIG`
without knowing whose voice it is.
"""
from __future__ import annotations

import xml.sax.saxutils as saxutils
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from . import ledger  # noqa: E402
from .config import BeardlibMod  # noqa: E402

#: the purpose-authored takes, loose under references/voice/Geralt (the recording
#: archives were unpacked here and deleted on 2026-12-13; one folder per character)
GERALT_DIR = ROOT / "references/voice/Geralt"
#: D151: the takes table is retired; the ledger's Rust rows carry every clip's metadata
LEDGER = ROOT / "voice_lines_vox/voices.csv"
DEFAULT_OUT = ROOT / "dist/Geralt/Geralt_VO_over_Rust.7z"

MOD_FOLDER = "Geralt VO over Rust"
MOD_NAME = "Geralt VO over Rust"
ZIP_EPOCH = (2020, 1, 1, 0, 0, 0)


def render_sound_fix_lua() -> str:
    """Return `hooks/beardlib_sound_fix.lua` fixing BeardLib 5.2.0's <Sounds> lifecycle."""
    return """-- Geralt VO over Rust: BeardLib 5.2.0 <Sounds> lifecycle fix.
--
-- Fixes four bugs that leave BeardLib <Sounds> silent, or stack hooks, in PAYDAY 2:
--   1. Modern SuperBLT (mods/base/base.lua) defines _G.XAudio = {} before
--      blt.xaudio.setup() runs, so SoundsModule:init()'s `if not XAudio` check
--      skips OpenAL initialization and blt.xaudio.issetup() remains false.
--   2. On older SuperBLT builds where _G.XAudio is nil until setup(), BeardLib's
--      Core.lua constructs BeardLibSoundManager with self.Closed = true and
--      skips MixedSoundSource.lua (`if not XAudio then return end`) before
--      SoundsModule runs.
--   3. Hooks/GeneralHooks.lua hooks Setup:unload_packages -> Sound:Close(),
--      wiping self.buffers = {} and setting self.Closed = true across state
--      transitions, while Sound:Open() returns early when self.Closed is true.
--   4. SoundManager:Open() wraps SoundDevice.create_source and Unit.sound_source
--      with no idempotency guard of its own. Fixing bug 3 means calling Open() on
--      every Setup:init_finalize(), so each menu -> heist -> menu cycle stacked
--      another closure: after three cycles one create_source fired the registered
--      hooks four times. _um_open_hooked makes the wrapping happen once per Lua
--      state, while buffers and sound_ids still restore on every Open().

local function ensure_xaudio()
\tif blt and blt.xaudio and blt.xaudio.setup then
\t\tif not blt.xaudio.issetup or not blt.xaudio.issetup() then
\t\t\tblt.xaudio.setup()
\t\tend
\tend
\treturn XAudio ~= nil
end

local function ensure_mixed_sound_source()
\tif not XAudio then
\t\treturn false
\tend
\tif not MixedSoundSource and BeardLib and BeardLib.ModPath then
\t\tlocal base = BeardLib.ModPath
\t\tlocal mss_path = (Path and Path.Combine and Path:Combine(base, "Classes/MixedSoundSource.lua"))
\t\t\tor (base .. "Classes/MixedSoundSource.lua")
\t\tlocal exists = (FileIO and FileIO.Exists and FileIO:Exists(mss_path))
\t\t\tor (SystemFS and SystemFS.exists and SystemFS:exists(mss_path))
\t\tif exists then
\t\t\tdofile(mss_path)
\t\tend
\tend
\tif MixedSoundSource and not MixedSoundSource._um_stop_patched then
\t\tMixedSoundSource._um_stop_patched = true
\t\tlocal orig_init = MixedSoundSource.init
\t\tfunction MixedSoundSource:init(sound_id, queue, engine_source, clbk, cookie)
\t\t\torig_init(self, sound_id, queue, engine_source, clbk, cookie)
\t\t\tif engine_source then
\t\t\t\tif engine_source.is_relative and engine_source:is_relative() then
\t\t\t\t\tself:set_relative(true)
\t\t\t\telseif engine_source.get_position then
\t\t\t\t\tlocal pos = engine_source:get_position()
\t\t\t\t\tif pos then
\t\t\t\t\t\tself:set_position(pos)
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\tend
\t\tfunction MixedSoundSource:stop()
\t\t\tself._queue = {}
\t\t\tif not self:is_closed() then
\t\t\t\tMixedSoundSource.super.stop(self)
\t\t\t\tself:close()
\t\t\tend
\t\tend
\tend
\treturn MixedSoundSource ~= nil
end

local function spec_key(data)
\treturn table.concat({
\t\ttostring(data.id or ""),
\t\ttostring(data.prefix or ""),
\t\ttostring(data.prefixes_strict and "1" or "0"),
\t\ttostring(data.full_path or ""),
\t}, "\\0")
end

local function apply_beardlib_sound_fix()
\tif not BeardLib or not BeardLib.Managers or not BeardLib.Managers.Sound then
\t\treturn
\tend
\tlocal sm = BeardLib.Managers.Sound
\tlocal has_xaudio = ensure_xaudio()
\tensure_mixed_sound_source()
\tif has_xaudio then
\t\tsm.Closed = false
\tend

\tif sm._um_sound_fix_v1 then
\t\treturn
\tend
\tsm._um_sound_fix_v1 = true
\tsm._um_persistent_map = sm._um_persistent_map or {}
\tsm._um_persistent_list = sm._um_persistent_list or {}

\tlocal orig_add_buffer = sm.AddBuffer
\tfunction sm:AddBuffer(data, force)
\t\tif ensure_xaudio() then
\t\t\tensure_mixed_sound_source()
\t\t\tself.Closed = false
\t\tend
\t\tif type(data) == "table" and data.full_path and not data.unload then
\t\t\tlocal k = spec_key(data)
\t\t\tif data.close_previous then
\t\t\t\tfor i = #self._um_persistent_list, 1, -1 do
\t\t\t\t\tlocal prev = self._um_persistent_list[i]
\t\t\t\t\tif prev.id == data.id and self:ComparePrefixes(prev, data.id, data.prefixes) then
\t\t\t\t\t\tself._um_persistent_map[spec_key(prev)] = nil
\t\t\t\t\t\ttable.remove(self._um_persistent_list, i)
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\t\tif not self._um_persistent_map[k] then
\t\t\t\tself._um_persistent_map[k] = data
\t\t\t\ttable.insert(self._um_persistent_list, data)
\t\t\telse
\t\t\t\tself._um_persistent_map[k] = data
\t\t\tend
\t\tend
\t\treturn orig_add_buffer(self, data, force)
\tend

\tlocal orig_open = sm.Open
\tfunction sm:Open()
\t\tif ensure_xaudio() then
\t\t\tensure_mixed_sound_source()
\t\t\tself.Closed = false
\t\t\tfor _, spec in ipairs(self._um_persistent_list) do
\t\t\t\tif not self:GetLoadedBuffer(spec.id, spec.prefixes, true) then
\t\t\t\t\tif not spec.load_on_play then
\t\t\t\t\t\tlocal buffer = XAudio.Buffer:new(spec.full_path)
\t\t\t\t\t\tbuffer.data = spec
\t\t\t\t\t\ttable.insert(self.buffers, buffer)
\t\t\t\t\telse
\t\t\t\t\t\ttable.insert(self.buffers, spec)
\t\t\t\t\tend
\t\t\t\t\tif not self:GetSound(spec.id, spec.prefixes) then
\t\t\t\t\t\tself:AddSoundID(spec)
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\t\tif SoundDevice then
\t\t\t\tfor _, redirect in ipairs(self.redirects) do
\t\t\t\t\tif redirect.id then
\t\t\t\t\t\tself:StoreFloat(redirect.id)
\t\t\t\t\tend
\t\t\t\tend
\t\t\tend
\t\tend
\t\t-- BeardLib 5.2.0's SoundManager:Open() wraps SoundDevice.create_source and
\t\t-- Unit.sound_source with no guard of its own. This fix re-opens the manager on
\t\t-- every Setup:init_finalize(), so without this flag each Close() -> Open()
\t\t-- cycle stacks another closure: create_source_hooks and set_link_object would
\t\t-- fire N times per call after N transitions. Buffers, sound_ids, StoreFloat and
\t\t-- Closed = false above still restore every time; only the engine metatable
\t\t-- wrapping runs once per Lua state.
\t\tif not self._um_open_hooked and XAudio and SoundSource and Unit then
\t\t\tself._um_open_hooked = true
\t\t\treturn orig_open(self)
\t\tend
\tend
end

apply_beardlib_sound_fix()
"""
def render_readme(num_clips: int, num_groups: int, num_events: int) -> str:
    num_sil = len(SILENCE_EVENTS)
    return f"""{MOD_NAME} — PAYDAY 2 Voice Pack
=================================

Replaces Rust's (`rb16`) combat barks and squad summon callouts with Geralt of Rivia's
voice and redirects {num_sil} safe unvoiced Rust bark/sheet events to a shared silent
`voicelines/silence.ogg` stub (~46 ms, D168) so vanilla English Rust stays quiet.

Prerequisites
-------------
  - SuperBLT (provides the `blt.xaudio` OpenAL API)
  - BeardLib 5.x (provides `<Sounds>` event redirection on `prefix="rb16"`)

Install (pick ONE folder — do not install in both at once)
----------------------------------------------------------
  1. Recommended (matches `Marine VO for Rust`):
       Extract `{MOD_FOLDER}` into `PAYDAY 2/assets/mod_overrides/` so that
       `PAYDAY 2/assets/mod_overrides/{MOD_FOLDER}/main.xml` exists.
     (Alternative: extract `{MOD_FOLDER}` into `PAYDAY 2/mods/` so that
      `PAYDAY 2/mods/{MOD_FOLDER}/main.xml` exists.)
  2. Start PAYDAY 2 and play a heist as Rust (or with Rust as an AI / co-op teammate).

Coverage ({num_clips} Russian Ogg Vorbis takes across {num_groups} sound-pool groups plus direct Rust callouts; {num_events} voiced + {num_sil} silent event redirects)
-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  - The v2 archive is the sole active audio source: every source MP3 is included once;
    no takes from the superseded Geralt archive are mixed into this pack.
  - `<random>` selects one member of each multi-take pool per trigger; it does not
    guarantee round-robin variety, so repeats are possible. All named-special kill takes
    remain in their pools: Cloaker (5), Dozer (7), Medic (6), Shield (3), Sniper (4), Taser (5).
  - The civilian-order event (`f40_any`) uses Geralt's `Follow me` take; `f41_sin`/`f41_plu`
    were retired in D174 (no shipped bank holds either name) and the generic and named
    teammate-follow routes are kept separate.
  - Additional Rust callouts cover teammate summons, stealth markers, movement, doors,
    search, loot, mission chatter, pagers, and equipment responses.
  - {num_sil} safe unvoiced Rust voice events (`Heister Voice IDs.csv` + unvoiced events,
    excluding `dsp_*`, `s32x_sin`, `whistling_attention`, and self-calls `f13w_sin`/`f21w_sin`)
    redirect to a single shared `voicelines/silence.ogg` (`geralt_silence`).
  - Other heisters (Hila `rb21`, Old Hoxton `rb5`, Dallas `rb4`, etc.) are untouched even
    when posting an event also redirected for Rust.

Why `hooks/beardlib_sound_fix.lua` is included
----------------------------------------------
BeardLib 5.2.0's `<Sounds>` module has four lifecycle bugs with modern SuperBLT:
  1. SuperBLT pre-defines `_G.XAudio = {{}}` before `blt.xaudio.setup()` runs, causing
     `SoundsModule:init()` (`if not XAudio`) to skip OpenAL initialization.
  2. If `XAudio` was nil when `Core.lua` ran, `BeardLibSoundManager.Closed` starts `true`
     and `MixedSoundSource` is skipped.
  3. `Setup:unload_packages` calls `BeardLib.Managers.Sound:Close()`, wiping `self.buffers`
     and leaving `self.Closed = true` when entering a heist.
  4. `SoundManager:Open()` wraps `SoundDevice.create_source` and `Unit.sound_source`
     with no guard of its own. Because bug 3 is fixed by re-opening on every
     `Setup:init_finalize()`, each menu -> heist -> menu cycle added another closure:
     after three cycles one `create_source` call fired the hooks four times.
`hooks/beardlib_sound_fix.lua` fixes all four idempotently without modifying BeardLib on
disk: the buffers, `sound_ids` and `Closed` flag are restored on every `Open()`, while the
engine wrapping is done once per Lua state (`_um_open_hooked`).

Uninstall
---------
Delete `{MOD_FOLDER}` from `assets/mod_overrides/` (or `mods/`).
"""
#: Safe unvoiced Rust (`rb16`) voice events redirected to the shared silent `voicelines/silence.ogg`
#: stub (D168/D169): every `Heister Voice IDs.csv` `event_ids` event not voiced by Geralt,
#: excluding `dsp_*` (e.g. `dsp_stop_all` radio DSP stop), `s32x_sin` (last cable tie, skipped in
#: `hila.py` too), `whistling_attention` (voiced by `geralt_call_teammate_hey_you`), Rust self-calls
#: (`f13w_sin`, `f21w_sin`, and `f11w_sin` — the downed help-up group left with no fitting take),
#: and the events D169 moved onto their matching voiced Geralt pools. `g41x_any` left this list
#: when «Ни хуя не вижу!» moved to `geralt_callout_flashbang`; `g50|p23`, the `f11*` help-up
#: events (minus `f11w_sin`), `p45`, and `s13` joined it when their only takes were excluded
#: as wrong-moment lines (the retired slot curation's EXCLUSIONS list; the ledger's
#: Rust rows now carry the surviving takes only).
SILENCE_EVENTS: tuple[str, ...] = (
    "f11a_sin", "f11aa_sin", "f11ab_sin", "f11ac_sin", "f11b_sin", "f11c_sin",
    "f11d_sin", "f11e_plu", "f11l_sin", "f11m_sin", "f11n_sin", "f11o_sin", "f11p_sin", "f11q_sin",
    "f11r_sin", "f11s_sin", "f11t_sin", "f11u_sin", "f11v_sin", "f11x_sin", "f11y_sin", "f11z_sin",
    "f13a_sin", "f13aa_sin", "f13ab_sin", "f13ac_sin", "f13b_sin", "f13c_sin",
    "f13d_sin", "f13l_sin", "f13m_sin", "f13n_sin", "f13o_sin", "f13p_sin", "f13q_sin", "f13r_sin",
    "f13s_sin", "f13t_sin", "f13u_sin", "f13v_sin", "f13x_sin", "f13y_sin", "f13z_sin", "f43_any",
    "f46x_any", "g01", "g06", "g11", "g15", "g20", "g23", "g25",
    "g26", "g28", "g50", "g61", "g62", "g63", "g64", "g65",
    "g66", "g67", "g68", "g69", "g72", "g90", "i01x_any", "p02",
    "p03", "p04", "p06", "p07", "p08", "p09", "p10", "p17",
    "p18", "p19", "p20", "p21", "p23", "p25", "p26", "p29", "p30",
    "p33", "p34", "p35", "p36", "p37", "p38", "p39", "p40",
    "p41", "p43", "p44", "p45", "p46", "p47", "r01x_sin", "s07x_sin", "s09a",
    "s09b", "s09c", "s12", "s13", "s14", "s20x_sin", "s21x_sin", "t01x_sin",
    "t02x_sin", "t03x_sin", "v05", "v12", "v13", "v17", "v18", "v19",
    "v20", "v21", "v25", "v28", "v29", "v30", "v31", "v34",
    "v36", "v37", "v40", "v42", "v43", "v46", "v48", "v49",
    "v54", "v55", "v58",
)


def render_mod_txt(num_clips: int, num_groups: int, num_events: int) -> str:
    return (
        "{\n"
        f'  "name": "{MOD_NAME}",\n'
        '  "description": "Geralt of Rivia voice pack over Rust (rb16): '
        f'{num_clips} Ogg Vorbis takes across {num_groups} sound groups ({num_events} voiced + '
        f'{len(SILENCE_EVENTS)} silenced bark events), '
        'with BeardLib 5.2.0 XAudio lifecycle fix.",\n'
        '  "author": "universal-modder",\n'
        '  "version": "1.0.0",\n'
        '  "blt_version": 2\n'
        "}\n"
    )
def render_main_xml(
    takes: list[dict[str, str]],
    *,
    silence_sound_id: str = "",
    silence_ogg: str = "",
    silence_events: tuple[str, ...] = (),
) -> str:
    """Render BeardLib `main.xml`: one event-named pool per event.

    The rows are one per ``take x event``: every row registers its own
    ``<sound>``, an event whose pool holds several takes gets a ``<random>``
    over them, and each event redirects to its own pool id. Scoping lives on
    the ``<Sounds prefix>`` element (BeardLib copies it down to every child in
    ``SoundsModule:ReadSounds``), so this pack's event names cannot collide
    with another pack's — every registration inherits ``rb16`` here.
    """
    prefixes = {row["prefix"] for row in takes if row.get("prefix")}
    if len(prefixes) > 1:
        raise ValueError(f"mixed sound prefixes {sorted(prefixes)} — one pack, one prefix")
    pack_prefix = prefixes.pop() if prefixes else "rb16"

    pools: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in takes:
        ev = ledger.event_key(row)
        if not ev:
            raise ValueError(f"take {row['sound_id']!r} claims no event — "
                             "event-named pools need one")
        pools.setdefault(ev, []).append(row)

    lines = [
        f'<mod name={saxutils.quoteattr(MOD_NAME)} min_lib_ver="3.38" core_class="hooks/beardlib_sound_fix.lua">',
        '\t<Hooks directory="hooks">',
        '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
        "\t</Hooks>",
        f'\t<Sounds directory="voicelines" prefix={saxutils.quoteattr(pack_prefix)}>',
    ]
    seen_redirects: set[tuple[str, str]] = set()
    for ev, pool_rows in pools.items():
        seen_sids: set[str] = set()
        for row in pool_rows:
            if row["sound_id"] in seen_sids:
                raise ValueError(f"duplicate sound id {row['sound_id']!r} in event {ev!r}")
            seen_sids.add(row["sound_id"])
            sid = saxutils.quoteattr(row["sound_id"])
            opath = saxutils.quoteattr(row["ogg_name"])
            lines.append(f"\t\t<sound id={sid} path={opath}/>")
        if len(pool_rows) > 1:
            lines.append(f"\t\t<random id={saxutils.quoteattr(ev)}>")
            for row in pool_rows:
                lines.append(f"\t\t\t<sound id={saxutils.quoteattr(row['sound_id'])}/>")
            lines.append("\t\t</random>")
        for prefix in sorted({row["prefix"] for row in pool_rows}):
            key = (ev, prefix)
            if key in seen_redirects:
                raise ValueError(f"duplicate redirect event {ev!r} for prefix {prefix!r}")
            seen_redirects.add(key)
            lines.append(
                f"\t\t<redirect id={saxutils.quoteattr(ev)} "
                f"to={saxutils.quoteattr(ev)} "
                f"prefix={saxutils.quoteattr(prefix)}/>"
            )
    if silence_events:
        if not silence_sound_id or not silence_ogg:
            raise ValueError("silence_events requires silence_sound_id and silence_ogg")
        lines.append(
            f"\t\t<sound id={saxutils.quoteattr(silence_sound_id)} "
            f"path={saxutils.quoteattr(silence_ogg)}/>"
        )
        prefix = pack_prefix
        for ev in silence_events:
            key = (ev, prefix)
            if key in seen_redirects:
                raise ValueError(f"duplicate redirect event {ev!r} for prefix {prefix!r}")
            seen_redirects.add(key)
            lines.append(
                f"\t\t<redirect id={saxutils.quoteattr(ev)} "
                f"to={saxutils.quoteattr(silence_sound_id)} "
                f"prefix={saxutils.quoteattr(prefix)}/>"
            )
    lines.append("\t</Sounds>")
    lines.append("</mod>")
    return "\n".join(lines) + "\n"


CONFIG = BeardlibMod(
    name="geralt",
    heister="Rust",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,  # D151: derived
    out_zip=DEFAULT_OUT,
    source_dir=GERALT_DIR,
    mod_folder=MOD_FOLDER,
    mod_name=MOD_NAME,
    prefix="rb16",
    manifest_name="geralt_rust_vo_map.csv",
    zip_epoch=ZIP_EPOCH,
    target_peak_dbfs=-1.0,
    render_main_xml=render_main_xml,
    render_mod_txt=render_mod_txt,
    render_readme=render_readme,
    render_lua=render_sound_fix_lua,
    language="ru",
    silence_events=SILENCE_EVENTS,
    silence_sound_id="geralt_silence",
)
