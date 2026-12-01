"""The two XPS heads this repository ships replacements for, as build plans.

`xps.py` reads a scene and `xps_import.py` puts one mesh into Diesel space; this
module is the hand-written part in between — which meshes of a hundred-mesh
outfit are the head, which atlas tile each of them draws, and what each pack's
manifest needs to know. Everything downstream (`build_xps_head_mods.py`) is
shared, so a new XPS head is a table entry and nothing else.

Landmark note: the two sources are cut from different bodies at different
scales, so the fit is per-head. Geralt's XPS head is a *slightly* oversized
33 cm skull and lands at scale 1.08; Miranda's is a 22 cm doll head that has to
grow to 1.17 to reach Hila's. Neither is close to 1.0, which is why the fit is
measured (eyes + crown) instead of assumed.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
import io
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image

import xps_import as xi

REPO_ROOT = Path(__file__).resolve().parents[2]
ROOT_REFERENCES = str(REPO_ROOT / "references" / "characters")


def _to_pd2(positions: np.ndarray) -> np.ndarray:
    """XPS scene space (Y up, +Z towards the viewer, source units) -> Diesel cm."""
    return np.stack([-positions[:, 0], positions[:, 2], positions[:, 1]], axis=1) * 100.0


@dataclass(frozen=True)
class PartPlan:
    """One source mesh -> one atlas tile."""

    mesh: str            # XPS mesh name prefix
    tile: str            # key of `xps_head_atlas.HEAD_TILES`
    cutout: bool = False  # drawn by the masked atom


@dataclass(frozen=True)
class HeadPlan:
    """Everything a builder needs about one source head."""

    name: str
    archive: str                  # repo-relative source zip
    scene: str                    # the .xps inside it
    face: str                     # mesh whose crown sets the fit
    eyes: str                     # eyeball mesh (the fit's other landmark)
    skull: str                    # mesh that carries the cranium (the crown)
    parts: tuple[PartPlan, ...]
    eye_z: float                  # target eye midpoint height, Diesel cm
    eye_y: float                  # target eye midpoint depth (forward), Diesel cm
    eye_ipd: float                # target distance between eyeball centres, Diesel cm
    crown_z: float                # crown height the fit should land near (a check, not an input)
    portrait_z: float             # icon render centre
    portrait_scale: float
    #: Per-tile art fix for a source whose cards arrive crushed: `{tile: {"floor": ..,
    #: "pivot": .., "tint": (r, g, b)}}` or spec-strand composition, applied by `dress_cards`.
    card_art: dict = field(default_factory=dict)
    #: Per-tile cutout threshold; tiles not named here use the builder's 0.25.
    cutout_coverage: dict = field(default_factory=dict)
    #: Repo-relative diffuse overrides `{tile: (zip_path, member)}` applied in `build_parts`.
    texture_overrides: dict[str, tuple[str, str]] = field(default_factory=dict)
    #: Repo-relative normal-map overrides `{tile: image_path}` applied in `_normal_atlas`
    #: after the scene's own `_Norm` slots: a user-supplied authored map replaces the
    #: source tile's, through the same `fit_image` + `pd2_normal_channels` path.
    normal_overrides: dict[str, str] = field(default_factory=dict)
    #: Alpha value written to covered cutout texels (255 = full gloss; ~20 = matte hair/lashes
    #: above `alpha_ref = 0.05` = 12.75, encoded with coverage-preserving mips).
    cutout_alpha: int = 255
    #: Rebuild orthonormal Gram-Schmidt tangent frames (`tangents.tangent_frames`) when
    #: the source scene's UV seams leave T/B sheared (`|U·V| -> 1`).
    orthonormal_tangents: bool = False
    #: Per-tile tangent-space normal XY attenuation (`{tile: scale}` in 0..1).
    normal_strength: dict[str, float] = field(default_factory=dict)
    extra: dict = field(default_factory=dict)

    def scene_object(self) -> xi.XpsScene:
        return xi.XpsScene.open(f"{ROOT_REFERENCES}/{self.archive}")

    def fit(self, scene: xi.XpsScene) -> tuple[float, np.ndarray]:
        """Scale/translation that takes this head onto the target head's eyes."""
        return self.fit_eyes(scene)

    def fit_eyes(self, scene: xi.XpsScene) -> tuple[float, np.ndarray]:
        """Fit on the eye pair: spacing sets the scale, the midpoint the offset."""
        left, right = xi.eyeball_centres(_to_pd2(scene.mesh(self.eyes).positions))
        half = self.eye_ipd / 2.0
        centre = np.array([0.0, self.eye_y, self.eye_z])
        return xi.similarity_from_eyes(
            left, right, centre + np.array([-half, 0.0, 0.0]), centre + np.array([half, 0.0, 0.0])
        )

    def check_fit(self, scene: xi.XpsScene) -> dict[str, float]:
        """What the fit actually produced, for the builder to print and a test to bound."""
        scale, translation = self.fit(scene)
        crown = xi._crown(_to_pd2(scene.mesh(self.skull).positions)) * scale + translation
        left, right = xi.eyeball_centres(_to_pd2(scene.mesh(self.eyes).positions))
        eye = 0.5 * (left + right) * scale + translation
        return {
            "scale": float(scale),
            "eye_z": float(eye[2]),
            "eye_y": float(eye[1]),
            "ipd": float(np.linalg.norm(right - left) * scale),
            "crown_z": float(crown[2]),
        }


