#!/usr/bin/env python3
"""Build PAYDAY 2 `mod_overrides` head-replacement mods (`Miranda_L4D2_over_Hila`, `Geralt_over_Rust`)
and share the Old Hoxton suit-head packager used by `tools/build_arivus_v2_mod.py`.

The head geometry, atlases and portrait icons these packs share are assembled
from the L4D2 outfit build, `build/pd2-las/Miranda_LAS.zip`, which
`tools/pd2-las/build_models.py` writes on demand — the LAS pack that used to ship
that model was retired on 2026-11-28 (D104); the over Joy/Clover/Bonnie/Sydney
variants the same code used to emit are retired, and so is the ME2 Romance head it
wrote for Hila, once the Romance line went (D83).

1. Hila (`npc_criminals_ecp_female`, from `references/templates/npc_criminals_ecp_female.7z`; no Safe House unit):
   - `dist/Miranda/Miranda_L4D2_over_Hila.zip` (+ `.sha256`)
   This is the one Miranda pack whose eye quadrant is the user's `references/textures/EYE_Diff.png`.
2. Rust (`npc_criminals_punk` + Safe House `npc_criminal_punk_chill`, from `references/characters/Geralt.7z`):
   - `dist/Geralt/Geralt_over_Rust.zip` (+ `.sha256`)

Old Hoxton's `Arivus_over_Hoxton_v2.zip` calls `build_arivus_hoxton_mod` from
`tools/build_arivus_v2_mod.py` (`heads_v2`); the earlier Random4 `.dff` v1 pack and its
`1581859199_135363.rar` source archive are retired.

The character icon's 128-byte DDS header is the tracked
`references/textures/icon_header_128x128_bgra8.dds` (written once by
`tools/extract_icon_header.py` from a reference icon), not a read of that archive.

All packages use fixed `2020-01-01 00:00:00` zip timestamps so builds are byte-reproducible.
"""
from __future__ import annotations

import io
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path
import sys as _dist_sys
_dist_sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))
from dist_paths import dist_path  # noqa: E402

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
import determinism  # noqa: E402
import diesel_model as dm  # noqa: E402
import las_outfit_pack  # noqa: E402
import me2_dae  # noqa: E402
import source_model as sm  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402
import vtf as vtf_mod  # noqa: E402


#: The 128-byte DDS header the character icons are written under: the uncompressed BGRA8
#: 128x128 header of the reference Joy icon, which the retired `Ada Wong over Joy.7z`
#: carried and `tools/extract_icon_header.py` wrote out, so the packs no longer read that
#: 11.7 MB archive for 128 bytes. The icon payload itself is always drawn here.
ICON_HEADER = ROOT / "references" / "textures" / "icon_header_128x128_bgra8.dds"

CLOVER_UNIT_DIR = "units/payday2/characters/npc_criminal_female_1"
CLOVER_TEX_DIR = "units/payday2/characters/shared_textures"
CLOVER_ICON_PATH = "guis/dlcs/character_pack_clover/textures/pd2/blackmarket/icons/characters/female_1.texture"

BONNIE_UNIT_DIR = "units/pd2_dlc_bonnie/characters/npc_criminal_bonnie"
BONNIE_ICON_PATH = "guis/dlcs/character_pack_bonnie/textures/pd2/blackmarket/icons/characters/bonnie.texture"

SYDNEY_UNIT_DIR = "units/pd2_dlc_opera/characters/npc_criminals_fem_3"
SYDNEY_ICON_PATH = "guis/dlcs/opera/textures/pd2/blackmarket/icons/characters/sydney.texture"

WILD_UNIT_DIR = "units/pd2_dlc_wild/characters/npc_criminals_wild_1"
WILD_ICON_PATH = "guis/dlcs/wild/textures/pd2/blackmarket/icons/characters/wild.texture"

CHILL_UNIT_DIR = "units/pd2_dlc_chill/characters/shared_character"
FPS_GLOVES_ZIP_PREFIX = "Heister - FPS Gloves in TPS/Heister - FPS Gloves in TPS/"
SUIT_UNIT_DIR = "units/payday2/characters/npc_criminals_suit_1"
SUIT_UNIT_STEM = "npc_criminals_suit_1"
#: the menu model's stem is its own (npc_criminals_suit_menu_1), not <stem>_menu
SUIT_MENU_STEM = "npc_criminals_suit_menu_1"
OLD_HOXTON_ICON_PATH = "guis/textures/pd2/blackmarket/icons/characters/old_hoxton.texture"
OLD_HOXTON_TEX_DIR = "units/payday2/characters/shared_textures"
#: Supplied 1024x1024 DXT5 Geralt face maps (painted beard & moustache diffuse + PD2 normal relief).
GERALT_HEAD_DF = ROOT / "references" / "textures" / "geralt_head_df.dds"
GERALT_HEAD_NM = ROOT / "references" / "textures" / "geralt_head_nm.dds"
# The supplied DDS is an edited Arivus atlas (not vanilla Hoxton UVs).
# `old_hoxton_head_df.dds` is the 2026-11-28 upload: it supersedes the
# `old_hoxton_head_df(1).dds` retouch, repainting 73,493 texels (1.75%) inside
# one face box (x 171-851, y 328-734) and leaving every other texel, and the
# whole alpha cutout, untouched. Same single-level 2048x2048 BC3 layout, so the
# builder still ships its base blocks byte for byte; the earlier bytes stay in
# git. Note the name: the *first* edit once carried this filename and was
# removed on 2026-11-26, but this is a different file (sha256 c1397b75...).
ARIVUS_DIFFUSE = ROOT / "references" / "textures" / "old_hoxton_head_df.dds"

# Hila (the H3H3 collaboration heister, DLC folder `ecp`) is not one of the units in the FPS-gloves
# archive: her heist + menu models, objects and material configs ship in her own reference 7z.
HILA_ARCHIVE = "references/templates/npc_criminals_ecp_female.7z"
HILA_DIR = "npc_criminals_ecp_female"
HILA_UNIT_STEM = "npc_criminal_ecp_female"
HILA_UNIT_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
HILA_ICON_PATH = "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture"
#: the supplied eyeball diffuse; magnified about its centre so the iris lands at the radius the
#: synthesized eye uses (r 0.156 of the quadrant in u,v, inside the 0.174 gloss iris disc, an
#: ~11.7 mm iris in a ~30 mm palpebral opening). The factor is measured off the source, not
#: guessed: the 2026-11-15 repaint draws its iris 1.38x larger than the first diffuse, so the
#: factor went 2.8 -> 2.03 to keep the same iris in game (D43).
HILA_EYE_SOURCE = "references/textures/EYE_Diff.png"
HILA_EYE_ZOOM = 2.03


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


def ensure_me2_extracted(tmp_dir: Path) -> Path:
    archive = ROOT / "references" / "characters" / "PC _ Computer - Mass Effect 2 - Non-Playable Characters - Miranda Lawson (Romance).zip"
    dae = "Miranda Lawson (Romance) - Adjusted Version.dae"
    if (tmp_dir / dae).is_file() and archive_cache.current(archive, tmp_dir):
        return tmp_dir

    def unpack(path: Path) -> None:
        with zipfile.ZipFile(archive) as source:
            source.extractall(path)
        nested = path / "Miranda Lawson (Romance)"
        if nested.is_dir():
            for member in nested.iterdir():
                target = path / member.name
                if not target.exists():
                    member.rename(target)

    archive_cache.refresh(archive, tmp_dir, unpack, (dae,))
    return tmp_dir


def ensure_hila_extracted(tmp_dir: Path) -> Path:
    _ensure_7z(tmp_dir, ROOT / HILA_ARCHIVE, Path(HILA_DIR) / f"{HILA_UNIT_STEM}.model")
    return tmp_dir / HILA_DIR


def ensure_geralt_extracted(tmp_dir: Path) -> Path:
    geralt = Path("1259069870")
    _ensure_7z(tmp_dir, ROOT / "references" / "characters" / "Geralt.7z", geralt / "models/survivors/survivor_gambler.mdl")
    return tmp_dir / geralt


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


def neck_skin_uv_island_mask(uv_img: np.ndarray, tris: np.ndarray | None = None) -> np.ndarray:
    """Select the exact Scalp_Diff neck-skin UV island (u in [0.005, 0.743], v_img in [0.737, 0.995])."""
    if tris is not None and len(tris) > 0:
        rounded = np.round(uv_img * 1000.0).astype(np.int64)
        _, inv = np.unique(rounded, axis=0, return_inverse=True)
        parent = list(range(int(inv.max()) + 1))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for a, b, c in tris:
            ra, rb, rc = find(int(inv[a])), find(int(inv[b])), find(int(inv[c]))
            parent[rb] = ra
            parent[rc] = ra
        roots = np.array([find(int(inv[i])) for i in range(len(uv_img))])
        seed_mask = (uv_img[:, 0] < 0.45) & (uv_img[:, 1] > 0.85)
        seed_roots = set(roots[seed_mask].tolist())
        return np.isin(roots, list(seed_roots))
    return (uv_img[:, 0] < 0.75) & (uv_img[:, 1] > 0.82)


def tuck_hair_for_joy_hood(
    p: np.ndarray, uv_img: np.ndarray | None = None, tris: np.ndarray | None = None
) -> np.ndarray:
    """Smoothly tuck lower hair inside Joy's collar while keeping low front locks behind the throat skin."""
    p = p.copy()
    is_hair = np.ones(len(p), dtype=bool)
    if uv_img is not None:
        is_hair = ~neck_skin_uv_island_mask(uv_img, tris)
    if not is_hair.any():
        return p
    zh, yh, xh = p[is_hair, 2], p[is_hair, 1], p[is_hair, 0]
    wz = np.clip((163.8 - zh) / 7.5, 0.0, 1.0)
    if (wz > 0).any():
        dx, dy = xh - 0.0, yh - 2.0
        r = np.hypot(dx, dy) + 1e-6
        r_target = np.minimum(r, 4.8 + (1.0 - wz) * 2.4)
        scale_r = (r * (1.0 - wz) + r_target * wz) / r
        x_new = dx * scale_r
        y_new = 2.0 + dy * scale_r
        w_front_tuck = np.clip((164.0 - zh) / 2.2, 0.0, 1.0)
        y_max_allowed = 4.2 * (1.0 - 0.3 * wz)
        y_new = y_new * (1.0 - w_front_tuck) + np.minimum(y_new, y_max_allowed) * w_front_tuck
        p[is_hair, 0] = x_new
        p[is_hair, 1] = y_new
    return p


def extend_scalp_neck_skin_into_collar(
    p: np.ndarray,
    uv_img: np.ndarray,
    z_drop: float = 3.8,
    y_push: float = 2.2,
    tris: np.ndarray | None = None,
) -> np.ndarray:
    """Smoothly extend the bottom rim of the Scalp_Diff neck-skin cylinder
    down into Joy's collar channel (z ~ 153cm, y ~ 9.2..10.4cm) so the entire throat is a single
    seamless mesh with zero horizontal seam."""
    p = p.copy()
    is_neck_skin = neck_skin_uv_island_mask(uv_img, tris)
    if not is_neck_skin.any():
        return p
    z = p[is_neck_skin, 2]
    y = p[is_neck_skin, 1]
    x = p[is_neck_skin, 0]

    w_bot = np.clip((161.0 - z) / 4.2, 0.0, 1.0)
    w_front = np.clip((y - 3.5) / 3.0, 0.0, 1.0)

    z_new = z - z_drop * (w_bot ** 1.15)
    y_new = y + y_push * w_bot * w_front

    # Keep lower rim strictly inside Joy's outer collar (y <= 10.6, |x| <= 6.2)
    low = z_new < 156.0
    if low.any():
        t_z = np.clip((156.0 - z_new[low]) / 4.5, 0.0, 1.0)
        y_cap = 10.5 + (1.0 - t_z) * 1.5
        y_new[low] = np.minimum(y_new[low], y_cap)
        x_cap = 6.0 + (1.0 - t_z) * 2.2
        x[low] = np.clip(x[low], -x_cap, x_cap)

    p[is_neck_skin, 0] = x
    p[is_neck_skin, 1] = y_new
    p[is_neck_skin, 2] = z_new
    return p


def shape_neck_and_hair_for_suit_collar(
    p: np.ndarray,
    uv_img: np.ndarray,
    z_drop: float = 5.4,
    y_push: float = 3.0,
    x_flare: float = 0.28,
    tris: np.ndarray | None = None,
) -> np.ndarray:
    """Shape the Scalp_Diff neck-skin cylinder and lower hair for Clover, Bonnie, and Sydney's suit collars."""
    p = p.copy()
    is_neck_skin = neck_skin_uv_island_mask(uv_img, tris)
    if is_neck_skin.any():
        z = p[is_neck_skin, 2]
        y = p[is_neck_skin, 1]
        x = p[is_neck_skin, 0]

        w_bot = np.clip((162.0 - z) / 4.5, 0.0, 1.0)
        w_front = np.clip((y - 1.0) / 4.5, 0.0, 1.0)
        w_side = np.clip((np.abs(x) - 1.5) / 3.5, 0.0, 1.0)

        extra_side_drop = 2.0 * w_side * w_bot
        z_new = z - (z_drop * (w_bot ** 1.1) + extra_side_drop)
        y_new = y + y_push * w_bot * w_front
        x_new = x * (1.0 + x_flare * w_bot)

        low = z_new < 157.0
        if low.any():
            t_z = np.clip((157.0 - z_new[low]) / 5.5, 0.0, 1.0)
            y_cap = 10.8 + (1.0 - t_z) * 1.0
            y_new[low] = np.minimum(y_new[low], y_cap)
            y_new[low] = np.maximum(y_new[low], -1.6 - (1.0 - t_z) * 0.6)
            x_cap = 7.2 + (1.0 - t_z) * 0.8
            x_new[low] = np.clip(x_new[low], -x_cap, x_cap)

        p[is_neck_skin, 0] = x_new
        p[is_neck_skin, 1] = y_new
        p[is_neck_skin, 2] = z_new

    is_hair = ~is_neck_skin
    if is_hair.any():
        zh, yh, xh = p[is_hair, 2], p[is_hair, 1], p[is_hair, 0]
        wz = np.clip((163.8 - zh) / 7.5, 0.0, 1.0)
        dx, dy = xh - 0.0, yh - 2.0
        r = np.hypot(dx, dy) + 1e-6
        r_target = np.minimum(r, 4.6 + (1.0 - wz) * 2.4)
        scale_r = (r * (1.0 - wz) + r_target * wz) / r
        x_new = dx * scale_r
        y_new = 2.0 + dy * scale_r
        w_front_tuck = np.clip((164.0 - zh) / 2.2, 0.0, 1.0)
        y_max_allowed = 4.2 * (1.0 - 0.3 * wz)
        y_new = y_new * (1.0 - w_front_tuck) + np.minimum(y_new, y_max_allowed) * w_front_tuck
        p[is_hair, 0] = x_new
        p[is_hair, 1] = y_new
    return p


