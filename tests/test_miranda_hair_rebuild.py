"""The over-Hila pack uses a dedicated, source-authored Miranda hairstyle mesh."""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import build_joy_head_mods as heads  # noqa: E402
import diesel_model as dm  # noqa: E402


PACK = ROOT / "dist/Miranda/Miranda_L4D2_over_Hila.zip"
UNIT = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female/"
MODEL = UNIT + "npc_criminal_ecp_female.model"


def test_miranda_hair_is_a_separate_source_mesh_and_material():
    with zipfile.ZipFile(PACK) as archive:
        prefix = archive.namelist()[0].split("/")[0]
        mf = dm.ModelFile.read(archive.read(f"{prefix}/{MODEL}"))
        md = next(
            dm.decode_model_data(section.payload)
            for section in mf.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(section.payload).get("name_hash") == dm.hash64("g_head")
        )
        group = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)
        geometry_ref = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        geometry = dm.decode_geometry(mf.by_id(geometry_ref["geometry"]).payload)
        config = archive.read(f"{prefix}/{UNIT}mtr_criminal_ecp_female.material_config").decode()
        hair_df = archive.read(f"{prefix}/{UNIT}npc_criminal_ecp_female_hair_df.texture")
        hair_op = archive.read(f"{prefix}/{UNIT}npc_criminal_ecp_female_hair_op.texture")

    assert len(md["atoms"]) == 3, "head, eyelashes, and rebuilt hair must be independent atoms"
    assert [atom["material_id"] for atom in md["atoms"]] == [0, 1, 2]
    assert [
        dm.decode_material(mf.by_id(material_id).payload)["name_hash"]
        for material_id in group["material_ids"]
    ] == [dm.hash64("mtr_head"), dm.hash64("mtr_lashes"), dm.hash64("mtr_hair")]
    assert md["atoms"][2]["tri_count"] == 3562, "the fitted head must use the ME2 Hair source mesh"
    hair_atom = md["atoms"][2]
    hair_positions = np.asarray(geometry["verts"])[
        hair_atom["base_vertex"]:hair_atom["base_vertex"] + hair_atom["slice_len"]
    ]
    assert len(geometry["verts"]) >= hair_atom["base_vertex"] + hair_atom["slice_len"]
    assert np.max(np.abs(hair_positions[:, 0])) <= 9.5, "the uniform refit must keep the temple silhouette compact"
    assert "npc_criminal_ecp_female_hair_df" in config
    assert "npc_criminal_ecp_female_hair_op" in config
    for payload in (hair_df, hair_op):
        assert payload[:4] == b"DDS "
        with Image.open(io.BytesIO(payload)) as texture:
            assert texture.size == (1024, 1024)


def test_new_hair_fit_eases_the_temple_curtain_back_without_changing_the_crown():
    hair = np.array([
        [4.0, 10.0, 172.0],  # temple: retreat behind the glasses arm
        [9.2, 10.0, 172.0],  # outside the fit band: preserve it
        [4.0, 10.0, 185.0],  # crown: preserve it
        [4.0, 10.0, 150.0],  # neck: preserve it
        [4.0, 10.0, 174.0],  # ramp: normal responds to the smooth depth gradient
    ])
    normals = np.tile([0.0, 1.0, 0.0], (len(hair), 1))
    fitted, fitted_normals = heads.settle_hair_temple_band(hair, normals)
    np.testing.assert_allclose(fitted[0], [4.0, 6.0, 172.0], atol=1e-5)
    np.testing.assert_array_equal(fitted[1:4], hair[1:4].astype(np.float32))
    np.testing.assert_allclose(np.linalg.norm(fitted_normals, axis=1), 1.0, atol=1e-6)
    assert not np.array_equal(fitted_normals[4], normals[4]), "normals must follow the depth warp"
