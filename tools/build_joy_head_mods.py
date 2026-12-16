#!/usr/bin/env python3
"""Shared heister head-replacement library for `tools/build_xps_head_mods.py` and `tools/build_arivus_v2_mod.py`.

Provides:
- Diesel `.model` head drawable patching (`patch_female_heister_model`, `_prepare_combined_head_arrays`),
  preserving legacy `0xFFFFFFFF` geometry layouts and shared `MATERIAL_GROUP` tables;
- Material-config and `.object` helpers (`patch_wild_material_config`,
  `patch_old_hoxton_material_config`, `disable_objects_in_xml`);
- Cutout head atlas encoding (`encode_cutout_head_df_dds`, `encode_rgba_dds`), portrait rendering,
  and 128x128 BGRA8 icon packaging (`render_head_portrait`, `make_character_icon_dds`) using
  the tracked `references/textures/icon_header_128x128_bgra8.dds` header (D91);
- Old Hoxton Arivus v2 neck-skirt closure and package assembly (`build_arivus_hoxton_mod`).

The retired L4D2, ME2 Romance, and Geralt v1 builders that originally lived in this module were
removed in the repository prune (D115, D120). All packages use one fixed `2020-01-01 00:00:00`
timestamp via `sevenzip_pack.sevenzip_bytes` so builds are byte-reproducible.
"""
from __future__ import annotations

import io
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
#: Derived archive trees under build/ are reused only while the input archive
#: and all previously extracted files still match their recorded hashes.
EXTRACT_DIR = ROOT / "build" / "head-mods"
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import archive_cache  # noqa: E402
import dds  # noqa: E402
import diesel_model as dm  # noqa: E402
import sevenzip_pack  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402

#: The 128-byte uncompressed BGRA8 128x128 DDS header used for character icons (D91).
ICON_HEADER = ROOT / "references" / "textures" / "icon_header_128x128_bgra8.dds"
#: The owner's edited menu icons of the three head packs (D141); the retired
#: `Miranda_over_Hila_v2` composed its icon from the atlas, under ICON_HEADER.
EDITED_ICONS = ROOT / "references" / "textures" / "Head_Menu_Icons_Edited.zip"

WILD_UNIT_DIR = "units/pd2_dlc_wild/characters/npc_criminals_wild_1"
WILD_ICON_PATH = "guis/dlcs/wild/textures/pd2/blackmarket/icons/characters/wild.texture"
WILD_HEAD_TEX = "units/pd2_dlc_wild/characters/npc_criminals_wild_1/npc_criminal_wild_1_head"

CHILL_UNIT_DIR = "units/pd2_dlc_chill/characters/shared_character"
FPS_GLOVES_ZIP_PREFIX = "Heister - FPS Gloves in TPS/Heister - FPS Gloves in TPS/"
SUIT_UNIT_DIR = "units/payday2/characters/npc_criminals_suit_1"
SUIT_UNIT_STEM = "npc_criminals_suit_1"
#: the menu model's stem is its own (npc_criminals_suit_menu_1), not <stem>_menu
SUIT_MENU_STEM = "npc_criminals_suit_menu_1"
OLD_HOXTON_ICON_PATH = "guis/textures/pd2/blackmarket/icons/characters/old_hoxton.texture"
OLD_HOXTON_TEX_DIR = "units/payday2/characters/shared_textures"
ARIVUS_DIFFUSE = ROOT / "references" / "textures" / "old_hoxton_head_df.dds"

HILA_ARCHIVE = "references/templates/npc_criminals_ecp_female.7z"
HILA_DIR = "npc_criminals_ecp_female"
HILA_UNIT_STEM = "npc_criminal_ecp_female"
HILA_UNIT_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
HILA_ICON_PATH = "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture"

NECK_TUCK = 0.35
NECK_SKIRT_BOTTOM_Z = 148.0
NECK_RING_MAX_Z = 170.5
NECK_AXIS_TOLERANCE_CM = 11.5
ARIVUS_NECK_AXIS_XY = (0.0, 1.0)
NECK_RIM_TARGET_Z = 159.0
NECK_RIM_FADE_DEG = 60.0


def _ensure_7z(cache: Path, archive: Path, model: Path) -> None:
    if (cache / model).is_file() and archive_cache.current(archive, cache):
        return

    def unpack(path: Path) -> None:
        try:
            import py7zr
        except ImportError:
            subprocess.run(["7z", "x", "-y", f"-o{path}", str(archive)], check=True)
        else:
            with py7zr.SevenZipFile(archive, mode="r") as z:
                z.extractall(path=path)

    archive_cache.refresh(archive, cache, unpack, (model,))


def ensure_hila_extracted(tmp_dir: Path) -> Path:
    _ensure_7z(tmp_dir, ROOT / HILA_ARCHIVE, Path(HILA_DIR) / f"{HILA_UNIT_STEM}.model")
    return tmp_dir / HILA_DIR


def ensure_suit_reference(tmp_dir: Path) -> Path:
    """Unpack the vanilla Old Hoxton suit unit (`npc_criminals_suit_1`).

    The shared suit model carries every suit heister's head as its own drawable
    (`g_head_old_hoxton` among them), so a head replacement needs the vanilla
    `npc_criminals_suit_1.model` / `npc_criminals_suit_1_menu.model`. They are
    game assets: extract `units/payday2/characters/npc_criminals_suit_1/` with
    DieselBundleViewer (open `assets/bundle_db_blb`) and drop the folder (zipped
    or bare) under `references/`. The Hila precedent is
    `references/templates/npc_criminals_ecp_female.7z`.
    """
    want = f"{SUIT_UNIT_STEM}.model"
    for archive in sorted((ROOT / "references").rglob("*")):
        if archive.suffix.lower() not in (".zip", ".7z") or not archive.is_file():
            continue
        try:
            if archive.suffix.lower() == ".zip":
                names = zipfile.ZipFile(archive).namelist()
                unpack_names = names
            else:
                import py7zr

                with py7zr.SevenZipFile(archive, mode="r") as z:
                    unpack_names = z.getnames()
        except Exception:
            continue
        hit = [n for n in unpack_names if n.replace("\\", "/").endswith((f"characters/{SUIT_UNIT_STEM}/{want}", f"{SUIT_UNIT_STEM}/{want}"))]
        if not hit:
            continue
        marker = Path(hit[0])
        if archive.suffix.lower() == ".zip":
            def unpack(path: Path, _archive=archive) -> None:
                with zipfile.ZipFile(_archive) as source:
                    source.extractall(path)
            archive_cache.refresh(archive, tmp_dir, unpack, (marker,))
        else:
            _ensure_7z(tmp_dir, archive, marker)
        found = _find_named(tmp_dir, want)
        if found is not None:
            return found.parent
    raise FileNotFoundError(
        "no archive under references/ contains units/payday2/characters/npc_criminals_suit_1/npc_criminals_suit_1.model; "
        "extract that folder from the game with DieselBundleViewer and add it to references/templates/"
    )


