# Geralt over Rust v2 — separate hairstyle packs

Geralt v2 is two **mutually exclusive** variants built from the tracked No Beard NIF source:

| Pack | Hairstyle | Distribution ZIP |
| --- | --- | --- |
| `Geralt_over_Rust_v2.a` | Long Pony Tail only | [`dist/Geralt/Geralt_over_Rust_v2.a.zip`](../../dist/Geralt/Geralt_over_Rust_v2.a.zip) · 6,003,555 B · SHA-256 `f3d12cbc72e681170dc2037d1570c4bb1385a7d631737517de05211f85e592ac` |
| `Geralt_over_Rust_v2.b` | Short Pony Tail only | [`dist/Geralt/Geralt_over_Rust_v2.b.zip`](../../dist/Geralt/Geralt_over_Rust_v2.b.zip) · 5,644,493 B · SHA-256 `e85057f3640162a75492ada0e70dc7747d7142aa3ce07721ca0b6dbd86b6beca` |

Install **one** variant at a time. Neither pack changes `dist/Geralt/Geralt_over_Rust.zip` (v1).
The input ZIP, manifest, builders and registry live in this repository; source provenance and
archive hashes are recorded in
[`references/geralt-v2/No_Beard_Version/SOURCE.txt`](../../references/geralt-v2/No_Beard_Version/SOURCE.txt).

## Build and status

```sh
make -sC tools/pd2-las geralt_v2
python tools/tasks.py geralt_v2
python tools/pd2-las/status.py geralt_v2
python tools/pd2-las/fresh.py check --builders geralt_v2
```

The build refreshes `build/geralt_import/` from the tracked NIF and sidecars, pins the v1 ZIP
SHA-256 (`37946e66a29e8c80bec221df2c10f2c4759e65c1da6517fafe9238d81fd87032`), then builds
both packs separately. Each starts from the v1 archive and is allowed to change exactly five
members: the two Wild-unit models, head diffuse texture, head normal texture, and HUD icon.
The builder checks the member list, CRCs, per-pack checksum sidecar, and the protected v1
bytes before and after writing. All other v1 members must remain byte-identical.

To build just one pack, run the script with `--variant a` or `--variant b`; `--out` may override
that one ZIP path but it must remain in `dist/Geralt/` and cannot alias v1. The default
`geralt_v2` target builds both outputs.

## State after the hair round (D111)

v1's hair art ships a levels remap and both v1 cards an orthonormal tangent frame in D111 (re-cut in
D112), and the v1 pin in `build_geralt_v2_mod.py` / `geralt_import.py` moved with both (`fd92d279…` →
`1cc9abac…` → `37946e66a29e8c80bec221df2c10f2c4759e65c1da6517fafe9238d81fd87032`). Rebuilt against
that baseline, v2.a and v2.b come out **byte-identical** to the tracked packs (`f3d12cbc…`,
`e85057f3…`): v2's atlas is built from the No Beard NIF source (`hair_d.dds` resized to its own
cutout cells), not from v1's remapped quadrant, and its cards run on their own tangent path. The
D111/D112 hair levels and the D109/D112 beard gains therefore do **not** reach these packs; their
hair slopes are whatever the NIF-derived build produces. If the v2 ponytails are wanted in the same
treatment, that is an explicit decision, not a side effect of a v1 rebuild.

## State after the split head (D108) and the darker beard (D109)

v2 builds *from* the v1 archive, so the two packs were rebuilt when v1's head became vanilla's
two-atom pair (`mtr_head` shell + `mtr_hair` cards, D108) and its beard atlas darkened (D109).
Two consequences, both recorded rather than hidden:

- v2's own head is still a **single atom** (`material_id 0`, the head material). Its composition
  welds the ponytail into the face mesh, so the head/card vertex blocks the split needs do not
  exist there; the pack therefore draws its hair with the head material exactly as it did before
  the rebuild. `g_head`'s material group now also lists `mtr_hair`, inherited from v1, and that
  slot is unused by v2 — a candidate for the split when v2 is next worked on.
