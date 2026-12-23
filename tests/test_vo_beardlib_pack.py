"""Contract and LuaJIT behavioural tests for the BeardLib `<Sounds>` VO packs.

Executes BeardLib 5.2.0's verbatim `SoundManager.lua`, `MixedSoundSource.lua`, and
`SoundsModule.lua` (vendored in `tests/fixtures/beardlib_sound/`) inside LuaJIT 2.1
against the shipped `dist/Geralt/Geralt_VO_over_Rust.zip` (`main.xml` +
`hooks/beardlib_sound_fix.lua`) to prove:
  1. All 308 routable MP3 takes from `references/voice/Geralt/` ship as trimmed mono 44.1 kHz
     Ogg Vorbis clips across 64 shared bark slots and 32 direct Rust callout groups; all six
     named-special kill pools retain every take, and no clip outside the source folder is active.
  2. Uncovered Rust lines stay vanilla (no `.stream` files; unmapped events fall through
     to `SoundSource:_post_event`), and non-Rust (`rb21`, `rb5`, `nil`) sources are untouched.
  3. Without `beardlib_sound_fix.lua`, BeardLib 5.2.0 reproduces all three `<Sounds>` bugs
     (SuperBLT `_G.XAudio = {}` skipping `blt.xaudio.setup()`, `Closed`/`MixedSoundSource`
     boot order, and `Setup:unload_packages` -> `Close()` wiping `self.buffers`); with
     `beardlib_sound_fix.lua`, all three are resolved across repeated heist transitions.
"""
from __future__ import annotations

import csv
import hashlib
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import sevenzip_pack  # noqa: E402
from vo import arivus, clips, geralt, ledger  # noqa: E402
from vo.config import BeardlibMod  # noqa: E402
from vo.mods import CONFIGS  # noqa: E402

FIXTURE_DIR = ROOT / "tests" / "fixtures" / "beardlib_sound"
FIXTURE_HASHES = {
    "FileIOXML.lua": "75e9e4f182e0b3e4e1204af61b7de0994d3937d220836a59305d3d4e741b9f0f",
    "SoundManager.lua": "d29989e13f1212a6afb57d8b7e89d9da09ab32efc6a2cdc03e72ecd85544d6f3",
    "MixedSoundSource.lua": "d1150f03aba77a7c1b976e38f0aefe068b5ebeeacab9fe9d349ffed0fc61adb7",
    "SoundsModule.lua": "d23fc7572d1953d13c91e0cfafdfbec8321502946ed23a3ca758e54caeefa708",
}
EVENT_RE = re.compile(r"^[a-z][a-z0-9_]*$")

BEARDLIB_MODS = sorted(n for n, c in CONFIGS.items() if isinstance(c, BeardlibMod))

#: per-mod BeardLib facts the suite pins (shipped clips)
EXPECT = {
    # geralt: 308 voiced OGGs + 1 shared silence.ogg = 309 OGGs; 151 voiced events
    # and 137 silenced events (the wrong-moment takes behind g50/p23, the f11* help-up
    # calls, p45 and s13 were excluded; g41x_any is voiced by the flashbang callout now).
    # The pools are event-named now: a clip shared by several legacy pools ships once
    # per event (sound_id = event[_take]), so the OGG count is per event, not per spec.
    "geralt": {"oggs": 309, "events": 151, "silence_events": 137},
}


def _geralt_takes():
    """The routable BeardLib rows with their event-named sound ids.

    Replaces the deleted ``takes.load_takes(beardlib=True)``: rows that ship
    (route ``beardlib``, slot/callout, an event claim to post under), each
    carrying the ``sound_id``/``ogg_name`` the pack's XML declares.
    """
    from types import SimpleNamespace

    from vo import ledger

    rows = [r for r in ledger.rows_of(CFG)
            if ledger.route_of(r) == "beardlib" and r["kind"] in ("slot", "callout")]
    names = ledger.beardlib_names(rows)
    out = []
    for r in rows:
        ev = ledger.event_key(r)
        if not ev:
            continue  # event-less rows ship no sound and cannot be posted
        sound_id, ogg_name = names[(r["heister"], ev, (r["take_index"] or "").strip())]
        out.append({**r, "event_ids": ev, "sound_id": sound_id, "ogg_name": ogg_name})
    by_pool: dict[str, list[dict]] = {}
    for r in out:
        by_pool.setdefault(r["group_id"], []).append(r)
    return SimpleNamespace(
        rows=out,
        callouts=[r for r in out if r["kind"] == "callout"],
        by_pool=by_pool,
    )

CFG = geralt.CONFIG
MOD = CFG.mod_folder
FOLDER = MOD + "/"



def test_rust_cop_kneel_has_a_routed_geralt_surrender_line():
    """The reported vanilla l02x kneel bark must not remain an uncovered Rust group."""
    from vo import ledger

    rows = ledger.rows_of(CFG)
    names = ledger.beardlib_names(rows)
    ids = [r for r in rows if r["bank"] == "char_rust" and r["kind"] == "id"
           and r["group_id"] == "geralt_cop_kneel"]
    assert len(ids) == 14
    # names are event-keyed now: the group ships as its event, l02x_sin
    assert all(ledger.route_of(r) == "beardlib"
               and names[(r["heister"], ledger.event_key(r), (r["take_index"] or "").strip())][0]
               .startswith("l02x_sin")
               for r in ids)
    with sevenzip_pack.Archive(CFG.out_zip) as z:
        xml = z.read(FOLDER + "main.xml").decode("utf-8")
        assert FOLDER + "voicelines/l02x_sin_1.ogg" in z.namelist()
        for ev in ("l02x_sin",):
            assert f'<redirect id="{ev}" to="{ev}" prefix="rb16"/>' in xml