def _find_named(root: Path, name: str) -> Path | None:
    hits = sorted(p for p in root.rglob(name) if p.is_file())
    return hits[0] if hits else None


def smoothstep(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def compute_joy_head_weights(
    verts: np.ndarray, bone_offset: int = 0, jaw_lift: float = 3.0
) -> tuple[list[tuple[int, ...]], list[tuple[float, ...]]]:
    """Compute continuous 3-bone weights on ['Spine2', 'Neck', 'Head'] (+ optional bone_offset).

    - When bone_offset == 0 (Joy): palette is ['Spine2', 'Neck', 'Head'] -> indices (0, 1, 2).
    - When bone_offset == 1 (Clover, Bonnie, Sydney, Rust): palette starts with ['Hips', 'Spine2', 'Neck', 'Head', ...]
      -> active indices are (1, 2, 3).
    """
    z = verts[:, 2]
    y = verts[:, 1]
    # Front chin/jaw transitions to Head earlier so the jaw/beard is 100% rigid with Head.
    y0 = 9.5 if jaw_lift <= 3.0 else 6.5
    z_eff = z + jaw_lift * np.clip((y - y0) / 4.5, 0.0, 1.0)

    u1 = smoothstep((z_eff - 156.0) / 5.5)
    u2 = smoothstep((z_eff - 161.5) / 4.5)

    w_spine2 = 1.0 - u1
    w_neck = u1 * (1.0 - u2)
    w_head = u1 * u2

    W = np.stack([w_spine2, w_neck, w_head], axis=1)
    W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-8)

    pal_idx: list[tuple[int, ...]] = []
    pal_w: list[tuple[float, ...]] = []
    for row in W:
        order = np.argsort(-row)
        i0, i1, i2 = int(order[0]) + bone_offset, int(order[1]) + bone_offset, int(order[2]) + bone_offset
        w0, w1, w2 = float(row[order[0]]), float(row[order[1]]), float(row[order[2]])
        s = w0 + w1 + w2
        if s > 0:
            w0, w1, w2 = w0 / s, w1 / s, w2 / s
        else:
            i0, i1, i2 = 2 + bone_offset, 0, 0
            w0, w1, w2 = 1.0, 0.0, 0.0
        if w1 < 1e-5:
            i1 = 0
            w1 = 0.0
        if w2 < 1e-5:
            i2 = 0
            w2 = 0.0
        pal_idx.append((i0, i1, i2, 0))
        pal_w.append((w0, w1, w2))
    return pal_idx, pal_w


def encode_rgba_dds(arr: np.ndarray) -> bytes:
    """Encode a square (N, N, 4) uint8 RGBA array into a mipmapped DXT5 DDS."""
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    size = int(arr.shape[0])
    assert arr.shape == (size, size, 4), f"Expected square RGBA array, got {arr.shape}"
    return dds.pack_dds(dds.mip_payloads_from_image(arr), size)


