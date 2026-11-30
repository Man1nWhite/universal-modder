"""The owner's Blender head stays separate from the XPS head pack."""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import zipfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/pd2-las'))
sys.path.insert(0, str(ROOT / 'tools/pd2-port'))
import build_miranda_blend_mod as builder  # noqa: E402
import diesel_model as dm  # noqa: E402

PACK = ROOT / 'dist/Miranda/Miranda_Blend_over_Hila.zip'


def drawable(raw, name):
    mf = dm.ModelFile.read(raw)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if md.get('name_hash') == dm.hash64(name):
            pg = dm.decode_passthroughgp(mf.by_id(md['passthroughgp']).payload)
            return md, dm.decode_geometry(mf.by_id(pg['geometry']).payload), mf, pg
    raise AssertionError(name)


def test_source_digest_and_evaluated_world_space():
    atoms = builder.load_atoms()  # also checks the source SHA256
    assert sum(len(a['verts']) // 3 for a in atoms) == 39672
    p = np.vstack([a['verts'] for a in atoms])
    np.testing.assert_allclose(p.min(axis=0), [-17.299652, -11.576843, 148.068237], atol=0.001)
    np.testing.assert_allclose(p.max(axis=0), [16.699409, 20.26577, 189.285278], atol=0.001)
    for atom in atoms:
        assert np.isfinite(atom['verts']).all()
        np.testing.assert_allclose(np.linalg.norm(atom['normals'], axis=1), 1, atol=1e-6)


def test_pack_contract_and_geometry():
    with zipfile.ZipFile(PACK) as z:
        names = z.namelist()
        assert len(names) == 10
        assert all(n.startswith('Miranda Blend over Hila/') for n in names)
        assert not any('sound' in n or n.endswith('.lua') for n in names)
        models = [n for n in names if n.endswith('.model')]
        assert len(models) == 2
        assert z.read(models[0]) == z.read(models[1])
        raw = z.read(models[0])
    md, geo, mf, pg = drawable(raw, 'g_head')
    assert [a['material_id'] for a in md['atoms']] == [0, 1]
    assert sum(a['tri_count'] for a in md['atoms']) == 39672
    idx = np.array(dm.decode_topology(mf.by_id(pg['topology']).payload)['indices'])
    for atom in md['atoms']:
        sub = idx[atom['base_index']:atom['base_index'] + 3 * atom['tri_count']]
        assert sub.min() >= atom['base_vertex']
        assert sub.max() < atom['base_vertex'] + atom['slice_len']
    w = np.array(geo['blendweights'])
    np.testing.assert_allclose(w.sum(axis=1), 1, atol=1e-6)
    assert (w >= 0).all()
    source = builder.heads.joy.ensure_hila_extracted(builder.heads.joy.EXTRACT_DIR / 'ecp_female')
    vanilla = (source / (builder.heads.joy.HILA_UNIT_STEM + '.model')).read_bytes()
    _, old_body, _, _ = drawable(vanilla, 'g_body')
    _, new_body, _, _ = drawable(raw, 'g_body')
    assert old_body == new_body


def test_packed_art_and_checksum():
    with Image.open(builder.INPUT / 'head_df.png') as im:
        a = np.array(im)
        assert im.size == (2048, 2048)
        assert a[..., 3].max() == 20  # matte gloss, not full-white plastic
    digest = hashlib.sha256(PACK.read_bytes()).hexdigest()
    assert PACK.with_suffix('.zip.sha256').read_text().split()[0] == digest
