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

from dataclasses import dataclass, field

import numpy as np

import xps_import as xi

ROOT_REFERENCES = "references/characters"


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
    extra={
        # Miranda's `25_MirandaHair` runs down past the shoulders (z 142 in the
        # source); the mask-off hair cards are collapsed on Hila, so the long
        # locks hang over the collar rather than being hidden inside it.
        "long_hair": True,
    },
)

PLANS: dict[str, HeadPlan] = {plan.name: plan for plan in (GERALT_ARMOR, MIRANDA_CUSTOM)}


def build_parts(plan: HeadPlan):
    """Map a plan's meshes into one merged soup plus the per-tile images it drew.

    Returns `(mesh, images, parts, scale, translation)`:

    * `mesh` — `verts`/`normals`/`uvs`/`tris`, the keys `_prepare_combined_head_arrays`
      takes, with the parts concatenated in plan order;
    * `images` — atlas tile name -> RGBA array in image order (top row first);
    * `parts` — the `SourcePart`s themselves, so a caller can split opaque from
      cutout triangles without walking the scene a second time (walking twice is
      how a builder drifts from the geometry it measured);
    * `scale`, `translation` — the fit that was applied.
    """
    import xps_head_atlas as atlas

    scene = plan.scene_object()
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
    if not parts:
        raise ValueError(f"{plan.name}: nothing mapped")
    return xi.merge_parts(parts), images, parts, scale, translation
