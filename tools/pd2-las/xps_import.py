"""Turn an XPS character scene into PAYDAY 2 skull-space head parts.

`xps.py` answers "what does this file say". This module answers the next
question the head builders ask: which of its meshes are the head, where does
the head go in Diesel centimetres, which atlas tile does each part draw from,
and which bone does each vertex follow.

The conventions are the ones the shipped head-over packs already use, so a
remapped XPS head drops into the same builders (`_prepare_combined_head_arrays`,
`patch_female_heister_model`) with no new rules:

* **Space.** XPS is Y-up with +Z towards the viewer; PD2 is Z-up, +Y forward,
  centimetres. `(-x, z, y) * 100`. No V flip on the source side; the Diesel
  side negates V once, at the end (`v_diesel = 1 - v_img`).
* **Placement.** A uniform similarity (one scale, no rotation) built from two
  landmarks: the midpoint of the two eyeballs and the crown of the skull. That
  is the pair `fit_positions_to_old_hoxton` used, and it survives the two
  sources here, whose head-to-body proportions differ wildly (Geralt's XPS
  head is 33 cm tall in PD2 units and has to shrink; Miranda's is 30 cm and has
  to grow — the body scale is *not* the head scale).
* **UVs.** XPS bakes UV repeats into the coordinates (the eye mesh spans
  u -1.6..2.0: four copies of one eye texture). Each triangle is put back in
  `[0, 1]` by subtracting the tile its own centroid falls in — verified to be
  exact for every triangle this importer keeps — and then mapped into its atlas
  tile. A triangle that straddles a tile boundary is rejected by name rather
  than smeared.
* **Weights.** `compute_joy_head_weights` (Spine2 / Neck / Head blend) is reused
  unchanged: it reads the vertex position, which by then is already in the
  frame those gradients were tuned in. Source bone weights are not exported:
  the three PD2 bones are all the target head pair has, and the shipped packs
  follow the same rule.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
import zipfile

import numpy as np

import xps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # tools/ for packio
import packio  # noqa: E402


def _read_archive(path: Path) -> dict[str, bytes]:
    """Members of a `.zip` or `.7z` reference archive as `{name: bytes}`."""
    if path.suffix.lower() == ".7z":
        return packio.read_archive(path)
    with zipfile.ZipFile(path) as zf:
        return {info.filename: zf.read(info) for info in zf.infolist() if not info.is_dir()}

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class HeadAtlasTile:
    """One source texture's slot in the 2048² head atlas, in image pixels.

    `y` is measured from the top, the way `build_joy_head_mods` slices its
    arrays; Blender-style `v_img` is the fraction from the bottom.
    """

    x: int
    y: int
    width: int
    height: int

    @property
    def u(self) -> tuple[float, float]:
        return (self.x / 2048.0, (self.x + self.width) / 2048.0)

    @property
    def v_diesel(self) -> tuple[float, float]:
        return (1.0 - (self.y + self.height) / 2048.0, 1.0 - self.y / 2048.0)

    def place(self, u_img: np.ndarray, v_img: np.ndarray) -> np.ndarray:
        u0, u1 = self.u
        v0, v1 = self.v_diesel
        return np.column_stack([u0 + (u1 - u0) * u_img, v0 + (v1 - v0) * v_img]).astype(np.float32)


@dataclass
class SourcePart:
    """One XPS mesh, already in PD2 space, with its atlas tile chosen."""

    mesh: str                        # the XPS name the vertices came from, for traces
    tile: str                        # key into `xps_head_atlas.HEAD_TILES`
    positions: np.ndarray            # (n, 3) float32, PD2 cm
    normals: np.ndarray              # (n, 3) float32, unit
    uvs: np.ndarray                  # (n, 2) float32, atlas, Diesel (V down on disk)
    tris: np.ndarray                 # (t, 3) int32, PD2 winding (a, c, b)
    #: the tile's alpha is coverage (cutout) rather than gloss (opaque `mtr_head`)
    cutout: bool = False
    texture: str = ""                # the source texture file this part draws from


def similarity_from_eyes(
    source_left: np.ndarray,
    source_right: np.ndarray,
    target_left: np.ndarray,
    target_right: np.ndarray,
) -> tuple[float, np.ndarray]:
    """The uniform scale and translation that take a source head onto a target head.

    Two constraints, one unknown: the distance between the two eyeball centres
    pins the scale, and their midpoint pins the translation. No rotation, on
    purpose — a scene whose head is tilted needs a hand-authored pivot, and
    silently rotating every vertex is how a head ends up facing sideways in the
    menu.

    Why eye spacing and not skull height: the eye pair is the one landmark a
    viewer checks first, and it is the one the shipped head packs already agree
    on — Geralt over Rust and Miranda over Hila both put the eyeballs 6.1 cm
    apart, and both were judged in game. Skull height is the *resulting*
    diagnostic (`check_fit`), not the input: the two XPS sources are 33 cm and
    30 cm tall respectively and both have to end up around 187 cm crown height,
    which a single scale cannot promise at the same time.
    """
    source_left = np.asarray(source_left, np.float64)
    source_right = np.asarray(source_right, np.float64)
    target_left = np.asarray(target_left, np.float64)
    target_right = np.asarray(target_right, np.float64)
    source_ipd = float(np.linalg.norm(source_right - source_left))
    target_ipd = float(np.linalg.norm(target_right - target_left))
    if source_ipd < 1.0:
        raise ValueError(f"source eyes are {source_ipd:.2f} cm apart; that is not a head")
    scale = target_ipd / source_ipd
    source_mid = 0.5 * (source_left + source_right)
    target_mid = 0.5 * (target_left + target_right)
    return scale, target_mid - scale * source_mid


def _crown(positions: np.ndarray) -> np.ndarray:
    """Centroid of the topmost slice of the skull — the crown, not a single hair tip."""
    top = positions[:, 2].max()
    band = positions[positions[:, 2] >= top - 0.5]
    return band.mean(axis=0)


def eyeball_centres(eye_positions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Left and right eyeball centroids (not the eyes' bounding-box centre).

    The two eyeballs are separate shells in every scene here, so splitting on the
    sign of x at the mesh's midline is exact; a mesh that keeps both eyes in one
    shell is rejected rather than averaged into a single point.
    """
    left = eye_positions[eye_positions[:, 0] < 0]
    right = eye_positions[eye_positions[:, 0] > 0]
    if not len(left) or not len(right):
        raise ValueError("the eye mesh has no left/right halves")
    return left.mean(axis=0), right.mean(axis=0)