def encode_cutout_head_df_dds(
    arr: np.ndarray,
    base_payload: bytes | None = None,
    *,
    mask_alpha: int = 24,
    mask_coverage: float = 6.0,
    solid_alpha: int = 18,
) -> bytes:
    """Encode a head atlas with coverage-preserving cutout mips.

    A supplied BC3 base level can be preserved verbatim while lower levels are
    built from its decoded pixels, avoiding a lossy second compression.

    The top half (face, teeth, eyes) is opaque and its alpha is forced up to
    `solid_alpha` in every mip. The bottom half is the cutout (hair, beard,
    lashes): a texel stays under a hair when at least `mask_coverage` of 255 of
    its area was covered, and is written as `mask_alpha`. The Arivus atlas keeps
    the gloss-flavoured defaults (24, 6); the Geralt atlas, whose cards are drawn
    by an `ALPHA_MASKED` material that reads the alpha as opacity, passes
    `255, 64.0` — a quarter-covered texel survives, the same 25 % the old 6-of-24
    rule meant, in units the filter can resolve (D108).
    """
    cur = np.ascontiguousarray(arr, dtype=np.uint8)
    size = int(cur.shape[0])
    if base_payload is not None and len(base_payload) != ((size + 3) // 4) ** 2 * 16:
        raise ValueError("invalid BC3 base level size")
    w, h = size, size
    payloads: list[bytes] = []
    while True:
        payloads.append(base_payload if not payloads and base_payload is not None else dds._level_payload(cur))
        if w == 1 and h == 1:
            break
        nxt = dds.downsample2x2(cur)
        nh, nw = nxt.shape[0], nxt.shape[1]
        if nh >= 2 and h >= 4:
            nxt[: nh // 2, :, 3] = np.maximum(nxt[: nh // 2, :, 3], solid_alpha)
            cur_bot = cur[h // 2 :, :, :].reshape(nh // 2, 2, nw, 2, 4).astype(np.float32)
            w_a = (cur_bot[..., 3:4] > 0).astype(np.float32)
            w_sum = w_a.sum(axis=(1, 3))
            rgb_bot = np.where(
                w_sum > 0,
                (cur_bot[..., :3] * w_a).sum(axis=(1, 3)) / np.maximum(w_sum, 1.0),
                nxt[nh // 2 :, :, :3],
            )
            nxt[nh // 2 :, :, :3] = np.clip(np.round(rgb_bot), 0, 255).astype(np.uint8)
            a_mean = cur_bot[..., 3].mean(axis=(1, 3))
            nxt[nh // 2 :, :, 3] = np.where(a_mean >= mask_coverage, mask_alpha, 0).astype(np.uint8)
        else:
            nxt[:, :, 3] = np.maximum(nxt[:, :, 3], solid_alpha)
        cur = nxt
        w, h = nw, nh
    return dds.pack_dds(payloads, size)


def neck_skirt_ring(rim: np.ndarray, axis_xy: tuple[float, float],
                    bottom_z: float, tuck: float) -> np.ndarray:
    """The single ring an open neck rim is closed with.

    Every rim vertex moves radially inward about ``axis_xy`` (a fraction
    ``tuck`` of its own radius) and down to ``bottom_z``, so the skirt narrows
    under the collar instead of pushing through it. Returns one point per rim
    vertex, in the same order.
    """
    p = np.asarray(rim, dtype=np.float64)
    ax, ay = axis_xy
    rel = p[:, :2] - np.array([ax, ay])
    return np.column_stack([ax + rel[:, 0] * tuck,
                            ay + rel[:, 1] * tuck,
                            np.full(len(p), bottom_z)])


def push_neck_rim(p: np.ndarray, rim_verts: list[int], *,
                  target_z: float = NECK_RIM_TARGET_Z,
                  fade_deg: float = NECK_RIM_FADE_DEG) -> None:
    """Drop the neck's cut rim to the collar's height, back and sides first.

    The ped's cut is a V: lowest across the throat, ~5.5 cm higher up the back
    of the neck. The suit's collar rim sits at z ~159.8-160.5, so the back of
    the V stands *above* it and the opening lets you see into the neck. This
    lowers rim vertices above ``target_z`` to it, at full weight from
    ``fade_deg`` either side of the back, fading to nothing at the throat, so the
    face, jaw and the front of the neck are untouched.
    """
    for v in rim_verts:
        z = float(p[v, 2])
        if z <= target_z:
            continue
        az = abs(float(np.degrees(np.arctan2(p[v, 0], p[v, 1]))))
        w = min(az / fade_deg, 1.0)
        p[v, 2] = z - w * (z - target_z)


def _neck_rim_loop(p: np.ndarray, rim_edges: list[tuple[int, int]]) -> list[int]:
    """The connected boundary loop that contains the neck's lowest vertex."""
    if not rim_edges:
        return []
    adj: dict[int, set[int]] = {}
    for a, b in rim_edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    lowest = min(adj, key=lambda v: p[v, 2])
    seen = {lowest}
    stack = [lowest]
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    return sorted(seen)


def extend_neck_into_collar(
    p: np.ndarray,
    n: np.ndarray,
    uv: np.ndarray,
    tris: np.ndarray,
    *,
    axis_xy: tuple[float, float] = ARIVUS_NECK_AXIS_XY,
    max_z: float = NECK_RING_MAX_Z,
    tuck: float = NECK_TUCK,
    bottom_z: float = NECK_SKIRT_BOTTOM_Z,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Close the head's open neck rim with a skirt that tucks inside the suit.

    Only the neck's own rim is used. The ped's open edges are a tangle: the cut
    ring, a jaw/ear loop above it and a strip that climbs the back of the head
    to z 186, all reachable from one another. The ring is therefore taken as the
    connected boundary loop owning the neck's lowest vertex, restricted to
    vertices near the neck axis and below z 170, so the jaw, the hair sheet and
    the scalp's cut are left alone. Returns ``(p, n, uv, tris)`` with vertices
    appended; existing indices do not change.
    """
    if len(tris) == 0:
        return p, n, uv, tris
    counts: dict[tuple[int, int], int] = {}
    for a, b, c in tris:
        for u, w in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            if u == w:
                continue
            key = (min(u, w), max(u, w))
            counts[key] = counts.get(key, 0) + 1
    rim_edges = []
    for (a, b), cnt in counts.items():
        if cnt != 1:
            continue
        pa, pb = np.asarray(p[a]), np.asarray(p[b])
        if max(pa[2], pb[2]) > max_z:
            continue
        if max(np.hypot(pa[0], pa[1]), np.hypot(pb[0], pb[1])) > NECK_AXIS_TOLERANCE_CM:
            continue
        rim_edges.append((a, b))
    if not rim_edges:
        return p, n, uv, tris

    # The ped's cut is a V: low across the throat, high up the back of the neck,
    # and a separate jaw/ear loop hangs above it. Take the connected boundary
    # loop that owns the neck's lowest vertex - that is the neck's own rim - and
    # leave every other open edge (jaw, hair sheet) alone.
    rim_verts = _neck_rim_loop(p, rim_edges)
    if not rim_verts:
        return p, n, uv, tris
    # The loop is the neck's cut ring plus a strip running up the back of the
    # head to the crown. Only the ring is both near the neck axis and low: the
    # strip's own vertices climb to z 186 and are left alone.
    rim_verts = [v for v in rim_verts
                 if p[v, 2] < 170.0 and np.hypot(p[v, 0], p[v, 1]) < 9.5]
    if not rim_verts:
        return p, n, uv, tris
    push_neck_rim(p, rim_verts)
    keep_set = set(rim_verts)
    rim_edges = [(a, b) for a, b in rim_edges if a in keep_set and b in keep_set]
    if not rim_edges:
        return p, n, uv, tris

    skirt = neck_skirt_ring(np.asarray([p[v] for v in rim_verts]), axis_xy, bottom_z, tuck)

    new_p = np.empty((len(rim_verts), p.shape[1]), dtype=p.dtype)
    new_n = np.empty((len(rim_verts), n.shape[1]), dtype=n.dtype)
    new_uv = np.empty((len(rim_verts), uv.shape[1]), dtype=uv.dtype)
    new_index: dict[int, int] = {}
    for row, v in enumerate(rim_verts):
        new_p[row] = skirt[row]
        new_uv[row] = uv[v]
        new_index[v] = len(p) + row

    # Normals point in and down: the skirt is the inside of the suit's collar,
    # and must not catch the key light like skin if a pose ever shows it.
    ax, ay = axis_xy
    for row in range(len(rim_verts)):
        d = np.array([ax - new_p[row, 0], ay - new_p[row, 1], 0.0])
        ln = float(np.linalg.norm(d))
        inward = d / ln if ln > 1e-9 else np.array([0.0, -1.0, 0.0])
        nv = inward + np.array([0.0, 0.0, -0.4])
        new_n[row] = nv / max(float(np.linalg.norm(nv)), 1e-9)

    new_tris = []
    for a, b in rim_edges:
        a2, b2 = new_index[a], new_index[b]
        # wind the strip so its front faces away from the neck axis (outward),
        # the way the cone above it already does
        tip = np.cross(np.asarray(p[b], np.float64) - np.asarray(p[a], np.float64),
                       np.asarray(new_p[b2 - len(p)], np.float64) - np.asarray(p[a], np.float64))
        ref = np.asarray(n[a], np.float64) + np.asarray(n[b], np.float64)
        if float(np.dot(tip, np.array([ref[0], ref[1], 0.0]))) < 0.0:
            new_tris += [(a, b2, b), (a, a2, b2)]
        else:
            new_tris += [(a, b, b2), (a, b2, a2)]

    return (np.vstack([p, new_p]), np.vstack([n, new_n]),
            np.vstack([uv, new_uv]),
            np.vstack([tris, np.asarray(new_tris, dtype=tris.dtype)]))


def compute_tangents(
    verts: np.ndarray, normals: np.ndarray, uvs: np.ndarray, tris: np.ndarray
) -> tuple[list[tuple[float, float, float]], list[tuple[float, float, float]]]:
    """Compute orthonormalized tangent (uvdir_u) and bitangent (uvdir_v) per vertex."""
    n_v = len(verts)
    tan_u = np.zeros((n_v, 3), dtype=np.float64)
    tan_v = np.zeros((n_v, 3), dtype=np.float64)

    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    w0 = uvs[tris[:, 0]]
    w1 = uvs[tris[:, 1]]
    w2 = uvs[tris[:, 2]]

    e1 = v1 - v0
    e2 = v2 - v0
    du1 = w1[:, 0] - w0[:, 0]
    dv1 = w1[:, 1] - w0[:, 1]
    du2 = w2[:, 0] - w0[:, 0]
    dv2 = w2[:, 1] - w0[:, 1]

    denom = du1 * dv2 - du2 * dv1
    valid = np.abs(denom) > 1e-8
    r = np.zeros_like(denom)
    r[valid] = 1.0 / denom[valid]

    sdir = (dv2[:, None] * e1 - dv1[:, None] * e2) * r[:, None]
    # Channel 22 (uvdir_v) stores +dP/dv_img = -dP/dv_diesel (p2mt ComputeUvDirections convention)
    tdir = (du2[:, None] * e1 - du1[:, None] * e2) * r[:, None]

    # Weld by (position, uv) when accumulating tangents so shared vertices across
    # corner-split triangles receive smooth area-weighted tangents.
    weld_key = np.hstack([
        np.round(verts * 1000.0).astype(np.int64),
        np.round(uvs * 10000.0).astype(np.int64),
    ])
    _, inv = np.unique(weld_key, axis=0, return_inverse=True)
    n_u = int(inv.max()) + 1
    tu_u = np.zeros((n_u, 3), dtype=np.float64)
    tv_u = np.zeros((n_u, 3), dtype=np.float64)
    for k in range(3):
        np.add.at(tu_u, inv[tris[:, k]], sdir)
        np.add.at(tv_u, inv[tris[:, k]], tdir)
    tan_u = tu_u[inv]
    tan_v = tv_u[inv]

    nrm = np.asarray(normals, dtype=np.float64)
    n_norm = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(n_norm > 1e-8, nrm / np.maximum(n_norm, 1e-8), np.array([0.0, 1.0, 0.0]))

    # Gram-Schmidt orthonormalize tan_u and tan_v against nrm
    dot_nu = np.sum(nrm * tan_u, axis=1, keepdims=True)
    tu = tan_u - nrm * dot_nu
    tu_len = np.linalg.norm(tu, axis=1, keepdims=True)
    fallback_u = np.where(np.abs(nrm[:, :1]) < 0.9, np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]))
    fallback_u = fallback_u - nrm * np.sum(nrm * fallback_u, axis=1, keepdims=True)
    fallback_u /= np.maximum(np.linalg.norm(fallback_u, axis=1, keepdims=True), 1e-8)
    tu = np.where(tu_len > 1e-6, tu / np.maximum(tu_len, 1e-6), fallback_u)

    tv = tan_v - nrm * np.sum(nrm * tan_v, axis=1, keepdims=True)
    tv_len = np.linalg.norm(tv, axis=1, keepdims=True)
    fallback_v = np.cross(nrm, tu)
    tv = np.where(tv_len > 1e-6, tv / np.maximum(tv_len, 1e-6), fallback_v)

    return [tuple(map(float, row)) for row in tu], [tuple(map(float, row)) for row in tv]


def deduplicate_mesh(p: np.ndarray, n: np.ndarray, uv: np.ndarray, tris: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Weld identical (position, normal, uv) vertices to avoid 3x triangle-soup vertex bloat."""
    p_f = np.asarray(p, dtype=np.float32)
    n_f = np.asarray(n, dtype=np.float32)
    uv_f = np.asarray(uv, dtype=np.float32)
    t_i = np.asarray(tris, dtype=np.int32)
    key = np.hstack([
        np.round(p_f * 1e4).astype(np.int64),
        np.round(n_f * 1e4).astype(np.int64),
        np.round(uv_f * 1e5).astype(np.int64),
    ])
    _, first_idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first_idx)
    remap = np.empty_like(order)
    remap[order] = np.arange(len(order))
    keep = first_idx[order]
    new_tris = remap[inv[t_i]].astype(np.int32)
    return p_f[keep], n_f[keep], uv_f[keep], new_tris


def _prepare_combined_head_arrays(
    atom0_mesh: dict[str, np.ndarray],
    atom1_mesh: dict[str, np.ndarray],
    bone_offset: int,
    jaw_lift: float = 3.0,
    single_atom: bool = False,
    double_side_atom1: bool = False,
    orthonormal_tangents: bool = False,
) -> dict:
    """Deduplicate and pack Atom 0 and Atom 1 into Diesel Geometry/Topology/ModelData arrays."""
    v0, n0, uv0, t0 = deduplicate_mesh(
        atom0_mesh["verts"], atom0_mesh["normals"], atom0_mesh["uvs"], atom0_mesh["tris"]
    )
    v1, n1, uv1, t1 = deduplicate_mesh(
        atom1_mesh["verts"], atom1_mesh["normals"], atom1_mesh["uvs"], atom1_mesh["tris"]
    )

    verts_all = np.vstack([v0, v1])
    norms_all = np.vstack([n0, n1])
    n_len = np.linalg.norm(norms_all, axis=1, keepdims=True)
    norms_all = np.where(n_len > 1e-6, norms_all / np.maximum(n_len, 1e-6), np.array([0.0, 1.0, 0.0], dtype=np.float32))
    uvs_all = np.vstack([uv0, uv1])
    tris_primary = np.vstack([t0, t1 + len(v0)])

    pal_idx, pal_w = compute_joy_head_weights(verts_all, bone_offset=bone_offset, jaw_lift=jaw_lift)
    if orthonormal_tangents:
        import tangents

        uvdir_u, uvdir_v = tangents.tangent_frames(verts_all, norms_all, uvs_all, tris_primary)
    else:
        uvdir_u, uvdir_v = compute_tangents(verts_all, norms_all, uvs_all, tris_primary)

    if double_side_atom1:
        t1 = np.vstack([t1, t1[:, [0, 2, 1]]])
    tris_all = np.vstack([t0, t1 + len(v0)])

    verts_list = [tuple(map(float, row)) for row in verts_all]
    norms_list = [tuple(map(float, row)) for row in norms_all]
    uvs_list = [tuple(map(float, row)) for row in uvs_all]
    flat_indices = [int(i) for tri in tris_all for i in tri]

    if single_atom:
        atoms = [
            {
                "base_vertex": 0,
                "tri_count": int(len(tris_all)),
                "base_index": 0,
                "slice_len": int(len(verts_all)),
                "material_id": 0,
            }
        ]
    else:
        atoms = [
            {
                "base_vertex": 0,
                "tri_count": int(len(t0)),
                "base_index": 0,
                "slice_len": int(len(v0)),
                "material_id": 0,
            },
            {
                "base_vertex": int(len(v0)),
                "tri_count": int(len(t1)),
                "base_index": int(len(t0) * 3),
                "slice_len": int(len(v1)),
                "material_id": 1,
            },
        ]
    bmin = tuple(map(float, verts_all.min(axis=0)))
    bmax = tuple(map(float, verts_all.max(axis=0)))
    center = 0.5 * (verts_all.min(axis=0) + verts_all.max(axis=0))
    radius = float(np.linalg.norm(verts_all - center, axis=1).max())
    return {
        "verts": verts_list,
        "normals": norms_list,
        "uv0": uvs_list,
        "blendindices": pal_idx,
        "blendweights": pal_w,
        "uvdir_v": uvdir_v,
        "uvdir_u": uvdir_u,
        "indices": flat_indices,
        "atoms": atoms,
        "bmin": bmin,
        "bmax": bmax,
        "radius": radius,
    }


def patch_female_heister_model(
    model_bytes: bytes,
    head_drawables: list[str],
    collapse_drawables: list[str],
    head_mat_name: str,
    hair_mat_name: str | None,
    packed_head: dict,
) -> bytes:
    """Patch head drawables and collapse legacy hair drawables in a heister `.model`.

    Two container/reference invariants matter when the input is a shared cooked suit unit
    (`npc_criminals_suit_1.model`, `DODB` v1):
    1. `dm.ModelFile.write()` emits a legacy `0xFFFFFFFF` container, whose engine loader
       shifts `GEOMETRY` channel `disk_type > 14` by `+2` and rejects cooked `item_size`
       8/9 (`UByte4N` / `Half2`). When the input starts with `DODB`, every unpatched
       `GEOMETRY` section must be decoded and re-encoded into the legacy layout too.
    2. In `npc_criminals_suit_1.model`, `g_head_old_hoxton` shares `MATERIAL_GROUP` 29
       (`[mtr_hair, mtr_head]`) with 16 other drawables. Never shrink a shared
       `MATERIAL_GROUP` in-place: remap the head's `material_id` onto the existing group
       when every target material is already in it, or allocate a private `MATERIAL_GROUP`.
    """
    is_dodb = model_bytes[:4] == b"DODB"
    mf = dm.ModelFile.read(model_bytes)
    next_id = max((s.id for s in mf.sections if s.id < 100000), default=10000) + 1

    mat_by_hash = {
        dm.decode_material(s.payload)["name_hash"]: s.id
        for s in mf.by_type(dm.MATERIAL)
    }
    head_mat_id = mat_by_hash[dm.hash64(head_mat_name)]
    hair_mat_id: int | None = None
    inserted_hair_mat_sec: dm.Section | None = None
    if hair_mat_name is not None:
        hair_hash = dm.hash64(hair_mat_name)
        if hair_hash in mat_by_hash:
            hair_mat_id = mat_by_hash[hair_hash]
        else:
            hair_mat_id = next_id
            next_id += 1
            base_mat_dec = dm.decode_material(mf.by_id(head_mat_id).payload)
            base_mat_dec["name_hash"] = hair_hash
            inserted_hair_mat_sec = dm.Section(dm.MATERIAL, hair_mat_id, dm.encode_material(base_mat_dec))

    wanted_mats = [head_mat_id] if hair_mat_id is None else [head_mat_id, hair_mat_id]

    head_hashes = {dm.hash64(n) for n in head_drawables}
    collapse_hashes = {dm.hash64(n) for n in collapse_drawables}

    head_md_ids: set[int] = set()
    head_geo_ids: set[int] = set()
    head_topo_ids: set[int] = set()
    head_mg_ids: set[int] = set()
    head_sb_ids: set[int] = set()

    col_md_ids: set[int] = set()
    col_geo_ids: set[int] = set()
    col_topo_ids: set[int] = set()
    col_mg_ids: set[int] = set()
    col_sb_ids: set[int] = set()

    mg_users: dict[int, set[int]] = {}
    md_mg: dict[int, int] = {}

    for s in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(s.payload)
        if "matgroup" in md:
            mg_users.setdefault(md["matgroup"], set()).add(s.id)
            md_mg[s.id] = md["matgroup"]
        nh = md.get("name_hash")
        if nh in head_hashes:
            pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            head_md_ids.add(s.id)
            head_geo_ids.add(pg["geometry"])
            head_topo_ids.add(pg["topology"])
            head_mg_ids.add(md["matgroup"])
            head_sb_ids.add(md["skinbones"])
        elif nh in collapse_hashes:
            pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            col_md_ids.add(s.id)
            col_geo_ids.add(pg["geometry"])
            col_topo_ids.add(pg["topology"])
            col_mg_ids.add(md["matgroup"])
            col_sb_ids.add(md["skinbones"])

    private_head_mgs: set[int] = set()
    head_md_atoms: dict[int, list[dict]] = {}
    head_md_new_mg: dict[int, int] = {}
    inserted_mg_after: dict[int, dm.Section] = {}
    for mg_id in sorted(head_mg_ids):
        if mg_users.get(mg_id, set()) <= head_md_ids:
            private_head_mgs.add(mg_id)
            continue
        existing_mats = dm.decode_material_group(mf.by_id(mg_id).payload)["material_ids"]
        if all(m in existing_mats for m in wanted_mats):
            remapped = [
                {**atom, "material_id": existing_mats.index(wanted_mats[atom["material_id"]])}
                for atom in packed_head["atoms"]
            ]
            for md_id in head_md_ids:
                if md_mg.get(md_id) == mg_id:
                    head_md_atoms[md_id] = remapped
        else:
            new_mg_id = next_id
            next_id += 1
            inserted_mg_after[mg_id] = dm.Section(
                dm.MATERIAL_GROUP,
                new_mg_id,
                dm.encode_material_group({"material_ids": wanted_mats, "remaining": b""}),
            )
            for md_id in head_md_ids:
                if md_mg.get(md_id) == mg_id:
                    head_md_new_mg[md_id] = new_mg_id

    private_col_mgs = {
        mg_id for mg_id in col_mg_ids if mg_users.get(mg_id, set()) <= col_md_ids
    }

    # Tiny non-degenerate triangle hidden deep inside the Head bone (0.0, 5.33, 166.76)
    c_verts = [(0.0, 5.33, 166.76), (0.05, 5.33, 166.76), (0.0, 5.38, 166.76)]
    c_norms = [(0.0, 0.0, 1.0)] * 3
    c_uvs = [(0.0, 0.0), (0.01, 0.0), (0.0, 0.01)]
    c_bi = [(1, 0, 0, 0)] * 3
    c_bw = [(1.0, 0.0, 0.0)] * 3
    c_uv_v = [(0.0, 1.0, 0.0)] * 3
    c_uv_u = [(1.0, 0.0, 0.0)] * 3
    c_atoms = [{"base_vertex": 0, "tri_count": 1, "base_index": 0, "slice_len": 3, "material_id": 0}]

    new_sections: list[dm.Section] = []
    for s in mf.sections:
        if s.id in head_geo_ids:
            dec = dm.decode_geometry(s.payload)
            dec["vert_count"] = len(packed_head["verts"])
            dec["verts"] = packed_head["verts"]
            dec["normals"] = packed_head["normals"]
            dec["uv0"] = packed_head["uv0"]
            dec["blendindices"] = packed_head["blendindices"]
            dec["blendweights"] = packed_head["blendweights"]
            dec["uvdir_v"] = packed_head["uvdir_v"]
            dec["uvdir_u"] = packed_head["uvdir_u"]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_geometry(dec)))
        elif s.id in head_topo_ids:
            dec = dm.decode_topology(s.payload)
            dec["indices"] = packed_head["indices"]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_topology(dec)))
        elif s.id in head_md_ids:
            dec = dm.decode_model_data(s.payload)
            dec["atoms"] = head_md_atoms.get(s.id, packed_head["atoms"])
            if s.id in head_md_new_mg:
                dec["matgroup"] = head_md_new_mg[s.id]
            dec["bounds_min"] = packed_head["bmin"]
            dec["bounds_max"] = packed_head["bmax"]
            dec["bounding_radius"] = packed_head["radius"]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_model_data(dec)))
        elif s.id in private_head_mgs:
            dec = dm.decode_material_group(s.payload)
            dec["material_ids"] = wanted_mats
            new_sections.append(dm.Section(s.type, s.id, dm.encode_material_group(dec)))
        elif s.id in head_sb_ids:
            dec = dm.decode_skinbones(s.payload)
            dec["maps"] = [list(range(len(dec["objects"]))) for _ in range(len(packed_head["atoms"]) + 1)]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_skinbones(dec)))
        elif s.id in col_geo_ids:
            dec = dm.decode_geometry(s.payload)
            dec["vert_count"] = 3
            dec["verts"] = c_verts
            dec["normals"] = c_norms
            dec["uv0"] = c_uvs
            dec["blendindices"] = c_bi
            dec["blendweights"] = c_bw
            dec["uvdir_v"] = c_uv_v
            dec["uvdir_u"] = c_uv_u
            new_sections.append(dm.Section(s.type, s.id, dm.encode_geometry(dec)))
        elif s.id in col_topo_ids:
            dec = dm.decode_topology(s.payload)
            dec["indices"] = [0, 1, 2]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_topology(dec)))
        elif s.id in col_md_ids:
            dec = dm.decode_model_data(s.payload)
            dec["atoms"] = c_atoms
            dec["bounds_min"] = (0.0, 5.33, 166.76)
            dec["bounds_max"] = (0.05, 5.38, 166.76)
            dec["bounding_radius"] = 0.05
            new_sections.append(dm.Section(s.type, s.id, dm.encode_model_data(dec)))
        elif s.id in private_col_mgs:
            dec = dm.decode_material_group(s.payload)
            dec["material_ids"] = [dec["material_ids"][0]]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_material_group(dec)))
        elif s.id in col_sb_ids:
            dec = dm.decode_skinbones(s.payload)
            dec["maps"] = [list(range(len(dec["objects"]))) for _ in range(2)]
            new_sections.append(dm.Section(s.type, s.id, dm.encode_skinbones(dec)))
        elif s.type == dm.CUSTOM_HASHLIST and inserted_hair_mat_sec is not None:
            dec = dm.decode_custom_hashlist(s.payload)
            if hair_mat_name not in dec["names"]:
                dec["names"].append(hair_mat_name)
            new_sections.append(dm.Section(s.type, s.id, dm.encode_custom_hashlist(dec)))
        elif is_dodb and s.type == dm.GEOMETRY:
            new_sections.append(dm.Section(s.type, s.id, dm.encode_geometry(dm.decode_geometry(s.payload))))
        else:
            new_sections.append(s)
            if s.id in inserted_mg_after:
                new_sections.append(inserted_mg_after[s.id])
            if s.id == head_mat_id and inserted_hair_mat_sec is not None:
                new_sections.append(inserted_hair_mat_sec)

    return dm.ModelFile(new_sections).write()