NECK_SKIRT_MAX_Z = 156.0   # rim edges below this are the neck sheet's open bottom
NECK_SKIRT_DROP_CM = 6.5   # how far the new ring dives below that rim
NECK_SKIRT_TUCK = 0.88     # radial scale of the new ring about the neck axis
NECK_SKIRT_FORWARD_CM = 0.5  # and this far towards +y, the character's front

# L4D2 Zoey's head stands on an upright neck (recessed eyeball hemisphere centre at y ~ 12.00 cm,
# cornea apex at y ~ 13.58 cm, z ~ 174.72 cm), whereas PAYDAY 2's female heister rig (Joy/Hila)
# leans `Neck -> Head` forward by +22.25° with cornea apex at y = 17.00..17.43 cm behind `a_head`
# eyewear and the face pitched forward by +10.5°. Mapping eyeball centre (12.00, 174.72) to
# (15.70, 173.80) places Miranda's cornea apex at y = 17.29 cm (strictly between Joy 17.00 and
# Hila 17.43) and aligns brow, nose, lips, chin, and throat with Joy/Hila without poking through
# sunglasses/masks. Rational half-angle tan(10.5° / 2) gives exact orthogonal `(cos, sin)` with
# IEEE-754 arithmetic only (no libm sin/cos drift).
L4D2_POSTURE_HALF_TAN = 0.09188709102124269  # tan(5.25 deg) -> +10.5 deg forward pitch
L4D2_SRC_EYE_YZ = (12.00, 174.72)
L4D2_TGT_EYE_YZ = (15.70, 173.80)
L4D2_POSTURE_BLEND_Z = (156.0, 163.2)  # 0 at collar rim/skirt (z<=156.0), 1 on head/seam (z>=163.2)
L4D2_THROAT_ARCH_CM = 0.90

#: Geralt's beard quadrant is the tracked diffuse times this gain. The supplied art is near-white
#: (mean 164) and reads as frost under PD2's lighting. D109 shipped 0.65 (mean 104); the owner's
#: in-game screenshots of that build (2026-11-29) still read "silver grains", so D112 ships 0.45
#: (mean ~72) — one constant, revertible.
BEARD_RGB_GAIN = 0.45

#: Geralt's hair quadrant (D111, re-cut D112). The supplied strand art is nearly flat and bright
#: (max-channel p1/p99 ~33/192, median ~163): under the old flat 0.86 it sat at 138-165, so the crests
#: clipped to white under the game's key light and the strands had no dark separation to read against
#: ("white foil"). The levels remap anchors the art's own percentiles and sinks the whole curve far
#: down: crests land at OUT_HI, troughs on OUT_LO, keeping per-texel hue and chroma ratios.
#: D112 (in-game screenshots, 2026-11-29): D111's OUT_HI 156 was far too hot — the game renders this
#: tile near-white against a mid-dark skin. The remap now sinks the tile into the 4..108 band
#: (mean ~58), in line with how dark Rust's own painted face plays.
HAIR_LEVELS_LO = 30.0  # the art's low anchor (its p1); below it the texels land on OUT_LO
HAIR_LEVELS_HI = 195.0  # the art's high anchor (its p99); above it the texels land on OUT_HI
HAIR_LEVELS_OUT_LO = 4.0
HAIR_LEVELS_OUT_HI = 108.0
HAIR_LEVELS_GAMMA = 1.35  # the mid-tone curve: the troughs fall faster than the crests


def geralt_hair_levels(rgb: np.ndarray) -> np.ndarray:
    """Levels remap of the Geralt hair card's RGB (D111).

    Maps the lowest anchor onto ``HAIR_LEVELS_OUT_LO`` and the highest onto
    ``HAIR_LEVELS_OUT_HI`` with a gamma curve through the mids, applied per texel
    as one scalar on the whole RGB triple: hue and per-texel chroma ratios are
    preserved exactly. Alpha is not touched.
    """
    arr = np.asarray(rgb, dtype=np.float64)
    m = arr.max(axis=2)
    span_in = HAIR_LEVELS_HI - HAIR_LEVELS_LO
    span_out = HAIR_LEVELS_OUT_HI - HAIR_LEVELS_OUT_LO
    t = np.clip((m - HAIR_LEVELS_LO) / span_in, 0.0, 1.0)
    f = (t ** HAIR_LEVELS_GAMMA) * span_out + HAIR_LEVELS_OUT_LO
    scale = np.where(m > 0.0, f / np.maximum(m, 1e-8), 0.0)
    return determinism.rounded(arr * scale[..., None], "the hair card of a Geralt head").astype(np.uint8)
L4D2_HAIR_THROAT_CLEAR_CM = 1.55

# D105: the eyewear is vanilla `a_head` on Hila's own rig, so the head has to meet it. Two
# measured corrections from the 2026-11-28 in-game screenshots (the third over-Hila report):
#   * the eye line sat 1.23 cm below Hila's (lashes z 172.27-174.24 vs her 173.53-175.45), so the
#     lenses centred under the pupils and the chin sat close to the collar. Raise the whole head
#     group on the neck by 1.25 cm; the raise fades out by the crown so the D86 hat clearance
#     stays where it was validated and the collar rim (z <= 156) still hides the skirt.
#   * the temple/jaw curtain stood up to 2.6 cm wider than Hila's own silhouette (|x| 11.75 at
#     z 171 vs her 9.11), so the eyewear arms vanished inside the hair and the frames read as
#     floating. Squeeze the silhouette into her measured head+hair envelope instead of flooring
#     the hair outward past the arms.
L4D2_HEAD_RAISE_CM = 1.25
L4D2_HEAD_RAISE_FADE_Z = (177.0, 184.0)  # full raise below 177.0, none from 184.0 up
L4D2_SIDE_SQUEEZE_MARGIN_CM = 0.15  # sit just outside her own silhouette
L4D2_SIDE_SQUEEZE_FLOOR_CM = 8.60  # behind the jaw her head is only 3.7 cm wide - never pinch below this
L4D2_SIDE_SQUEEZE_FLOOR_Y = (2.0, 5.0)  # the floor holds behind the jaw and is gone in front of the ear
L4D2_SIDE_SQUEEZE_KEEP = 0.15  # compress, don't flatten: the outer 85 % of the excess goes
L4D2_SIDE_SQUEEZE_GATE_X = (7.0, 7.6)  # the face shell ends at 6.68, so only hair and the ear rim move
L4D2_SIDE_SQUEEZE_SOFT_CM = 0.3  # how softly the ceiling bites
L4D2_SIDE_SMOOTH_PASSES = 1  # extra 5-tap blurs on her silhouette: the ceiling's slope is a shear
L4D2_SIDE_SQUEEZE_GATE_Z = (161.0, 163.0, 178.0, 180.0)  # the eyewear arm's own band is z 164.5-179.5
#: D106: edge-relax iterations on the squeeze's displacement field (see
#: :func:`relax_hair_clearance_creases`); 0 turns the relaxer off.
L4D2_HAIR_RELAX_ITERATIONS = 16


def _l4d2_posture_cos_sin(half_tan: float = L4D2_POSTURE_HALF_TAN) -> tuple[float, float]:
    t2 = half_tan * half_tan
    denom = 1.0 + t2
    return (1.0 - t2) / denom, (2.0 * half_tan) / denom


def rigid_l4d2_head_posture(
    positions: np.ndarray,
    normals: np.ndarray,
    *,
    src_eye_yz: tuple[float, float] = L4D2_SRC_EYE_YZ,
    tgt_eye_yz: tuple[float, float] = L4D2_TGT_EYE_YZ,
    half_tan: float = L4D2_POSTURE_HALF_TAN,
) -> tuple[np.ndarray, np.ndarray]:
    """Apply the rigid forward pitch + eye-socket alignment from L4D2 bind pose to PD2 female heister posture."""
    c, s = _l4d2_posture_cos_sin(half_tan)
    src_y, src_z = src_eye_yz
    tgt_y, tgt_z = tgt_eye_yz

    p = np.asarray(positions, dtype=np.float64)
    p_out = p.copy()
    dy = p[:, 1] - src_y
    dz = p[:, 2] - src_z
    p_out[:, 1] = tgt_y + dy * c + dz * s
    p_out[:, 2] = tgt_z - dy * s + dz * c

    n = np.asarray(normals, dtype=np.float64)
    n_out = n.copy()
    ny, nz = n[:, 1], n[:, 2]
    n_out[:, 1] = ny * c + nz * s
    n_out[:, 2] = -ny * s + nz * c
    return p_out.astype(np.float32), n_out.astype(np.float32)



