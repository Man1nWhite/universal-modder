# universal-modder, Man1nWhite's fork

A fork of [rehan-remade/universal-modder](https://github.com/rehan-remade/universal-modder): skills, the `um`
CLI and a knowledge base with which an AI coding agent mods PC games. Upstream's README describes the
toolkit, its skills and its examples. This page says what is different here.

**Agents start at [`AGENTS.md`](AGENTS.md).** It has one command per question, and this page repeats none
of them.

## What this fork adds

PAYDAY 2 packs, tracked in `dist/` and rebuilt byte for byte by CI: the OfficeSuite body as a native
outfit over Hop to It (`OfficeSuite_over_Bunny`), the XPS head pack over Rust
(`Geralt_Armor_over_Rust`, D113, accepted in game), the Blender-sculpted Miranda head over Hila
(`Miranda_over_Hila_v3`, D124–D126/D137/D141, superseding `Miranda_Custom_over_Hila` and the standalone
`Miranda_over_Hila_v2` zip with `HMF_HED_PROMiranda_Face_Norm.png` face normals and edited menu icon),
a head replacement over Old Hoxton sculpted in the owner's Blender scene (`Arivus_over_Hoxton_v2`),
the standalone bundle of owner-edited character-menu icons (`Head_Menu_Icons`, D140),
and the fork's audio — Miranda Lawson's voice over Hila (`rb21`) via `1,062` Wwise IMA ADPCM `.stream`
files across `regular_vox` + `robbers_mission_gen` plus an optional BeardLib `<Sounds>` Vorbis fallback
(`Miranda_Lawson_VO_over_Hila_Stream`, D135/D138/D139; install contract and
format in the VO workbook [`voice_lines_vox/vo_master.xlsx`](voice_lines_vox/vo_master.xlsx),
`install` and `format` tabs), plus Geralt's barks and squad summon callouts over Rust (`rb16`)
via BeardLib `<Sounds>` and a companion XAudio lifecycle fix (`Geralt_VO_over_Rust`, D99).
The retired lines (the L4D2 LAS outfit, the L4D2 and v2 head packs over Hila and Rust, the Romance
line) and their orphaned builders/diagnostics were removed (D115, D120); git history keeps them.
Three pipelines under `tools/` build them; [`tools/README.md`](tools/README.md) says which builds what, how a
pack is installed and what the pipelines share.

## Packs and previews

- Browse the ZIPs and their checksum sidecars in [`dist/`](dist/): [Miranda](dist/Miranda/),
  [Geralt](dist/Geralt/), [Arivus](dist/Arivus/) and [Icons](dist/Icons/). The Miranda folder holds
  the OfficeSuite body over the vanilla bunny outfit, the Blender-sculpted `Miranda_over_Hila_v3`
  head over Hila, and the voice swap; [Icons](dist/Icons/) holds
  `Head_Menu_Icons.zip`, the owner-edited blackmarket menu icons of `Arivus_over_Hoxton_v2`,
  `Miranda_over_Hila_v3`, and `Geralt_Armor_over_Rust`, unpacked as `.dds` files (D140) — the same
  bytes those three head packs now install in-game (D141). The retired
  lines are gone as packs: `OfficeSuite.zip` and `Miranda_L4D2_LAS.zip` on 2026-11-28 (D103, D104),
  the L4D2 over-Hila head pack, both Geralt v2 hairstyle packs and the split-head Rust pack on
  2026-11-29, `Miranda_Custom_over_Hila.zip` + `Miranda_Custom_over_Hila_GLB.zip` on
  2026-12-01 (D126, D127), and standalone `Miranda_over_Hila_v2.zip` on 2026-12-09 in favour of `v3`;
  `OfficeSuite` and `Miranda_over_Hila_v2` live on as build intermediates under `build/` and git history keeps the rest.
- The ME2 Romance line was retired on 2026-11-26: the Romance LAS outfit, the Romance head over
  Hila, the native OfficeSuite + Romance override (D82) and `OfficeSuite_Head` (D83). Active pack
  and capture renders live in [`docs/renders/`](docs/renders/README.md).
- See the user-supplied [OfficeSuite](docs/renders/honoka/in-game/officesuite/2026-11-15/README.md) screenshots,
  the [Arivus over Old Hoxton v2](docs/renders/arivus/model/over-hoxton-v2/README.md) sheet, and the
  [render index](docs/renders/README.md). Software renders are not proof of in-game behavior;
  screenshots do not establish the installed pack hashes.
- Sources and templates are catalogued in [`references/README.md`](references/README.md). The
  [handoff](docs/pd2-las/HANDOFF.md) distinguishes in-game observations from offline results.

## Cloning

This is a heavy checkout by design: about 76 MB of built packs under `dist/`, ~256 MB of source
archives under `references/` (the only copy of some of them), and ~30 MB of archived renders, so
`.git` is around 370 MB with no Git LFS. Two ways to pay less:

```sh
git clone --filter=blob:none https://github.com/Man1nWhite/universal-modder   # blobs on demand
git clone --depth 1 https://github.com/Man1nWhite/universal-modder            # one commit only
```

Agents that only need the toolkit, the knowledge base and the skills can go further and skip the
packs and archives with a sparse checkout (`git sparse-checkout set --no-cone '/*' '!/dist' '!/references'`),
then read [`tools/pd2-las/README.md`](tools/pd2-las/README.md) before rebuilding anything.
`tests/test_repo_weight.py` stops a new file over 25 MB from being committed unnoticed.

## Installing

Upstream's plugin, marketplace and extension commands install upstream, which has none of the above. To work
on this fork, clone it and start the agent inside the clone.

| In a clone | reads |
|---|---|
| Claude Code 2.1.277 or later, Codex, Cursor, Copilot, OpenCode | `AGENTS.md` |
| Gemini CLI | `GEMINI.md`, which is the one line `@AGENTS.md` |

Skills are in `skills/`, copied to `.agents/skills` and `.claude/skills` where the harnesses look. MCP
config is in `.mcp.json`, `.codex/config.toml`, `.cursor/mcp.json`, `.vscode/mcp.json`,
`gemini-extension.json` and `opencode.json`.

## Licence

The **code, skills, knowledge base and documentation** are MIT licensed ([`LICENSE`](LICENSE));
credits are in upstream's README. That grant covers what this repository authored, not the
third-party material it carries as build input and as deliverables: the archives under
`references/`, the game-derived meshes, textures and voice lines inside the ZIPs under `dist/`,
and the archived captures under `docs/renders/` remain the property of their creators and are
here at the owner's call. [`NOTICE.md`](NOTICE.md) says which is which and points at the
per-archive provenance table in [`references/README.md`](references/README.md).
