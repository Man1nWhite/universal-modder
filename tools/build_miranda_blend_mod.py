#!/usr/bin/env python3
"""Build the owner's Miranda.blend head over Hila; see miranda_from_blend.py.

Pure Python rebuild: .venv/bin/python tools/build_miranda_blend_mod.py
No body/outfit or voice changes. Do not install alongside another Hila head.
"""
from pathlib import Path
import gzip
import hashlib
import json
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/pd2-las'))
import build_joy_head_mods as joy
from build_xps_head_mods import patch_hila_head_and_hair
import determinism
from dist_paths import dist_path

INPUT = ROOT / 'references/miranda_blend'
PREFIX = 'Miranda Blend over Hila'


def load_head():
    data = json.loads(gzip.decompress((INPUT / 'head.json.gz').read_bytes()))
    source = ROOT / 'references/characters/Miranda.blend'
    if hashlib.sha256(source.read_bytes()).hexdigest() != data['source_sha256']:
        raise ValueError('Miranda.blend changed: re-run miranda_from_blend.py')
    atoms = [{k: np.asarray(v) for k, v in a.items()} for a in data['atoms']]
    packed = joy._prepare_combined_head_arrays(*atoms, bone_offset=1, orthonormal_tangents=True)
    # Welding keeps first occurrences in source order. Mirror its key and order
    # to retain the owner's skinning rather than regenerate height-based weights.
    indices, weights = [], []
    for atom in atoms:
        key = np.hstack([np.round(atom['verts'].astype(np.float32) * 1e4),
                         np.round(atom['normals'].astype(np.float32) * 1e4),
                         np.round(atom['uvs'].astype(np.float32) * 1e5)]).astype(np.int64)
        _, first = np.unique(key, axis=0, return_index=True)
        for row in atom['weights'][np.sort(first)]:
            order = np.argsort(-row, kind='stable')[:3]
            w = row[order]
            if row.sum() - w.sum() > 1e-5:
                raise ValueError('Source requires more than three skin weights')
            w = w / w.sum()
            indices.append(tuple(int(i) for i in order) + (0,))
            weights.append(tuple(float(x) for x in w))
    assert len(weights) == len(packed['verts'])
    packed['blendindices'], packed['blendweights'] = indices, weights
    return packed, atoms


def main():
    packed, atoms = load_head()
    hila = joy.ensure_hila_extracted(joy.EXTRACT_DIR / 'ecp_female')
    stem = joy.HILA_UNIT_STEM
    hair = ['g_hair_mask_off', 'g_hair_mask_on']
    model = joy.patch_female_heister_model(
        (hila / f'{stem}.model').read_bytes(), head_drawables=['g_head'],
        collapse_drawables=hair, head_mat_name='mtr_head', hair_mat_name='mtr_hair', packed_head=packed)
    base = f'{PREFIX}/{joy.HILA_UNIT_DIR}'
    files = {}
    for suffix in ('', '_menu'):
        files[f'{base}/{stem}{suffix}.model'] = model
        files[f'{base}/{stem}{suffix}.object'] = joy.disable_objects_in_xml(
            (hila / f'{stem}{suffix}.object').read_bytes(), hair)
    for suffix in ('', '_cc'):
        name = f'mtr_criminal_ecp_female{suffix}.material_config'
        files[f'{base}/{name}'] = patch_hila_head_and_hair((hila / name).read_bytes())
    for suffix in ('df', 'nm'):
        pixels = np.asarray(Image.open(INPUT / f'head_{suffix}.png').convert('RGBA'))
        files[f'{base}/{stem}_head_{suffix}.texture'] = joy.encode_rgba_dds(pixels)
    pixels = np.asarray(Image.open(INPUT / 'head_df.png').convert('RGBA'))
    portrait = joy.render_head_portrait(*atoms, pixels[:, :, :3], pixels, alpha_cut=True,
                                        z_center=177.0, scale=6.0)
    files[f'{PREFIX}/{joy.HILA_ICON_PATH}'] = joy.make_character_icon_dds(portrait)
    files[f'{PREFIX}/README.txt'] = (
        'Miranda Blend over Hila — head only\n'
        'Extract this folder into PAYDAY 2/assets/mod_overrides/.\n'
        'Disable other Hila head/model replacements, including Miranda Custom over Hila.\n'
        'Vanilla body, outfits, FPS arms and voice are unchanged. No LAS required.\n'
        'Offline validated; in-game mask, animation and outfit checks still required.\n'
        'Uninstall: remove the Miranda Blend over Hila folder.\n').encode()
    joy.write_deterministic_zip(files, [dist_path(ROOT, 'Miranda_Blend_over_Hila.zip')])


if __name__ == '__main__':
    determinism.enter(__file__)
    main()