def _lua_runtime():
    lupa = pytest.importorskip("lupa", reason="lupa (LuaJIT) not installed")
    try:
        from lupa import luajit21  # PD2's exact LuaJIT 2.1 dialect
    except ImportError:
        luajit21 = None
    if luajit21 is not None:
        return luajit21.LuaRuntime(unpack_returned_tuples=True)
    return lupa.LuaRuntime(unpack_returned_tuples=True)


def _xml_to_lua_input(el: ET.Element) -> str:
    """Represent blt.parsexml's node table so BeardLib's own converter can consume it."""
    params = ", ".join(f"[{key!r}] = {value!r}" for key, value in el.attrib.items())
    children = ", ".join(_xml_to_lua_input(child) for child in el)
    return f"{{ name = {el.tag!r}, params = {{{params}}}, {children} }}"


def _xml_to_lua_config(xml_text: str) -> str:
    """Convert BeardLib `main.xml`'s `<Sounds>` node to the Lua table `ScriptSerializer` produces."""
    root = ET.fromstring(xml_text)
    sounds = root.find("Sounds")
    assert sounds is not None

    def elem_to_lua(el: ET.Element) -> str:
        # BeardLib's BLTXMLToScriptSerializerOutput returns value_node's scalar directly and
        # stores each child both positionally and under its tag name.
        if el.tag == "value_node":
            return repr(el.attrib["value"])
        parts = [f"_meta = {el.tag!r}"]
        for k, v in el.attrib.items():
            value = {"true": "true", "false": "false"}.get(v, repr(v))
            parts.append(f"{k} = {value}")
        for child in el:
            converted = elem_to_lua(child)
            parts.extend((converted, f"{child.tag} = {converted}"))
        return "{" + ", ".join(parts) + "}"

    return elem_to_lua(sounds)