def disable_objects_in_xml(xml_bytes: bytes, obj_names: list[str]) -> bytes:
    """Set enabled=\"false\" on the given <object name=\"...\" .../> entries in a .object XML."""
    text = xml_bytes.decode("utf-8", errors="ignore")
    for name in obj_names:
        pattern = rf'(<object\s+name="{re.escape(name)}"\s+enabled=")true(")'
        text = re.sub(pattern, r"\1false\2", text)
    return text.encode("utf-8")


def patch_wild_material_config(xml_bytes: bytes, alpha_ref: str = "0.05") -> bytes:
    """Rust's head as vanilla splits it: an opaque contoured `mtr_head` and a masked `mtr_hair`.

    Both materials read the one atlas and each atom samples its own quadrants: `mtr_head` draws the
    opaque top half (face, teeth, eyes), `mtr_hair` the cards (hair, beard, lashes). Every vanilla
    heister head that carries cards is this pair — Bonnie's `g_head` is two atoms on `mtr_head` +
    `mtr_hair`, and all 20 `mtr_head` blocks of the tracked heister template are
    `generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS` with both contour
    variables. Neither block here is new: `mtr_head` is vanilla's own head template and `mtr_hair` is
    the masked template this pack shipped for the whole head before, which rendered (D107 shipped it
    for months, and its cutout is what the 2026-11-28 screenshots show). Merging them — a masked head
    material with a contour — drew the head black (D107), so the pair is the way back to an outline.

    The cutout alpha of the card quadrants is 0/255 with `alpha_ref` 0.05: the old 0/24 sat 1.9x above
    the cut, so any filter that averaged more than 47 % background punched pin-holes in the strands
    (D108).
    """
    text = xml_bytes.decode("utf-8", errors="ignore")
    new_head = (
        '<material name="mtr_head" unique="true" '
        'render_template="generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{WILD_HEAD_TEX}_df"/>\n'
        f'        <bump_normal_texture file="{WILD_HEAD_TEX}_nm"/>\n'
        '        <variable value="0 0 0" type="vector3" name="contour_color"/>\n'
        '        <variable value="0" type="scalar" name="contour_opacity"/>\n'
        "    </material>\n"
        '    <material name="mtr_hair" unique="true" '
        'render_template="generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{WILD_HEAD_TEX}_df"/>\n'
        f'        <bump_normal_texture file="{WILD_HEAD_TEX}_nm"/>\n'
        f'        <variable value="{alpha_ref}" type="scalar" name="alpha_ref"/>\n'
        "    </material>"
    )
    text = re.sub(
        r'<material\s+[^>]*name="mtr_head"[^>]*>.*?</material>',
        new_head,
        text,
        flags=re.DOTALL,
    )
    return text.encode("utf-8")


