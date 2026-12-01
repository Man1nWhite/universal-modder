# `Miranda_over_Hila_v3` — the supplied face normal, end to end (2026-12-01)

Request 2026-12-01: *"Make v3 miranda over hila with
`references/textures/HMF_HED_PROMiranda_Face_Norm.png`."* PR #113 had uploaded that PNG and nothing
read it. This is the report: what the file is, what was built, what was checked, and what was left
alone. The decision is [D129](../pd2-las/DECISIONS.md#d129--miranda_over_hila_v3-ships-v2s-accepted-head-with-the-owners-supplied-face-normal).

**Outcome in one line:** a seventh tracked pack, `dist/Miranda/Miranda_over_Hila_v3.zip`, is v2's
accepted head byte for byte except the `face` tile of the shipped `_head_nm` atlas; it rebuilds to
its own bytes on a second run and in `fresh`, and it has not been seen in game.

## What the upload is

| Check | Result |
| --- | --- |
| Format | 512×512 RGB PNG, `302,531` B, sha256 `c55ce9a9202e…` (Photoshop XMP: created 2026-11-29, saved 2026-12-01 — the day it was uploaded) |
| Same name as the scene's map | yes, `Miranda Lawson Custom Outfit/HMF_HED_PROMiranda_Face_Norm.png` (`240,087` B) — the name does not identify the art |
| Re-encode of the scene's map? | **no**: 104,260 of 262,144 texels (39.8 %) move by > 8 of 255, 48,965 by > 24 |
| Which channels matter | R (X) and G (Y) only: `dds.pd2_normal_channels` writes red white, blue black, Y from green (inverted) and X into alpha |
| What moves in those channels | brows, eyelids, nostrils, lips and both mouth-corner patches re-drawn; three ~12×8 mm relief bumps beside the left brow and two beside the nose removed; X median 127 → 125, Y std 13.2 → 14.2 |
| What does not | the unused blue channel's flat 255 becomes a 206 floor |

The relief difference is rendered from the shipped bytes, not the PNGs, in
[`docs/renders/miranda/texture/face-normal/`](../renders/miranda/texture/face-normal/README.md).

## What was built

| Piece | Where |
| --- | --- |
| Plan field | `xps_head_plans.HeadPlan.normal_overrides` (`{tile: (repo_path, member-or-None)}`), set on `MIRANDA_CUSTOM` for `face` |
| Reader | `build_xps_head_mods._normal_override_image` / `_normal_atlas` — same `dds.pd2_normal_channels` conversion as a scene slot; a named-but-missing override raises instead of falling back |
| Builder | `tools/build_miranda_v3_mod.py` — `build_miranda_v2_mod.build(plan=…)` with the one override and the v3 prefix (make target `miranda_v3`) |
| v2 stays put | `build_miranda_v2_mod.SCENE_PLAN` pins v2 to the scene's own maps, so `Miranda_over_Hila_v2.zip` keeps the bytes the 2026-12-01 capture was taken against |
| Pack | `dist/Miranda/Miranda_over_Hila_v3.zip`, `8,724,127` B, sha256 `1332b69afba7…`, nine members under `Miranda over Hila v3/` |
| Tests | `tests/test_miranda_v3.py` (9 tests), plus the pack-table views: `packs.py`, `status.INPUTS`, `fresh.BUILDERS`, `tasks.py`, the `Makefile`, `test_dist_layout.py` |
| Renders | `docs/renders/miranda/model/over-hila-v3/` (pack sheet) and `docs/renders/miranda/texture/face-normal/` (relief before/after) |

## What was checked

| Check | Result |
| --- | --- |
| v2 → v3 member diff | 8 of 9 members byte-identical; only `npc_criminal_ecp_female_head_nm.texture` differs, at the same length |
| Normal-atlas tile diff, mip 0 | `face` 885,663 texels move; `teeth`, `eyes`, `neck`, `hair`, `lashes`, `scalp` **0** |
| Shipped face tile vs the supplied PNG | X off by 0.11 of a level on average, Y by 0.89 (BC3's 6-bit colour endpoints); red stays `{255}`, blue `{0}` |
| Shipped face tile vs the scene's map | X off by ≥ 2 levels on average — it is not the old map under the new code path |
| `--check`, both packs | v2 and v3 each reproduce their tracked bytes |
| `fresh` | 7 of 7 tracked zips are the tracked bytes after a clean rebuild |
| `green` | all 12 stages pass (lint, types, suite `1009 passed`, skip budget, links, docs index) |
| v2's render sheet | byte-identical after the shared-code refactor that moved its unit path into `_ECP_HEAD` |

## What was deliberately not done

- **No in-place v2 rebuild.** v2's bytes are the accepted record of the 2026-12-01 in-game check
  (D126); the new relief is a new zip.
- **No second v2 code path.** v2 and v3 share one `build()`; the difference is a plan field and the
  archive prefix.
- **No edits to the upload**, no second copy of it under `references/characters/`, and no change to
  any other pack.
- **No claim about the game.** `runtime_verified` stays `false`; the checklist entry in
  [`docs/pd2-las/in-game-checklist.md`](../pd2-las/in-game-checklist.md) says what to look at.

## Caveat the render tree states and this audit repeats

The pack sheets shade vertex normals only, so `Miranda_over_Hila_v3`'s model sheet looks the same as
v2's **by design** — it proves the pack loads and its diffuse and icon are intact, not what its
relief looks like. The relief has to be judged from the texture render or, finally, the game.