LUA_BEARDLIB_HOST = r"""
-- Minimal PAYDAY 2 + SuperBLT + BeardLib 5.2.0 host environment so BeardLib's
-- verbatim SoundManager.lua, MixedSoundSource.lua, and SoundsModule.lua run unmodified.

function alive(obj)
    return obj ~= nil and not obj._destroyed
end

function NotNil(val, default)
    if val == nil then return default end
    return val
end

function ClassClbk(tbl, func)
    return function(...) return tbl[func](tbl, ...) end
end

function class(super)
    local c = {}
    c.__index = c
    if super then
        c.super = super
        setmetatable(c, { __index = super })
    end
    function c:new(...)
        local inst = setmetatable({}, c)
        if inst.init then inst:init(...) end
        return inst
    end
    return c
end

blt_class = class

function string:split(sep)
    local out = {}
    for piece in (self .. sep):gmatch("(.-)" .. sep) do
        table.insert(out, piece)
    end
    return out
end

function table.contains(t, val)
    if not t then return false end
    for _, v in pairs(t) do
        if v == val then return true end
    end
    return false
end

function table.contains_any(a, b)
    if not a or not b then return false end
    for _, v in pairs(a) do
        if table.contains(b, v) then return true end
    end
    return false
end

function table.contains_all(a, b)
    if not a or not b then return false end
    for _, v in pairs(b) do
        if not table.contains(a, v) then return false end
    end
    return true
end

function table.merge(dst, src)
    dst = dst or {}
    if not src then return dst end
    for k, v in pairs(src) do dst[k] = v end
    return dst
end

function table.map_values(t)
    local out = {}
    if not t then return out end
    for _, v in pairs(t) do table.insert(out, v) end
    return out
end

_RANDOM_IDX = 0
function table.random(t)
    _RANDOM_IDX = (_RANDOM_IDX % #t) + 1
    return t[_RANDOM_IDX]
end

Path = {}
function Path:Combine(a, b)
    if not a or a == "" then return b or "" end
    if not b or b == "" then return a end
    if a:sub(-1) == "/" then return a .. b end
    return a .. "/" .. b
end

VIRTUAL_FILES = {}
FileIO = {}
function FileIO:Exists(p)
    return VIRTUAL_FILES[p] == true
end

Hooks = { _post = {} }
function Hooks:PostHook(cls, method, id, fn)
    assert(cls ~= nil, "PostHook target class is nil for " .. tostring(method))
    local key = tostring(cls) .. ":" .. method
    if not self._post[key] then
        self._post[key] = { order = {}, map = {} }
        local orig = cls[method]
        cls[method] = function(...)
            local ret = orig and orig(...) or nil
            for _, hid in ipairs(self._post[key].order) do
                self._post[key].map[hid](...)
            end
            return ret
        end
    end
    if not self._post[key].map[id] then
        table.insert(self._post[key].order, id)
    end
    self._post[key].map[id] = fn
end

-- Engine classes (SoundDevice, SoundSource, Unit, Setup)
SoundDevice = { _map = {}, _next = 1000.5 }
function SoundDevice:string_to_id(s)
    if not self._map[s] then
        self._map[s] = self._next
        self._next = self._next + 1.0
    end
    return self._map[s]
end
-- the engine call BeardLib's SoundManager:Open() wraps (SoundManager.lua:342-358)
function SoundDevice:create_source(name, ...)
    local ss = SoundSource:new()
    ss._engine_name = name
    return ss
end

VANILLA_POSTED = {}
SoundSource = class()
function SoundSource:init(unit_pos)
    self._stopped = 0
    self._init_pos = unit_pos
end
function SoundSource:key() return tostring(self) end
function SoundSource:set_position(pos) end
function SoundSource:set_link_object(obj) end
function SoundSource:stop() self._stopped = self._stopped + 1 end
function SoundSource:set_switch(switch, state) end
function SoundSource:post_event(event, clbk, cookie, flags)
    table.insert(VANILLA_POSTED, { event = event, prefixes = self.get_prefixes and self:get_prefixes() or nil })
    return { vanilla = true, event = event }
end

Unit = class()
function Unit:sound_source() return self._ss end

Setup = class()
function Setup:unload_packages() end
function Setup:init_finalize() end

-- SuperBLT XAudio mock matching PAYDAY2-SuperBLT-Lua/req/xaudio/*.lua
function build_xaudio_globals()
    local XA = {
        _sources = {},
        _next_source_id = 1,
        _base_gains = { sfx = 0.2, music = 0.2 },
    }
    local Buffer = class()
    function Buffer:init(path)
        assert(blt.xaudio.issetup(), "OpenAL not initialized: blt.xaudio.setup() was never called!")
        assert(FileIO:Exists(path), "Missing OGG file: " .. tostring(path))
        self._path = path
        self._closed = false
    end
    function Buffer:close(force)
        self._closed = true
    end
    function Buffer:get_length() return 1.25 end
    XA.Buffer = Buffer

    local Source = class()
    Source.PLAYING = 1
    Source.PAUSED = 2
    Source.STOPPED = 3
    Source.INITIAL = 4
    Source.OTHER = 5
    Source.SOUND_EFFECT = "sfx"
    Source.MUSIC = "music"
    function Source:init(buffer)
        assert(blt.xaudio.issetup(), "OpenAL not initialized: blt.xaudio.setup() was never called!")
        self._source_id = XA._next_source_id
        XA._next_source_id = XA._next_source_id + 1
        XA._sources[self._source_id] = self
        self._closed = false
        self._state = Source.INITIAL
        self._gain = 1
        self._relative = false
        self._looping = false
        self._single_sound = false
        if buffer then
            self:set_buffer(buffer)
            self._single_sound = true
        end
    end
    function Source:set_buffer(buf)
        assert(not buf._closed, "Attempted to play a closed XAudio.Buffer: " .. tostring(buf._path))
        self._buffer = buf
        table.insert(PLAYED_BUFFERS, { path = buf._path, source = self })
    end
    function Source:play() self._state = Source.PLAYING end
    function Source:pause() self._state = Source.PAUSED end
    function Source:stop() self._state = Source.STOPPED end
    function Source:close()
        XA._sources[self._source_id] = nil
        self._closed = true
        self._state = Source.STOPPED
    end
    function Source:is_closed() return self._closed end
    function Source:is_active() return self._state == Source.PLAYING or self._state == Source.PAUSED end
    function Source:get_state() return self._state end
    function Source:set_volume(v) self._gain = v end
    function Source:get_volume() return self._gain end
    function Source:set_relative(r) self._relative = r end
    function Source:is_relative() return self._relative end
    function Source:set_auto_pause(a) self._auto_pause = a end
    function Source:set_looping(l) self._looping = l end
    function Source:set_single_sound(s) self._single_sound = s end
    function Source:set_position(p) self._pos = p end
    function Source:update(t, dt, paused)
        if self._closed then error("Cannot update closed source") end
        if self._single_sound then
            if self._state == Source.INITIAL then
                self:play()
            elseif self._state == Source.STOPPED then
                self:close()
            end
        end
    end
    XA.Source = Source
    return XA
end

PLAYED_BUFFERS = {}

function tick_audio(t, dt)
    -- SuperBLT XAudio.lua:39 Base_XAudio_GameSetupUpdate + BeardLibGameSetupUpdate
    if _G.XAudio and _G.XAudio._sources then
        for _, src in pairs(_G.XAudio._sources) do
            if not src:is_closed() then
                src:update(t, dt, false)
            end
        end
    end
    BeardLib.Managers.Sound:Update(t, dt)
end

function setup_superblt(mode)
    -- mode == "modern": _G.XAudio = build_xaudio_globals() exists at boot BEFORE blt.xaudio.setup()
    -- mode == "legacy": _G.XAudio is nil until blt.xaudio.setup() runs
    local is_setup = false
    blt = {
        xaudio = {
            issetup = function() return is_setup end,
            setup = function()
                is_setup = true
                if not _G.XAudio then
                    _G.XAudio = build_xaudio_globals()
                end
            end,
        }
    }
    if mode == "modern" then
        _G.XAudio = build_xaudio_globals()
    else
        _G.XAudio = nil
    end
end

ModuleBase = class()
function ModuleBase:init(mod, config)
    self._mod = mod
    self._config = config
    if self.init_final then self:init_final() end
    return true
end
function ModuleBase:GetPath(directory, prev_dir)
    local base = prev_dir or self._mod:GetPath()
    if directory then
        return Path:Combine(base, directory)
    end
    return base
end
function ModuleBase:Err(...) end

local _bl_managers = {}
BeardLib = {
    ModPath = "mods/BeardLib/",
    Managers = _bl_managers,
    managers = _bl_managers,
    Modules = {},
    Options = { GetValue = function() return false end },
    Utils = {
        SetupXAudio = function(self)
            if blt and blt.xaudio then blt.xaudio.setup() end
        end
    },
    DevLog = function() end,
    log = function() end,
}
function BeardLib:ManagerClass(name)
    local c = class()
    c.type_name = name
    self._pending_manager = c
    return c
end
function BeardLib:ModuleClass(name, super)
    local c = class(super)
    c.type_name = name
    self.Modules[name] = c
    return c
end

function dofile(path)
    local content = FIXTURE_SOURCES[path]
    assert(content, "Unknown dofile path: " .. tostring(path))
    return assert(loadstring(content, "@" .. path))()
end
"""


def test_vendored_beardlib_sound_fixtures_match_pinned_hashes():
    for name, expected in FIXTURE_HASHES.items():
        path = FIXTURE_DIR / name
        assert path.is_file(), f"missing fixture {path}"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, f"{name} drifted from pinned BeardLib commit"