def patch_old_hoxton_material_config(xml_bytes: bytes, alpha_ref: str = "0.05") -> bytes:
    """Give Arivus the vanilla two-material head: contoured shell and masked hair.

    Old Hoxton's heist and Safe House configs use different head texture paths.  Preserve
    the paths from each config, but put the opaque face/eyes/teeth on vanilla's contoured
    ``mtr_head`` template and the cutout hair sheet on ``mtr_hair``.  This is the same
    split that fixed Geralt: adding ``CONTOUR`` to the combined masked material is not a
    supported Diesel template and renders the entire head black.
    """
    text = xml_bytes.decode("utf-8", errors="ignore")
    block_m = re.search(r'<material\s+[^>]*name="mtr_head"[^>]*>.*?</material>', text, flags=re.DOTALL)
    block = block_m.group(0) if block_m else ""
    df_m = re.search(r'<diffuse_texture\s+file="([^"]+)"', block)
    nm_m = re.search(r'<bump_normal_texture\s+file="([^"]+)"', block)
    df_rel = df_m.group(1) if df_m else f"{OLD_HOXTON_TEX_DIR}/old_hoxton_head_p_df"
    nm_rel = nm_m.group(1) if nm_m else f"{OLD_HOXTON_TEX_DIR}/old_hoxton_head_p_nm"
    # Vanilla already defines an unrelated mtr_hair (usually Sokol's) in these shared
    # configs.  Do not leave two materials with the same name after inserting our pair.
    text = re.sub(
        r'<material\s+[^>]*name="mtr_hair"[^>]*>.*?</material>',
        "",
        text,
        flags=re.DOTALL,
    )
    new_head = (
        '<material name="mtr_head" unique="true" '
        'render_template="generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{df_rel}"/>\n'
        f'        <bump_normal_texture file="{nm_rel}"/>\n'
        '        <variable value="0 0 0" type="vector3" name="contour_color"/>\n'
        '        <variable value="0" type="scalar" name="contour_opacity"/>\n'
        "    </material>\n"
        '    <material name="mtr_hair" unique="true" '
        'render_template="generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{df_rel}"/>\n'
        f'        <bump_normal_texture file="{nm_rel}"/>\n'
        f'        <variable value="{alpha_ref}" type="scalar" name="alpha_ref"/>\n'
        "    </material>"
    )
    text = re.sub(
        r'<material\s+[^>]*name="mtr_head"[^>]*>.*?</material>',
        new_head,
        text,
        flags=re.DOTALL,
    )
    return text.encode("utf-8")


