# Geralt over Rust v2 — separate hairstyle packs

Geralt v2 is two **mutually exclusive** variants built from the tracked No Beard NIF source:

| Pack | Hairstyle | Distribution ZIP |
| --- | --- | --- |
| `Geralt_over_Rust_v2.a` | Long Pony Tail only | [`dist/Geralt/Geralt_over_Rust_v2.a.zip`](../../dist/Geralt/Geralt_over_Rust_v2.a.zip) · 6,029,570 B · SHA-256 `d65a19071ad4fad56eb552c8dfe630b955a92ffcc984f244cd72fc348ecbb9f3` |
| `Geralt_over_Rust_v2.b` | Short Pony Tail only | [`dist/Geralt/Geralt_over_Rust_v2.b.zip`](../../dist/Geralt/Geralt_over_Rust_v2.b.zip) · 5,669,686 B · SHA-256 `7b842d550ee1c9cc5f28f13ebc653566b164d20f7c38690ba48d4118a4742615` |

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
SHA-256 (`48f4a5bc43aac90c11c1ac6ca1911e7261eed9b3db4afcb8e1275fa8648e3f7b`), then builds
both packs separately. Each starts from the v1 archive and is allowed to change exactly five
members: the two Wild-unit models, head diffuse texture, head normal texture, and HUD icon.
The builder checks the member list, CRCs, per-pack checksum sidecar, and the protected v1
bytes before and after writing. All other v1 members must remain byte-identical.

To build just one pack, run the script with `--variant a` or `--variant b`; `--out` may override
that one ZIP path but it must remain in `dist/Geralt/` and cannot alias v1. The default
`geralt_v2` target builds both outputs.

## Offline geometry and atlas audit

The import contract resolves seven source shapes and an eye-based fit at scale `1.424395422`
with translation `[-0.13845624, 6.25355324, 0.59513329]` cm. Each output contains the face,
inner eye, eyeballs, both lash cards and only its selected ponytail. The selected hair's source
UVs cross integer tiles, so clipping is per-triangle and constrained to its own atlas cell with
a two-pixel gutter; the other hair cell stays empty. The build decodes the finished diffuse DDS
to verify selected cutout coverage and variant isolation.

| Audit | v2.a Long | v2.b Short |
| --- | ---: | ---: |
| Final vertices / triangles | 10,791 / 16,907 | 7,403 / 11,227 |
| Source-hair triangles split across UV tiles | 967 | 355 |
| Source-hair triangles after clipping | 11,067 | 5,387 |
| Zero-area clip slivers discarded | 66 | 0 |
| Local normal repairs after clipping | 42 total (39 face/skirt, 3 hair) | 39 face/skirt |
| Degenerate output triangles | 0 | 0 |
| Nonpositive geometric-normal alignments | 0 | 0 |
| Minimum face-normal cosine | 0.0273 | 0.0273 |
| Maximum blend index / bone-palette size | 3 / 6 | 3 / 6 |
| Blendweight sum error (maximum) | 0.0 | 0.0 |
| Diffuse + normal atlas | 2048² DXT5/BC3, 12 mips | 2048² DXT5/BC3, 12 mips |

Every final UV lies in `[0,1]` and within its assigned atlas cell and gutter. All final normals
are finite and unit length; every non-degenerate triangle's geometric normal has positive dot
alignment with its vertex-normal sum. The builder rejects invalid skin indices, negative or
non-unit-sum blendweights, escaped UVs, degenerate triangles and nonpositive normal alignment.

### Skirt and inherited source topology

The 60-edge source neck loop is joined to three generated 60-vertex rings (at one-third,
two-thirds and the audited bottom) by 360 triangles. All 60 source seam edges become
closed two-face edges; the skirt creates 480 ordinary two-face edges and only the intended
60-edge open bottom boundary. It adds no non-manifold edge and no two-face winding conflict.
The whole source boundary count remains 341 before/after the skirt; the source's 13
non-manifold edges and six two-face orientation conflicts are inherited and unchanged.

The body-containment check uses four-ray parity against Rust's `g_body`, not nearest-vertex
proximity. Ring counts are 12/60 at the source seam, 24/60 at one-third, 30/60 at two-thirds,
and 60/60 at the final ring. Thus **only the final ring is fully inside the body**; the
intermediate skirt deliberately bridges the measured head/body gap and must not be described
as wholly enclosed. The bottom ring's four-ray test is 60/60 inside; its surface-distance
p95 is 2.348 cm (maximum 2.604 cm). The importer records the 2.743/5.605/5.638 cm RMS/p95/max
source-to-v1 neck-ring mismatch, so the endpoint test is not presented as proof of the entire
interpolated surface being contained.

## What is not verified

These results are offline archive, geometry, DDS, UV and skinweight checks. No game installation,
menu preview or animation has been reported for either v2 pack; see the dated table in
[`HANDOFF.md`](HANDOFF.md) and the [v2 in-game checklist](in-game-checklist.md#geralt-over-rust-v2--hairstyle-selection-not-yet-seen-in-game).
v1 remains the known protected baseline and is not a substitute for in-game verification of v2.
