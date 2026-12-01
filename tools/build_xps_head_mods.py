#!/usr/bin/env python3
"""The head-only replacement pack taken from XPS scenes (`Geralt_Armor_over_Rust`).

    .venv/bin/python tools/build_xps_head_mods.py            # Geralt_Armor_over_Rust
    .venv/bin/python tools/build_xps_head_mods.py geralt     # same

Writes, through the same emitters the other head packs use:

    dist/Geralt/Geralt_Armor_over_Rust.zip        (npc_criminal_wild_1)

`Miranda_Custom_over_Hila` (v1) was retired in D126 (and its `.glb` pack in
D127) once `Miranda_over_Hila_v2` was accepted; `ensure_miranda_custom()` still
builds its Diesel zip into `build/xps_heads/Miranda_Custom_over_Hila.zip` on
demand as the v1 reference intermediate for `tests/test_xps_heads.py` and
`tests/test_miranda_v2.py`.

Both are *heads only*: nothing else of the outfit, no body, no first-person
arms, no voice. What each pack replaces is the target's `g_head` drawable, so
the vanilla body, collar and everything else stay exactly as the game ships
them — which is also why the two callers reuse `patch_female_heister_model` and
`_prepare_combined_head_arrays` from `build_joy_head_mods.py` instead of writing
a second model patcher.

Two atoms, not one, for the same reason Geralt over Rust has two: atom 0 draws
the opaque `mtr_head` (face, teeth, eyes), atom 1 the `ALPHA_MASKED`
`mtr_hair`/`mtr_lashes` cards (hair, lashes). A masked material with a contour
renders black (D107); a single atom cannot be both.

The source side is `xps_head_plans.py` (which meshes are the head, and where it
lands in Diesel centimetres) over `xps_import.py` (space, UV repeats, winding).
Neither builder holds a number that a scene could state.
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import build_joy_head_mods as joy  # noqa: E402
import dds  # noqa: E402
import determinism  # noqa: E402
import xps_head_atlas as atlas_mod  # noqa: E402
import xps_head_plans as plans  # noqa: E402
import xps_import as xi  # noqa: E402
from dist_paths import dist_path  # noqa: E402


def _smoothstep(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def break_hair_at_collar(verts: np.ndarray, *, z_top: float, z_bottom: float) -> np.ndarray:
    """Fade a long hair sheet in below the jaw, for a target whose clearance masks are off.

    Hila's own hair is two hidden drawables (`g_hair_mask_off/_on`) that the pack
    collapses, and her collar is authored around *her* bob. Miranda's hair reaches
    the shoulders, so the part of it that would sit inside the collar is blended
    down onto the neck axis rather than being left to intersect the coat. Above
    `z_top` nothing moves; below `z_bottom` the sheet is on the neck's radius.
    """
    out = verts.copy()
    z = out[:, 2]
    weight = 1.0 - _smoothstep((z - z_bottom) / max(z_top - z_bottom, 1e-6))
    if not weight.any():
        return out
    radial = out[:, :2].copy()
    radius = np.linalg.norm(radial, axis=1, keepdims=True)
    target = np.minimum(radius, 7.0)
    shrunk = radial / np.maximum(radius, 1e-6) * target
    keep_locks = np.clip((158.0 - z) / 6.0, 0.0, 1.0)  # the long locks may hang past the collar
    weight = weight * (1.0 - keep_locks)
    out[:, :2] = radial * (1.0 - weight[:, None]) + shrunk * weight[:, None]
    return out


def lift_crushed_art(rgba: np.ndarray, *, floor: float, pivot: float,
                     tint: tuple[int, int, int] | None = None) -> np.ndarray:
    """Raise an authored near-black albedo off the floor, keeping the hue and the alpha.

    Both of Miranda's card textures arrive crushed: her hair diffuse never leaves
    0..36 across the whole covered area (p50 6/4/3, p99 23/15/9) and her lash art is
    literally `(0, 0, 0)`. Shaded through a `generic` specular lobe a near-black
    albedo has nothing to say but its highlight, which in game reads as glossy black
    ribbons rather than as hair and as one solid black wing rather than as lashes —
    the 2026-11-29 report.

    The remap is the one the over-Hila bob needed (D111/D112): one scalar per texel,
    `floor..pivot` mapped linearly over the texels at or below `pivot`, everything
    above untouched, so the strand separation is what gets scaled up rather than
    invented. The alpha channel is not touched — it is the cutout.

    A multiplicative remap cannot move a texel that is *exactly* black, and her lash
    art is exactly black (every channel 0 over the whole tile). Those texels take
    `tint`, which is vanilla's own lash albedo `(16, 12, 8)`: the darkest colour the
    game's own lashes carry, so the cards read as lashes rather than as a silhouette.
    """
    arr = np.asarray(rgba, dtype=np.float64).copy()
    m = arr[..., :3].max(axis=2)
    t = np.clip(m / pivot, 0.0, 1.0)
    f = floor + t * (pivot - floor)
    scale = np.where(m > 0.0, f / np.maximum(m, 1e-8), 0.0)
    out = arr[..., :3] * scale[..., None]
    out = np.where(m[..., None] > pivot, arr[..., :3], out)
    if tint is not None:
        out = np.where(m[..., None] <= 0.0, np.asarray(tint, np.float64), out)
    arr[..., :3] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return arr.astype(np.uint8)


def infuse_strand_spec(
    rgba: np.ndarray,
    spec_rgba: np.ndarray,
    *,
    base: float,
    spec_gain: float,
    lum_gain: float,
    rgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> np.ndarray:
    """Compose raven-black strand diffuse from a flat dark base + per-strand spec mask.

    UE3/ME2 hair cards store a nearly flat dark base in `_Diff` (whose 2.3:1.0 R:B
    skew turns chestnut brown if multiplied) while painting individual hair strands in
    `_Spec`. Mapping the greyscale `_Spec` strand relief plus `_Diff` luminance onto a
    neutral dark raven-black range preserves natural black hair colour matching
    `Scalp_Diff` while giving each lock visible strand separation without specular glare.
    """
    src = np.asarray(rgba, dtype=np.uint8)
    out = src.copy()
    lum = (
        0.299 * src[..., 0].astype(np.float64)
        + 0.587 * src[..., 1].astype(np.float64)
        + 0.114 * src[..., 2].astype(np.float64)
    ) / 255.0
    sp = np.asarray(spec_rgba[..., 0], dtype=np.float64) / 255.0
    curve = 0.45 * sp + 0.55 * (sp * sp)
    val = base + spec_gain * curve + lum_gain * lum
    rw, gw, bw = rgb
    out[..., 0] = determinism.floor8(val * rw, "hair_strand_r")
    out[..., 1] = determinism.floor8(val * gw, "hair_strand_g")
    out[..., 2] = determinism.floor8(val * bw, "hair_strand_b")
    return out


def attenuate_normal_xy(nm_rgba: np.ndarray, strength: float) -> np.ndarray:
    """Scale PD2 normal-map tangent XY channels (G=Y, A=X) toward neutral 128."""
    out = nm_rgba.copy()
    num = int(round(strength * 1000.0))
    for ch in (1, 3):
        centered = out[..., ch].astype(np.int32) - 128
        scaled = (centered * num + 128000 + 500) // 1000
        out[..., ch] = np.clip(scaled, 0, 255).astype(np.uint8)
    return out


def dress_cards(images: dict[str, np.ndarray], art: dict[str, dict],
                scenes: dict[str, xi.XpsScene] | None = None) -> dict[str, np.ndarray]:
    """Apply the per-tile art fixes a plan asks for (`HeadPlan.card_art`).

    `scenes` lets a caller hand in already-open archives (keyed by archive name,
    as in `HeadPlan.archive`), so the spec texture is read from the same scene the
    rest of the build parsed instead of re-opening the `.xps`. Any archive this
    call still has to open itself is closed *and removed from `scenes`* before it
    returns, so the caller's dict holds only the scenes it handed in.
    """
    out = dict(images)
    if scenes is None:
        scenes = {}
    opened: list[str] = []
    try:
        for tile, spec in art.items():
            if tile not in out:
                continue
            if "spec" in spec:
                arch = spec["spec_archive"]
                if arch not in scenes:
                    scenes[arch] = xi.XpsScene.open(f"{plans.ROOT_REFERENCES}/{arch}")
                    opened.append(arch)
                h, w = out[tile].shape[:2]
                spec_im = atlas_mod.fit_image(scenes[arch].texture(spec["spec"]), (w, h))
                out[tile] = infuse_strand_spec(
                    out[tile],
                    spec_im,
                    base=spec["base"],
                    spec_gain=spec["spec_gain"],
                    lum_gain=spec["lum_gain"],
                    rgb=tuple(spec.get("rgb", (1.0, 1.0, 1.0))),
                )
            else:
                out[tile] = lift_crushed_art(
                    out[tile], floor=spec["floor"], pivot=spec["pivot"], tint=spec.get("tint"))
        return out
    finally:
        # remove what this call opened, not just close it: leaving a closed scene in
        # the caller's dict would make its next reuse read from a closed archive
        for arch in opened:
            scenes.pop(arch).close()


def _pack_atoms(plan: plans.HeadPlan, mesh, parts) -> tuple[dict, dict, dict]:
    """Split the soup into the opaque and cutout atoms and pack them for Diesel.

    The split is by atlas tile, not by material name: the tiles a plan marks
    `cutout` (hair, lashes) are the ones drawn by the masked atom, and everything
    else is the opaque `mtr_head` atom.
    """
    cutout_tiles = {"hair", "lashes"}
    opaque_tris: list[np.ndarray] = []
    cut_tris: list[np.ndarray] = []
    offset = 0
    for part in parts:
        tris = part.tris + offset
        (cut_tris if part.tile in cutout_tiles else opaque_tris).append(tris)
        offset += len(part.positions)
    if offset != len(mesh["verts"]):
        raise AssertionError(f"{plan.name}: merged {len(mesh['verts'])} vertices, walked {offset}")

    def atom_from(tris: np.ndarray) -> dict[str, np.ndarray]:
        used, inverse = np.unique(tris.ravel(), return_inverse=True)
        return {
            "verts": mesh["verts"][used],
            "normals": mesh["normals"][used],
            "uvs": mesh["uvs"][used],
            "tris": inverse.reshape(-1, 3).astype(np.int32),
        }

    atom0 = atom_from(np.vstack(opaque_tris))
    # A head with no cards at all still needs an atom 1: the target's `g_head`
    # has two atoms and a material group of two, so an empty masked atom is a
    # degenerate triangle rather than a mismatch.
    atom1 = atom_from(np.vstack(cut_tris)) if cut_tris else {
        "verts": atom0["verts"][:3].copy(),
        "normals": atom0["normals"][:3].copy(),
        "uvs": np.zeros((3, 2), np.float32),
        "tris": np.array([[0, 1, 2]], np.int32),
    }
    packed = joy._prepare_combined_head_arrays(
        atom0,
        atom1,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=plan.orthonormal_tangents,
    )
    return packed, atom0, atom1


def _diffuse_atlas(plan: plans.HeadPlan, images: dict[str, np.ndarray]) -> np.ndarray:
    """The pack's `_head_df`: one atlas, the cutouts cut at the thresholds the plan names."""
    return atlas_mod.build(
        atlas_mod.HEAD_TILES,
        images,
        normal=False,
        cutout_tiles={"hair", "lashes"},
        cutout_alpha=plan.cutout_alpha,
        cutout_coverage=plan.cutout_coverage or 0.25,
    )


