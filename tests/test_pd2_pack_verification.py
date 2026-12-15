"""Pack checks fail closed without conflating the different build pipelines."""
from __future__ import annotations

import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
if str(Path(__file__).resolve().parents[2] / "tools") not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import packio  # noqa: E402
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path[:0] = [str(TOOLS / "pd2-las"), str(TOOLS / "pd2-port")]

import check_all  # noqa: E402
import check_mesh_geometry as mesh  # noqa: E402
from pack_checksum import sidecar_path, write_checksum  # noqa: E402

#: Live tracked Diesel `.model` pack with multi-drawable `.object` XML (g_body, g_head, g_hands, s_body).
MODEL_PACK = ROOT / "dist" / "Miranda" / "Miranda_over_Hila_v2.7z"
#: Live tracked soundbank/VO pack without `.model` entries.
VO_PACK = ROOT / "dist" / "Geralt" / "Geralt_VO_over_Rust.7z"


def cli(script, *args):
    return subprocess.run([sys.executable, str(TOOLS / "pd2-port" / script), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True)


def test_selected_pack_only_gets_its_own_checksum_and_geometry(tmp_path):
    pack = tmp_path / "selected pack.7z"
    shutil.copyfile(MODEL_PACK, pack)
    write_checksum(pack)
    result = cli("check_all.py", "--pack", pack)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "all 2 stages passed" in result.stdout
    assert "not a full outfit audit" in result.stdout
    assert "131480 triangles" in result.stdout
    assert "normal-map convention" not in result.stdout and "mutations" not in result.stdout


def test_selected_non_model_pack_skips_geometry_cleanly(tmp_path):
    pack = tmp_path / "selected vo.7z"
    shutil.copyfile(VO_PACK, pack)
    write_checksum(pack)
    result = cli("check_all.py", "--pack", pack)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "all 2 stages passed" in result.stdout
    assert "no .model entries in archive" in result.stdout


@pytest.mark.parametrize("content", [None, b"", b"0" * 64 + b"  not-the-pack.zip\n"])
def test_selected_pack_with_invalid_sidecar_fails_as_a_check(tmp_path, capsys, content):
    pack = tmp_path / "pack.zip"
    shutil.copyfile(MODEL_PACK, pack)
    if content is not None:
        sidecar_path(pack).write_bytes(content)
    assert check_all.main(["--pack", str(pack)]) == 1
    output = capsys.readouterr()
    assert "[FAIL] pack matches its checksum" in output.out
    assert "Traceback" not in output.err


@pytest.mark.parametrize("changed", ["stale-names", "one-stale-name", "all-disabled"])
def test_mesh_geometry_rejects_missing_enabled_drawables(tmp_path, capsys, changed):
    pack = tmp_path / "bad-drawables.zip"
    with packio.open(MODEL_PACK) as good, zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as bad:
        for name in good.namelist():
            data = good.read(name)
            if name.endswith("/npc_criminal_ecp_female.object"):
                tree = ET.fromstring(data)
                listed = [e for e in tree.findall(".//graphics//object") if e.get("enabled") == "true"]
                assert len(listed) > 1  # keep one drawable unchanged for the partial case
                for element in listed[:1] if changed == "one-stale-name" else listed:
                    if changed == "all-disabled":
                        element.set("enabled", "false")
                    else:
                        element.set("name", f"stale_{element.get('name')}")
                data = ET.tostring(tree)
            bad.writestr(name, data)
    assert mesh.main([str(pack)]) == 1
    output = capsys.readouterr().out
    if changed != "one-stale-name":
        assert "no analyzable triangles in third person (npc_criminal_ecp_female)" in output
    else:
        assert "stale_" in output and "enabled drawables missing geometry" in output


def test_mesh_geometry_names_uncovered_drawables(tmp_path, capsys, monkeypatch):
    pack = tmp_path / "no-tangents.zip"
    with packio.open(MODEL_PACK) as good, zipfile.ZipFile(pack, "w") as bad:
        for entry in good.namelist():
            if entry.endswith(("/npc_criminal_ecp_female.model", "/npc_criminal_ecp_female.object")):
                bad.writestr(entry, good.read(entry))
    decode = mesh.Geometry

    def absent_tangent(*args):
        g = decode(*args)
        g.tangent = []
        return g

    monkeypatch.setattr(mesh, "Geometry", absent_tangent)
    assert mesh.main([str(pack)]) == 1
    out = capsys.readouterr().out
    assert "missing tangents" in out and "no analyzable triangles" in out


def test_tangent_diagnostic_accounts_for_mirrored_uvs():
    positions = [(0., 0., 0.), (1., 0., 0.), (0., 1., 0.)]
    g = SimpleNamespace(pos=positions, nrm=[(0., 0., 1.)] * 3, uv=[(0., 0.), (-1., 0.), (0., 1.)],
                        tangent=[(-1., 0., 0.)] * 3, bitangent=[(0., 1., 0.)] * 3)
    assert mesh.analyse("mirrored uv", g, [(0, 1, 2)])["tangent_agree"] == 1.0