@pytest.mark.parametrize("mod", BEARDLIB_MODS)
def test_shipped_pack_contains_trimmed_mono_44k1_vorbis_oggs_and_zero_streams(mod):
    cfg = CONFIGS[mod]
    pack_path = cfg.out_zip
    assert pack_path.is_file(), f"missing {pack_path}"
    folder = cfg.mod_folder + "/"

    ff = clips.ffmpeg_bin()
    with sevenzip_pack.Archive(pack_path) as zf:
        names = set(zf.namelist())
        assert f"{folder}main.xml" in names
        assert f"{folder}mod.txt" in names
        assert f"{folder}README.txt" in names
        assert f"{folder}{cfg.manifest_name}" in names
        assert f"{folder}hooks/beardlib_sound_fix.lua" in names
        assert [n for n in names if n.endswith(".stream")] == []

        oggs = sorted(n for n in names if n.endswith(".ogg"))
        assert len(oggs) == EXPECT[mod]["oggs"]

        manifest = list(
            csv.DictReader(zf.read(f"{folder}{cfg.manifest_name}").decode("utf-8").splitlines())
        )
        assert len(manifest) == EXPECT[mod]["oggs"]

        for row in manifest:
            member = f"{folder}{row['ogg_path']}"
            assert member in names
            data = zf.read(member)
            assert data[:4] == b"OggS", f"{member} is not an Ogg stream"
            # Verify Vorbis identification header: \x01vorbis, version=0, channels=1, rate=44100
            vorbis_pos = data.find(b"\x01vorbis")
            assert vorbis_pos != -1, f"{member} has no Vorbis ID header"
            ver, channels, rate = struct.unpack_from("<IBI", data, vorbis_pos + 7)
            assert ver == 0
            assert channels == 1, f"{member} must be mono for OpenAL 3D attenuation"
            assert rate == 44100

        # Spot-decode the first manifest clip through ffmpeg to confirm clean PCM roundtrip
        sample_ogg = zf.read(f"{folder}{manifest[0]['ogg_path']}")
        pcm = subprocess.run(
            [ff, "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", "44100", "-"],
            input=sample_ogg,
            check=True,
            capture_output=True,
        ).stdout
        assert len(pcm) > 4410  # any bark is more than 0.05 s of samples


def _boot_beardlib_sound_vm(
    mode: str,
    *,
    with_fix: bool,
    cfg=CFG,
    folder: str = FOLDER,
    mod: str = MOD,
    mod_root: str = "assets/mod_overrides",
) -> tuple[object, str]:
    """Boot LuaJIT with verbatim BeardLib 5.2.0 sound classes and load shipped `main.xml`."""
    pack_path = cfg.out_zip
    with sevenzip_pack.Archive(pack_path) as zf:
        xml_text = zf.read(f"{folder}main.xml").decode("utf-8")
        fix_lua = zf.read(f"{folder}hooks/beardlib_sound_fix.lua").decode("utf-8")
        ogg_members = [n for n in zf.namelist() if n.endswith(".ogg")]

    lua = _lua_runtime()
    lua.execute(LUA_BEARDLIB_HOST)

    fixture_sources = lua.eval("{}")
    fixture_sources["mods/BeardLib/Classes/Managers/SoundManager.lua"] = (
        FIXTURE_DIR / "SoundManager.lua"
    ).read_text(encoding="utf-8")
    fixture_sources["mods/BeardLib/Classes/MixedSoundSource.lua"] = (
        FIXTURE_DIR / "MixedSoundSource.lua"
    ).read_text(encoding="utf-8")
    fixture_sources["mods/BeardLib/Modules/Utils/SoundsModule.lua"] = (
        FIXTURE_DIR / "SoundsModule.lua"
    ).read_text(encoding="utf-8")
    lua.globals()["FIXTURE_SOURCES"] = fixture_sources

    vfiles = lua.globals()["VIRTUAL_FILES"]
    vfiles["mods/BeardLib/Classes/MixedSoundSource.lua"] = True
    for m in ogg_members:
        vfiles[f"{mod_root}/{m}"] = True

    # 1. SuperBLT boot
    lua.execute(f"setup_superblt({mode!r})")

    # 2. BeardLib Core.lua boot order: MixedSoundSource, SoundManager:new(), SoundsModule, GeneralHooks
    lua.execute('dofile("mods/BeardLib/Classes/MixedSoundSource.lua")')
    lua.execute('dofile("mods/BeardLib/Classes/Managers/SoundManager.lua")')
    lua.execute("BeardLib.Managers.Sound = BeardLib._pending_manager:new()")
    lua.execute('dofile("mods/BeardLib/Modules/Utils/SoundsModule.lua")')
    lua.execute(
        """
        Hooks:PostHook(Setup, "unload_packages", "BeardLibUnloadPackages", function(self)
            BeardLib.Managers.Sound:Close()
        end)
        Hooks:PostHook(Setup, "init_finalize", "BeardLibSetupInitFinalize", function(self)
            BeardLib.Managers.Sound:Open()
        end)
        """
    )

    # 3. ModCore:InitModules() loads core_class before <Sounds>
    if with_fix:
        lua.execute(fix_lua)

    sounds_lua_tbl = _xml_to_lua_config(xml_text)
    lua.execute(
        f"""
        voice_mod = {{
            Name = "{mod}",
            ModPath = "{mod_root}/{folder}",
            GetPath = function(self) return self.ModPath end,
        }}
        SoundsModule:new(voice_mod, {sounds_lua_tbl})
        """
    )
    return lua, fix_lua