def _portrait(plan, atom0, atom1, images) -> Image.Image:
    """Front portrait for the character icon, from the same atlas the pack ships.

    `render_head_portrait` samples one RGB array for atom 0 and one RGBA array
    for atom 1; the pack's atlas is a single image with both halves, so each
    call is handed the whole atlas (the UVs are already in atlas space) and the
    icons come out of the exact pixels that ship.
    """
    df = _diffuse_atlas(plan, images)
    return joy.render_head_portrait(
        atom0, atom1, df[:, :, :3], df, alpha_cut=True,
        z_center=plan.portrait_z, scale=plan.portrait_scale,
    )


def _normal_override_image(plan: plans.HeadPlan, tile_name: str) -> np.ndarray | None:
    """The plan's supplied normal map for one tile, or `None` to use the scene's own slot.

    `HeadPlan.normal_overrides` names a loose image (`member` `None`) or a member inside a
    `.zip`, repo-relative in both cases. A name that is in the plan but not on disk is an
    error, not a silent fall back to the scene: a pack that claims a supplied map and ships
    the source's would look built while carrying the map it was meant to replace.
    """
    entry = plan.normal_overrides.get(tile_name)
    if entry is None:
        return None
    rel, member = entry
    path = ROOT / rel
    if not path.is_file():
        raise FileNotFoundError(f"{plan.name}: {tile_name} normal override {rel} is missing")
    if member is None:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGBA"), np.uint8)
    import zipfile

    with zipfile.ZipFile(path) as zf:
        with Image.open(io.BytesIO(zf.read(member))) as im:
            return np.asarray(im.convert("RGBA"), np.uint8)


