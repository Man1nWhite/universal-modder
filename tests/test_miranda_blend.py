"""Offline invariants for the supplied Blender head, independent of bpy."""
import hashlib
import io
import sys
import struct
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/pd2-las'))
import build_miranda_blend_mod as builder
import diesel_model as dm

PACK = ROOT / 'dist/Miranda/Miranda_Blend_over_Hila.zip'


def test_source_and_skinning():
    packed, atoms = builder.load_head()
    assert [len(a['tris']) for a in atoms] == [19496, 20176]
    assert len(packed['atoms']) == 2
    p = np.asarray(packed['verts'])
    assert 148 < p[:, 2].min() < 149
    assert 189 < p[:, 2].max() < 190
    assert np.isfinite(p).all()
    w = np.asarray(packed['blendweights'])
    assert np.allclose(w.sum(axis=1), 1, atol=1e-6)
    assert w.min() >= 0
    assert np.max(packed['blendindices']) <= 3
    for a in packed['atoms']:
        idx = packed['indices'][a['base_index']:a['base_index'] + 3*a['tri_count']]
        assert min(idx) >= a['base_vertex']
        assert max(idx) < a['base_vertex'] + a['slice_len']


def test_pack_and_untouched_body():
    import build_joy_head_mods as joy
    source = joy.ensure_hila_extracted(joy.EXTRACT_DIR / 'ecp_female')
    stem = joy.HILA_UNIT_STEM
    vanilla = dm.ModelFile.read((source / f'{stem}.model').read_bytes())
    with zipfile.ZipFile(PACK) as z:
        assert z.testzip() is None
        base = f'{builder.PREFIX}/{joy.HILA_UNIT_DIR}'
        raw = z.read(f'{base}/{stem}.model')
        assert raw == z.read(f'{base}/{stem}_menu.model')
        model = dm.ModelFile.read(raw)
        # Body geometry/topology and all skeleton transforms remain byte-identical.
        for section in vanilla.by_type(dm.MODEL_DATA):
            md = dm.decode_model_data(section.payload)
            if md.get('name_hash') == dm.hash64('g_body'):
                pg = dm.decode_passthroughgp(vanilla.by_id(md['passthroughgp']).payload)
                for sid in (pg['geometry'], pg['topology']):
                    assert model.by_id(sid).payload == vanilla.by_id(sid).payload
        for section in vanilla.by_type(dm.OBJECT3D):
            assert model.by_id(section.id).payload == section.payload
        for suffix in ('df', 'nm'):
            texture = z.read(f'{base}/{stem}_head_{suffix}.texture')
            assert struct.unpack_from('<I', texture, 28)[0] == 12
            with Image.open(io.BytesIO(texture)) as im:
                assert im.size == (2048, 2048)
        for suffix in ('', '_cc'):
            text = z.read(f'{base}/mtr_criminal_ecp_female{suffix}.material_config').decode()
            assert 'ALPHA_MASKED' in text
            assert f'{stem}_head_df' in text
        assert not any('/soundbanks/' in n or '/player_styles/' in n for n in z.namelist())
    expected = PACK.with_suffix('.zip.sha256').read_text().split()[0]
    assert hashlib.sha256(PACK.read_bytes()).hexdigest() == expected