- v2 has **no beard cards at all**: it is built from the No Beard NIF and its 2048 atlas carries
  face, eyes, lashes and the selected ponytail only. D109's `0.65` beard gain therefore does not
  reach these packs, and their beard is whatever the face map's painted strands are.

## Offline geometry and atlas audit

The import contract resolves seven source shapes and an eye-based fit at scale `1.424395422`
with translation `[-0.13845624, 6.25355324, 0.59513329]` cm. Each output contains the face,
inner eye, eyeballs, both lash cards and only its selected ponytail. The selected hair's source
UVs cross integer tiles, so clipping is per-triangle and constrained to its own atlas cell with
a two-pixel gutter; the other hair cell stays empty. The build decodes the finished diffuse DDS
to verify selected cutout coverage and variant isolation.

| Audit | v2.a Long | v2.b Short |
| --- | ---: | ---: |
| Final vertices / triangles | 10,500 / 16,547 | 7,112 / 10,867 |
| Source-hair triangles split across UV tiles | 967 | 355 |
| Source-hair triangles after clipping | 11,067 | 5,387 |
| Zero-area clip slivers discarded | 66 | 0 |
| Local normal repairs | 5 total (2 head, 3 hair) | 2 (head) |
| Generated neck-bridge vertices / triangles | 0 / 0 | 0 / 0 |
| Degenerate output triangles | 0 | 0 |
| Nonpositive geometric-normal alignments | 0 | 0 |
| Minimum face-normal cosine | 0.1474 | 0.1474 |
| Maximum blend index / bone-palette size | 3 / 6 | 3 / 6 |
| Blendweight sum error (maximum) | 0.0 | 0.0 |
| Diffuse + normal atlas | 2048² DXT5/BC3, 12 mips | 2048² DXT5/BC3, 12 mips |

Every final UV lies in `[0,1]` and within its assigned atlas cell and gutter. All final normals
are finite and unit length; every non-degenerate triangle's geometric normal has positive dot
alignment with its vertex-normal sum. The builder rejects invalid skin indices, negative or
non-unit-sum blendweights, escaped UVs, degenerate triangles and nonpositive normal alignment.

### Neck correction from in-game captures

On 2026-11-28, the user supplied in-game close-ups showing triangular spikes and visible
texture patches along the throat and nape. The installed v2 variant and ZIP hash were not
identified; both variants share the affected neck mesh. The old radial-tuck extension added
180 vertices and 360 triangles. Its endpoint-only containment audit did not establish that the
interpolated surface was hidden by the body, and the rendered strip produced the reported
faceting and texture distortion.

The corrected builder keeps the source NIF `Head002` neck unchanged and adds no bridge
vertices or triangles. The updated offline sheets no longer show the triangular fan. The source
NIF's 60-edge neck boundary remains open as authored; its source topology still has 341 boundary
edges, 13 non-manifold edges and six two-face orientation conflicts. No new neck topology is
added. The importer keeps the old radial-tuck measurements only under
`rejected_neck_extension_candidate`; those diagnostic values are not used to build the packs.

The source-to-v1 neck-ring mismatch remains 2.743/5.605/5.638 cm RMS/p95/max. The static offline
render now has a clean collar transition, but it cannot establish fit during the game's head
turns or movement. Both rebuilt variants still need an in-game retest.

## What is not verified

These results are offline archive, geometry, DDS, UV, skinweight and render checks. The user has
supplied in-game captures showing the previous neck artifact, but the installed variant and hash
are unknown. The corrected ZIPs have not yet been tested in game; see the dated table in
[`HANDOFF.md`](HANDOFF.md) and the [v2 neck retest checklist](in-game-checklist.md#geralt-over-rust-v2-neck-and-collar-correction-retest-required).
v1 remains unchanged and is not a substitute for in-game verification of the corrected v2 packs.