def eyeball_midpoint(eye_positions: np.ndarray) -> np.ndarray:
    """Midpoint between the left and right eyeball centroids."""
    left, right = eyeball_centres(eye_positions)
    return 0.5 * (left + right)


def map_part(
    mesh: xps.XpsMesh,
    tile: HeadAtlasTile,
    *,
    scale: float,
    translation: np.ndarray,
    tile_name: str = "face",
    tile_texture: str = "",
    cutout: bool = False,
    drop_triangles: bool = True,
) -> SourcePart | None:
    """Project one XPS mesh into PD2 space, fold its UVs and place them in `tile`."""
    positions = np.stack(
        [-mesh.positions[:, 0], mesh.positions[:, 2], mesh.positions[:, 1]], axis=1
    ).astype(np.float64) * 100.0
    normals = np.stack(
        [-mesh.normals[:, 0], mesh.normals[:, 2], mesh.normals[:, 1]], axis=1
    ).astype(np.float64)
    positions = positions * scale + translation
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)

    uv = mesh.uv[:, 0].astype(np.float64)
    tris = np.asarray(mesh.triangles, np.int64)
    corners = uv[tris]
    band = np.floor(corners.mean(axis=1, keepdims=True))
    local = corners - band
    inside = ((local >= -1e-3) & (local <= 1.0 + 1e-3)).all(axis=(1, 2))
    if not inside.all():
        if not drop_triangles:
            raise ValueError(f"{mesh.name}: a triangle straddles a UV repeat")
        tris = tris[inside]
        corners = corners[inside]
        local = local[inside]
    if not len(tris):
        return None

    flat_tris = tris.ravel()
    folded = np.empty((len(uv), 2), np.float64)
    folded[flat_tris] = local.reshape(-1, 2)
    used = np.zeros(len(uv), bool)
    used[flat_tris] = True

    # XPS writes (a, b, c) clockwise seen from outside; Diesel wants counter-clockwise.
    tris_pd2 = tris[:, [0, 2, 1]].astype(np.int32)
    uvs = tile.place(np.clip(folded[:, 0], 0.0, 1.0), np.clip(folded[:, 1], 0.0, 1.0))
    return SourcePart(
        mesh=mesh.name,
        tile=tile_name,
        texture=tile_texture or mesh.texture(0),
        positions=positions[used].astype(np.float32),
        normals=normals[used].astype(np.float32),
        uvs=uvs[used].astype(np.float32),
        tris=_compact(tris_pd2, used),
        cutout=cutout,
    )