def make_character_icon_dds(portrait_rgb: Image.Image) -> bytes:
    """Create a 128x128 uncompressed BGRA8 DDS character icon in PAYDAY 2 high-contrast B&W style.

    The 128-byte header is the tracked reference icon's (`ICON_HEADER`); the pixels are
    the portrait, drawn here the same way for every head pack.
    """
    header = ICON_HEADER.read_bytes()
    if len(header) != 128:
        raise SystemExit(f"{ICON_HEADER.relative_to(ROOT)} must be a 128-byte DDS header")
    gray = portrait_rgb.convert("L").resize((128, 128), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.float32)
    bg_mask = arr <= 34.0
    norm = np.clip((arr - 42.0) / 135.0, 0.0, 1.0)
    contrasted = np.power(norm, 0.85) * 255.0
    contrasted[bg_mask] = 0.0
    yy, xx = np.mgrid[0:128, 0:128]
    fade = np.clip((122.0 - yy) / 14.0, 0.0, 1.0)
    val = np.clip(contrasted * fade, 0.0, 255.0).astype(np.uint8)

    bgra = np.zeros((128, 128, 4), dtype=np.uint8)
    bgra[:, :, 0] = val
    bgra[:, :, 1] = val
    bgra[:, :, 2] = val
    bgra[:, :, 3] = 255
    return header + bgra.tobytes()


