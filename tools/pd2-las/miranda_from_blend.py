#!/usr/bin/env python3
"""Extract Miranda.blend once; normal builds need no Blender.

Run with a scratch bpy environment:
  python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_from_blend.py [--check]
Reads the evaluated g_head in world space (metres -> Diesel centimetres),
loop normals and UVs, triangles and the two packed PNGs. Ignores the Icosphere.
No refitting, UV flip, hair shortening or additional backfaces is applied.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'references/characters/Miranda.blend'
OUT = ROOT / 'references/miranda_blend'


def extract():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    obj = bpy.data.objects['g_head'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.to_mesh()
    try:
        mesh.calc_loop_triangles()
        normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
        atoms = []
        for material in ('mtr_head', 'mtr_hair'):
            positions, normals, uvs = [], [], []
            for tri in mesh.loop_triangles:
                if mesh.materials[tri.material_index].name != material:
                    continue
                for loop_id in tri.loops:
                    loop = mesh.loops[loop_id]
                    p = obj.matrix_world @ mesh.vertices[loop.vertex_index].co
                    n = (normal_matrix @ mesh.corner_normals[loop_id].vector).normalized()
                    positions.append([round(float(v) * 100, 6) for v in p])
                    normals.append([round(float(v), 7) for v in n])
                    uvs.append([round(float(v), 8) for v in mesh.uv_layers.active.data[loop_id].uv])
            if not positions:
                raise ValueError(f'No triangles for {material}')
            atoms.append(dict(verts=positions, normals=normals, uvs=uvs))
        data = dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(), atoms=atoms)
        outputs = {'head.json.gz': gzip.compress(json.dumps(data, separators=(',', ':')).encode(), mtime=0)}
        for suffix in ('df', 'nm'):
            image = bpy.data.images[f'npc_criminal_ecp_female_head_{suffix}']
            if not image.packed_file or tuple(image.size) != (2048, 2048):
                raise ValueError(f'Expected packed 2048 square image: {image.name}')
            outputs[f'head_{suffix}.png'] = bytes(image.packed_file.data)
        return outputs
    finally:
        obj.to_mesh_clear()


def main():
    check = '--check' in sys.argv
    for name, raw in extract().items():
        path = OUT / name
        if check:
            if not path.exists() or path.read_bytes() != raw:
                raise SystemExit(f'Stale derived input: {path}')
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        print(('Checked ' if check else 'Wrote ') + str(path.relative_to(ROOT)))


if __name__ == '__main__':
    main()