def test_hila_scoped_redirect_uses_beardlibs_own_xml_conversion():
    """Run FileIO.lua's converter on the shipped node, including value_node and booleans."""
    cfg = CONFIGS["hila"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as zf:
        root = ET.fromstring(zf.read(f"{cfg.install}/main.xml"))
    redirect = root.find("./Sounds/redirect[@id='f48x_any']")
    assert redirect is not None
    lua = _lua_runtime()
    lua.execute(f"ConvertXML = dofile({str(FIXTURE_DIR / 'FileIOXML.lua')!r})")
    lua.execute(f"PARSED_REDIRECT = ConvertXML({_xml_to_lua_input(redirect)})")
    assert lua.eval("PARSED_REDIRECT._meta") == "redirect"
    assert lua.eval("PARSED_REDIRECT.prefixes_strict") is True
    assert lua.eval("type(PARSED_REDIRECT.prefixes_strict)") == "boolean"
    assert lua.eval("PARSED_REDIRECT.prefix") == "rb21"
    assert lua.eval("#PARSED_REDIRECT.prefixes") == 2
    assert lua.eval("PARSED_REDIRECT.prefixes[1]") == "rb21"
    assert lua.eval("PARSED_REDIRECT.prefixes[2]") == "assault"


def test_hila_f48x_redirect_fires_only_for_rb21_assault_in_luajit():
    """The shared event changes only for Hila's assault state; control/others stay vanilla here.

    The fixture has no numeric .stream player, so a vanilla post is the expected control/other-
    heister result. The archive-level test separately proves those numeric .stream files remain.
    """
    cfg = CONFIGS["hila"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    lua, _ = _boot_beardlib_sound_vm(
        "modern", with_fix=True, cfg=cfg, folder=cfg.install + "/",
        mod=cfg.install, mod_root="mods",
    )
    lua.execute("s = Setup:new(); s:init_finalize()")
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == 34  # 30 Vorbis + 4 scoped hold takes
    lua.execute(
        """
        for _, redirect in ipairs(BeardLib.Managers.Sound.redirects) do
            if redirect.id == "f48x_any" then SCOPED_REDIRECT = redirect end
        end
        """
    )
    # FileIO's value_node conversion returns scalars into the positional prefix list; XML's
    # "true" attribute is a Lua boolean, and prefix="rb21" stays a non-nil string.
    assert lua.eval("type(SCOPED_REDIRECT.prefixes_strict)") == "boolean"
    assert lua.eval("SCOPED_REDIRECT.prefixes_strict") is True
    assert lua.eval("SCOPED_REDIRECT.prefix") == "rb21"
    assert lua.eval("#SCOPED_REDIRECT.prefixes") == 2
    assert lua.eval("SCOPED_REDIRECT.prefixes[1]") == "rb21"
    assert lua.eval("SCOPED_REDIRECT.prefixes[2]") == "assault"
    lua.execute(
        """
        hila_assault = SoundSource:new()
        hila_assault:set_switch("robber", "rb21")
        hila_assault:set_switch("wave_flag", "assault")
        hila_assault:set_switch("int_ext", "third")
        hila_control = SoundSource:new()
        hila_control:set_switch("robber", "rb21")
        hila_control:set_switch("wave_flag", "control")
        hila_control:set_switch("int_ext", "third")
        hoxton_assault = SoundSource:new()
        hoxton_assault:set_switch("robber", "rb5")
        hoxton_assault:set_switch("wave_flag", "assault")
        hoxton_assault:set_switch("int_ext", "third")
        hila_no_switches = SoundSource:new()
        """
    )
    lua.execute(
        """
        PLAYED_BUFFERS = {}; VANILLA_POSTED = {}
        hila_assault:post_event("f48x_any")
        tick_audio(1.0, 0.016)
        """
    )
    assert lua.eval("#PLAYED_BUFFERS") == 1
    assert lua.eval("#VANILLA_POSTED") == 0
    assert Path(str(lua.eval("PLAYED_BUFFERS[1].path"))).name in {
        "f48x_any_1.ogg", "f48x_any_2.ogg", "f48x_any_3.ogg", "f48x_any_4.ogg",
    }
    for source, event in (("hila_control", "f48x_any"),
                          ("hila_no_switches", "f48x_any"),
                          ("hoxton_assault", "f48x_any"),
                          ("hila_assault", "f03a_sin"),
                          ("hila_assault", "f03a_plu")):
        lua.execute(
            f"""
            PLAYED_BUFFERS = {{}}; VANILLA_POSTED = {{}}
            {source}:post_event({event!r})
            tick_audio(2.0, 0.016)
            """
        )
        assert lua.eval("#PLAYED_BUFFERS") == 0, (source, event)
        assert lua.eval("#VANILLA_POSTED") == 1, (source, event)
        assert lua.eval("VANILLA_POSTED[1].event") == event


def test_arivus_redirects_play_in_luajit():
    """Every rb5 redirect plays its own takes; replies and other heisters keep their ids."""
    cfg = CONFIGS["arivus"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    lua, _ = _boot_beardlib_sound_vm(
        "modern", with_fix=True, cfg=cfg, folder=cfg.install + "/",
        mod=cfg.install, mod_root="mods",
    )
    lua.execute("s = Setup:new(); s:init_finalize(); s:unload_packages(); s:init_finalize()")
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == 142
    lua.execute(
        """
        function speaker(robber, int_ext)
            local source = SoundSource:new()
            source:set_switch("robber", robber)
            source:set_switch("wave_flag", "assault")
            source:set_switch("int_ext", int_ext)
            return source
        end
        hoxton_fp = speaker("rb5", "first")
        hoxton_ai = speaker("rb5", "third")
        rust = speaker("rb16", "first")
        hila = speaker("rb21", "first")
        """
    )

    def post(source: str, event: str) -> tuple[list[str], list[str]]:
        lua.execute(
            f"""
            PLAYED_BUFFERS = {{}}; VANILLA_POSTED = {{}}
            {source}:post_event({event!r})
            tick_audio(2.0, 0.016)
            """
        )
        return ([Path(str(b.path)).name for b in lua.globals()["PLAYED_BUFFERS"].values()],
                [str(v.event) for v in lua.globals()["VANILLA_POSTED"].values()])

    expected = {
        "f21w_sin": {f"f21w_sin_{n}.ogg" for n in range(1, 5)},
        "f21ab_sin": {"f21ab_sin.ogg"},
        "g92": {f"g92_{n}.ogg" for n in range(1, 4)},
    }
    for event, names in expected.items():
        for source in ("hoxton_fp", "hoxton_ai"):
            played, vanilla = post(source, event)
            assert len(played) == 1 and played[0] in names, (source, event, played)
            assert vanilla == [], (source, event)
        for source in ("rust", "hila"):
            assert post(source, event) == ([], [event]), (source, event)
    assert post("hoxton_ai", "r01x_sin") == ([], ["r01x_sin"])

    with sevenzip_pack.Archive(cfg.out_zip) as z:
        root = ET.fromstring(z.read(f"{cfg.install}/main.xml"))
    sounds = root.find("Sounds")
    pool_of = {rnd.get("id"): {s.get("id") for s in rnd.findall("sound")}
               for rnd in sounds.findall("random")}
    target = {r.get("id"): r.get("to") for r in sounds.findall("redirect")}
    assert set(target) == set(expected) | {event for event, _b, _p in arivus.VORBIS_EVENTS}
    for event, _bank, prefixes in arivus.VORBIS_EVENTS:
        names = {f"{sid}.ogg" for sid in pool_of.get(target[event], {target[event]})}
        for source, int_ext in (("hoxton_fp", "first"), ("hoxton_ai", "third")):
            played, vanilla = post(source, event)
            if len(prefixes) == 1 or int_ext in prefixes:
                assert len(played) == 1 and played[0] in names, (source, event, played)
                assert vanilla == [], (source, event)
            else:
                assert (played, vanilla) == ([], [event]), (source, event)
        assert post("rust", event) == ([], [event]), event


def test_arivus_redirected_calls_are_vorbis_ids_and_g92_shares_the_reply_ids():
    """Why numeric files cannot serve these events, read out of the shipped bank."""
    from vo import trace_events, wwise

    paths = trace_events.bank_paths()
    if "regular_vox" not in paths:
        pytest.skip("the shipped soundbanks archive is absent")
    objs = trace_events.bank_objects(paths["regular_vox"])
    codec = {struct.unpack_from("<I", body, trace_events.SOURCE_OFFSET)[0]:
             struct.unpack_from("<I", body)[0]
             for kind, body in objs.values() if kind == trace_events.SOUND}
    traced = trace_events.trace(objs)
    mine = {int(r["stream_id"]) for r in ledger.rows_of(CONFIGS["arivus"])
            if r["kind"] == "id" and r["bank"] == "regular_vox"}

    def ids(event: str) -> set[int]:
        return {sid for sid in mine if wwise.fnv1(event) in traced.get(sid, ())}

    for event in ("f21w_sin", "f21ab_sin"):
        assert ids(event) and {codec[sid] for sid in ids(event)} == {0x40001}, event
    assert ids("g92") == {42850860, 52538624}
    assert ids("g92") <= ids("r01x_sin")


def test_arivus_redirects_every_voiced_event_with_a_vorbis_id():
    """`VORBIS_EVENTS` is exactly what the shipped banks and the ledger's takes say it is."""
    from vo import trace_events, wwise

    paths = trace_events.bank_paths()
    if "regular_vox" not in paths:
        pytest.skip("the shipped soundbanks archive is absent")
    rows = ledger.rows_of(CONFIGS["arivus"])
    found = set()
    for bank in ("regular_vox", arivus.MISSION_BANK):
        objs = trace_events.bank_objects(paths[bank])
        vorbis = {struct.unpack_from("<I", body, trace_events.SOURCE_OFFSET)[0]
                  for kind, body in objs.values() if kind == trace_events.SOUND
                  and struct.unpack_from("<I", body)[0] == 0x40001}
        traced = trace_events.trace(objs)
        mine = [r for r in rows if r["bank"] == bank]
        silent = set().union(*(traced.get(int(r["stream_id"]), set()) for r in mine
                               if r["kind"] == "id" and int(r["stream_id"]) in vorbis))
        key = "" if bank == "regular_vox" else bank
        found |= {(event, key) for event in ledger.pools(mine) if wwise.fnv1(event) in silent}
    declared = {(event, bank) for event, bank, _prefixes in arivus.VORBIS_EVENTS}
    assert found - {("f21w_sin", ""), ("f21ab_sin", "")} == declared


def test_without_fix_older_beardlib_or_post_reset_skips_xaudio_setup():
    """Bug 1: If `blt.xaudio` resets on state change (`Open()` never calls `setup()`), XAudio stays unsetup."""
    lua, _ = _boot_beardlib_sound_vm("modern", with_fix=False)
    # Simulate SuperBLT resetting OpenAL state across VM/heist transition before `Open()`
    lua.execute("setup_superblt('modern')")
    assert lua.eval("blt.xaudio.issetup()") is False
    lua.execute("s = Setup:new(); s:init_finalize()")
    assert lua.eval("blt.xaudio.issetup()") is False


def test_without_fix_legacy_boot_drops_all_buffers_and_mixed_sound_source():
    """Bug 2: If `_G.XAudio` is nil when `Core.lua` runs, `Closed == true` and `MixedSoundSource == nil`."""
    lua, _ = _boot_beardlib_sound_vm("legacy", with_fix=False)
    assert lua.eval("MixedSoundSource == nil") is True
    assert lua.eval("BeardLib.Managers.Sound.Closed") is True
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == 0


def test_without_fix_unload_packages_wipes_buffers_before_heist():
    """Bug 3: `Setup:unload_packages` -> `Sound:Close()` wipes `buffers` and blocks `Sound:Open()`."""
    lua, _ = _boot_beardlib_sound_vm("modern", with_fix=False)
    lua.execute(
        """
        menu_setup = Setup:new()
        menu_setup:init_finalize()
        menu_setup:unload_packages()   -- leaving main menu to load heist
        game_setup = Setup:new()
        game_setup:init_finalize()     -- entering heist

        rust_src = SoundSource:new()
        rust_src:set_switch("robber", "rb16")
        rust_src:set_switch("int_ext", "first")
        rust_src:post_event("g30x_any")
        """
    )
    assert lua.eval("BeardLib.Managers.Sound.Closed") is True
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == 0
    assert lua.eval("#PLAYED_BUFFERS") == 0
    assert lua.eval("#VANILLA_POSTED") == 1


@pytest.mark.parametrize("mode", ["modern", "legacy"])
def test_with_fix_geralt_vo_plays_across_heist_transitions_and_scopes_to_rust(mode: str):
    """End-to-end verification of `main.xml` + `beardlib_sound_fix.lua` in both SuperBLT modes."""
    lua, fix_lua = _boot_beardlib_sound_vm(mode, with_fix=True)
    # Re-running the hook (as `<Hooks>` on `lib/setups/setup` does) must be idempotent
    lua.execute(fix_lua)

    assert lua.eval("blt.xaudio.issetup()") is True
    assert lua.eval("MixedSoundSource ~= nil") is True
    assert lua.eval("BeardLib.Managers.Sound.Closed") is False
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == EXPECT["geralt"]["oggs"]
    initial_sound_ids = lua.eval("#BeardLib.Managers.Sound.sound_ids")

    # Simulate Main Menu -> Heist 1 -> Main Menu -> Heist 2 package unload/reopen cycles
    lua.execute(
        """
        s = Setup:new()
        s:init_finalize()
        s:unload_packages()
        s:init_finalize()
        s:unload_packages()
        s:init_finalize()
        """
    )
    assert lua.eval("BeardLib.Managers.Sound.Closed") is False
    assert lua.eval("#BeardLib.Managers.Sound.buffers") == EXPECT["geralt"]["oggs"]
    assert lua.eval("#BeardLib.Managers.Sound.sound_ids") == initial_sound_ids

    # Create SoundSources for Rust (1st & 3rd person), Hila (rb21), Old Hoxton (rb5), and a Cop (nil)
    lua.execute(
        """
        rust_fp = SoundSource:new()
        rust_fp:set_position({ x = 0, y = 0, z = 0 })
        rust_fp:set_switch("robber", "rb16")
        rust_fp:set_switch("int_ext", "first")

        rust_ai = SoundSource:new()
        rust_ai:set_position({ x = 150, y = -200, z = 40 })
        rust_ai:set_switch("robber", "rb16")
        rust_ai:set_switch("int_ext", "third")

        hila_src = SoundSource:new()
        hila_src:set_switch("robber", "rb21")
        hila_src:set_switch("int_ext", "third")

        hoxton_src = SoundSource:new()
        hoxton_src:set_switch("robber", "rb5")
        hoxton_src:set_switch("int_ext", "third")

        cop_src = SoundSource:new()
        """
    )

    # 1. Rust calling Hila (`f21ab_sin`) and Old Hoxton (`f21d_sin`)
    lua.execute(
        """
        PLAYED_BUFFERS = {}
        VANILLA_POSTED = {}
        src1 = rust_fp:post_event("f21ab_sin")
        tick_audio(1.0, 0.016)
        src2 = rust_ai:post_event("f21d_sin")
        tick_audio(1.1, 0.016)
        """
    )
    assert lua.eval("#VANILLA_POSTED") == 0
    assert lua.eval("#PLAYED_BUFFERS") == 2
    assert Path(str(lua.eval("PLAYED_BUFFERS[1].path"))).name in {
        r["ogg_name"] for r in _geralt_takes().callouts
        if r["group_id"] == "geralt_call_teammate_hila"
    }
    assert lua.eval("PLAYED_BUFFERS[1].source:is_relative()") is True  # 1st-person Rust (already on frame 1!)
    assert Path(str(lua.eval("PLAYED_BUFFERS[2].path"))).name in {
        r["ogg_name"] for r in _geralt_takes().callouts
        if r["group_id"] == "geralt_call_teammate_hoxton"
    }
    assert lua.eval("PLAYED_BUFFERS[2].source:is_relative()") is False  # 3rd-person/AI 3D spatialized
    assert lua.eval("PLAYED_BUFFERS[2].source._pos.x") == 150

    # 2. Network-synced float event ID (`UnitNetworkHandler:say` passes `SoundDevice:string_to_id(...)`)
    lua.execute(
        """
        PLAYED_BUFFERS = {}
        net_id = SoundDevice:string_to_id("g30x_any")
        rust_ai:post_event(net_id)
        tick_audio(2.0, 0.016)
        """
    )
    assert lua.eval("#PLAYED_BUFFERS") == 1
    assert Path(str(lua.eval("PLAYED_BUFFERS[1].path"))).name in {
        r["ogg_name"] for r in _geralt_takes().by_pool["geralt_kill_dozer"]
    }

    # 3. Every multi-take pool (including all six named-special kill pools)
    # resolves every v2 recording. The fixture's table.random is deliberately a
    # deterministic cycle; this proves each member is loadable, not that the game
    # guarantees round-robin variety (production draws may repeat).
    pool_rows = {}
    # The XML's <random> pools are the event pools now: a group's takes split
    # across the events they answer, and each event cycles its own members.
    # (Only routable rows ship, so only they can be cycled here — event-less
    # rows carry no event to post and are not part of the cycle.)
    for row in _geralt_takes().rows:
        pool_rows.setdefault(row["event_ids"], []).append(row)
    now = 3.0
    for event, rows in pool_rows.items():
        if len(rows) < 2:
            continue
        lua.execute("PLAYED_BUFFERS = {}")
        for idx in range(len(rows)):
            lua.execute(
                f"rust_fp:post_event({event!r}); tick_audio({now + idx * 0.1}, 0.016)"
            )
        played = {
            Path(str(lua.eval(f"PLAYED_BUFFERS[{idx}].path"))).name
            for idx in range(1, len(rows) + 1)
        }
        assert played == {r["ogg_name"] for r in rows}, event
        now += len(rows) * 0.1 + 0.2

    # 4. Newly covered Rust callouts play (`whistling_attention` is voiced by `geralt_call_teammate_hey_you`);
    # safe unvoiced events (`g90`, `v58`) resolve to the shared `silence.ogg` stub (D168), while
    # excluded events (`dsp_stop_all`, `s32x_sin`, self-calls `f13w_sin`/`f21w_sin`) and unknown
    # events stay vanilla.
    lua.execute(
        """
        PLAYED_BUFFERS = {}
        VANILLA_POSTED = {}
        rust_fp:post_event("g90")
        rust_fp:post_event("v58")
        rust_fp:post_event("dsp_radio_checking_1")
        rust_fp:post_event("dsp_stop_all")
        rust_fp:post_event("s32x_sin")
        rust_fp:post_event("f21w_sin")
        rust_fp:post_event("unmapped_probe_event")
        tick_audio(20.0, 0.016)
        """
    )
    assert lua.eval("#PLAYED_BUFFERS") == 3
    assert Path(str(lua.eval("PLAYED_BUFFERS[1].path"))).name == "silence.ogg"
    assert Path(str(lua.eval("PLAYED_BUFFERS[2].path"))).name == "silence.ogg"
    assert Path(str(lua.eval("PLAYED_BUFFERS[3].path"))).name in {
        r["ogg_name"] for r in _geralt_takes().by_pool["geralt_pager_clear"]
    }
    assert lua.eval("#VANILLA_POSTED") == 4

    # 5. Other heisters (Hila rb21, Old Hoxton rb5) and Cops (nil) are never intercepted
    lua.execute(
        """
        PLAYED_BUFFERS = {}
        VANILLA_POSTED = {}
        hila_src:post_event("g30x_any")
        hila_src:post_event("f21d_sin")
        hila_src:post_event("f40_any") -- the Rust-only escort alias must not intercept Hila
        hila_src:post_event("p24") -- Hila's Miranda retreat fallback stays on rb21
        hoxton_src:post_event("f03a_sin")
        hoxton_src:post_event("f21ab_sin")
        cop_src:post_event("g30x_any")
        tick_audio(7.0, 0.016)
        """
    )
    assert lua.eval("#PLAYED_BUFFERS") == 0
    assert lua.eval("#VANILLA_POSTED") == 7

    # 6. Interrupting speech (`PlayerSound:say` calling `_last_speech:stop()`) closes the source cleanly
    lua.execute(
        """
        PLAYED_BUFFERS = {}
        interrupted = rust_fp:post_event("g24")
        interrupted:stop()
        tick_audio(8.0, 0.016)
        """
    )
    assert lua.eval("interrupted:is_closed()") is True
    assert lua.eval("#PLAYED_BUFFERS") == 0


def test_every_redirected_event_in_main_xml_resolves_to_a_geralt_ogg_in_luajit():
    """Exhaustively fire every redirected v2 event on Rust (`rb16`) inside BeardLib LuaJIT."""
    lua, _ = _boot_beardlib_sound_vm("modern", with_fix=True)
    lua.execute(
        """
        s = Setup:new()
        s:init_finalize()
        s:unload_packages()
        s:init_finalize()
        rust_fp = SoundSource:new()
        rust_fp:set_switch("robber", "rb16")
        rust_fp:set_switch("int_ext", "first")
        """
    )
    rows = _geralt_takes().rows
    all_events = sorted({r["event_ids"] for r in rows})
    assert len(all_events) == EXPECT["geralt"]["events"]
    for idx, ev in enumerate(all_events, 1):
        lua.execute(
            f"""
            PLAYED_BUFFERS = {{}}
            VANILLA_POSTED = {{}}
            rust_fp:post_event({ev!r})
            tick_audio({10.0 + idx * 0.1}, 0.016)
            """
        )
        assert lua.eval("#VANILLA_POSTED") == 0, f"{ev} fell back to vanilla instead of playing Geralt"
        assert lua.eval("#PLAYED_BUFFERS") == 1, f"{ev} did not play a Geralt OGG buffer"
        assert str(lua.eval("PLAYED_BUFFERS[1].path")).endswith(".ogg")
    # Also verify every safe unvoiced event resolves to `silence.ogg` (D168)
    for idx, ev in enumerate(geralt.SILENCE_EVENTS, 1):
        lua.execute(
            f"""
            PLAYED_BUFFERS = {{}}
            VANILLA_POSTED = {{}}
            rust_fp:post_event({ev!r})
            tick_audio({40.0 + idx * 0.1}, 0.016)
            """
        )
        assert lua.eval("#VANILLA_POSTED") == 0, f"{ev} leaked vanilla instead of silence.ogg"
        assert Path(str(lua.eval("PLAYED_BUFFERS[1].path"))).name == "silence.ogg", ev


@pytest.mark.parametrize("mode", ["modern", "legacy"])
def test_repeated_open_does_not_stack_the_engine_create_source_hook(mode: str):
    """BeardLib 5.2.0's `SoundManager:Open()` wraps `SoundDevice.create_source` with no
    idempotency guard (SoundManager.lua:342-358). This fix re-opens the manager on every
    `Setup:init_finalize()`, so without a guard three Close()->Open() cycles leave three
    nested closures and `create_source_hooks` fires three times per source.

    Both SuperBLT boots: on `legacy` the engine globals are absent at first, so the
    guard flag must stay unset until an `Open()` that can actually do the wrapping —
    otherwise the hooks would never be installed at all."""
    lua, _ = _boot_beardlib_sound_vm(mode, with_fix=True)
    lua.execute(
        """
        HOOK_CALLS = 0
        BeardLib.Managers.Sound:CreateSourceHook("count_test", function(name, source)
            HOOK_CALLS = HOOK_CALLS + 1
        end)
        s = Setup:new()
        for _ = 1, 3 do
            s:init_finalize()
            s:unload_packages()
        end
        s:init_finalize()
        SoundDevice:create_source("probe")
        """
    )
    assert lua.eval("HOOK_CALLS") == 1, "the engine create_source hook stacked across Open() calls"
    # the manager is still open and its buffers still restored on every cycle
    assert lua.eval("BeardLib.Managers.Sound.Closed") is False
    assert lua.eval("#BeardLib.Managers.Sound.buffers") > 0