GERALT_ARMOR = HeadPlan(
    name="Geralt armor set",
    archive="Geralt armor set.zip",
    scene="Geralt armor set/xps.xps",
    face="40_geralt head",
    eyes="4_geralt eye",
    skull="40_geralt head",
    parts=(
        PartPlan("40_geralt head", "face"),
        PartPlan("40_geralt teeth", "teeth"),
        PartPlan("4_geralt eye", "eyes"),
        PartPlan("41_hair", "hair", cutout=True),
        PartPlan("5_item", "hair", cutout=True),
        PartPlan("7_eyelashes", "lashes", cutout=True),
    ),
    eye_z=174.9,
    eye_y=15.5,
    eye_ipd=6.1,
    crown_z=187.6,
    portrait_z=176.5,
    portrait_scale=8.2,
    extra={
        # `41_hair 10` is stored with a leading space in its name (`41_ hair 10`);
        # the prefix match above is `41_hair`, so it is skipped on purpose rather
        # than silently matched with a space-stripping rule that would also match
        # something else on the next scene.
        "skipped": ("41_ hair 10",),
        "eyelashes": "7_eyelashes_0.1_16_16",
    },
)

MIRANDA_CUSTOM = HeadPlan(
    name="Miranda Lawson Custom Outfit",
    archive="Miranda Lawson Custom Outfit.zip",
    scene="Miranda Lawson Custom Outfit/xps.xps",
    face="24_MirandaFace",
    eyes="24_MirandaEyes",
    skull="24_MirandaScalp",
    parts=(
        PartPlan("24_MirandaFace", "face"),
        PartPlan("24_MirandaEyes", "eyes"),
        PartPlan("24_MirandaScalp", "scalp"),
        PartPlan("24_MirandaNeck", "neck"),
        PartPlan("25_MirandaHair", "hair", cutout=True),
        PartPlan("7_MirandaLashes", "lashes", cutout=True),
    ),
    eye_z=174.9,
    eye_y=15.5,
    eye_ipd=6.1,
    crown_z=187.6,
    portrait_z=176.0,
    portrait_scale=8.4,
    # Miranda's source hair diffuse (`HMF_HIR_PROMiranda_Diff Brown.tga`) is a nearly
    # flat brown-skewed dark base (p50 6/4/3, R:G:B ~ 2.3:1.5:1.0) because Mass Effect 2's
    # UE3 hair shader carried all per-strand relief in `HMF_HIR_PROMiranda_Spec.tga`
    # (slot 3 of `25_MirandaHair`, greyscale p5=36..p95=180). Multiplying `Diff Brown`
    # alone (D114) amplified the 2.3:1.0 brown bias into chestnut brown against her
    # neutral-black `Scalp_Diff` (p50 8/8/8, p95 28/28/27) while leaving `mtr_hair` at
    # `diffuse.a = 255` (100% gloss) and un-orthonormalized tangents (`max|U·V| = 0.9999`),
    # producing wet-plastic specular glare in game. Composing the hair tile from her own
    # `Spec.tga` strand mask + `Diff` luminance at neutral raven-black (`p50 ~ 19/18/17`,
    # `p95 ~ 30/28/27`), dropping `cutout_alpha` to 20 (7.8% gloss, matching matte skin
    # 18 while safely above `alpha_ref = 0.05` = 12.75 with coverage-preserving mips),
    # rebuilding orthonormal tangents, and damping steep hair normal ridges (`0.45`)
    # kills the plastic glare while keeping natural dark/black hair with crisp strands.
    card_art={
        "hair": {
            "spec_archive": "Miranda Lawson Custom Outfit.zip",
            "spec": "HMF_HIR_PROMiranda_Spec.tga",
            "base": 10.5,
            "spec_gain": 30.0,
            "lum_gain": 12.0,
            "rgb": (1.10, 0.97, 0.94),
        },
        "lashes": {"floor": 26.0, "pivot": 96.0, "tint": (16, 12, 8)},
    },
    # A hair sheet is a broad mass and a lash fan is a spray of thin strands: at 0.25
    # the fan's gaps close up and the lashes read as one card. Cut at 0.5 they measure
    # 0.231 coverage, which is vanilla Hila's own lash diffuse to the thousandth.
    cutout_coverage={"lashes": 0.5},
    # User-supplied 256x256 eye diffuse override (PR #101): crisp blue iris detail and
    # upper-left catchlight on the exact `24_MirandaEyes` UV layout.
    texture_overrides={
        "eyes": ("references/textures/Miranda_Eyes_Diff.zip", "Miranda_Eyes_Diff.png"),
    },
    cutout_alpha=20,
    orthonormal_tangents=True,
    normal_strength={"hair": 0.45},
    extra={
        # Miranda's `25_MirandaHair` runs down past the shoulders (z 142 in the
        # source); the mask-off hair cards are collapsed on Hila, so the long
        # locks hang over the collar rather than being hidden inside it.
        "long_hair": True,
    },
)