def _normal_atlas(plan: plans.HeadPlan, images: dict[str, np.ndarray],
                  scene: xi.XpsScene | None = None) -> np.ndarray:
    """PD2 normal atlas from each source part's `_n` map, neutral where a part has none.

    XPS names its slots `_d01`/`_n01`/`_s01` (Geralt) or `_Diff`/`_Norm` (Miranda);
    only the normal slot is used here, and the conversion is the one every other
    pack ships (`dds.pd2_normal_channels`, invert Y for DirectX-authored
    sources, move X into alpha). A tile named in `plan.normal_overrides` takes the
    supplied image instead of the scene's slot and runs through the same conversion.

    A caller that already opened the scene passes it in, so the `.xps` is not
    parsed a second time just to read the normal slots.
    """
    own_scene = scene is None
    if own_scene:
        scene = plan.scene_object()
    try:
        normals: dict[str, np.ndarray] = {}
        for part_plan in plan.parts:
            if part_plan.tile in normals:
                continue
            image = _normal_override_image(plan, part_plan.tile)
            if image is None:
                meshes = scene.meshes(part_plan.mesh)
                if not meshes:
                    continue
                source = None
                for candidate in meshes[0].textures:
                    stem = candidate[0].rsplit(".", 1)[0].lower()
                    if stem.endswith("_n01") or stem.endswith("_norm"):
                        source = candidate[0]
                        break
                if source is None:
                    continue
                image = np.asarray(scene.texture(source).convert("RGBA"), np.uint8)
            tile = atlas_mod.HEAD_TILES[part_plan.tile]
            image = atlas_mod.fit_image(Image.fromarray(image), (tile.w, tile.h))
            nm_tile = dds.pd2_normal_channels(image, invert_y=True)
            if part_plan.tile in plan.normal_strength:
                nm_tile = attenuate_normal_xy(nm_tile, plan.normal_strength[part_plan.tile])
            normals[part_plan.tile] = nm_tile
        return atlas_mod.build(
            atlas_mod.HEAD_TILES, normals, normal=True,
        )
    finally:
        if own_scene:
            scene.close()


