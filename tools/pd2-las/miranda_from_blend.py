#!/usr/bin/env python3
"""Extract Miranda.blend once with bpy; normal pack builds do not need Blender.

Run: build/bpy-env/bin/python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_from_blend.py
Requires bpy==5.0.1. Reads the evaluated g_head only (not the Icosphere).
Positions are world-space metres converted to Diesel centimetres; UVs are
already Diesel UVs. Packed atlases are already PD2-swizzled, so copy unchanged.
"""
from pathlib import Path
import gzip
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'references/characters/Miranda.blend'
OUT = ROOT / 'references/miranda_blend'


def main():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    obj = bpy.data.objects['g_head']
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    normal_matrix = evaluated.matrix_world.to_3x3().inverted().transposed()
    atoms = [dict(verts=[], normals=[], uvs=[], tris=[], weights=[]) for _ in range(2)]
    groups = {g.index: int(g.name.rsplit('_', 1)[1]) for g in obj.vertex_groups}
    palette = {10118: 0, 10121: 1, 10122: 2, 10123: 3}
    for tri in mesh.loop_triangles:
        atom = atoms[tri.material_index]
        start = len(atom['verts'])
        atom['tris'].append([start, start + 1, start + 2])
        for li in tri.loops:
            v = mesh.vertices[mesh.loops[li].vertex_index]
            atom['verts'].append([round(float(x) * 100, 6) for x in evaluated.matrix_world @ v.co])
            atom['normals'].append([round(float(x), 7) for x in (normal_matrix @ mesh.corner_normals[li].vector).normalized()])
            atom['uvs'].append([round(float(x), 7) for x in mesh.uv_layers.active.data[li].uv])
            weights = [0.0] * 4
            for g in v.groups:
                weights[palette[groups[g.group]]] = round(g.weight, 8)
            if sum(weights) <= 0:
                raise ValueError('Unweighted source vertex')
            atom['weights'].append(weights)
    OUT.mkdir(parents=True, exist_ok=True)
    data = dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(), atoms=atoms)
    (OUT / 'head.json.gz').write_bytes(gzip.compress(json.dumps(data, separators=(',', ':')).encode(), mtime=0))
    for suffix in ('df', 'nm'):
        image = bpy.data.images[f'npc_criminal_ecp_female_head_{suffix}']
        (OUT / f'head_{suffix}.png').write_bytes(bytes(image.packed_file.data))
    evaluated.to_mesh_clear()
    print('Extracted', [len(a['tris']) for a in atoms], 'triangles')


if __name__ == '__main__':
    main()
