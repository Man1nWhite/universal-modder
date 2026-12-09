# CI: what runs, what must pass, how to change it

`.github/workflows/test.yml` has four jobs; there is no per-pack workflow any more (the Romance
LAS one went with its pack, D83). The checks are **advisory**: the repository owner prefers fast
uploads and accepts the risk of an untested pull request, so `main` requires no status checks and
no approvals. `smoke` proves the CLI and the Windows-only code paths on the other platforms.

| Job | Runs | Cost | Required on `main`? |
| --- | --- | --- | --- |
| `test` | every gate that reads the tree: checksums, ruff, mypy, links, docs index, VO workbook check, the suite (+ coverage floor), skip budget, `um` CLI, knowledge base, publish check | ~4 min | no |
| `changes` | pull requests only: did this change touch `dist/`, `tools/` or `references/`? | seconds | no, it feeds `packs` |
| `smoke` | Windows and macOS: the launchers, the CLI help, the pure quoting/launch tests | ~2 min | no |
| `packs` | `tools/pd2-las/fresh.py check`: every tracked ZIP built again from scratch and compared byte for byte | ~15 min | no |

`packs` runs on a push to `main`, a tag, the nightly schedule, a manual run with
`rebuild_packs`, a pull request labelled `rebuild-packs`, and — the 2026-11-26 addition — a
pull request whose `changes` job says it touched `dist/`, `tools/` or `references/`. The
label is still there for what paths cannot see: a runner image change, a new `pins.txt`
installer. Run it by hand on a branch with:

```sh
gh workflow run test.yml --ref <branch> -f rebuild_packs=true
```

## Branch rules: what is set, and how to set it again

The workflow token cannot change repository rules (`403 Resource not accessible by integration`),
and making checks mandatory made uploads too slow for this one-person repository. Branch
protection is a ruleset named **`main: required checks`** (id 28219531), but its required-check
and approval requirements are off. Its record is readable with

```sh
gh api repos/Man1nWhite/universal-modder/rulesets/28219531
```

If the owner ever recreates it in Settings → **Rules** → **Rulesets**, keep the safety rules
that do not wait on CI — restrict deletions, block force pushes, and require a pull request with
**0** approvals — and leave **Require status checks to pass** unticked. Target `refs/heads/main`
(the form adds the prefix; entering it twice makes the ruleset inert). Do not add `test`,
`changes`, `smoke` or `packs` as required checks: `packs` alone takes about fifteen minutes,
and a skipped conditional job cannot satisfy a required check anyway. The workflow still runs
and reports every failure; the owner decides whether a pull request is safe to merge.

**Verify the effective rules.** A ruleset can be Active and still match no branch. Ask which
rules `main` actually gets:

```sh
gh api repos/Man1nWhite/universal-modder/rules/branches/main \
  --jq '.[] | "\(.type): \(.parameters.required_status_checks // "" | tostring)"'
```

`required_status_checks` must be absent (or carry an empty check list), and there must be no
required-approval rule. The deletion, force-push and pull-request rules may still be present.
`[]` means the ruleset is inert, and the pattern is the thing to look at. The ruleset's own
record shows the stored pattern:

```sh
gh api repos/Man1nWhite/universal-modder/rulesets \
  --jq '.[] | .id' | xargs -I{} gh api "repos/Man1nWhite/universal-modder/rulesets/{}" \
  --jq '.conditions.ref_name.include'
```

Do the same for any other branch that should be protected. Nothing in the repository can
enforce this from the outside, which is why the steps are written here rather than only in a
workflow comment.

## The gates, and where their settings live

| Gate | Command | Settings |
| --- | --- | --- |
| lint | `python -m ruff check .` | `[tool.ruff]` in `pyproject.toml` (rules, ignores, excluded trees) |
| types | `python -m mypy` | `[tool.mypy]` — byte-critical pack modules, the `um` CLI, and the shared VO stream backend |
| tests | `python -m pytest -q -rsxX tests --cov --cov-fail-under=63` | `[tool.pytest.ini_options]`, `[tool.coverage.*]` |
| skip budget | `tools/pd2-port/check_skip_budget.py --report …` | the budget in that script |
| links, docs index, VO workbook fresh, Geralt recording brief fresh, Miranda cross-reference fresh, Geralt recording sheet fresh, Geralt mission sheet fresh | `tools/pd2-port/check_links.py`, `tools/gen_docs_index.py --check`, `tools/build_vo_master.py --check`, `tools/geralt_rust_record_brief.py --check`, `tools/geralt_miranda_crossref.py --check`, `tools/geralt_recording_sheet.py --check`, `tools/geralt_mission_sheet.py --check` | — |
| packs | `tools/pd2-las/fresh.py check` | `tools/pd2-las/packs.py` |

`make -sC tools/pd2-las green` runs the same list locally; `tests/test_agent_docs.py` fails if
the workflow and `check_all.py` ever run different commands.

Third-party GitHub Actions are pinned to an exact 40-character commit SHA with the release tag in
a comment, with `.github/dependabot.yml` moving actions and pip weekly
(`tests/test_supply_chain_pins.py` holds the line). The coverage floor is a ratchet: raise it
when the suite earns more, never lower it to make a change pass.