def edited_icon_dds(name: str) -> bytes:
    """One of the owner's edited menu icons (D141) as a pack's `.texture` member.

    The archive's members are raw DDS buffers — single-level 128x128 DXT5 — so the
    pack ships the owner's file byte for byte, the same bytes the retired
    `Head_Menu_Icons` bundle shipped (D140, retired in D156).
    """
    with zipfile.ZipFile(EDITED_ICONS) as zf:
        try:
            icon = zf.read(name)
        except KeyError as error:
            raise SystemExit(f"{EDITED_ICONS.relative_to(ROOT)} has no {name}") from error
    if icon[:4] != b"DDS ":
        raise SystemExit(f"{name} in {EDITED_ICONS.relative_to(ROOT)} is not a DDS file")
    return icon


def render_head_portrait(
    atom0_mesh: dict,
    atom1_mesh: dict,
    atlas_rgb: np.ndarray,
    atom1_rgba: np.ndarray,
    alpha_cut: bool,
    *,
    z_center: float | None = None,
    scale: float | None = None,
) -> Image.Image:
    """Render a front portrait of the head for the character icon."""
    W, H = 256, 256
    img = np.full((H, W, 3), [28, 30, 38], dtype=np.uint8)
    zbuf = np.full((H, W), -1e9, dtype=np.float32)
    light = np.array([0.20, 0.88, 0.42], dtype=np.float32)
    light /= np.linalg.norm(light)
    if z_center is None or scale is None:
        z_max_a1 = float(np.asarray(atom1_mesh["verts"], np.float32)[:, 2].max())
        if z_max_a1 > 189.0:
            default_z, default_scale = 176.5, 8.2
        else:
            default_z, default_scale = 173.5, 9.2
        if z_center is None:
            z_center = default_z
        if scale is None:
            scale = default_scale

    for m, tex, is_cut in [(atom0_mesh, atlas_rgb, False), (atom1_mesh, atom1_rgba, alpha_cut)]:
        pos = np.asarray(m["verts"], np.float32)
        nrm = np.asarray(m["normals"], np.float32)
        tris = np.asarray(m["tris"], np.int32)
        uv = np.asarray(m["uvs"], np.float32)
        sx = (W * 0.5 + pos[:, 0] * scale).astype(np.float32)
        sy = (H * 0.5 - (pos[:, 2] - z_center) * scale).astype(np.float32)
        py = pos[:, 1]
        shade = np.clip(0.25 + 0.80 * np.maximum(0.0, nrm[:, 0] * light[0] + nrm[:, 1] * light[1] + nrm[:, 2] * light[2]), 0.15, 1.15)
        th, tw = tex.shape[:2]
        for a, b, c in tris:
            x0, x1, x2, y0, y1, y2 = sx[a], sx[b], sx[c], sy[a], sy[b], sy[c]
            ix_min, ix_max = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1)
            iy_min, iy_max = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
            denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if denom <= 1e-5:
                continue
            inv_d = 1.0 / denom
            for py_i in range(iy_min, iy_max + 1):
                for px_i in range(ix_min, ix_max + 1):
                    w0 = ((y1 - y2) * (px_i - x2) + (x2 - x1) * (py_i - y2)) * inv_d
                    w1 = ((y2 - y0) * (px_i - x2) + (x0 - x2) * (py_i - y2)) * inv_d
                    w2 = 1.0 - w0 - w1
                    if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                        z_p = w0 * py[a] + w1 * py[b] + w2 * py[c]
                        if z_p > zbuf[py_i, px_i]:
                            u_p = np.clip(w0 * uv[a, 0] + w1 * uv[b, 0] + w2 * uv[c, 0], 0.0, 1.0)
                            v_img_p = np.clip(1.0 - (w0 * uv[a, 1] + w1 * uv[b, 1] + w2 * uv[c, 1]), 0.0, 1.0)
                            tx_i, ty_i = int(u_p * (tw - 1)), int(v_img_p * (th - 1))
                            if is_cut and tex.shape[2] == 4 and tex[ty_i, tx_i, 3] < 15:
                                continue
                            sh = w0 * shade[a] + w1 * shade[b] + w2 * shade[c]
                            col = np.clip(tex[ty_i, tx_i, :3] * sh, 0, 255).astype(np.uint8)
                            zbuf[py_i, px_i] = z_p
                            img[py_i, px_i] = col
    return Image.fromarray(img)


def write_deterministic_zip(files: dict[str, bytes], out_zip_paths: list[Path]) -> None:
    raw = sevenzip_pack.sevenzip_bytes((name, files[name]) for name in sorted(files))
    for zp in out_zip_paths:
        zp.parent.mkdir(parents=True, exist_ok=True)
        zp.write_bytes(raw)
        sha = write_pack_checksum(zp, ROOT)
        print(f"Wrote {zp} ({len(raw):,} bytes, sha256={sha[:16]}…)")