def _head_textures(
    plan: plans.HeadPlan,
    images: dict[str, np.ndarray],
    scene: xi.XpsScene | None = None,
) -> tuple[bytes, bytes]:
    df = _diffuse_atlas(plan, images)
    nm = _normal_atlas(plan, images, scene=scene)
    if plan.cutout_alpha < 255:
        df_dds = atlas_mod.encode(
            df,
            tiles=atlas_mod.HEAD_TILES,
            cutout_tiles={"hair", "lashes"},
            cutout_alpha=plan.cutout_alpha,
        )
    else:
        df_dds = atlas_mod.encode(df)
    return df_dds, atlas_mod.encode(nm)


def patch_hila_head_and_hair(xml_bytes: bytes) -> bytes:
    """Hila's `mtr_head` and `mtr_hair`, both pointed at this pack's one atlas.

    `patch_hila_material_config` (the L4D2 pack's) leaves `mtr_hair` and
    `mtr_lashes` alone because that pack only replaces head and lashes. This
    pack draws hair *and* lashes — one masked atom, one texture — so both
    materials are rewritten over the atlas, with the same two templates the Rust
    pack uses: an opaque contoured `mtr_head` and an `ALPHA_MASKED` `mtr_hair`.

    `mtr_head` also loses the ECP GSMA gloss map: it was authored for Hila's own
    UVs, and every other heister carries gloss in the diffuse alpha instead.
    """
    text = xml_bytes.decode("utf-8", errors="ignore")
    base = f"{joy.HILA_UNIT_DIR}/{joy.HILA_UNIT_STEM}"
    head = (
        '<material name="mtr_head" unique="true" '
        'render_template="generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{base}_head_df"/>\n'
        f'        <bump_normal_texture file="{base}_head_nm"/>\n'
        '        <variable value="0 0 0" type="vector3" name="contour_color"/>\n'
        '        <variable value="0" type="scalar" name="contour_opacity"/>\n'
        "    </material>"
    )
    hair = (
        '<material name="mtr_hair" unique="true" '
        'render_template="generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS" version="2">\n'
        f'        <diffuse_texture file="{base}_head_df"/>\n'
        f'        <bump_normal_texture file="{base}_head_nm"/>\n'
        '        <variable value="0.05" type="scalar" name="alpha_ref"/>\n'
        "    </material>"
    )
    for name, block in (("mtr_head", head), ("mtr_hair", hair)):
        text, count = re.subn(
            rf'<material\s+[^>]*name="{name}"[^>]*>.*?</material>', block, text, flags=re.DOTALL
        )
        if count != 1:
            raise ValueError(f"{name}: {count} blocks in the vanilla config, expected one")
    return text.encode("utf-8")