# `Miranda_over_Hila_v3` is `Miranda_over_Hila_v2`'s geometry, diffuse atlas and
# `card_art` with one change: the face tile's normal map is the owner's authored
# ME2 face normal (`references/textures/HMF_HED_PROMiranda_Face_Norm.png`, a re-save
# of the ME2 `HMF_HED_PROMiranda_Face_Norm.tga`) instead of the flattened copy inside
# the XPS archive. The archive's own `HMF_HED_PROMiranda_Face_Norm.png` is the same
# map with its blue (Z) channel clamped to 255 and R/G re-authored; PD2's shader
# reads only red (X) and green (Y), so the override swaps the face's bump detail
# without touching any other tile or any mesh.
MIRANDA_V3 = dataclasses.replace(
    MIRANDA_CUSTOM,
    name="Miranda Lawson Custom Outfit v3",
    normal_overrides={
        "face": "references/textures/HMF_HED_PROMiranda_Face_Norm.png",
    },
)

PLANS: dict[str, HeadPlan] = {plan.name: plan for plan in (GERALT_ARMOR, MIRANDA_CUSTOM, MIRANDA_V3)}


def build_parts(plan: HeadPlan, scene: xi.XpsScene | None = None):
    """Map a plan's meshes into one merged soup plus the per-tile images it drew.

    Returns `(mesh, images, parts, scale, translation)`:

    * `mesh` — `verts`/`normals`/`uvs`/`tris`, the keys `_prepare_combined_head_arrays`
      takes, with the parts concatenated in plan order;
    * `images` — atlas tile name -> RGBA array in image order (top row first);
    * `parts` — the `SourcePart`s themselves, so a caller can split opaque from
      cutout triangles without walking the scene a second time (walking twice is
      how a builder drifts from the geometry it measured);
    * `scale`, `translation` — the fit that was applied.

    A caller that already opened the scene passes it in (`scene`), so the binary
    `.xps` is parsed once for the whole build; otherwise this opens and closes its
    own.
    """
    import xps_head_atlas as atlas

    own_scene = scene is None
    if own_scene:
        scene = plan.scene_object()
    try:
        scale, translation = plan.fit(scene)
        parts, images = [], {}
        for part_plan in plan.parts:
            meshes = scene.meshes(part_plan.mesh)
            if not meshes:
                raise KeyError(f"{plan.name}: no mesh starts with {part_plan.mesh!r}")
            for mesh in meshes:
                tile = atlas.HEAD_TILES[part_plan.tile]
                part = xi.map_part(
                    mesh,
                    xi.HeadAtlasTile(tile.x, tile.y, tile.w, tile.h),
                    scale=scale,
                    translation=translation,
                    tile_name=part_plan.tile,
                    cutout=part_plan.cutout,
                )
                if part is None:
                    continue
                parts.append(part)
                if part_plan.tile not in images:
                    images[part_plan.tile] = atlas.fit_image(
                        scene.texture(mesh.texture(0)), (tile.w, tile.h)
                    )
        for tile_name, (zip_rel, member) in plan.texture_overrides.items():
            tile = atlas.HEAD_TILES[tile_name]
            with zipfile.ZipFile(REPO_ROOT / zip_rel) as zf:
                with Image.open(io.BytesIO(zf.read(member))) as im:
                    images[tile_name] = atlas.fit_image(im, (tile.w, tile.h))
        if not parts:
            raise ValueError(f"{plan.name}: nothing mapped")
        return xi.merge_parts(parts), images, parts, scale, translation
    finally:
        if own_scene:
            scene.close()