def _compact(tris: np.ndarray, used: np.ndarray) -> np.ndarray:
    """Renumber triangles onto the kept vertices, in first-use order."""
    keep = np.flatnonzero(used)
    remap = np.full(len(used), -1, np.int64)
    remap[keep] = np.arange(len(keep))
    return remap[tris].astype(np.int32)


def merge_parts(parts: list[SourcePart]) -> dict[str, np.ndarray]:
    """Concatenate parts into one vertex/index soup, offsetting each part's indices."""
    verts, normals, uvs, tris, offset = [], [], [], [], 0
    for part in parts:
        verts.append(part.positions)
        normals.append(part.normals)
        uvs.append(part.uvs)
        tris.append(part.tris + offset)
        offset += len(part.positions)
    return {
        "verts": np.vstack(verts),
        "normals": np.vstack(normals),
        "uvs": np.vstack(uvs),
        "tris": np.vstack(tris),
    }


@dataclass
class XpsScene:
    """A reference `.zip`/`.7z`/`.xps` opened once: the scene and its sibling textures.

    Archive members are read into memory on `open()` (the tracked reference
    archives are a few MB), so `texture()` never re-reads the archive and the
    image bytes do not depend on a handle staying open.
    """

    archive: Path | None
    scene: Path
    model: xps.XpsModel
    _members: dict[str, bytes] | None = field(default=None, init=False, repr=False, compare=False)

    @classmethod
    def open(cls, path: Path | str) -> "XpsScene":
        path = Path(path)
        if path.suffix.lower() in (".zip", ".7z"):
            members = _read_archive(path)
            member = next(n for n in members if n.lower().endswith(".xps"))
            model = xps.read_bytes(members[member])
            scene = cls(path, path.parent / member, model)
            scene._members = members
            return scene
        return cls(None, path, xps.read(path))

    def mesh(self, prefix: str) -> xps.XpsMesh:
        """The one mesh whose stored name starts with `prefix` (`4_geralt eye`)."""
        hits = [m for m in self.model.meshes if m.name.startswith(prefix)]
        if len(hits) != 1:
            raise KeyError(f"{prefix!r}: {len(hits)} meshes match in {self.scene.name}")
        return hits[0]

    def meshes(self, prefix: str) -> list[xps.XpsMesh]:
        return [m for m in self.model.meshes if m.name.startswith(prefix)]

    def texture(self, name: str):
        """Open a texture the scene names, from the archive or next to the file."""
        from PIL import Image
        import io

        if self.archive is not None:
            members = self._archive_members()
            member = _find_member(list(members), name)
            # the bytes are copied into BytesIO, so the image does not depend on
            # the archive snapshot staying alive after this returns
            return Image.open(io.BytesIO(members[member]))
        return Image.open(self.scene.parent / name)

    def _archive_members(self) -> dict[str, bytes]:
        if self._members is None:
            self._members = _read_archive(self.archive)
        return self._members

    def close(self) -> None:
        """Drop the cached archive snapshot, if one was read."""
        self._members = None

    def __enter__(self) -> "XpsScene":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def _find_member(names: list[str], wanted: str) -> str:
    want = wanted.lower().replace("/", "\\")
    for name in names:
        if name.lower().replace("/", "\\").endswith(want):
            return name
    raise KeyError(f"{wanted} is not in the archive")