def _catmull_sample(grid: np.ndarray, a: np.ndarray, b: np.ndarray
                    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Bicubic (Catmull-Rom) sample of ``grid[row=b, col=a]`` and its two slopes.

    Row/column coordinates are in grid-index units. Only +, *, / enter, so the
    bytes do not depend on the machine's libm (D26).
    """
    def _weights(t):
        t2 = t * t
        t3 = t2 * t
        w0 = -0.5 * t3 + t2 - 0.5 * t
        w1 = 1.5 * t3 - 2.5 * t2 + 1.0
        w2 = -1.5 * t3 + 2.0 * t2 + 0.5 * t
        w3 = 0.5 * t3 - 0.5 * t2
        d0 = -1.5 * t2 + 2.0 * t - 0.5
        d1 = 4.5 * t2 - 5.0 * t
        d2 = -4.5 * t2 + 4.0 * t + 0.5
        d3 = 1.5 * t2 - t
        return (w0, w1, w2, w3), (d0, d1, d2, d3)

    rows, cols = grid.shape
    fa = np.clip(a, 1.0, cols - 3.0)
    fb = np.clip(b, 1.0, rows - 3.0)
    ia = np.floor(fa - 1.0).astype(np.int64)
    ib = np.floor(fb - 1.0).astype(np.int64)
    ta = fa - 1.0 - ia
    tb = fb - 1.0 - ib
    (wa, dwa), (wb, dwb) = _weights(ta), _weights(tb)
    val = np.zeros_like(fa)
    da = np.zeros_like(fa)
    db = np.zeros_like(fa)
    for m in range(4):
        for k in range(4):
            g = grid[ib + m, ia + k]
            val += wb[m] * wa[k] * g
            da += wb[m] * dwa[k] * g
            db += dwb[m] * wa[k] * g
    return val, da, db


def _blur_grid(grid: np.ndarray, passes: int) -> np.ndarray:
    """The same 5-tap separable blur `_smooth_grid` ends with, applied `passes` times."""
    kernel = np.array([1.0, 4.0, 6.0, 4.0, 1.0]) / 16.0
    out = grid
    for _ in range(passes):
        tmp = np.empty_like(out)
        for r in range(out.shape[0]):
            tmp[r] = np.convolve(out[r], kernel, mode="same")
        nxt = np.empty_like(out)
        for c in range(out.shape[1]):
            nxt[:, c] = np.convolve(tmp[:, c], kernel, mode="same")
        out = nxt
    return out


def _smooth_grid(values: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Fill invalid cells from the nearest valid cell, then a 5-tap separable blur."""
    filled = values.copy()
    if not valid.all():
        flat = np.where(valid.ravel())[0]
        for r in range(values.shape[0]):
            for c in range(values.shape[1]):
                if not valid[r, c]:
                    if flat.size:
                        # nearest valid by index distance in the flattened grid
                        dist = np.abs(flat - (r * values.shape[1] + c))
                        filled[r, c] = values.ravel()[flat[int(np.argmin(dist))]]
    kernel = np.array([1.0, 4.0, 6.0, 4.0, 1.0]) / 16.0
    tmp = np.empty_like(filled)
    for r in range(filled.shape[0]):
        tmp[r] = np.convolve(filled[r], kernel, mode="same")
    out = np.empty_like(filled)
    for c in range(filled.shape[1]):
        out[:, c] = np.convolve(tmp[:, c], kernel, mode="same")
    return out


_HILA_ENVELOPES: dict | None = None


def hila_accessory_envelopes() -> dict:
    """Vanilla Hila's accessory envelopes, as two smoothed grids with slopes.

    Every `a_head` accessory was authored to sit on Hila's own head, so her head
    is the offline stand-in for the missing accessory meshes: her front surface
    bounds where eyewear frames may reach (face may not poke past it), and her
    side silhouette bounds how wide the head may be where the eyewear arm rides
    (D105: the curtain has to stop at her profile so the arm stays outside it).
    ``front`` is max-y of her head+hair per (|x|, z); ``side`` is max-|x| of her
    head+hair per (y, z).
    """
    global _HILA_ENVELOPES
    if _HILA_ENVELOPES is not None:
        return _HILA_ENVELOPES
    hila_dir = ensure_hila_extracted(EXTRACT_DIR / "ecp_female")
    mf = dm.ModelFile.read((hila_dir / f"{HILA_UNIT_STEM}.model").read_bytes())

    def _verts(name: str) -> np.ndarray:
        h = dm.hash64(name)
        for s in mf.by_type(dm.MODEL_DATA):
            md = dm.decode_model_data(s.payload)
            if md.get("name_hash") == h:
                pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
                geo = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
                return np.asarray(geo["verts"], dtype=np.float64)
        raise ValueError(f"{HILA_UNIT_STEM}.model: no drawable {name}")

    head = _verts("g_head")
    hair = _verts("g_hair_mask_off")
    both = np.vstack([head, hair])

    def _cell_max(points: np.ndarray, u_of, z_of, value_of, u_grid, z_grid, half=1.0):
        vals = np.full((len(z_grid), len(u_grid)), np.nan)
        u_pts = u_of(points)
        z_pts = z_of(points)
        v_pts = value_of(points)
        for iz, zc in enumerate(z_grid):
            zm = (z_pts >= zc - half) & (z_pts < zc + half)
            for iu, uc in enumerate(u_grid):
                m = zm & (u_pts >= uc - half) & (u_pts < uc + half)
                if m.any():
                    vals[iz, iu] = v_pts[m].max()
        valid = ~np.isnan(vals)
        return _smooth_grid(np.where(valid, vals, 0.0), valid), valid

    # front: rows z, cols |x| mirrored to [-12, 12] so the slope at x = 0 is 0
    u_front = np.arange(-12.0, 12.0 + 1e-9, 0.5)
    z_front = np.arange(160.0, 190.0 + 1e-9, 0.5)
    front_vals = np.full((len(z_front), len(u_front)), np.nan)
    u_pts = np.abs(both[:, 0])
    for iz, zc in enumerate(z_front):
        zm = (both[:, 2] >= zc - 1.0) & (both[:, 2] < zc + 1.0) & (both[:, 1] > 6.0)
        for iu, uc in enumerate(u_front):
            m = zm & (u_pts >= abs(uc) - 1.0) & (u_pts < abs(uc) + 1.0)
            if m.any():
                front_vals[iz, iu] = both[m, 1].max()
    front_valid = ~np.isnan(front_vals)
    front_grid = _smooth_grid(np.where(front_valid, front_vals, 0.0), front_valid)

    # side: rows z, cols y
    y_side = np.arange(-3.0, 20.0 + 1e-9, 0.5)
    z_side = np.arange(155.0, 190.0 + 1e-9, 0.5)
    side_grid, _ = _cell_max(both, lambda v: v[:, 1], lambda v: v[:, 2],
                             lambda v: np.abs(v[:, 0]), y_side, z_side)
    side_grid = _blur_grid(side_grid, L4D2_SIDE_SMOOTH_PASSES)
    _HILA_ENVELOPES = {
        "front_grid": front_grid, "front_u": u_front, "front_z": z_front,
        "side_grid": side_grid, "side_y": y_side, "side_z": z_side,
    }
    return _HILA_ENVELOPES


def _smoothmax_poly(e: np.ndarray, k: float) -> tuple[np.ndarray, np.ndarray]:
    """C1 polynomial smooth ``max(e, 0)`` with compact support, and its slope.

    ``g = 0`` below ``-k``, ``g = e`` above ``+k``; between, ``(e+k)^2 / (4k)``.
    Only +, *, / - no libm - and exactly zero away from the band, so points that
    need no correction are moved by exactly nothing.
    """
    band = np.abs(e) < k
    g = np.where(band, np.maximum(e + k, 0.0) ** 2 / (4.0 * k), np.maximum(e, 0.0))
    dg = np.where(band, np.maximum(e + k, 0.0) / (2.0 * k), (e >= k).astype(np.float64))
    return g, dg


def fit_l4d2_accessory_clearance(
    positions: np.ndarray, normals: np.ndarray, *, fit_envelope: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Fit the tilted head inside the envelope vanilla Hila's accessories were made for.

    Three continuous coordinate-space warps compose (face, scalp, eyes and lashes
    all receive the same function of position, so the welded Face <-> Scalp seam
    and the eyeballs stay together; the collar rim at z <= 156 is untouched):

    1. the D86 trial base - a small whole-head setback and the crown ease down
       and back below Hila's own crown (kept from the earlier trial, it is what
       keeps the throat/collar junction and the crown clearance validated then);
    2. **front-envelope tuck** - face surface in the eyewear band is clamped to
       vanilla Hila's own front envelope + 5 mm, so brow, forehead and cheek sit
       where her face sat behind `a_head` frames (the 2026-11-28 in-game report
       showed the frames cutting Miranda's brow and cheek, which sat 0.3-0.9 cm
       in front of Hila's);
    3. **side squeeze** - every surface wider than Hila's own measured head+hair
       silhouette is compressed back to it (plus 5 mm, keeping a seventh of the
       excess so the hair keeps its layering). D100 floored the hair *outward*
       instead, which buried the eyewear arms: her temple is 9.11 cm wide and
       her arms ride outside that, while Miranda's curtain stood at 11.75. The
       gates start beyond the face shell (|x| 7.0-7.6), so only hair and the
       welded ear rim move; the eye bundle rides stage 1 only.

    No accessory meshes exist offline, so Hila's own measured head is the
    stand-in for them; this is a measured fit to her envelope, not a claim of
    collision-free clearance with every hat or pair of glasses. Normals follow
    the exact inverse transpose of the composed Jacobian (adjugate form, so only
    +, *, / enter the build).
    """
    env = hila_accessory_envelopes()
    p = np.asarray(positions, dtype=np.float64)
    n = np.asarray(normals, dtype=np.float64)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]

    def ramp(lo: float, hi: float):
        t = np.clip((z - lo) / (hi - lo), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t), 6.0 * t * (1.0 - t) / (hi - lo)

    def framp(lo: float, hi: float, v: np.ndarray):
        t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t), 6.0 * t * (1.0 - t) / (hi - lo)

    # ---- 1) base: whole-head setback + crown ease (the validated D86 trial) ----
    w, dw = ramp(159.0, 164.0)
    crown, dcrown = ramp(180.0, 184.0)
    top, dtop = ramp(178.5, 182.5)
    dx_field = -0.04 * x
    dy_field = -0.35 - 0.03 * (y - 15.70)
    top_distance = np.maximum(z - 178.5, 0.0)
    out = p.copy()
    out[:, 0] += w * dx_field
    out[:, 1] += w * dy_field - 0.75 * crown
    out[:, 2] -= 0.10 * top_distance * top
    j1 = np.zeros((len(p), 3, 3))
    j1[:, 0, 0] = 1.0 - 0.04 * w
    j1[:, 0, 2] = dw * dx_field
    j1[:, 1, 1] = 1.0 - 0.03 * w
    j1[:, 1, 2] = dw * dy_field - 0.75 * dcrown
    j1[:, 2, 2] = 1.0 - 0.10 * (top + top_distance * dtop)

    # Every later stage measures against the position the previous stage left,
    # so each stage's Jacobian is exactly the derivative of its own step and the
    # composition cannot fold (a clamp at its ceiling holds, it never reverses).
    absx = np.abs(out[:, 0])
    signx = np.where(out[:, 0] >= 0.0, 1.0, -1.0)

    # ---- 2) front-envelope tuck: face surface behind Hila's own front + 5 mm ----
    # The eye bundle (eyeballs, teeth, lashes) rides the base only: clamping the
    # lashes to the same envelope sheet as the tucked lid would sink them into it,
    # and the pinned cornea apex is the D86 trial's clearance anchor.
    if not fit_envelope:
        # closed-form inverse transpose of the triangular j1, per vertex
        a = j1[:, 0, 0]
        b = j1[:, 1, 1]
        c = j1[:, 1, 2]
        d = j1[:, 2, 2]
        e0 = j1[:, 0, 2]
        nx = n[:, 0] / a
        ny = n[:, 1] / b
        nz = (n[:, 2] - nx * e0 - ny * c) / d
        normal = np.column_stack((nx, ny, nz))
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
        return out.astype(np.float32), normal.astype(np.float32)
    gu, gz = env["front_u"], env["front_z"]
    col = (out[:, 0] - gu[0]) / (gu[1] - gu[0]) + 1.0
    row = (out[:, 2] - gz[0]) / (gz[1] - gz[0]) + 1.0
    t_val, t_da, t_db = _catmull_sample(env["front_grid"], col, row)
    t_x = t_da / (gu[1] - gu[0])
    t_z = t_db / (gz[1] - gz[0])
    wc, dwc = framp(4.8, 3.8, absx)  # 1 on the brow corridor, 0 past |x| 4.8
    z_up, dz_up = ramp(166.5, 168.5)
    # D105: the 1.25 cm head raise moved the brow ridge up to z 179-184, so the corridor's
    # upper fade moved with it (it used to end at 181.5) - otherwise the ridge above the
    # band stayed 1.4 cm in front of Hila's forehead and the frame's top bar cut it again.
    z_dn, dz_dn = ramp(180.5, 183.0)
    wz = z_up * (1.0 - z_dn)
    dwz = dz_up * (1.0 - z_dn) - z_up * dz_dn
    w_tuck = wc * wz
    e = out[:, 1] - (t_val + 0.05)
    g, dg = _smoothmax_poly(e, 0.35)
    out[:, 1] -= w_tuck * g
    j2 = np.tile(np.eye(3), (len(p), 1, 1))
    wt_x = dwc * signx * wz
    wt_z = wc * dwz
    j2[:, 1, 0] = -wt_x * g + w_tuck * dg * t_x
    j2[:, 1, 1] = 1.0 - w_tuck * dg
    j2[:, 1, 2] = -wt_z * g + w_tuck * dg * t_z

    # ---- 3) side squeeze: the curtain stops at Hila's own silhouette ----
    # The arm rides outside Hila's head over her ear and temple, where her own silhouette is
    # |x| 9.11, and her head simply ends behind the jaw (3.7 cm wide there), so the arm tip
    # crosses open space. Miranda's hair curtain stood at 10.6-11.75 in those same cells, so
    # the arms disappeared inside it - the 2026-11-28 report read that as the frames floating
    # with no arms - and the tips glinted through the jaw curtain. Squeeze every surface past
    # her measured profile back to it, keeping a seventh of the excess so the hair keeps its
    # layering instead of collapsing onto one flat sheet. Her jaw gap is too narrow to keep a
    # curtain in, so the ceiling never drops below 8.6 cm; the arms then sit outside the hair
    # exactly where vanilla Hila wears them.
    sy, sz = env["side_y"], env["side_z"]
    col = (out[:, 1] - sy[0]) / (sy[1] - sy[0]) + 1.0
    row = (out[:, 2] - sz[0]) / (sz[1] - sz[0]) + 1.0
    s_val, s_da, s_db = _catmull_sample(env["side_grid"], col, row)
    s_y = s_da / (sy[1] - sy[0])
    s_z = s_db / (sz[1] - sz[0])
    # Her head really does end behind the jaw (3.7 cm), and no curtain can be squeezed into that,
    # so the ceiling is floored there only; in front of the ear (y >= 5) her own profile rules,
    # which is what pulls the curtain back off the temple so the arm has skin to ride on.
    floor = L4D2_SIDE_SQUEEZE_FLOOR_CM * (1.0 - framp(2.0, 5.0, out[:, 1])[0])
    dfloor = -L4D2_SIDE_SQUEEZE_FLOOR_CM * framp(2.0, 5.0, out[:, 1])[1]
    ceiling = np.maximum(s_val, floor) + L4D2_SIDE_SQUEEZE_MARGIN_CM
    s_y = np.where(s_val >= floor, s_y, dfloor)
    wx3, dwx3 = framp(L4D2_SIDE_SQUEEZE_GATE_X[0], L4D2_SIDE_SQUEEZE_GATE_X[1], absx)
    wy3, dwy3 = framp(-0.5, 1.0, out[:, 1])
    wy3 = wy3 * (1.0 - framp(14.0, 15.5, out[:, 1])[0])
    dwy3 = dwy3 * (1.0 - framp(14.0, 15.5, out[:, 1])[0]) \
        - framp(-0.5, 1.0, out[:, 1])[0] * framp(14.0, 15.5, out[:, 1])[1]
    z3_up, dz3_up = ramp(L4D2_SIDE_SQUEEZE_GATE_Z[0], L4D2_SIDE_SQUEEZE_GATE_Z[1])
    z3_dn, dz3_dn = ramp(L4D2_SIDE_SQUEEZE_GATE_Z[2], L4D2_SIDE_SQUEEZE_GATE_Z[3])
    wz3 = z3_up * (1.0 - z3_dn)
    dwz3 = dz3_up * (1.0 - z3_dn) - z3_up * dz3_dn
    w3 = wx3 * wy3 * wz3
    h3, dh3 = _smoothmax_poly(absx - ceiling, L4D2_SIDE_SQUEEZE_SOFT_CM)
    keep = 1.0 - L4D2_SIDE_SQUEEZE_KEEP
    out[:, 0] -= signx * w3 * h3 * keep

    j3 = np.tile(np.eye(3), (len(p), 1, 1))
    # x' = x - sign(x) * w * h * keep with h = max(|x| - ceiling(y, z), 0) and d|x|/dx =
    # sign(x): the weight slope and the clamp slope both enter x, and the ceiling's own y/z
    # slopes pull the point in as it slides along her profile.
    j3[:, 0, 0] = 1.0 - (dwx3 * wy3 * wz3 * h3 + w3 * dh3) * keep
    j3[:, 0, 1] = -signx * (wx3 * dwy3 * wz3 * h3 - w3 * dh3 * s_y) * keep
    j3[:, 0, 2] = -signx * (wx3 * wy3 * dwz3 * h3 - w3 * dh3 * s_z) * keep

    # ---- normals: adjugate of the composed Jacobian, applied to n ----
    jt = j3 @ j2 @ j1
    normal = np.empty_like(n)
    normal[:, 0] = (jt[:, 1, 1] * jt[:, 2, 2] - jt[:, 1, 2] * jt[:, 2, 1]) * n[:, 0] \
        + (jt[:, 1, 2] * jt[:, 2, 0] - jt[:, 1, 0] * jt[:, 2, 2]) * n[:, 1] \
        + (jt[:, 1, 0] * jt[:, 2, 1] - jt[:, 1, 1] * jt[:, 2, 0]) * n[:, 2]
    normal[:, 1] = (jt[:, 0, 2] * jt[:, 2, 1] - jt[:, 0, 1] * jt[:, 2, 2]) * n[:, 0] \
        + (jt[:, 0, 0] * jt[:, 2, 2] - jt[:, 0, 2] * jt[:, 2, 0]) * n[:, 1] \
        + (jt[:, 0, 1] * jt[:, 2, 0] - jt[:, 0, 0] * jt[:, 2, 1]) * n[:, 2]
    normal[:, 2] = (jt[:, 0, 1] * jt[:, 1, 2] - jt[:, 0, 2] * jt[:, 1, 1]) * n[:, 0] \
        + (jt[:, 0, 2] * jt[:, 1, 0] - jt[:, 0, 0] * jt[:, 1, 2]) * n[:, 1] \
        + (jt[:, 0, 0] * jt[:, 1, 1] - jt[:, 0, 1] * jt[:, 1, 0]) * n[:, 2]
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    return out.astype(np.float32), normal.astype(np.float32)


def relax_hair_clearance_creases(
    before: np.ndarray, positions: np.ndarray, normals: np.ndarray,
    tris: np.ndarray, iterations: int = 3, rate: float = 0.6,
) -> tuple[np.ndarray, np.ndarray]:
    """Blur the squeeze's lateral displacement field across the hair sheet (D106).

    The side squeeze maps `|x|` through a clamped map whose slope falls to near zero at
    the ceiling, so neighbouring vertices 2-4 cm apart end up 2-3 mm apart and the
    triangles between them fold: the D105 pack left 41 inverted and 117 >60 deg
    triangles at the temples, which the in-game key light reads as creased, plastered
    hair. The map itself is fine - it is the *slope* that has to be continuous - so this
    relaxes the per-vertex displacement (not the positions) over the mesh edges first and
    only then applies it: the silhouette keeps its mean, the folds go away.

    Normals follow: the warp's inverse-transpose normals were built from the unrelaxed
    slope, so every vertex whose displacement moved by more than 0.2 mm gets its normal
    blended half way to the relaxed sheet's geometric normal (the authored strand
    direction still dominates outside the smoothed band).
    """
    p = np.asarray(positions, dtype=np.float64)
    n = np.asarray(normals, dtype=np.float64)
    b = np.asarray(before, dtype=np.float64)
    disp = b[:, 0] - p[:, 0]  # positive where the squeeze pulled the vertex inward
    moved = np.abs(disp) > 1e-4
    if not moved.any() or iterations <= 0:
        return positions, normals

    t = np.asarray(tris, dtype=np.int64)
    edges = np.vstack((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    nbr_sum = np.zeros(len(p))
    nbr_cnt = np.zeros(len(p))
    # Vertices the warp did not move hold the field at zero, which is what keeps the
    # smoothing from dragging the whole squeezed band inward.
    np.add.at(nbr_sum, edges[:, 0], disp[edges[:, 1]])
    np.add.at(nbr_sum, edges[:, 1], disp[edges[:, 0]])
    np.add.at(nbr_cnt, edges[:, 0], 1.0)
    np.add.at(nbr_cnt, edges[:, 1], 1.0)

    smoothed = disp.copy()
    for _ in range(iterations):
        candidate = (1.0 - rate) * smoothed + rate * nbr_sum / np.maximum(nbr_cnt, 1.0)
        smoothed = np.where(moved, candidate, smoothed)
        nbr_sum = np.zeros(len(p))
        np.add.at(nbr_sum, edges[:, 0], smoothed[edges[:, 1]])
        np.add.at(nbr_sum, edges[:, 1], smoothed[edges[:, 0]])

    change = smoothed - disp
    touched = moved & (np.abs(change) > 2e-4)
    if not touched.any():
        return positions, normals

    out = p.copy()
    out[:, 0] = b[:, 0] - smoothed

    # geometric normals of the relaxed sheet, wound the same way as the authored ones
    a, bb, c = out[t[:, 0]], out[t[:, 1]], out[t[:, 2]]
    face = np.cross(bb - a, c - a)
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    gsum = np.zeros_like(out)
    for k in range(3):
        np.add.at(gsum, t[:, k], face)
    gnorm = gsum / np.maximum(np.linalg.norm(gsum, axis=1, keepdims=True), 1e-12)
    flip = np.einsum("ij,ij->i", gnorm, n) < 0.0
    gnorm[flip] *= -1.0
    mixed = 0.5 * n + 0.5 * gnorm
    mixed /= np.maximum(np.linalg.norm(mixed, axis=1, keepdims=True), 1e-8)
    n_out = np.where(touched[:, None], mixed, n)
    return out.astype(np.float32), n_out.astype(np.float32)


def raise_l4d2_head_on_neck(
    positions: np.ndarray, normals: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Lift the head group on the neck so the eye line meets Hila's (D105).

    The eyewear is vanilla ``a_head``: its lens centres were authored at Hila's
    pupil height, z 174.49 (her lashes span 173.53-175.45). Miranda's lashes sat
    at 172.27-174.24, 1.23 cm low, so her frames centred under the eyes, the top
    rims cut the brow, and her chin sat close to the collar ("maybe just a bit
    longer neck"). One rigid +1.25 cm lift of every head-group vertex puts the
    pupils back on the lens centres and pulls 1.25 cm of the neck sheet out of
    the collar - the neck reads longer without touching the suit, whose body
    drawable is byte-identical to vanilla and whose collar rim still covers the
    skirt (the sheet's lower edge rises to z 144.2, deep inside the torso).

    The lift fades to nothing between z 177 and 184 so the crown, and with it the
    D86 hat clearance, stays where it was validated; the head is a touch shorter
    over the skull, which is what a face sitting 1.2 cm low needed anyway. A
    z-only stretch has an exact inverse transpose, so normals are rescaled rather
    than rebuilt.
    """
    p = np.asarray(positions, dtype=np.float64)
    n = np.asarray(normals, dtype=np.float64)
    z = p[:, 2]
    lo, hi = L4D2_HEAD_RAISE_FADE_Z
    t = np.clip((z - lo) / (hi - lo), 0.0, 1.0)
    fade = t * t * (3.0 - 2.0 * t)
    dfade = 6.0 * t * (1.0 - t) / (hi - lo)
    out = p.copy()
    out[:, 2] += L4D2_HEAD_RAISE_CM * (1.0 - fade)
    stretch = np.maximum(1.0 - L4D2_HEAD_RAISE_CM * dfade, 1e-3)
    normal = n.copy()
    normal[:, 2] /= stretch
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    return out.astype(np.float32), normal.astype(np.float32)


def blend_l4d2_scalp_and_neck_posture(
    p_raw: np.ndarray,
    n_raw: np.ndarray,
    p_skirted: np.ndarray,
    n_skirted: np.ndarray,
    is_neck_skin_raw: np.ndarray,
    *,
    blend_z: tuple[float, float] = L4D2_POSTURE_BLEND_Z,
    throat_arch_cm: float = L4D2_THROAT_ARCH_CM,
    hair_throat_clear_cm: float = L4D2_HAIR_THROAT_CLEAR_CM,
) -> tuple[np.ndarray, np.ndarray]:
    """Lean the L4D2 neck cylinder and hair smoothly from the collar socket into the tilted head.

    Vertices at or below ``blend_z[0]`` (156.0 cm, the collar rim and extruded skirt) stay fixed
    inside the body collar, while vertices at or above ``blend_z[1]`` (163.2 cm, below every
    `Face <-> Scalp` seam vertex at z >= 163.49 cm) receive the exact rigid head transform.
    Interpolating directly between the collar-shaped mesh ``p_skirted`` and ``rigid(p_raw)``
    avoids double-shifting the mid-neck and hair tuck zone, while gently keeping lower side
    hair locks tucked behind the forward-leaning throat silhouette.
    """
    p0 = np.asarray(p_raw, dtype=np.float64)
    n0 = np.asarray(n_raw, dtype=np.float64)
    ps = np.asarray(p_skirted, dtype=np.float64)
    ns = np.asarray(n_skirted, dtype=np.float64)
    n_orig = len(p0)

    p_raw_ext = ps.copy()
    p_raw_ext[:n_orig] = p0
    n_raw_ext = ns.copy()
    n_raw_ext[:n_orig] = n0

    p_rig, n_rig = rigid_l4d2_head_posture(p_raw_ext, n_raw_ext)
    p_rig64 = np.asarray(p_rig, dtype=np.float64)
    n_rig64 = np.asarray(n_rig, dtype=np.float64)

    z_lo, z_hi = blend_z
    z_blend = ps[:, 2].copy()
    z_blend[:n_orig] = np.where(p0[:, 2] >= z_hi, p0[:, 2], 0.5 * (ps[:n_orig, 2] + p0[:, 2]))
    z_blend = np.where(ps[:, 2] <= z_lo, ps[:, 2], z_blend)
    w = smoothstep((z_blend - z_lo) / (z_hi - z_lo))

    p_out = ps * (1.0 - w[:, None]) + p_rig64 * w[:, None]

    is_ns_ext = np.zeros(len(ps), dtype=bool)
    is_ns_ext[: len(is_neck_skin_raw)] = is_neck_skin_raw
    u_phys = np.clip((p_out[:, 2] - 156.5) / (z_hi - 156.5), 0.0, 1.0) * np.where((w > 0.0) & (w < 1.0), 1.0, 0.0)
    w_arch = 4.0 * u_phys * (1.0 - u_phys) * (0.75 + 0.50 * u_phys)
    w_throat = np.clip((ps[:, 1] - 1.5) / 5.0, 0.0, 1.0)
    p_out[is_ns_ext, 1] += throat_arch_cm * w_arch[is_ns_ext] * w_throat[is_ns_ext]

    is_hr = ~is_ns_ext
    if is_hr.any() and hair_throat_clear_cm > 0.0:
        w_hr_band = 4.0 * w[is_hr] * (1.0 - w[is_hr])
        p_out[is_hr, 1] -= hair_throat_clear_cm * w_hr_band * smoothstep((p_out[is_hr, 1] - 4.0) / 5.0)

    n_out = ns * (1.0 - w[:, None]) + n_rig64 * w[:, None]
    n_len = np.sqrt(np.sum(n_out * n_out, axis=1, keepdims=True))
    n_out /= np.maximum(n_len, 1e-8)
    return p_out.astype(np.float32), n_out.astype(np.float32)


def extend_neck_skirt(
    p: np.ndarray,
    n: np.ndarray,
    uv: np.ndarray,
    tris: np.ndarray,
    *,
    max_z: float = NECK_SKIRT_MAX_Z,
    drop: float = NECK_SKIRT_DROP_CM,
    tuck: float = NECK_SKIRT_TUCK,
    forward: float = NECK_SKIRT_FORWARD_CM,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Give the neck sheet a skirt so its open rim ends *inside* the body.

    The head models are cut off at the neck: the neck sheet's outer boundary ends
    across the throat, at z 149.5 on the heister rig. Over the bodies measured so
    far that rim is already hidden - on the retired Christie body **0 of its 98-120
    edges** are the front-most surface, from the front or from behind
    (docs/audits/2026-11-07-christie-slim-diagnosis.md §10.2) - but a rim that
    stops exactly where a collar ends is one wider neckline away from being the
    front-most surface, and a sheet's open edge seen edge-on is a hard line no
    texture can hide. That is what this pass is for: insurance, not a fix for an
    observed line. On Christie it changes no pixel.

    It extrudes one ring below the rim - dropped, pulled in towards the neck axis
    and nudged 0.5 cm towards the front (+y is the character's side of this model
    space) - and stitches it to the rim with two triangles per rim edge. The ring
    keeps the rim's UV, so the neck island's last rows stretch over it, and the
    rim's normal; it lands under the body's own surface, so the junction becomes
    the intersection curve the two meshes define instead of a floating edge.

    Only rim edges that sit near the neck axis and below ``max_z`` are used, so
    the scalp's cut (which is part of the same loop) and the hair sheets are
    untouched. Returns the extended ``(p, n, uv, tris)``; indices of the existing
    vertices do not change.
    """
    if len(tris) == 0:
        return p, n, uv, tris
    counts: dict[tuple[int, int], int] = {}
    for a, b, c in tris:
        for u, v in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            if u == v:
                continue
            e = (u, v) if u < v else (v, u)
            counts[e] = counts.get(e, 0) + 1

    rim_edges = []
    for (a, b), cnt in counts.items():
        if cnt != 1:
            continue
        pa, pb = p[a], p[b]
        if pa[2] > max_z or pb[2] > max_z:
            continue
        if max(np.hypot(pa[0], pa[1] - 2.0), np.hypot(pb[0], pb[1] - 2.0)) > 8.5:
            continue
        rim_edges.append((a, b))
    if not rim_edges:
        return p, n, uv, tris

    rim_verts = sorted({v for e in rim_edges for v in e})
    rim_p = np.asarray([p[v] for v in rim_verts], dtype=np.float64)
    cx, cy = float(rim_p[:, 0].mean()), float(rim_p[:, 1].mean())

    new_p = np.empty((len(rim_verts), p.shape[1]), dtype=p.dtype)
    new_n = np.empty((len(rim_verts), n.shape[1]), dtype=n.dtype)
    new_uv = np.empty((len(rim_verts), uv.shape[1]), dtype=uv.dtype)
    new_index: dict[int, int] = {}
    for row, v in enumerate(rim_verts):
        x, y, z = (float(c) for c in p[v])
        new_p[row] = (cx + (x - cx) * tuck, cy + (y - cy) * tuck + forward, z - drop)
        new_n[row] = n[v]
        new_uv[row] = uv[v]
        new_index[v] = len(p) + row

    new_tris = []
    for a, b in rim_edges:
        a2, b2 = new_index[a], new_index[b]
        quad = [(a, b, b2), (a, b2, a2)]
        # keep the sheet's facing: wind the strip the way the rim's own faces run
        tip = np.cross(p[b] - p[a], new_p[a2 - len(p)] - p[a])
        ref = n[a].astype(np.float64) + n[b].astype(np.float64)
        if float(np.dot(tip, ref)) < 0.0:
            quad = [(a, b2, b), (a, a2, b2)]
        new_tris.extend(quad)

    p_out = np.vstack([p, new_p])
    n_out = np.vstack([n, new_n])
    uv_out = np.vstack([uv, new_uv])
    tris_out = np.vstack([tris, np.asarray(new_tris, dtype=tris.dtype)])
    return p_out, n_out, uv_out, tris_out


# ---------------------------------------------------------------- Arivus neck
# The Random4 ped is a low-poly tube: its neck cone is not tall enough to reach
# Old Hoxton's collar, so `build_arivus_hoxton_mod` used to drag the whole cone
# down (up to 4.3 cm at the throat) and push it up again near the collar. That
# squashed the neck into half its height and left its open rim on show as a
# jagged skin line across the collarbones (D79).
#
# The ped is now left where it lands. Its open neck rim is closed by a skirt that
# is tucked in towards the ped's own neck axis and dropped to just above where
# the suit stops surrounding the neck, so the open edge ends inside the suit.
# Measured, not guessed: a ray-parity test against the suit's `g_body` (parity
# along +-x and +-y from each skirt vertex) says **26 of the rim loop's 27**
# vertices are enclosed, the 27th being a degenerate point 0.3 cm off the
# model's z axis. `tests/test_arivus_neck_fit.py` measures the same thing on
# all three shipped models.
NECK_TUCK = 0.35          # skirt radius as a fraction of the rim's own radius
NECK_SKIRT_BOTTOM_Z = 148.0  # z where the suit still surrounds the neck
NECK_RING_MAX_Z = 170.5   # rim edges below this are the neck's own open bottom
NECK_AXIS_TOLERANCE_CM = 11.5  # ... and this close to the neck axis
#: the ped's neck axis in PD2 space (x, y): the cone is centred ~1-3 cm forward
#: of the model's z axis, so tucking towards the origin would swing it sideways.
ARIVUS_NECK_AXIS_XY = (0.0, 1.0)
#: the ped's neck is cut in a V: z 159.4 across the throat, z 164.9 at the back,
#: and the suit's collar rim only reaches z ~159.8-160.5. D72 hid that V by
#: shifting the whole cone 4 cm; that squashed the neck. Instead the rim is
#: dropped to the collar's own height, so the open edge ends under the collar
#: instead of standing above it, and a skirt closes it from below.
NECK_RIM_TARGET_Z = 159.0
#: the rim's back half is pushed down at full weight from |azimuth| > 60 deg,
#: fading to nothing across the throat, so the throat keeps its length.
NECK_RIM_FADE_DEG = 60.0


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


def repair_skin_and_neck_normals(
    face_p: np.ndarray,
    face_n: np.ndarray,
    face_t: np.ndarray,
    scalp_p: np.ndarray,
    scalp_n: np.ndarray,
    scalp_uv_img: np.ndarray,
    scalp_t: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Repair corrupted cheek/mouth-corner boundary normals and recompute smooth normals on extended neck skin."""
    fn_out = np.asarray(face_n, dtype=np.float64).copy()
    sn_out = np.asarray(scalp_n, dtype=np.float64).copy()
    fp = np.asarray(face_p, dtype=np.float64)
    sp = np.asarray(scalp_p, dtype=np.float64)
    ft = np.asarray(face_t, dtype=np.int32)
    st = np.asarray(scalp_t, dtype=np.int32)

    is_ns = neck_skin_uv_island_mask(scalp_uv_img, st)
    ns_tri_mask = is_ns[st[:, 0]] & is_ns[st[:, 1]] & is_ns[st[:, 2]]
    st_ns = st[ns_tri_mask] + len(fp)

    p_all = np.vstack([fp, sp])
    t_skin = np.vstack([ft, st_ns])
    v0, v1, v2 = p_all[t_skin[:, 0]], p_all[t_skin[:, 1]], p_all[t_skin[:, 2]]
    tri_fn = np.cross(v1 - v0, v2 - v0)
    rounded = np.round(p_all * 100.0).astype(np.int64)
    _, inv = np.unique(rounded, axis=0, return_inverse=True)
    gn_u = np.zeros((inv.max() + 1, 3), dtype=np.float64)
    for k in range(3):
        np.add.at(gn_u, inv[t_skin[:, k]], tri_fn)
    gn_u /= np.maximum(np.linalg.norm(gn_u, axis=1, keepdims=True), 1e-8)
    gn_all = gn_u[inv]
    if float(np.sum(fn_out * gn_all[: len(fp)], axis=1).mean()) < 0.0:
        gn_all = -gn_all

    gn_f = gn_all[: len(fp)]
    gn_s = gn_all[len(fp) :]

    bad_f = np.sum(fn_out * gn_f, axis=1) < 0.75
    fn_out[bad_f] = gn_f[bad_f]

    bad_s = is_ns & (np.sum(sn_out * gn_s, axis=1) < 0.75)
    sn_out[bad_s] = gn_s[bad_s]

    # Smoothly update extended lower neck-skin normals to match the flared collar slope
    if is_ns.any():
        w_ext = np.clip((161.5 - sp[is_ns, 2]) / 2.5, 0.0, 1.0)[:, None]
        blended = sn_out[is_ns] * (1.0 - w_ext) + gn_s[is_ns] * w_ext
        blended /= np.maximum(np.linalg.norm(blended, axis=1, keepdims=True), 1e-8)
        sn_out[is_ns] = blended

    # Weld normals across coincident Face <-> Scalp(neck_skin) seam pairs
    map_f: dict[tuple[int, int, int], list[int]] = {}
    for i, p in enumerate(fp):
        k = (int(round(p[0] * 100.0)), int(round(p[1] * 100.0)), int(round(p[2] * 100.0)))
        map_f.setdefault(k, []).append(i)
    for j in np.nonzero(is_ns)[0]:
        p = sp[j]
        k = (int(round(p[0] * 100.0)), int(round(p[1] * 100.0)), int(round(p[2] * 100.0)))
        if k in map_f:
            f_idxs = map_f[k]
            avg_n = sn_out[j].copy()
            for fi in f_idxs:
                avg_n = avg_n + fn_out[fi]
            avg_n /= max(float(np.linalg.norm(avg_n)), 1e-8)
            sn_out[j] = avg_n
            for fi in f_idxs:
                fn_out[fi] = avg_n

    # Keep the repaired source normals around the nostrils. The former broad
    # downward override affected the visible nose wings and produced dark blotches;
    # the diffuse and normal-map cavity treatments remain restricted to the UV pockets.

    return fn_out.astype(np.float32), sn_out.astype(np.float32)


def build_crisp_miranda_eye_texture(me2_dir: Path, size: int = 1024) -> np.ndarray:
    """Synthesize a crisp 1024x1024 radially symmetric deep-sapphire Miranda eye texture."""
    # float64, and a radius made of * + and sqrt: the same on every machine. What goes
    # through sin, cos, exp, arctan2 and powers below is rounded with a margin at the end.
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u = (xx + 0.5) / size - 0.5
    v = (yy + 0.5) / size - 0.5
    r = np.sqrt(u * u + v * v)
    theta = np.arctan2(v, u)

    iris_outer = 0.28
    iris_inner = 0.25
    pupil_r = 0.115

    f1 = np.sin(theta * 58.0 + 0.35 * np.sin(theta * 7.0))
    f2 = np.cos(theta * 94.0 - 0.40 * np.cos(theta * 11.0))
    f3 = np.sin(theta * 142.0 + r * 28.0)
    fiber_detail = 0.45 * f1 + 0.35 * f2 + 0.20 * f3

    rn = np.clip((r - pupil_r) / max(iris_inner - pupil_r, 1e-4), 0.0, 1.0)
    bump = (rn - 0.28) / 0.14
    collarette = np.exp(-(bump * bump))
    radial = 1.0 - 0.38 * (rn ** 1.35) + 0.12 * collarette + 0.14 * fiber_detail
    radial = np.clip(radial, 0.22, 1.25)

    upper_iris_ao = np.clip(1.0 - 0.12 * np.clip((-v - 0.04) / 0.22, 0.0, 1.0), 0.85, 1.0)
    iris_r = np.clip((38.0 * radial + 8.0 * collarette) * upper_iris_ao, 6.0, 75.0)
    iris_g = np.clip((102.0 * radial + 16.0 * collarette) * upper_iris_ao, 24.0, 148.0)
    iris_b = np.clip((196.0 * radial + 24.0 * collarette) * upper_iris_ao, 72.0, 228.0)

    limbus_t = np.clip((r - (iris_inner - 0.025)) / (iris_outer - (iris_inner - 0.025)), 0.0, 1.0)
    limbus_dark = 1.0 - 0.78 * (limbus_t ** 1.4)
    iris_r *= limbus_dark
    iris_g *= limbus_dark
    iris_b *= limbus_dark

    pupil_mask = np.clip((pupil_r + 0.012 - r) / 0.018, 0.0, 1.0)
    iris_r = iris_r * (1.0 - pupil_mask) + 2.0 * pupil_mask
    iris_g = iris_g * (1.0 - pupil_mask) + 3.0 * pupil_mask
    iris_b = iris_b * (1.0 - pupil_mask) + 5.0 * pupil_mask

    sclera_ao = np.clip(1.0 - 0.32 * np.clip((r - iris_outer) / 0.22, 0.0, 1.0), 0.62, 1.0)
    eyelid_ao = np.clip(1.0 - 0.22 * np.clip((-v - 0.05) / 0.25, 0.0, 1.0), 0.72, 1.0)
    sc_r = 162.0 * sclera_ao * eyelid_ao
    sc_g = 148.0 * sclera_ao * eyelid_ao
    sc_b = 142.0 * sclera_ao * eyelid_ao

    iris_mask = np.clip((iris_outer + 0.012 - r) / 0.022, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, 0] = determinism.floor8(sc_r * (1.0 - iris_mask) + iris_r * iris_mask, "the eye of a head pack")
    rgba[:, :, 1] = determinism.floor8(sc_g * (1.0 - iris_mask) + iris_g * iris_mask, "the eye of a head pack")
    rgba[:, :, 2] = determinism.floor8(sc_b * (1.0 - iris_mask) + iris_b * iris_mask, "the eye of a head pack")
    rgba[:, :, 3] = np.where(r < 0.125, 4, np.where(r < 0.28, 10, 8)).astype(np.uint8)
    return rgba


def project_me2_eye_uv_img(positions: np.ndarray) -> np.ndarray:
    """Planar-project eyeball positions into top-down (u_img, v_img) in [0, 1]^2
    centered on the visible eyelid opening (palpebral fissure)."""
    p = np.asarray(positions, dtype=np.float64)
    uv_img = np.full((len(p), 2), 0.5, dtype=np.float32)
    for sign in (-1.0, 1.0):
        mask = (p[:, 0] * sign) > 0.0
        if not mask.any():
            continue
        sub = p[mask]
        cx_bbox = 0.5 * (sub[:, 0].min() + sub[:, 0].max())
        cz_bbox = 0.5 * (sub[:, 2].min() + sub[:, 2].max())
        rx = 0.5 * (sub[:, 0].max() - sub[:, 0].min()) or 1.0
        dx_frac = 0.08 if sign > 0.0 else 0.13
        cx = cx_bbox + sign * dx_frac * rx
        cz = cz_bbox - 0.125 * rx
        scale = 0.45 / rx
        u = np.clip(0.5 - scale * (sub[:, 0] - cx), 0.02, 0.98)
        v_img = np.clip(0.5 - scale * (sub[:, 2] - cz), 0.02, 0.98)
        uv_img[mask, 0] = u.astype(np.float32)
        uv_img[mask, 1] = v_img.astype(np.float32)
    return uv_img


def soften_eyeball_normals(normals: np.ndarray) -> np.ndarray:
    """Soften horizontal and vertical normal tilt across the recessed 1.5cm eyeball sphere."""
    n = np.asarray(normals, dtype=np.float64).copy()
    n[:, 0] *= 0.35
    n[:, 2] *= 0.35
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
    return n.astype(np.float32)


def map_uv_to_quadrant(uv_img: np.ndarray, qx: int, qy: int) -> np.ndarray:
    """Map top-down image UVs (u_img, v_img) in [0, 1]^2 into quadrant (qx, qy) of a 2x2 atlas,
    returning Diesel Geometry uv0 (u_diesel, v_diesel = 1 - v_img_atlas)."""
    u_clamped = np.clip(uv_img[:, 0], 0.002, 0.998)
    v_clamped = np.clip(uv_img[:, 1], 0.002, 0.998)
    u_atlas = 0.5 * qx + 0.5 * u_clamped
    v_img_atlas = 0.5 * qy + 0.5 * v_clamped
    return np.column_stack([u_atlas, 1.0 - v_img_atlas]).astype(np.float32)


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


#: where Geralt's atlas lives, in both materials of the head
WILD_HEAD_TEX = "units/pd2_dlc_wild/characters/npc_criminals_wild_1/npc_criminal_wild_1_head"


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
    """Upgrade `mtr_head` in Old Hoxton's .material_config to ALPHA_MASKED, keeping its texture paths.

    The suit-chill config points `mtr_head` at `shared_textures/old_hoxton_head_p_df/_nm`
    and the heist config at the non-`_p_` pair; the pack overrides all four textures,
    so only the render template changes: hair cards need ALPHA_MASKED with an external
    alpha_ref to cut out against the atlas' 0/24 hair alpha.
    """
    text = xml_bytes.decode("utf-8", errors="ignore")
    block_m = re.search(r'<material\s+[^>]*name="mtr_head"[^>]*>.*?</material>', text, flags=re.DOTALL)
    block = block_m.group(0) if block_m else ""
    df_m = re.search(r'<diffuse_texture\s+file="([^"]+)"', block)
    nm_m = re.search(r'<bump_normal_texture\s+file="([^"]+)"', block)
    df_rel = df_m.group(1) if df_m else f"{OLD_HOXTON_TEX_DIR}/old_hoxton_head_p_df"
    nm_rel = nm_m.group(1) if nm_m else f"{OLD_HOXTON_TEX_DIR}/old_hoxton_head_p_nm"
    new_head = (
        '<material name="mtr_head" unique="true" '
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


def load_hila_eye_texture(size: int = 1024) -> np.ndarray:
    """Scale `references/textures/EYE_Diff.png` into the head atlas' eye quadrant, gloss in the alpha channel.

    The supplied diffuse is a 256x256 ME2 eyeball map: the iris is a small disc in the middle of a
    wide sclera field, because the game samples it through the eyeball's own spherical UVs. Both head
    pipelines here re-project the eyeball as a planar pass across the palpebral opening, so the image
    is magnified about its centre by `HILA_EYE_ZOOM` to bring its iris to the radius the synthesized
    eye used. Alpha is PD2 gloss, as in `build_crisp_miranda_eye_texture`: 10 on the iris, 8 on the
    sclera, 4 in the pupil.
    """
    src = np.asarray(Image.open(ROOT / HILA_EYE_SOURCE).convert("RGB"))
    side = int(round(src.shape[0] / HILA_EYE_ZOOM))
    lo = src.shape[0] // 2 - side // 2
    crop = src[lo : lo + side, lo : lo + side]
    rgb = np.asarray(Image.fromarray(crop).resize((size, size), Image.Resampling.LANCZOS))
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u = (xx + 0.5) / size - 0.5
    v = (yy + 0.5) / size - 0.5
    r = np.sqrt(u * u + v * v)
    rgba = np.dstack([rgb, np.where(r < 0.078, 4, np.where(r < 0.174, 10, 8)).astype(np.uint8)])
    return rgba



def match_romance_hila_skin_to_honoka(atlas: np.ndarray) -> np.ndarray:
    """Warm/lighten the face and scalp skin for Honoko without tinting hair, eyes or gloss.

    OfficeSuite's exposed upper-neck diffuse samples have median RGB around 204/152/123;
    Romance-over-Hila's adjacent scalp-skin samples are around 170/134/107. A restrained
    channel gain moves the two closer. A soft skin-colour mask preserves dark hair, lashes
    and mouth details; only the face and scalp quadrants are considered. Integer arithmetic
    makes the output deterministic across numpy and CPU implementations. This changes only
    the Romance Hila atlas, not the body or the other heister packs.
    """
    if atlas.shape != (2048, 2048, 4) or atlas.dtype != np.uint8:
        raise ValueError("expected a 2048x2048 uint8 RGBA head atlas")
    out = atlas.copy()
    gains = np.array([1200, 1140, 1180], dtype=np.int32)
    for x in (0, 1024):
        skin = out[:1024, x:x + 1024, :3]
        rgb = skin.astype(np.int32)
        red, green, blue = rgb.transpose(2, 0, 1)
        weight = np.minimum.reduce([
            np.clip((np.minimum(np.minimum(red, green), blue) - 40) * 255 // 35, 0, 255),
            np.clip((red - green - 5) * 255 // 10, 0, 255),
            np.clip((green - blue - 3) * 255 // 10, 0, 255),
        ])[..., None]
        target = (rgb * gains + 500) // 1000
        skin[:] = np.clip((rgb * (255 - weight) + target * weight + 127) // 255, 0, 255).astype(np.uint8)
    return out

def patch_hila_material_config(xml_bytes: bytes) -> bytes:
    """Point Hila's `mtr_head` at the atlas and drop the vanilla GSMA gloss map.

    The ECP head material is `generic:CONTOUR:DIFFUSE_TEXTURE:GSMA_TEXTURE:NORMALMAP:SKINNED_3WEIGHTS`
    over `npc_criminal_ecp_female_head_gsma`, which was authored for Hila's own UVs. Every other
    heister's `mtr_head` carries gloss in the diffuse alpha instead, so the material becomes the same
    plain `generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS`. `mtr_lashes` is
    already `opacity:DIFFUSE_TEXTURE:SKINNED_3WEIGHTS` and keeps its texture slots: the pack writes the
    shaved ME2 lash diffuse and its opacity map to exactly those two names.
    """
    text = xml_bytes.decode("utf-8", errors="ignore")
    new_head = (
        '<material name="mtr_head" unique="true" '
        'render_template="generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_head_df"/>\n'
        f'        <bump_normal_texture file="{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_head_nm"/>\n'
        '        <variable value="0 0 0" type="vector3" name="contour_color"/>\n'
        '        <variable value="0" type="scalar" name="contour_opacity"/>\n'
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


#: The over-Hila strand art (D111, re-cut D112). The L4D2 head texture's hair islands are authored
#: nearly black (max-channel p1/p50/p99 ~ 8/41/82), so with an `mtr_head` material they stayed a
#: flat black mass in game. The lift maps every texel at or below the pivot linearly into
#: L4D2_HAIR_LIFT_FLOOR..L4D2_HAIR_LIFT_PIVOT (contrast inside the strand range is kept, the crush is
#: gone), and every texel above the pivot is left byte-identical — the teeth/mouth art, the neck strip
#: and the skin islands all live there. One scalar per texel, so hue is preserved exactly.
#: D112 (in-game screenshots, 2026-11-29): the D111 gamma lift compressed the strand range and left
#: the art's painted sheen bands standing as glossy ribbons; a linear floor at 26 and a hard pivot at
#: 96 pulls the blacks up and holds the ribbons to within 1.2x of the base tone instead.
L4D2_HAIR_LIFT_FLOOR = 26.0
L4D2_HAIR_LIFT_PIVOT = 96.0


def lift_l4d2_hair(head_df_rgba: np.ndarray,
                   exclude: tuple[tuple[int, int, int, int], ...] = ()) -> np.ndarray:
    """Lift the L4D2 head diffuse's strand art so it stops reading as a black mass (D111/D112).

    Texels whose max channel is at or below ``L4D2_HAIR_LIFT_PIVOT`` are remapped linearly onto
    ``L4D2_HAIR_LIFT_FLOOR``..``L4D2_HAIR_LIFT_PIVOT``; everything above the pivot is untouched, so the
    neck strip, the skin islands and the teeth/mouth art keep their authored bytes. One scalar per
    texel keeps the hue; the alpha is untouched.

    ``exclude`` holds ``(y0, y1, x0, x1)`` boxes in the quadrant's pixel coordinates that keep
    their exact authored art: the mouth-interior/teeth pocket, which is authored near-black
    like the hair and is not part of the strand art.
    """
    arr = np.asarray(head_df_rgba, dtype=np.float64)
    m = arr[..., :3].max(axis=2)
    t = np.clip(m / L4D2_HAIR_LIFT_PIVOT, 0.0, 1.0)
    f = L4D2_HAIR_LIFT_FLOOR + t * (L4D2_HAIR_LIFT_PIVOT - L4D2_HAIR_LIFT_FLOOR)
    scale = np.where(m > 0.0, f / np.maximum(m, 1e-8), 0.0)
    out = arr[..., :3] * scale[..., None]
    out = np.where((m[..., None] > L4D2_HAIR_LIFT_PIVOT), arr[..., :3], out)
    for y0, y1, x0, x1 in exclude:
        out[y0:y1, x0:x1, :3] = arr[y0:y1, x0:x1, :3]
    arr[..., :3] = determinism.rounded(out, "the strand art of the over-Hila head").astype(np.uint8)
    return arr.astype(np.uint8)


def shade_nostril_cavities(face_rgba: np.ndarray) -> np.ndarray:
    """Darken the two nostril-cavity interior UV pockets and zero their specular gloss so inner nostril walls do not catch bright frontal highlights.

    Evaluated in double precision and cut off to bytes with a margin
    (`determinism.floor8`): in single precision the result depended on the
    math library of the machine that built the pack.
    """
    out = face_rgba.copy()
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64) / float(H)
    right, left, down = (xx - 0.454) / 0.020, (xx - 0.559) / 0.020, (yy - 0.472) / 0.025
    d_min = np.minimum(np.sqrt(right * right + down * down), np.sqrt(left * left + down * down))
    w_nost = np.clip(1.0 - (d_min ** 1.6), 0.0, 1.0) * 0.90
    target_dark = np.array([14.0, 7.0, 5.0])
    for c_i in range(3):
        out[:, :, c_i] = determinism.floor8(
            out[:, :, c_i] * (1.0 - w_nost) + target_dark[c_i] * w_nost, "the nostrils of a head pack"
        )
    out[:, :, 3] = np.where(d_min < 1.0, np.minimum(out[:, :, 3], 2), out[:, :, 3]).astype(np.uint8)
    # Darken the upper eyelid lash margin + upper waterline so the upper lash line is crisp
    w_lash = np.zeros_like(xx)
    for uc, u_min, u_max in ((0.260, 0.190, 0.322), (0.747, 0.684, 0.808)):
        du = (xx - uc) / 0.062
        du2 = du * du
        v_center = 0.293 + 0.003 * du2
        dv = (yy - v_center) / 0.011
        w_eye = np.exp(-(du2 * du2) - (dv * dv) * 1.8) * (
            (xx >= u_min) & (xx <= u_max) & (yy <= 0.3055)
        )
        w_lash = np.maximum(w_lash, w_eye)
    near, far, low = (xx - 0.068) / 0.042, (xx - 0.927) / 0.036, (yy - 0.926) / 0.010
    w_wl = np.maximum(
        np.exp(-(near * near) * (near * near) - low * low),
        np.exp(-(far * far) * (far * far) - low * low),
    )
    w_l = np.clip(np.maximum(w_lash, w_wl) * 0.88, 0.0, 1.0)
    target_lash = np.array([18.0, 13.0, 11.0])
    for c_i in range(3):
        out[:, :, c_i] = determinism.floor8(
            out[:, :, c_i] * (1.0 - w_l) + target_lash[c_i] * w_l, "the lash lines of a head pack"
        )
    return out


def flatten_nostril_normals(face_nm_pd2: np.ndarray) -> np.ndarray:
    """Flatten PD2 normal map ([255, ny, 0, nx]) inside the two nostril UV pockets to neutral [255, 128, 0, 128]."""
    out = face_nm_pd2.copy()
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / float(H)
    d_min = np.minimum(
        np.hypot((xx - 0.454) / 0.022, (yy - 0.472) / 0.026),
        np.hypot((xx - 0.559) / 0.022, (yy - 0.472) / 0.026),
    )
    m = d_min < 1.0
    out[m, 0] = 255
    out[m, 1] = 128
    out[m, 2] = 0
    out[m, 3] = 128
    return out


def prepare_crisp_eyelash_textures(me2_dir: Path) -> tuple[np.ndarray, bytes, bytes]:
    """Load miranda_eyelashes.png and sharpen its alpha mask so semi-transparent strip halos don't smudge the eyelids."""
    lash_rgba = np.asarray(Image.open(me2_dir / "miranda_eyelashes.png").convert("RGBA")).copy()
    a_f = lash_rgba[:, :, 3].astype(np.float32)
    a_sharp = np.clip((a_f - 115.0) / 60.0, 0.0, 1.0) * 255.0
    lash_rgba[:, :, 3] = a_sharp.astype(np.uint8)
    # Soften pure-black (0,0,0) to deep espresso-black (18,14,12) so lashes blend naturally
    lash_rgba[:, :, 0] = 18
    lash_rgba[:, :, 1] = 14
    lash_rgba[:, :, 2] = 12
    lashes_df_dds = encode_rgba_dds(lash_rgba)
    lash_op = np.zeros_like(lash_rgba)
    lash_op[:, :, 0] = lash_rgba[:, :, 3]
    lash_op[:, :, 1] = lash_rgba[:, :, 3]
    lash_op[:, :, 2] = lash_rgba[:, :, 3]
    lash_op[:, :, 3] = 255
    lashes_op_dds = encode_rgba_dds(lash_op)
    return lash_rgba, lashes_df_dds, lashes_op_dds


def find_miranda_las_zip() -> Path:
    """The outfit build Miranda's face is taken from, written on demand.

    The LAS pack that used to ship this zip was retired on 2026-11-28 (D104): the outfit is a
    build intermediate now, and `tools/pd2-las/build_models.py` writes it when it is missing.
    """
    import build_models

    return build_models.ensure_outfit()


def write_deterministic_zip(files: dict[str, bytes], out_zip_paths: list[Path]) -> None:
    raw = las_outfit_pack.zip_bytes((name, files[name]) for name in sorted(files))
    for zp in out_zip_paths:
        zp.parent.mkdir(parents=True, exist_ok=True)
        zp.write_bytes(raw)
        sha = write_pack_checksum(zp, ROOT)
        print(f"Wrote {zp} ({len(raw):,} bytes, sha256={sha[:16]}…)")


def _emit_hila_packages(
    variant_tag: str,
    packed_suit_head: dict,
    head_df_dds: bytes,
    head_nm_dds: bytes,
    sec_df_dds: bytes,
    sec_op_dds: bytes,
    icon_dds: bytes,
) -> None:
    """Package Miranda over Hila (npc_criminals_ecp_female) from references/templates/npc_criminals_ecp_female.7z.

    Hila's `g_head` carries two atoms (head, 3D eyelashes) on `mtr_head` + `mtr_lashes`, and her hair
    lives in `g_hair_mask_off` / `g_hair_mask_on`, which are collapsed to the hidden triangle and
    disabled in both object files exactly like Sydney's. There is no Safe House (`*_chill`) unit for
    her, so the pack replaces the heist and menu models only.
    """
    hila_root = ensure_hila_extracted(EXTRACT_DIR / "ecp_female")
    hair_objs = ["g_hair_mask_off", "g_hair_mask_on"]
    model_bytes = patch_female_heister_model(
        (hila_root / f"{HILA_UNIT_STEM}.model").read_bytes(),
        head_drawables=["g_head"],
        collapse_drawables=hair_objs,
        head_mat_name="mtr_head",
        hair_mat_name="mtr_lashes",
        packed_head=packed_suit_head,
    )
    obj = disable_objects_in_xml(
        (hila_root / f"{HILA_UNIT_STEM}.object").read_bytes(), hair_objs
    )
    menu_obj = disable_objects_in_xml(
        (hila_root / f"{HILA_UNIT_STEM}_menu.object").read_bytes(), hair_objs
    )
    mtr = patch_hila_material_config(
        (hila_root / "mtr_criminal_ecp_female.material_config").read_bytes()
    )
    mtr_cc = patch_hila_material_config(
        (hila_root / "mtr_criminal_ecp_female_cc.material_config").read_bytes()
    )
    prefix = f"Miranda {variant_tag} over Hila"
    files = {
        f"{prefix}/{HILA_ICON_PATH}": icon_dds,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}.model": model_bytes,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_menu.model": model_bytes,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}.object": obj,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_menu.object": menu_obj,
        f"{prefix}/{HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{prefix}/{HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_head_df.texture": head_df_dds,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_head_nm.texture": head_nm_dds,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_lashes_df.texture": sec_df_dds,
        f"{prefix}/{HILA_UNIT_DIR}/{HILA_UNIT_STEM}_lashes_op.texture": sec_op_dds,
    }
    write_deterministic_zip(files, [dist_path(ROOT, f"Miranda_{variant_tag}_over_Hila.zip")])


def build_l4d2_hila_head(me2_dir: Path, sec_nm_dds: bytes) -> None:
    """Build the L4D2 Miranda head and emit `Miranda_L4D2_over_Hila.zip`.

    The over Joy/Clover/Bonnie/Sydney variants this assembly used to write were retired in
    the dist clean-up, together with their zip; what remains is the assembly and the Hila
    pack it feeds (D80).
    """
    with zipfile.ZipFile(find_miranda_las_zip()) as zf:
        mir_bytes = zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda.model")
        face_df_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_face_df.texture"))).convert("RGBA")
        face_nm_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_face_nm.texture"))).convert("RGBA")
        head_df_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_head_df.texture"))).convert("RGBA")
        head_nm_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_head_nm.texture"))).convert("RGBA")
        body_df_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_body_df.texture"))).convert("RGBA")
        body_nm_im = Image.open(io.BytesIO(zf.read("Miranda_LAS/assets/units/miranda/skins/miranda/miranda_body_nm.texture"))).convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)

    body_df_arr = np.asarray(body_df_im).copy()
    by0, by1 = int(0.48 * body_df_arr.shape[0]), int(0.56 * body_df_arr.shape[0])
    bx0, bx1 = int(0.58 * body_df_arr.shape[1]), int(0.75 * body_df_arr.shape[1])
    bpatch = body_df_arr[by0:by1, bx0:bx1, :3]
    bskin_med = np.median(bpatch[bpatch.mean(axis=2) > 135], axis=0).astype(np.uint8)
    bpatch[bpatch.mean(axis=2) < 130] = bskin_med
    body_df_arr[by0:by1, bx0:bx1, :3] = bpatch

    crisp_eye_1024 = build_crisp_miranda_eye_texture(me2_dir, size=1024)

    # The mouth-interior/teeth pocket (measured off the quadrant: the arcs span x 0-266, y 460-780)
    # is authored near-black like the strand art and is not hair; keep it byte-identical.
    head_df_arr = lift_l4d2_hair(np.asarray(head_df_im), exclude=((420, 800, 0, 270),))

    atlas_df = np.zeros((2048, 2048, 4), dtype=np.uint8)
    atlas_df[0:1024, 0:1024] = np.asarray(face_df_im)
    atlas_df[0:1024, 1024:2048] = head_df_arr
    atlas_df[1024:2048, 0:1024] = body_df_arr
    atlas_df[1024:2048, 1024:2048] = crisp_eye_1024
    atlas_df[0:1024, 0:1024, 3] = np.minimum(atlas_df[0:1024, 0:1024, 3], 18)
    atlas_df[0:1024, 0:1024] = shade_nostril_cavities(atlas_df[0:1024, 0:1024])
    atlas_df[0:1024, 1024:2048, 3] = 16
    atlas_df[1024:2048, 0:1024, 3] = np.minimum(atlas_df[1024:2048, 0:1024, 3], 18)

    atlas_nm = np.zeros((2048, 2048, 4), dtype=np.uint8)
    atlas_nm[:, :] = [255, 128, 0, 128]
    atlas_nm[0:1024, 0:1024] = flatten_nostril_normals(np.asarray(face_nm_im))
    atlas_nm[0:1024, 1024:2048] = np.asarray(head_nm_im)
    atlas_nm[1024:2048, 0:1024] = np.asarray(body_nm_im)
    atlas_nm[:, :, 0] = 255
    atlas_nm[:, :, 2] = 0

    pm_mir = dm.ModelFile.read(mir_bytes)
    md_head = dm.decode_model_data(pm_mir.by_id(94).payload)
    pg_head = dm.decode_passthroughgp(pm_mir.by_id(md_head["passthroughgp"]).payload)
    geo_head = dm.decode_geometry(pm_mir.by_id(pg_head["geometry"]).payload)
    topo_head = np.array(dm.decode_topology(pm_mir.by_id(pg_head["topology"]).payload)["indices"], dtype=np.int32).reshape(-1, 3)

    vh = np.asarray(geo_head["verts"], dtype=np.float32)
    nh = np.asarray(geo_head["normals"], dtype=np.float32)
    uvh_img = np.column_stack([np.asarray(geo_head["uv0"])[:, 0], 1.0 - np.asarray(geo_head["uv0"])[:, 1]])

    # Fit rigid similarity transform from ME2 Face to L4D2 Face so Atom 1 can carry 3D Eyelashes
    dae_path = me2_dir / "Miranda Lawson (Romance) - Adjusted Version.dae"
    scene = me2_dae.load_dae(dae_path.read_bytes())
    m_me2_face = [m for m in scene.meshes if m.name == "Face"][0]
    m_me2_lashes = [m for m in scene.meshes if m.name == "Eyelashes"][0]
    a3 = md_head["atoms"][3]
    pos_l4d_face = np.asarray(geo_head["verts"], dtype=np.float64)[a3["base_vertex"] : a3["base_vertex"] + a3["slice_len"]]
    uv_l4d_face = np.asarray(geo_head["uv0"], dtype=np.float64)[a3["base_vertex"] : a3["base_vertex"] + a3["slice_len"]]
    pos_me2_face = np.asarray(m_me2_face.positions, dtype=np.float64)
    uv_me2_face = np.asarray(m_me2_face.uvs, dtype=np.float64)

    dists = np.linalg.norm(uv_l4d_face[:, None, :] - uv_me2_face[None, :, :], axis=2)
    nearest = dists.argmin(axis=1)
    P_src, P_tgt = pos_me2_face[nearest], pos_l4d_face
    mu_s, mu_t = P_src.mean(axis=0), P_tgt.mean(axis=0)
    U, S, Vt = np.linalg.svd((P_tgt - mu_t).T @ (P_src - mu_s))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    scale = float(np.sum(S) / np.sum((P_src - mu_s) ** 2))
    t_vec = mu_t - scale * (R @ mu_s)
    lash_p = ((scale * (R @ np.asarray(m_me2_lashes.positions, dtype=np.float64).T)).T + t_vec).astype(np.float32)
    lash_n = (R @ np.asarray(m_me2_lashes.normals, dtype=np.float64).T).T.astype(np.float32)
    lash_uv = np.asarray(m_me2_lashes.uvs, dtype=np.float32)
    lash_tris = np.asarray(m_me2_lashes.triangles, dtype=np.int32)

    def build_l4d2_meshes(for_suit: bool) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
        a0_verts, a0_norms, a0_uvs, a0_tris = [], [], [], []

        def append_part(target_v, target_n, target_uv, target_t, p, n, uv, t):
            offset = sum(len(x) for x in target_v)
            target_v.append(p)
            target_n.append(n)
            target_uv.append(uv)
            target_t.append(t + offset)

        # Extract Face (Atom 3, mid==1) and Scalp/Neck (Atom 4, mid==2) first so we can repair seam normals
        atoms_by_mid: dict[int, list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]] = {}
        for atom in md_head["atoms"]:
            bv, sl, bi, tc, mid = atom["base_vertex"], atom["slice_len"], atom["base_index"], atom["tri_count"], atom["material_id"]
            p_s = vh[bv : bv + sl].copy()
            n_s = nh[bv : bv + sl].copy()
            uv_s = uvh_img[bv : bv + sl].copy()
            t_s = topo_head[bi // 3 : bi // 3 + tc] - bv
            if mid == 3:
                if for_suit:
                    p_raw = p_s.copy()
                    n_raw = n_s.copy()
                    is_ns_raw = neck_skin_uv_island_mask(uv_s, t_s)
                    p_s = shape_neck_and_hair_for_suit_collar(p_s, uv_s, z_drop=5.4, y_push=3.0, x_flare=0.28, tris=t_s)
                    p_s, n_s, uv_s, t_s = extend_neck_skirt(p_s, n_s, uv_s, t_s)
                    p_s, n_s = blend_l4d2_scalp_and_neck_posture(p_raw, n_raw, p_s, n_s, is_ns_raw)
                else:
                    p_s = extend_scalp_neck_skin_into_collar(p_s, uv_s, z_drop=3.2, y_push=2.0, tris=t_s)
                    p_s = tuck_hair_for_joy_hood(p_s, uv_s, tris=t_s)
                    p_s, n_s, uv_s, t_s = extend_neck_skirt(p_s, n_s, uv_s, t_s)
            else:
                if mid == 0:
                    uv_s = project_me2_eye_uv_img(p_s)
                    n_s = soften_eyeball_normals(n_s)
                if for_suit:
                    p_s, n_s = rigid_l4d2_head_posture(p_s, n_s)
            if for_suit:
                p_before_clearance = p_s.copy()
                p_s, n_s = fit_l4d2_accessory_clearance(p_s, n_s, fit_envelope=mid in (1, 3))
                p_s, n_s = raise_l4d2_head_on_neck(p_s, n_s)
                if mid == 3:
                    p_s, n_s = relax_hair_clearance_creases(
                        p_before_clearance, p_s, n_s, t_s,
                        iterations=L4D2_HAIR_RELAX_ITERATIONS)
            atoms_by_mid.setdefault(mid, []).append((p_s, n_s, uv_s, t_s))

        face_p, face_n, face_uv, face_t = atoms_by_mid[1][0]
        scalp_p, scalp_n, scalp_uv, scalp_t = atoms_by_mid[3][0]
        face_n, scalp_n = repair_skin_and_neck_normals(
            face_p, face_n, face_t, scalp_p, scalp_n, scalp_uv, scalp_t
        )
        atoms_by_mid[1][0] = (face_p, face_n, face_uv, face_t)
        atoms_by_mid[3][0] = (scalp_p, scalp_n, scalp_uv, scalp_t)

        mat_quad = {1: (0, 0), 2: (1, 0), 3: (1, 0), 0: (1, 1)}
        for mid in (3, 0, 1, 2):
            qx, qy = mat_quad[mid]
            for p_s, n_s, uv_s, t_s in atoms_by_mid.get(mid, []):
                uv_q = map_uv_to_quadrant(uv_s, qx, qy)
                append_part(a0_verts, a0_norms, a0_uvs, a0_tris, p_s, n_s, uv_q, t_s)

        if for_suit:
            lp_out, ln_out = rigid_l4d2_head_posture(lash_p, lash_n)
            lp_out, ln_out = fit_l4d2_accessory_clearance(lp_out, ln_out, fit_envelope=False)
            lp_out, ln_out = raise_l4d2_head_on_neck(lp_out, ln_out)
        else:
            lp_out, ln_out = lash_p.copy(), lash_n.copy()

        return (
            {
                "verts": np.vstack(a0_verts),
                "normals": np.vstack(a0_norms),
                "uvs": np.vstack(a0_uvs),
                "tris": np.vstack(a0_tris),
            },
            {
                "verts": lp_out,
                "normals": ln_out,
                "uvs": lash_uv.copy(),
                "tris": lash_tris.copy(),
            },
        )

    atom0_joy, atom1_joy = build_l4d2_meshes(for_suit=False)
    atom0_suit, atom1_suit = build_l4d2_meshes(for_suit=True)
    packed_suit_head = _prepare_combined_head_arrays(
        atom0_suit, atom1_suit, bone_offset=1, orthonormal_tangents=True
    )

    lash_rgba, lashes_df_dds, lashes_op_dds = prepare_crisp_eyelash_textures(me2_dir)
    eyes_df_dds = lashes_df_dds

    head_nm_dds = encode_rgba_dds(atlas_nm)

    portrait = render_head_portrait(atom0_joy, atom1_joy, atlas_df[:, :, :3], lash_rgba, alpha_cut=True)
    icon_dds = make_character_icon_dds(portrait)

    hila_atlas_df = atlas_df.copy()
    hila_atlas_df[1024:2048, 1024:2048] = load_hila_eye_texture()
    _emit_hila_packages(
        variant_tag="L4D2",
        packed_suit_head=packed_suit_head,
        head_df_dds=encode_rgba_dds(hila_atlas_df),
        head_nm_dds=head_nm_dds,
        sec_df_dds=eyes_df_dds,
        sec_op_dds=lashes_op_dds,
        icon_dds=icon_dds,
    )


def _read_geralt_face_dds(path: Path) -> tuple[np.ndarray, bytes]:
    """Read a 1024x1024 DXT5 Geralt face DDS (single-level or mipmapped) and its level-0 BC3 blocks."""
    if not path.is_file():
        raise FileNotFoundError(f"missing {path}")
    data = path.read_bytes()
    if len(data) < 128 or data[:4] != b"DDS " or data[84:88] != b"DXT5":
        raise ValueError(f"{path}: expected a 1024x1024 DXT5 DDS")
    height, width = struct.unpack_from("<II", data, 12)
    mips = max(1, struct.unpack_from("<I", data, 28)[0])
    expected = 128 + sum(
        max(1, (width >> i) // 4) * max(1, (height >> i) // 4) * 16 for i in range(mips)
    )
    if (height, width) != (1024, 1024) or len(data) != expected:
        raise ValueError(f"{path}: expected a 1024x1024 DXT5 DDS")
    base_bc3 = data[128 : 128 + 1024 * 1024]
    blocks = np.frombuffer(base_bc3, dtype=np.uint8).reshape(-1, 16)
    c0 = blocks[:, 8].astype(np.int32) | (blocks[:, 9].astype(np.int32) << 8)
    c1 = blocks[:, 10].astype(np.int32) | (blocks[:, 11].astype(np.int32) << 8)
    if (c0 < c1).any():
        raise ValueError(f"{path}: BC3 colour blocks contain c0 < c1 transparent mode")
    with Image.open(io.BytesIO(data)) as image:
        pixels = np.array(image.convert("RGBA"), dtype=np.uint8)
    return pixels, base_bc3


def load_geralt_face_diffuse(path: Path = GERALT_HEAD_DF) -> tuple[np.ndarray, bytes]:
    """Read the supplied 1024x1024 BC3 Geralt face diffuse, setting solid specular alpha=18."""
    pixels, base_bc3 = _read_geralt_face_dds(path)
    pixels[:, :, 3] = 18
    return pixels, base_bc3


def load_geralt_face_normal(path: Path = GERALT_HEAD_NM) -> np.ndarray:
    """Read the supplied 1024x1024 BC3 Geralt face normal in PD2 layout (X=alpha, Y+=green)."""
    pixels, _ = _read_geralt_face_dds(path)
    if pixels[:, :, 0].mean() < 240.0 or pixels[:, :, 2].mean() > 15.0:
        raise ValueError(f"{path}: expected PAYDAY 2 normal layout (R~255, G=Y+, B~0, A=X)")
    pixels[:, :, 0] = 255
    pixels[:, :, 2] = 0
    return pixels


def build_geralt_rust_mod(geralt_root: Path, out_zip_paths: list[Path]) -> None:
    """Build Witcher 3 Geralt of Rivia head replacement over Rust (npc_criminal_wild_1)."""
    gm = sm.load_model(
        (geralt_root / "models" / "survivors" / "survivor_gambler.mdl").read_bytes(),
        (geralt_root / "models" / "survivors" / "survivor_gambler.vvd").read_bytes(),
        (geralt_root / "models" / "survivors" / "survivor_gambler.dx90.vtx").read_bytes(),
    )

    vtf_by_lower = {p.stem.lower(): p for p in geralt_root.rglob("*.vtf")}

    def load_vtf_rgba(stem: str, size: tuple[int, int] | None = None) -> np.ndarray:
        vimg = vtf_mod.parse_vtf(vtf_by_lower[stem.lower()].read_bytes())
        im = Image.open(io.BytesIO(vtf_mod.to_dds(vimg))).convert("RGBA")
        if size is not None and im.size != size:
            rgb = np.asarray(im.convert("RGB").resize(size, Image.Resampling.LANCZOS))
            alpha = np.asarray(im.getchannel("A").resize(size, Image.Resampling.LANCZOS))
            return np.dstack([rgb, alpha]).copy()
        return np.asarray(im).copy()

    def load_pd2_nm(stem: str, size: tuple[int, int]) -> np.ndarray:
        arr = load_vtf_rgba(stem, size)
        return dds.pd2_normal_channels(arr, invert_y=True).copy()

    def load_beard_texture(suffix: str) -> np.ndarray:
        """One of the tracked beard maps (`references/textures/geralt_beard_<suffix>.dds`).

        Written by `tools/extract_beard_textures.py` from this archive's `beard_d.vtf` /
        `beard_n.vtf`; the pack reads the tracked file so the hand-out copy and the pack
        ship the same pixels. Missing means the checkout is incomplete - the extractor is
        the command that fixes it.
        """
        path = ROOT / "references" / "textures" / f"geralt_beard_{suffix}.dds"
        if not path.is_file():
            raise SystemExit(f"missing {path.relative_to(ROOT)}; run python tools/extract_beard_textures.py")
        with Image.open(path) as im:
            arr = np.asarray(im.convert("RGBA")).copy()
        if arr.shape[:2] != (512, 1024):
            raise SystemExit(f"{path.relative_to(ROOT)} is {arr.shape[1]}x{arr.shape[0]}, expected 1024x512")
        return arr

    # Unified 2048x2048 atlas in npc_criminal_wild_1_head_df / _nm (single vanilla mtr_head with ALPHA_MASKED, alpha_ref=0.05):
    # Top half y in [0, 1024] (100% opaque with low natural specular alpha=18..28 > 13):
    # - [0:1024, 0:1024]     (u in [0.00, 0.50], v_img in [0.00, 0.50]): Geralt_head_BM (1024x1024, alpha=18)
    # - [0:512, 1024:2048]   (u in [0.50, 1.00], v_img in [0.00, 0.25]): Teeths_BM (1024x512 native, alpha=18)
    # - [512:1024, 1024:1536] (u in [0.50, 0.75], v_img in [0.25, 0.50]): Eyes_BM (512x512 native, alpha=28)
    # Bottom half y in [1024, 2048] (cutout alpha=0 vs opaque alpha=22 > 13 for ALPHA_MASKED alpha_ref=0.05):
    # - [1024:2048, 0:1024]    (u in [0.00, 0.50], v_img in [0.50, 1.00]): hair_d (1024x1024)
    # - [1024:1536, 1024:2048] (u in [0.50, 1.00], v_img in [0.50, 0.75]): beard_d (1024x512 native)
    # - [1536:2048, 1024:1536] (u in [0.50, 0.75], v_img in [0.75, 1.00]): eyelashes (512x512 native)
    head_df_atlas = np.zeros((2048, 2048, 4), dtype=np.uint8)
    head_df_atlas[0:1024, 0:2048, 3] = 18

    # The face's two maps are tracked 1024x1024 DXT5 build inputs in `references/textures/`
    # (`geralt_head_df.dds`, `geralt_head_nm.dds`), carrying the painted beard/moustache
    # diffuse and matching PD2 normal relief. Preserve the supplied BC1 colour halves in
    # level 0 of the face quadrant while setting solid specular alpha=18.
    head_bm_arr, head_bm_bc3 = load_geralt_face_diffuse()
    teeth_bm_arr = load_vtf_rgba("teeths_bm", (1024, 512))
    teeth_bm_arr[:, :, 3] = 18
    eyes_bm_arr = load_vtf_rgba("eyes_bm", (512, 512))
    eyes_bm_arr[:, :, 3] = 28

    hair_arr = load_vtf_rgba("hair_d", (1024, 1024))
    hair_arr[:, :, :3] = geralt_hair_levels(hair_arr[:, :, :3])
    hair_mask = (hair_arr[:, :, 3] >= 25).astype(np.int32)
    # Remove only isolated 1px specks (neigh_sum == 1) while preserving 1px diagonal temple hair strands
    padded = np.pad(hair_mask, 1, mode="edge")
    neigh_sum = sum(padded[dy : dy + 1024, dx : dx + 1024] for dy in range(3) for dx in range(3))
    hair_keep = (hair_mask == 1) & (neigh_sum >= 2)
    hair_arr[:, :, 3] = np.where(hair_keep, 255, 0).astype(np.uint8)

    # The beard's two maps are tracked build inputs of their own, written from the VTF pair by
    # `tools/extract_beard_textures.py` (the same conversions this builder used to inline); the
    # pack's beard quadrant is built from those files, so the texture the repository hands out
    # and the texture the pack ships cannot drift apart.
    # The card gain (D109). The supplied beard is thin, dense, near-white strands (mean RGB 164);
    # with no shadowing between them and a `generic` material that has no specular, PD2's lighting
    # drove it to near 255 in game, where it read as frost rather than hair — white on white leaves
    # no dark separation. The hair card keeps its 0.86; the beard ships at 0.65, which is 0.72 of
    # the 0.90 it carried before (the user picked that factor off a four-panel shading test).
    # Reversible: it changes no material, only the colour of one atlas quadrant.
    beard_arr = load_beard_texture("df")
    beard_rgb_scaled = np.clip(beard_arr[:, :, :3].astype(np.float32) * BEARD_RGB_GAIN, 0, 255)
    beard_core = beard_arr[:, :, 3] >= 12
    pad_b = np.pad(beard_core.astype(np.int32), 1, mode="edge")
    pad_rgb = np.pad(beard_rgb_scaled * beard_core[:, :, None], ((1, 1), (1, 1), (0, 0)), mode="edge")
    b_cnt = sum(pad_b[dy : dy + 512, dx : dx + 1024] for dy in range(3) for dx in range(3))
    b_rgb_sum = sum(pad_rgb[dy : dy + 512, dx : dx + 1024] for dy in range(3) for dx in range(3))
    beard_dil = b_cnt > 0
    fringe = beard_dil & (~beard_core)
    beard_rgb_scaled[fringe] = b_rgb_sum[fringe] / np.maximum(b_cnt[fringe, None], 1)
    beard_arr[:, :, :3] = np.clip(beard_rgb_scaled, 0, 255).astype(np.uint8)
    beard_arr[:, :, 3] = np.where(beard_dil, 255, 0).astype(np.uint8)

    lash_arr = load_vtf_rgba("eyelashes", (512, 512))
    lash_arr[:, :, 3] = np.where(lash_arr[:, :, 3] >= 25, 255, 0).astype(np.uint8)

    head_df_atlas[0:1024, 0:1024] = head_bm_arr
    head_df_atlas[0:512, 1024:2048] = teeth_bm_arr
    head_df_atlas[512:1024, 1024:1536] = eyes_bm_arr
    head_df_atlas[1024:2048, 0:1024] = hair_arr
    head_df_atlas[1024:1536, 1024:2048] = beard_arr
    head_df_atlas[1536:2048, 1024:1536] = lash_arr

    head_nm_atlas = np.zeros((2048, 2048, 4), dtype=np.uint8)
    head_nm_atlas[:, :] = [255, 128, 0, 128]
    head_nm_atlas[0:1024, 0:1024] = load_geralt_face_normal()
    head_nm_atlas[0:512, 1024:2048] = load_pd2_nm("teeths_nm", (1024, 512))
    head_nm_atlas[1024:2048, 0:1024] = load_pd2_nm("hair_n", (1024, 1024))
    head_nm_atlas[1024:1536, 1024:2048] = load_beard_texture("nm")
    head_nm_atlas[:, :, 0] = 255
    head_nm_atlas[:, :, 2] = 0

    src_anchor = np.array([0.0, 4.43, 65.80], dtype=np.float32)
    dst_anchor = np.array([0.0, 19.3, 171.8], dtype=np.float32)
    scale = 2.62

    def extract_geralt_part(
        mat_name: str, u_off: float, u_scale: float, v_off: float, v_scale: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        m = next(x for x in gm.meshes if x.material == mat_name)
        # Swap (a, b, c) -> (a, c, b) to convert Source Engine CW winding to PAYDAY 2 Diesel CCW winding
        idx = np.asarray(m.triangle_indices, dtype=np.int32).reshape(-1, 3)[:, [0, 2, 1]]

        p_raw = np.array([gm.vertices[vi].pos for vi in idx.ravel()], dtype=np.float32)
        n_raw = np.array([gm.vertices[vi].normal for vi in idx.ravel()], dtype=np.float32)
        uv_raw = np.array([gm.vertices[vi].uv for vi in idx.ravel()], dtype=np.float32).reshape(-1, 3, 2)

        # Shift all 3 vertices of each triangle by the same integer UV tile offset
        u_tile = np.floor(uv_raw[:, :, 0].mean(axis=1, keepdims=True))
        v_tile = np.floor(uv_raw[:, :, 1].mean(axis=1, keepdims=True))
        u_img = np.clip(uv_raw[:, :, 0] - u_tile, 0.002, 0.998).ravel()
        v_img = np.clip(uv_raw[:, :, 1] - v_tile, 0.002, 0.998).ravel()

        p_rot = np.column_stack([-p_raw[:, 0], -p_raw[:, 1], p_raw[:, 2]])
        n_rot = np.column_stack([-n_raw[:, 0], -n_raw[:, 1], n_raw[:, 2]])
        p = (p_rot - src_anchor) * scale + dst_anchor
        n = n_rot.copy()
        t = np.arange(len(p), dtype=np.int32).reshape(-1, 3)

        if mat_name == "Geralt_head_BM":
            w_bot = np.clip((163.8 - p[:, 2]) / 5.5, 0.0, 1.0)
            w_front = np.clip((p[:, 1] - 1.0) / 7.0, 0.0, 1.0)
            w_back = np.clip((1.0 - p[:, 1]) / 6.0, 0.0, 1.0)
            p[:, 2] -= 4.8 * (w_bot ** 1.1)
            p[:, 0] *= 1.0 + 0.12 * (w_bot ** 1.4)
            p[:, 1] += 0.45 * w_bot * w_front - 0.5 * w_bot * w_back
        elif mat_name == "hair_d":
            w_low = np.clip((161.5 - p[:, 2]) / 6.5, 0.0, 1.0)
            p[:, 0] *= 1.0 - 0.10 * (w_low ** 1.2)
            p[:, 2] -= 1.8 * w_low
            center = np.array([0.0, 4.0, 172.0], dtype=np.float32)
            radial = p - center
            radial /= np.maximum(np.linalg.norm(radial, axis=1, keepdims=True), 1e-6)
            dot = np.sum(n * radial, axis=1)
            n[dot < -0.05] *= -1.0
            n = 0.75 * n + 0.25 * radial
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        elif mat_name == "beard_d":
            p[:, 1] += 0.18
            p[:, 0] += 0.06 * np.sign(p[:, 0])
        elif mat_name == "Eyes_BM":
            n = soften_eyeball_normals(n)

        u_atlas = u_off + u_scale * u_img
        v_img_atlas = v_off + v_scale * v_img
        uv_diesel = np.column_stack([u_atlas, 1.0 - v_img_atlas]).astype(np.float32)
        return p, n.astype(np.float32), uv_diesel, t

    a0_v, a0_n, a0_uv, a0_t = [], [], [], []
    for mname, uo, us, vo, vs in [
        ("Geralt_head_BM", 0.0, 0.5, 0.0, 0.5),
        ("Teeths_BM", 0.5, 0.5, 0.0, 0.25),
        ("Eyes_BM", 0.5, 0.25, 0.25, 0.25),
    ]:
        p, n, uv, t = extract_geralt_part(mname, uo, us, vo, vs)
        off = sum(len(x) for x in a0_v)
        a0_v.append(p)
        a0_n.append(n)
        a0_uv.append(uv)
        a0_t.append(t + off)

    a1_v, a1_n, a1_uv, a1_t = [], [], [], []
    for mname, uo, us, vo, vs in [
        ("hair_d", 0.0, 0.5, 0.5, 0.5),
        ("beard_d", 0.5, 0.5, 0.5, 0.25),
        ("eyelashes", 0.5, 0.25, 0.75, 0.25),
    ]:
        p, n, uv, t = extract_geralt_part(mname, uo, us, vo, vs)
        off = sum(len(x) for x in a1_v)
        a1_v.append(p)
        a1_n.append(n)
        a1_uv.append(uv)
        a1_t.append(t + off)

    atom0_mesh = {
        "verts": np.vstack(a0_v),
        "normals": np.vstack(a0_n),
        "uvs": np.vstack(a0_uv),
        "tris": np.vstack(a0_t),
    }
    atom1_mesh = {
        "verts": np.vstack(a1_v),
        "normals": np.vstack(a1_n),
        "uvs": np.vstack(a1_uv),
        "tris": np.vstack(a1_t),
    }

    # Two atoms, not one: vanilla Bonnie's `g_head` is exactly this pair — atom 0 the opaque
    # `mtr_head` (face, teeth, eyes), atom 1 the `ALPHA_MASKED` `mtr_hair` (hair/beard/lash cards) —
    # and a merged atom cannot be both. A masked material with a contour renders black in game
    # (D107), and without the contour the head is the one player head no outline pass can see.
    # The orthonormal frames (D111): the `compute_tangents` fallback this call used to take
    # never orthogonalised V against U, so every card vertex stored a basis ~11° sheared from
    # the vanilla convention (|U·V| 0.195 vs vanilla's 0.0) — the shader's binormal came from
    # an inconsistent V on the strand/beard/lash cards. `tangents.tangent_frames` stores the
    # vanilla basis exactly (U normal to N, V = ±cross(N, U), |U·V| ~ 6e-8), with the sign
    # accumulated from the UV map per vertex — the same code path the L4D2 head uses.
    packed_rust_head = _prepare_combined_head_arrays(
        atom0_mesh,
        atom1_mesh,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=True,
    )

    def encode_geralt_head_df_dds(arr: np.ndarray, face_bc3: bytes) -> bytes:
        """Encode Geralt's 2048x2048 head_df atlas with supplied face BC1 colour blocks and cutout mips."""
        lvl0 = np.frombuffer(dds._level_payload(arr), dtype=np.uint8).reshape(512, 512, 16).copy()
        face_blocks = np.frombuffer(face_bc3, dtype=np.uint8).reshape(256, 256, 16)
        lvl0[:256, :256, 0:8] = [18, 18, 0, 0, 0, 0, 0, 0]
        lvl0[:256, :256, 8:16] = face_blocks[:, :, 8:16]
        return encode_cutout_head_df_dds(
            arr, base_payload=lvl0.tobytes(), mask_alpha=255, mask_coverage=64.0
        )

    head_df_dds = encode_geralt_head_df_dds(head_df_atlas, head_bm_bc3)
    head_nm_dds = encode_rgba_dds(head_nm_atlas)

    portrait = render_head_portrait(
        atom0_mesh, atom1_mesh, head_df_atlas[:, :, :3], head_df_atlas, alpha_cut=True
    )
    icon_dds = make_character_icon_dds(portrait)

    fps_zip = ROOT / "references" / "templates" / "Heister - FPS Gloves in TPS 2.zip"
    with zipfile.ZipFile(fps_zip) as zf:
        rust_model = patch_female_heister_model(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{WILD_UNIT_DIR}/npc_criminal_wild_1.model"),
            head_drawables=["g_head"],
            collapse_drawables=[],
            head_mat_name="mtr_head",
            hair_mat_name="mtr_hair",
            packed_head=packed_rust_head,
        )
        rust_obj = zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{WILD_UNIT_DIR}/npc_criminal_wild_1.object")
        rust_menu_obj = zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{WILD_UNIT_DIR}/npc_criminal_wild_1_menu.object")
        rust_mtr = patch_wild_material_config(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{WILD_UNIT_DIR}/mtr_criminal_wild_1.material_config"),
            alpha_ref="0.05",
        )
        rust_mtr_cc = patch_wild_material_config(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{WILD_UNIT_DIR}/mtr_criminal_wild_1_cc.material_config"),
            alpha_ref="0.05",
        )
        rust_chill_mtr = patch_wild_material_config(
            zf.read(f"{FPS_GLOVES_ZIP_PREFIX}{CHILL_UNIT_DIR}/mtr_criminal_wild_1.material_config"),
            alpha_ref="0.05",
        )

    prefix = "Geralt over Rust"
    files = {
        f"{prefix}/{WILD_ICON_PATH}": icon_dds,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1.model": rust_model,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1_menu.model": rust_model,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1.object": rust_obj,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1_menu.object": rust_menu_obj,
        f"{prefix}/{WILD_UNIT_DIR}/mtr_criminal_wild_1.material_config": rust_mtr,
        f"{prefix}/{WILD_UNIT_DIR}/mtr_criminal_wild_1_cc.material_config": rust_mtr_cc,
        f"{prefix}/{CHILL_UNIT_DIR}/mtr_criminal_wild_1.material_config": rust_chill_mtr,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1_head_df.texture": head_df_dds,
        f"{prefix}/{WILD_UNIT_DIR}/npc_criminal_wild_1_head_nm.texture": head_nm_dds,
    }
    write_deterministic_zip(files, out_zip_paths)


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
        single_atom=True,
        double_side_atom1=True,
    )
    packed_chill_head = _prepare_combined_head_arrays(
        atom0_mesh,
        atom1_mesh,
        bone_offset=1,  # suit_chill SkinBones: [Hips, Spine2, Neck, Head]
        jaw_lift=7.5,
        single_atom=True,
        double_side_atom1=True,
    )

    portrait = render_head_portrait(
        atom0_mesh,
        atom1_mesh,
        head_df_atlas[:, :, :3],
        head_df_atlas,
        alpha_cut=True,
        z_center=175.0,
        scale=8.4,
    )
    icon_dds = make_character_icon_dds(portrait)
    head_df_dds = encode_cutout_head_df_dds(head_df_atlas, base_payload=head_df_base)
    head_nm_dds = encode_rgba_dds(head_nm_atlas)

    def patch_suit_model(model_bytes: bytes, packed_head: dict) -> bytes:
        return patch_female_heister_model(
            model_bytes,
            head_drawables=["g_head_old_hoxton"],
            collapse_drawables=[],
            head_mat_name="mtr_head",
            hair_mat_name=None,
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


def main() -> None:
    determinism.enter(__file__)
    me2_dir = ensure_me2_extracted(EXTRACT_DIR / "me2_extract")
    geralt_root = ensure_geralt_extracted(EXTRACT_DIR / "geralt_extract")
    flat_nm = np.zeros((512, 512, 4), dtype=np.uint8)
    flat_nm[:, :] = [255, 128, 0, 128]
    sec_nm_dds = encode_rgba_dds(flat_nm)

    build_l4d2_hila_head(me2_dir, sec_nm_dds=sec_nm_dds)
    build_geralt_rust_mod(
        geralt_root,
        [dist_path(ROOT, "Geralt_over_Rust.zip")],
    )


if __name__ == "__main__":
    main()