def build_geralt_armor() -> None:
    """`Geralt_Armor_over_Rust`: the XPS armour scene's head over Rust."""
    import zipfile

    plan = plans.GERALT_ARMOR
    # one parse of the .xps for the whole build: parts and the normal atlas share it
    with plan.scene_object() as scene:
        mesh, images, parts, scale, translation = plans.build_parts(plan, scene)
        print(f"{plan.name}: scale {scale:.4f}, {len(mesh['verts']):,} vertices")
        packed, atom0, atom1 = _pack_atoms(plan, mesh, parts)
        head_df_dds, head_nm_dds = _head_textures(plan, images, scene=scene)

    portrait = _portrait(plan, atom0, atom1, images)
    icon_dds = joy.make_character_icon_dds(portrait)

    fps_zip = ROOT / "references" / "templates" / "Heister - FPS Gloves in TPS 2.zip"
    wild = joy.WILD_UNIT_DIR
    chill = joy.CHILL_UNIT_DIR
    with zipfile.ZipFile(fps_zip) as zf:
        model = joy.patch_female_heister_model(
            zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{wild}/npc_criminal_wild_1.model"),
            head_drawables=["g_head"],
            collapse_drawables=[],
            head_mat_name="mtr_head",
            hair_mat_name="mtr_hair",
            packed_head=packed,
        )
        obj = zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{wild}/npc_criminal_wild_1.object")
        menu_obj = zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{wild}/npc_criminal_wild_1_menu.object")
        mtr = joy.patch_wild_material_config(
            zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{wild}/mtr_criminal_wild_1.material_config"))
        mtr_cc = joy.patch_wild_material_config(
            zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{wild}/mtr_criminal_wild_1_cc.material_config"))
        chill_mtr = joy.patch_wild_material_config(
            zf.read(f"{joy.FPS_GLOVES_ZIP_PREFIX}{chill}/mtr_criminal_wild_1.material_config"))

    prefix = "Geralt Armor over Rust"
    files = {
        f"{prefix}/{joy.WILD_ICON_PATH}": icon_dds,
        f"{prefix}/{wild}/npc_criminal_wild_1.model": model,
        f"{prefix}/{wild}/npc_criminal_wild_1_menu.model": model,
        f"{prefix}/{wild}/npc_criminal_wild_1.object": obj,
        f"{prefix}/{wild}/npc_criminal_wild_1_menu.object": menu_obj,
        f"{prefix}/{wild}/mtr_criminal_wild_1.material_config": mtr,
        f"{prefix}/{wild}/mtr_criminal_wild_1_cc.material_config": mtr_cc,
        f"{prefix}/{chill}/mtr_criminal_wild_1.material_config": chill_mtr,
        f"{prefix}/{wild}/npc_criminal_wild_1_head_df.texture": head_df_dds,
        f"{prefix}/{wild}/npc_criminal_wild_1_head_nm.texture": head_nm_dds,
    }
    joy.write_deterministic_zip(files, [dist_path(ROOT, "Geralt_Armor_over_Rust.zip")])


DEFAULT_MIRANDA_INTERMEDIATE = (
    Path(__file__).resolve().parent.parent / "build" / "xps_heads" / "Miranda_Custom_over_Hila.zip"
)


def build_miranda_custom(out_path: Path | None = None) -> Path:
    """`Miranda_Custom_over_Hila` (v1): build intermediate for v1-vs-v2 regression tests."""
    target = out_path or DEFAULT_MIRANDA_INTERMEDIATE
    plan = plans.MIRANDA_CUSTOM
    # one parse of the .xps for the whole build: parts, the hair spec card and the
    # normal atlas all read the same scene (the spec archive is the plan's own)
    with plan.scene_object() as scene:
        mesh, images, parts, scale, translation = plans.build_parts(plan, scene)
        images = dress_cards(images, plan.card_art, scenes={plan.archive: scene})
        print(f"{plan.name}: scale {scale:.4f}, {len(mesh['verts']):,} vertices")
        mesh["verts"] = break_hair_at_collar(mesh["verts"], z_top=163.0, z_bottom=151.0)
        packed, atom0, atom1 = _pack_atoms(plan, mesh, parts)
        head_df_dds, head_nm_dds = _head_textures(plan, images, scene=scene)

    portrait = _portrait(plan, atom0, atom1, images)
    icon_dds = joy.make_character_icon_dds(portrait)

    hila_root = joy.ensure_hila_extracted(joy.EXTRACT_DIR / "ecp_female")
    hair_objs = ["g_hair_mask_off", "g_hair_mask_on"]
    stem = joy.HILA_UNIT_STEM
    model = joy.patch_female_heister_model(
        (hila_root / f"{stem}.model").read_bytes(),
        head_drawables=["g_head"],
        collapse_drawables=hair_objs,
        head_mat_name="mtr_head",
        hair_mat_name="mtr_hair",
        packed_head=packed,
    )
    obj = joy.disable_objects_in_xml((hila_root / f"{stem}.object").read_bytes(), hair_objs)
    menu_obj = joy.disable_objects_in_xml(
        (hila_root / f"{stem}_menu.object").read_bytes(), hair_objs)
    mtr = patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female.material_config").read_bytes())
    mtr_cc = patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female_cc.material_config").read_bytes())

    prefix = "Miranda Custom over Hila"
    files = {
        f"{prefix}/{joy.HILA_ICON_PATH}": icon_dds,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}.model": model,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_menu.model": model,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}.object": obj,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_menu.object": menu_obj,
        f"{prefix}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{prefix}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_head_df.texture": head_df_dds,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_head_nm.texture": head_nm_dds,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    joy.write_deterministic_zip(files, [target])
    return target


def ensure_miranda_custom(out_path: Path = DEFAULT_MIRANDA_INTERMEDIATE) -> Path:
    """Return the v1 Miranda intermediate zip, building it on demand if absent."""
    if out_path.is_file():
        return out_path
    return build_miranda_custom(out_path)


BUILDERS = {
    "geralt": build_geralt_armor,
}


def main() -> None:
    determinism.enter(__file__)
    wanted = sys.argv[1:] or list(BUILDERS)
    for name in wanted:
        if name not in BUILDERS:
            raise SystemExit(f"unknown pack {name!r}; pick from {', '.join(BUILDERS)}")
        BUILDERS[name]()


if __name__ == "__main__":
    main()
