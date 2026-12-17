# universal-modder

Game-modding toolkit and knowledge base for AI coding agents, forked from `rehan-remade/universal-modder`.
The work in this fork is PAYDAY 2: tracked packs in `dist/`, built by three pipelines under `tools/`.

## PAYDAY 2 packs: one command per question

| Question | Run or read |
|---|---|
| Fresh clone or restarted sandbox (no `.venv`, `dist/` listed deleted) | `make -sC tools/pd2-las env` |
| State of the packs, their sizes and hashes, what to run next | `make -sC tools/pd2-las status` |
| Is everything green? Every check of the `test` workflow | `make -sC tools/pd2-las green` |
| Rebuild a pack and prove its bytes (`"is": "tracked"`) | `make -sC tools/pd2-las <target>`: `bunny`, `heads_v2`, `xps_heads`, `miranda_v3`, `voices_stream`, `voices_arivus`, `voices_geralt`, or `ingame_folder` |
| Was a pack seen in game, which bytes? Dead ends | `docs/pd2-las/HANDOFF.md` |
| Why a route or format is so, and if it holds | `docs/pd2-las/DECISIONS.md` (indexed, cited `D<n>`) |
| What is open | "Next" in `README.md` |
| Where a document lives | `docs/README.md` (generated: `python tools/gen_docs_index.py`) |
| Before changing a builder, codec or pack contents | `README.md` (the three pipelines, the VO data, the archives and their shared invariants), then that pipeline's own README |

- Take sizes, hashes and counts from `status` and `green`, not from a document.
- No `make` (native Windows)? `python tools/tasks.py <target>` runs the same targets (a test keeps the lists equal).
- A rebuilt pack needs no document edited: commit the `.7z` with its `.sha256` (`status` prints it if
  the builder writes the sidecar itself; `make -sC tools/pd2-las status` is the check).
- A strange git state (`HEAD` behind the branch, uncommitted work, "deleted" `dist/`) is **never** a
  reason for `git reset --hard`, `git checkout -- .` or `git clean -fd`: each discards unpushed work,
  and one has already cost this repo commits. Recover with `git fetch`, `git stash push -u`, `git
  rebase origin/<branch>`, `git stash pop`; reset only once `git log origin/<branch>..HEAD` is empty
  *and* a stash holds every edit. Generated tables are rebuilt, not merged. Lost only
  `.venv`/`dist/`? `make -sC tools/pd2-las env`. (D148.)
## Voice-line database (`voice_lines_vox/`)

Two tables, joined 1:1 on `row_id` (D158): [`voice_lines_vox/voices.csv`](voice_lines_vox/voices.csv)
is the operational table — read it first; [`voice_lines_vox/voice_details.csv`](voice_lines_vox/voice_details.csv)
is evidence, opened only for transcription, audio, provenance or build investigation. Column
contract: [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md) §4.

- One `voices.csv` row answers purpose (`intent`, `category`), replacement (`status` +
  `redirect_to`), mapping (the routing columns) and the open problem (`review`) without a join.
- A missing `pack_line` is not missing coverage: read `status` and `redirect_to` before
  proposing a recording.
- `whisper_line`/`whisper_transcript` are drafts, never verified; `community_line` is
  community-sourced, not canonical dialogue.
- A `review` warning is an open action — never discard it unresolved.
- Details evidence never reinterprets `voices.csv` without an explicit flag in `voices.csv`, and
  nothing here overrides the primary recordings in `references/voice/`.
- Redundancy is deliberate: keep both of `intent`+`category`, `community_line`+`whisper_line`,
  `slot_event_ids`+`event_ids`, `sound_id`+`group_id`, and every stream ID and recording variant.
- `status` is a closed vocabulary (`reference`, `shipped`, `redirect`, `missing_take`,
  `no_event`, `vanilla`, `pending`, `unknown`); `review` is terse, actionable, empty when idle.
  Both are derived: edit the inputs, then `python3 tools/vo/ledger.py --refresh` (`--check`
  fails on a stale cell).
- `sheet_text` is not dialogue — often a label (`Command`, `Hurt`, `Name`, `Direction`).

## Modding any other game
`skills/mod-any-game/SKILL.md` is the loop: intake → recon → route → lab (backups) → source of truth →
vertical slice → assets → verify in the real game → showcase → publish. Search the knowledge base first
(`bin/um kb search "<game>"`, `knowledge/INDEX.md`); at the end write a field note (`bin/um kb new`) and,
once your human agrees, open a PR (`knowledge/README.md`, `CONTRIBUTING.md`).

## Tools
- `bin/um` is the Python CLI; `bin/um --help` lists its groups and every group has `--help`. It runs
  through `uv`, falling back to `.venv/bin/python` or `python3` when `uv` is absent.
- The fal MCP server needs `FAL_KEY` in the agent's environment; without MCP, `um fal` does the same over
  REST (`skills/fal-assets`).
- Skills: edit `skills/`, then `python tools/sync_skills.py`; a test fails while the copies differ.
- Engine playbooks: `skills/mod-any-game/references/engines/`. Worked examples: `examples/`.

## Rules (full reasoning in `skills/mod-any-game/references/safety.md`)
- **What you can mod:** any game. Never touch online clients protected by anti-cheat and never write
  cheats against other players.
- **Saves:** `um backup` saves before modded launches.
- **What you ship:** game-derived assets and exports may be committed anywhere at the owner's call;
  keep decompiles and secrets out.
- **Renders:** tracked renders go in `docs/renders/<project>/<ext>/...` (`docs/renders/README.md`);
  renders under the tracked `docs/renders/` tree (D110).
- **Processes:** kill by exact PID (`um win kill`), never a name pattern.
- **Ask first** before: driving mouse/keyboard (and never focus a game with an online mode while the user
  types); installing loaders into game folders or changing the registry; publishing anything, PRs included.
- **Keep a journal:** `MODLOG.md` in the mod's folder; it becomes your field note.
- **Keep state in a command:** don't make the next agent rebuild it from a journal (`tools/pd2-las/status.py`).
- **Sequence edits:** parallel edits to one file clobber each other.

## Working on the toolkit itself
- **Python:** 3.11+, deps Pillow, numpy and PyYAML. Code lives in `um/`, one module per CLI group, each
  with `register(sub)` and a docstring that doubles as `--help`.
- **Windows tools:** `um/ps1/*.ps1` embed C# 5 (Windows PowerShell 5.1's compiler): no string
  interpolation, no `out var`, no expression-bodied members.
- **Tests:** `pip install -e '.[dev]'` once, then `make -sC tools/pd2-las test` (the suite) and `green`
  (everything CI checks, docs included).
- **Wording:** keep skills and docs agent-neutral ("the agent", not a product name) except in sections
  about one specific agent.

