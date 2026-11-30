#!/usr/bin/env python3
"""Build the separate Miranda Blender head over Hila; no Blender on the build path."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/pd2-las'))
sys.path.insert(0, str(ROOT / 'tools/pd2-port'))

import determinism  # noqa: E402
import build_xps_head_mods as heads  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402

INPUT = ROOT / 'references/miranda_blend'
NAME = 'Miranda_Blend_over_Hila'


def load_atoms():
    data = json.loads(gzip.decompress((INPUT / 'head.json.gz').read_bytes()))
    source = ROOT / 'references/characters/Miranda.blend'
    if hashlib.sha256(source.read_bytes()).hexdigest() != data['source_sha256']:
        raise ValueError('Miranda.blend changed: re-run miranda_from_blend.py')
    atoms = []
    for entry in data['atoms']:
        atom = {k: np.asarray(v, dtype=np.float64) for k, v in entry.items()}
        atom['tris'] = np.arange(len(atom['verts']), dtype=np.int32).reshape(-1, 3)
        atoms.append(atom)
    return atoms


def main():
    determinism.enter(__file__)
    opaque, cutout = load_atoms()
    packed = heads.joy._prepare_combined_head_arrays(
        opaque, cutout, bone_offset=1, jaw_lift=7.5,
        double_side_atom1=False, orthonormal_tangents=True)
    # The shared weight helper zeroes contributions below 1e-5; renormalise
    # the retained weights so every new vertex still sums exactly to one.
    packed['blendweights'] = [tuple(float(x / sum(row)) for x in row)
                              for row in packed['blendweights']]
    diffuse = np.array(Image.open(INPUT / 'head_df.png').convert('RGBA'))
    rgb = np.array(Image.open(INPUT / 'head_nm.png').convert('RGB'))
    # Packed Blender image is tangent-space RGB, Y+, not a DDS-swizzled image.
    normal = np.empty((*rgb.shape[:2], 4), np.uint8)
    normal[..., 0] = 255
    normal[..., 1] = rgb[..., 1]
    normal[..., 2] = 0
    normal[..., 3] = rgb[..., 0]
    df_dds = atlas.encode(diffuse, tiles=atlas.HEAD_TILES,
                          cutout_tiles={'hair', 'lashes'}, cutout_alpha=20)
    nm_dds = atlas.encode(normal)
    portrait = heads.joy.render_head_portrait(
        opaque, cutout, diffuse[..., :3], diffuse, alpha_cut=True,
        z_center=176.0, scale=8.2)
    icon = heads.joy.make_character_icon_dds(portrait)
    readme = (ROOT / 'references/miranda_blend/INSTALL.txt').read_bytes()
    heads.write_hila_head_pack(packed, df_dds, nm_dds, icon,
                               'Miranda Blend over Hila', NAME + '.zip',
                               {'INSTALL.txt': readme})


if __name__ == '__main__':
    main()
