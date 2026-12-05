# In-game capture — `OfficeSuite_over_Bunny` in first person (2026-12-05)

One user-supplied PNG of a heist played in **Hop to It** with `OfficeSuite_over_Bunny` installed,
archived byte-identically to the upload (no resizing or recompression; the red arrows are the user's
own annotation). It is the evidence for [D134](../../../../../pd2-las/DECISIONS.md): geometry of the
outfit hanging in the first-person view.

| # | Upload | Archived file | View | Shows |
| --- | --- | --- | --- | --- |
| 1 | `image.png` | [`officesuite_fps_shoulder_01.png`](officesuite_fps_shoulder_01.png) | first person, weapon held, a stairwell | a long grey strip from the right arm to the top of the screen, a white bar and flat grey panels beside it |

## What this shows

- The shapes the arrows point at are not part of the level: they are flat, unlit-looking strips on
  the right-arm side of the view, one of them running from the sleeve at the bottom edge to the top
  of the screen.
- The white dress gloves and the black sleeve under the weapon are as they should be.

## What this does not show

- Not which triangles those are. The reading in D134 — the outfit's shoulders and collar, bound to
  the spine and the shoulder joints, stretched between the camera and the arm — comes from the
  model, not from this frame.
- No other weapon, stance or heister, and no frame of the build that followed. The installed bytes
  were identified by the user, not hash-measured.

Exact dimensions, size and SHA-256 digest: [`manifest.json`](manifest.json). The offline sheets of
the rebuilt first-person arms are in [`../../../model/over-bunny/`](../../../model/over-bunny/README.md).