def load_arivus_diffuse(path: Path = ARIVUS_DIFFUSE) -> tuple[np.ndarray, bytes]:
    """Read the supplied single-level 2048² BC3 Arivus atlas, retaining its blocks."""
    data = path.read_bytes()
    if (len(data) != 128 + 2048 * 2048 or data[:4] != b"DDS "
            or data[84:88] != b"DXT5"
            or struct.unpack_from("<II", data, 12) != (2048, 2048)
            or struct.unpack_from("<I", data, 28)[0] not in (0, 1)):
        raise ValueError(f"{path}: expected a single-level 2048x2048 DXT5 DDS")
    with Image.open(io.BytesIO(data)) as image:
        pixels = np.array(image.convert("RGBA"), dtype=np.uint8)
    # Skin must pass the material's alpha test; hair uses alpha for cutout.
    if pixels[:1024, :, 3].min() < 15:
        raise ValueError(f"{path}: skin alpha falls below the material cutout threshold")
    return pixels, data[128:]


def build_arivus_hoxton_mod(
    suit_unit_dir: Path,
    out_zip_paths: list[Path],
    *,
    parts: dict[str, dict],
    prefix: str = "Arivus over Hoxton v2",
    close_neck: bool = False,
) -> None:
    """Build the Arivus head replacement over Old Hoxton from pre-placed Diesel-space parts.

    Old Hoxton is one of the suit heisters: his head is the `g_head_old_hoxton`
    drawable inside the shared `npc_criminals_suit_1` model (heist + menu), and
    the Safe House rides `npc_criminals_suit_chill.model`. The pack replaces that
    drawable and overrides the four `shared_textures/old_hoxton_head[_p_]df/_nm`
    textures with the supplied 2048 Arivus atlas and a flat normal map.

    ``parts`` is a ``{"head": atom0_mesh, "hair": atom1_mesh}`` pair of Diesel-space
    meshes with "verts"/"normals"/"uvs"/"tris", already cut, placed, and UV-mapped
    onto the 2048 atlas (`tools/build_arivus_v2_mod.py`).

    Note the two skin palettes: `npc_criminals_suit_1.model` / `npc_criminals_suit_menu_1.model`
    list `[Spine2, Neck, Head]` (`bone_offset=0`), whereas `npc_criminals_suit_chill.model`
    lists `[Hips, Spine2, Neck, Head]` (`bone_offset=1`).
    """
    head_df_atlas, head_df_base = load_arivus_diffuse()

    head_nm_atlas = np.zeros((2048, 2048, 4), dtype=np.uint8)
    head_nm_atlas[:, :] = [255, 128, 0, 128]

    def suit_bytes(name: str) -> bytes:
        p = _find_named(suit_unit_dir, name)
        if p is None:
            raise FileNotFoundError(f"{name} missing from the npc_criminals_suit_1 reference")
        return p.read_bytes()

    atom0_mesh = {key: np.array(value) for key, value in parts["head"].items()}
    atom1_mesh = {key: np.array(value) for key, value in parts["hair"].items()}
    if close_neck:
        welded = deduplicate_mesh(atom0_mesh["verts"], atom0_mesh["normals"],
                                  atom0_mesh["uvs"], atom0_mesh["tris"])
        neck_skirt = extend_neck_into_collar(*welded)
        atom0_mesh = {"verts": neck_skirt[0], "normals": neck_skirt[1],
                      "uvs": neck_skirt[2], "tris": neck_skirt[3]}
    packed_suit_head = _prepare_combined_head_arrays(
        atom0_mesh,
        atom1_mesh,
        bone_offset=0,  # suit_1 / suit_menu_1 SkinBones: [Spine2, Neck, Head]
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
    )
    packed_chill_head = _prepare_combined_head_arrays(
        atom0_mesh,
        atom1_mesh,
        bone_offset=1,  # suit_chill SkinBones: [Hips, Spine2, Neck, Head]
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
    )

    icon_dds = edited_icon_dds("Arivus_over_Hoxton_v2.dds")   # D141: the owner's edited menu icon
    head_df_dds = encode_cutout_head_df_dds(head_df_atlas, base_payload=head_df_base)
    head_nm_dds = encode_rgba_dds(head_nm_atlas)

    def patch_suit_model(model_bytes: bytes, packed_head: dict) -> bytes:
        return patch_female_heister_model(
            model_bytes,
            head_drawables=["g_head_old_hoxton"],
            collapse_drawables=[],
            head_mat_name="mtr_head",
            hair_mat_name="mtr_hair",
            packed_head=packed_head,
        )

    suit_model = patch_suit_model(suit_bytes(f"{SUIT_UNIT_STEM}.model"), packed_suit_head)
    suit_menu_model = patch_suit_model(suit_bytes(f"{SUIT_MENU_STEM}.model"), packed_suit_head)

    fps_zip = ROOT / "references" / "templates" / "Heister - FPS Gloves in TPS 2.zip"
    with zipfile.ZipFile(fps_zip) as zf:
        chill_model = patch_suit_model(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{CHILL_UNIT_DIR}/npc_criminals_suit_chill.model"),
            packed_chill_head,
        )
        chill_mtr = patch_old_hoxton_material_config(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{CHILL_UNIT_DIR}/mtr_old_hoxton.material_config")
        )

    files: dict[str, bytes] = {
        f"{prefix}/{OLD_HOXTON_ICON_PATH}": icon_dds,
        f"{prefix}/{SUIT_UNIT_DIR}/{SUIT_UNIT_STEM}.model": suit_model,
        f"{prefix}/{SUIT_UNIT_DIR}/{SUIT_MENU_STEM}.model": suit_menu_model,
        f"{prefix}/{CHILL_UNIT_DIR}/npc_criminals_suit_chill.model": chill_model,
        f"{prefix}/{CHILL_UNIT_DIR}/mtr_old_hoxton.material_config": chill_mtr,
    }
    for cfg in sorted(suit_unit_dir.rglob("mtr_old_hoxton*.material_config")):
        files[f"{prefix}/{SUIT_UNIT_DIR}/{cfg.name}"] = patch_old_hoxton_material_config(cfg.read_bytes())
    for obj_name in (f"{SUIT_UNIT_STEM}.object", f"{SUIT_MENU_STEM}.object"):
        obj = _find_named(suit_unit_dir, obj_name)
        if obj is not None:
            files[f"{prefix}/{SUIT_UNIT_DIR}/{obj_name}"] = obj.read_bytes()
    for stem in ("old_hoxton_head_p_df", "old_hoxton_head_p_nm", "old_hoxton_head_df", "old_hoxton_head_nm"):
        payload = head_df_dds if stem.endswith("_df") else head_nm_dds
        files[f"{prefix}/{OLD_HOXTON_TEX_DIR}/{stem}.texture"] = payload
    write_deterministic_zip(files, out_zip_paths)
