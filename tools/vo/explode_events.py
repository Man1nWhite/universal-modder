#!/usr/bin/env python3
"""One row per event: explode `voices.csv` and apply the four audit fixes (one-time pass).

Before this pass the voice table keyed one row per (bank, id) or per take and carried a
pipe-joined `event_ids` cell naming every event the row answers. After it:

* **one row per event** — every row names exactly one event (or none, for the take
  inventory and id rows that answer no event by design); a row that answered N events
  becomes N rows, in the cell's own order, sharing every other cell;
* **`take_index` is the event pool's position** — pools are keyed `(heister, bank,
  event)` and merge every row kind (id, slot, callout) that carries the same clip
  spec, renumbered 1..N in (old take_index, file order) so a shared clip gets one
  index everywhere it appears. Take rows with no event claim follow their clip into
  the first event pool that carries the same spec, so one clip has one index;
* **the confirmed mistakes of `MISTAKEN_MAPPINGS.md` are fixed** (§1, §2, §3A,
  §3B — the 115 rows the first audit proved wrong against the shipped bank graph, the
  take naming rule and the pool intent — plus §7, the second pass's `pack_line`
  pool-part corrections (94 pre-split rows → 133 after the explode): `Изда жирному!`→`Пизда жирному!` in `geralt_kill_dozer`,
  the `geralt_cop_kneel` take dropped from `geralt_cop_hands`, and the two missing
  `geralt_civ_down` take texts added back)
  §8, the third pass's 18 retargets borrowed from the parallel audit branch:
  12 name-call ids off the 23-event attention blanket onto their `f13X|f21X`
  pairs, 3 generic help lines onto the `f11*` family, 2 Bonnie name-calls onto
  `f13q|f21q`, and id `51911402`'s en "Bye bye, Wolf!" → "Bye bye, wall!" —
  plus §9, the twin-rule fills: 105 empty `event_ids` cells (90 singles, 15
  multi-event) take the claim shape their same-text twins agree on).

The pass is deterministic and re-runnable against its input copy: it never reads the
file it writes.

    python3 tools/vo/explode_events.py            # build/ref/voices_before.csv -> voices.csv
    python3 tools/vo/explode_events.py --check    # exit 1 if the output would differ
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import FIELDS, sheet_events, write_ledger  # noqa: E402

SRC = ROOT / "build" / "ref" / "voices_before.csv"
DST = ROOT / "voice_lines_vox" / "voices.csv"

#: §3A — the canonical clip pool of `group_id=geralt_move_follow` (the shipped slot row's
#: cell): the 19 `f21*` follow events whose `main.xml` redirects all target the group.
#: The 106 id rows that carried the take on name-call pools are re-bound to it.
FOLLOW_POOL = (
    "f21a_sin|f21c_sin|f21b_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|"
    "f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21x_sin|f21y_sin|"
    "f21z_sin|f21ac_sin|f21aa_sin"
)

#: §3B — the canonical pool of `group_id=geralt_call_teammate_hila`: the Hila name-call
#: event the shipped callout rows answer (the 7 id rows carried the take on the follow pool).
HIla_NAME_POOL = "f21ab_sin"

#: §7 — `geralt_civ_down`'s pool-join listed four of the pool's six take texts.
_CIV_DOWN_STALE = "А ну лежать! Быстро! | Лежать! | Морды в пол! Живо! | Живо на землю, блять!"
_CIV_DOWN_FULL = (
    "На землю! | Лежать! | ЛЕЖАТЬ БЛЯТЬ | А ну лежать! Быстро! | "
    "Морды в пол! Живо! | Живо на землю, блять!"
)

#: §8 — name-call / help-up claims retargeted by the parallel audit branch's sweep
#: (branch arena/276b43d6): these ids are absent from every shipped bank's play graph,
#: so the evidence is the convention the 154/162 in-bank name-call ids follow — a
#: name-call line answers its own `f13X_sin|f21X_sin` pair, a generic help line answers
#: the `f11*` help-up family. The old 23-event generic-attention blanket played them at
#: every attention/follow moment.
_NAME_CALL_FIX: dict[str, str] = {
    # Clover name-calls -> the Clover pair (n)
    "134804651": "f13n_sin|f21n_sin", "14333153": "f13n_sin|f21n_sin",
    "203141979": "f13n_sin|f21n_sin", "436663540": "f13n_sin|f21n_sin",
    "446036735": "f13n_sin|f21n_sin", "58172029": "f13n_sin|f21n_sin",
    "61754072": "f13n_sin|f21n_sin",
    # Wick name-calls -> the Wick pair (m)
    "5412565": "f13m_sin|f21m_sin", "89007072": "f13m_sin|f21m_sin",
    "147570009": "f13m_sin|f21m_sin", "185650650": "f13m_sin|f21m_sin",
    "244955231": "f13m_sin|f21m_sin",
}
#: the generic help-up ids: the whole `f11*` family (both name-call singles and the
#: `f11e_plu` plural), replacing the generic-attention blanket.
_HELP_UP_FIX: dict[str, str] = {
    sid: "f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|"
         "f11e_plu|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|"
         "f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11w_sin|f11x_sin|"
         "f11y_sin|f11z_sin"
    for sid in ("34870438", "52731947", "75264500")
}
#: char_rust Bonnie name-calls sat on the f41+whistling attention pair; the text
#: convention puts them on the Bonnie pair (q).
_BONNIE_FIX: dict[str, str] = {"181521952": "f13q_sin|f21q_sin",
                               "394493997": "f13q_sin|f21q_sin"}


#: §9 — the parallel branch's twin-rule fills: rows whose `state` asserts a mapping
#: but whose `event_ids` cell was empty take the claim of their same-bank, same-heister,
#: same-text twins where every twin agrees on one shape (bank-absent ids; the fill is
#: documentation of intent, not a bank fact — see MISTAKEN_MAPPINGS.md §9).
_FILL_FIX: dict[str, str] = {
    "10938873": "f21a_sin|f21aa_sin|f21ab_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21x_sin|f21y_sin|f21z_sin|f38_any",
    "20163277": "f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11x_sin|f11y_sin|f11z_sin",
    "20422574": "f13a_sin|f13aa_sin|f13ac_sin|f13b_sin|f13c_sin|f13d_sin|f13l_sin|f13m_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13w_sin|f13x_sin|f13y_sin|f13z_sin",
    "27628994": "f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|f11e_plu|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11x_sin|f11y_sin|f11z_sin",
    "28990026": "f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|f11e_plu|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11x_sin|f11y_sin|f11z_sin",
    "40041990": "f13a_sin|f13aa_sin|f13ab_sin|f13ac_sin|f13b_sin|f13c_sin|f13d_sin|f13l_sin|f13m_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13x_sin|f13y_sin|f13z_sin",
    "42020235": "f21a_sin|f21aa_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin|f38_any",
    "47260794": "v46",
    "49331403": "f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11x_sin|f11y_sin|f11z_sin",
    "60039454": "f21a_sin|f21aa_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin|f38_any",
    "65248895": "v51",
    "66330211": "f13a_sin|f13aa_sin|f13ab_sin|f13ac_sin|f13b_sin|f13c_sin|f13d_sin|f13l_sin|f13m_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13x_sin|f13y_sin|f13z_sin",
    "74296094": "v08",
    "76044266": "v54",
    "82052562": "v01",
    "94300230": "f13a_sin|f13aa_sin|f13ab_sin|f13ac_sin|f13b_sin|f13c_sin|f13d_sin|f13l_sin|f13m_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13x_sin|f13y_sin|f13z_sin",
    "107439441": "v01",
    "113782587": "v05",
    "113823213": "v21",
    "122604090": "v30",
    "147112411": "v01",
    "162440556": "v10",
    "176933863": "v36",
    "185395995": "v34",
    "186720032": "v39",
    "203812461": "v05",
    "233720555": "r02a_sin",
    "241618469": "v44",
    "252144598": "v53",
    "260432896": "v03",
    "283011197": "r02a_sin",
    "292392831": "r02a_sin",
    "300133189": "v51",
    "307363577": "v36",
    "316486216": "v16",
    "325219321": "v30",
    "330322618": "v49",
    "331683005": "v08",
    "347992489": "v03",
    "350257878": "v22",
    "370862312": "v04",
    "379060382": "v04",
    "379720544": "dsp_radio_checking_1|fri_dsp_radio_checking_1|mex_dsp_radio_checking_1",
    "379758694": "v15",
    "388762113": "v33",
    "392121006": "v11",
    "403577558": "v38",
    "426078134": "dsp_radio_checking_1|fri_dsp_radio_checking_1|mex_dsp_radio_checking_1",
    "427616771": "v16",
    "430059859": "v46",
    "433316439": "v08",
    "433918060": "v24",
    "434978046": "v06",
    "454979342": "v01",
    "455325612": "v11",
    "457413231": "v11",
    "478972119": "v50",
    "484108777": "v03",
    "487845551": "v15",
    "491132461": "v01",
    "493557289": "v31",
    "503788328": "v01",
    "508404306": "v31",
    "509167931": "v06",
    "510531431": "v08",
    "541132560": "v42",
    "548918039": "v03",
    "567392391": "r02a_sin",
    "571306587": "v19",
    "580261319": "v42",
    "586573938": "v41",
    "599039047": "v10",
    "607658271": "v33",
    "615233808": "v36",
    "637710207": "v05",
    "639702206": "v41",
    "651528815": "v07",
    "653623356": "v15",
    "655143073": "v06",
    "697435249": "v07",
    "704297843": "v36",
    "704843575": "v15",
    "709584407": "v06",
    "734155251": "v37",
    "737012900": "v28",
    "749357881": "r02a_sin",
    "750262057": "v34",
    "752773978": "v18",
    "755417834": "v09",
    "773173335": "v16",
    "793503772": "f03a_plu|f03a_sin|f48x_any",
    "809728410": "r02a_sin",
    "812025321": "v10",
    "816589020": "v33",
    "851244242": "v06",
    "889861186": "v37",
    "926128123": "v09",
    "927549723": "r02a_sin",
    "927685267": "dsp_radio_checking_1|fri_dsp_radio_checking_1|mex_dsp_radio_checking_1",
    "932340978": "v01",
    "942045117": "v33",
    "983982773": "r02a_sin",
    "1008024854": "r02a_sin",
    "1029679628": "r02a_sin",
    "1053371643": "v01",
}

def events_of(row: dict[str, str]) -> list[str]:
    """The row's event claims, deduplicated in cell order."""
    seen: list[str] = []
    for ev in (row.get("event_ids") or "").split("|"):
        ev = ev.strip()
        if ev and ev not in seen:
            seen.append(ev)
    return seen


def spec_of(row: dict[str, str]) -> tuple[str, str, str]:
    """The clip spec a take row carries: source file plus trim window."""
    return (row.get("source_file") or "", row.get("t_start") or "", row.get("t_end") or "")


def apply_audit_fixes(rows: list[dict[str, str]]) -> dict[str, int]:
    """MISTAKEN_MAPPINGS.md §1/§2/§3/§7 — the confirmed mistakes, in place."""
    hits = {"§1": 0, "§2": 0, "§3A": 0, "§3B": 0, "§7": 0, "§8": 0, "§9": 0}
    for row in rows:
        if (row.get("heister") == "Hoxton" and row.get("kind") == "id"
                and row.get("stream_id") == "112561212"):
            # §1: the bank graph links this id to the Chains name-call pair only.
            row["event_ids"] = "f13b_sin|f21b_sin"
            hits["§1"] += 1
        if row.get("heister") == "Hila" and row.get("kind") == "id" \
                and row.get("stream_id") == "29320553":
            # §2: the take is «Excellent work!» (Mission Success), not the mask-on line.
            row["pack_line"] = "Excellent work!"
            hits["§2"] += 1
        if row.get("heister") == "Rust" and row.get("kind") == "id" \
                and row.get("group_id") == "geralt_move_follow":
            # §3A: the follow take was bound to name-call pools; bind it to the group's
            # own follow pool (every event there redirects to the group in main.xml).
            row["event_ids"] = FOLLOW_POOL
            hits["§3A"] += 1
        if row.get("heister") == "Rust" and row.get("kind") == "id" \
                and row.get("group_id") == "geralt_call_teammate_hila":
            # §3B: the Hila name-call take was bound to the follow pool; bind it to the
            # Hila name-call event its callout rows answer.
            row["event_ids"] = HIla_NAME_POOL
            hits["§3B"] += 1
        # §7 — second pass: a pool-join pack_line must list exactly the pool's takes.
        if row.get("group_id") == "geralt_kill_dozer" and "Изда жирному!" in (row.get("pack_line") or ""):
            # Whisper's «Изда» is the registered mishearing; the take (and its audio) is «Пизда».
            row["pack_line"] = row["pack_line"].replace("Изда жирному!", "Пизда жирному!")
            hits["§7"] += 1
        if row.get("group_id") == "geralt_cop_hands" and "Сдавайся, Пидор!" in (row.get("pack_line") or ""):
            # That take ships in geralt_cop_kneel, not in this pool.
            row["pack_line"] = row["pack_line"].replace("Сдавайся, Пидор! | ", "").replace(" | Сдавайся, Пидор!", "")
            hits["§7"] += 1
        if row.get("group_id") == "geralt_civ_down" and row.get("kind") == "id" \
                and row.get("pack_line") == _CIV_DOWN_STALE:
            # The pool ships six takes; the join listed only four.
            row["pack_line"] = _CIV_DOWN_FULL
            hits["§7"] += 1
        # §8 — bank-absent name-call/help-up ids: blanket claims -> the convention pair.
        sid8 = row.get("stream_id") or ""
        if row.get("kind") == "id" and sid8 in _NAME_CALL_FIX:
            row["event_ids"] = _NAME_CALL_FIX[sid8]
            hits["§8"] += 1
        if row.get("kind") == "id" and sid8 in _HELP_UP_FIX:
            row["event_ids"] = _HELP_UP_FIX[sid8]
            hits["§8"] += 1
        if row.get("kind") == "id" and sid8 in _BONNIE_FIX:
            row["event_ids"] = _BONNIE_FIX[sid8]
            hits["§8"] += 1
        if sid8 == "51911402" and row.get("en") == "Bye bye, Wolf!":
            # the community sheet reads "Byebye wall!" and the cut is "Wall is breached."
            row["en"] = "Bye bye, wall!"
            hits["§8"] += 1
        # §9 — empty claim cells take their unambiguous same-text twins' shape.
        if row.get("kind") == "id" and sid8 in _FILL_FIX \
                and not (row.get("event_ids") or "").strip():
            row["event_ids"] = _FILL_FIX[sid8]
            hits["§9"] += 1
    want = {"§1": 1, "§2": 1, "§3A": 106, "§3B": 7, "§7": 94, "§8": 18, "§9": 105}
    if hits != want:
        raise SystemExit(f"audit fix counts drifted: got {hits}, want {want}")
    return hits


def renumber(rows: list[dict[str, str]]) -> tuple[dict[str, int], dict]:
    """Compute every event pool's clip positions; renumber the event-less take rows.

    Pools are `(heister, bank, event)`; candidates are the take rows claiming the
    event, ordered by (old take_index, file order), deduplicated by clip spec so an
    id row and the slot/callout row carrying the same clip share one index. One clip
    can sit at different positions in different event pools, so the per-event index
    is applied by `explode` on the exploded rows; take rows without an event claim
    take the index of the first event pool holding their clip.
    """
    pools: dict[tuple[str, str, str], list[tuple[int, int, tuple[str, str, str]]]] = {}
    for enc, row in enumerate(rows):
        if not (row.get("take_index") and row.get("source_file")):
            continue
        old = int(row["take_index"])
        spec = spec_of(row)
        for ev in events_of(row):
            pools.setdefault((row["heister"], row["bank"], ev), []).append((old, enc, spec))

    spec_index: dict[tuple[str, str, str, tuple[str, str, str]], int] = {}
    for key, candidates in pools.items():
        candidates.sort(key=lambda c: (c[0], c[1]))
        seen: dict[tuple[str, str, str], int] = {}
        for _old, _enc, spec in candidates:
            if spec not in seen:
                seen[spec] = len(seen) + 1
        for spec, index in seen.items():
            spec_index[(*key, spec)] = index

    # one clip = one index for the event-less take rows: they join the first pool
    # that carries their clip (the same first-wins rule the projections used)
    first_pool: dict[tuple[str, str, str, tuple[str, str, str]], int] = {}
    for (heister, bank, _ev, spec), index in spec_index.items():
        first_pool.setdefault((heister, bank, spec), index)

    changed = 0
    for row in rows:
        if not (row.get("take_index") and row.get("source_file")):
            continue
        if events_of(row):
            continue  # applied per exploded event row in explode()
        new = first_pool.get((row["heister"], row["bank"], spec_of(row)),
                             int(row["take_index"]))
        if str(new) != row["take_index"]:
            row["take_index"] = str(new)
            changed += 1
    return {"renumbered": changed, "pools": len(pools)}, spec_index


def explode(rows: list[dict[str, str]],
            spec_index: dict[tuple[str, str, str, tuple[str, str, str]], int]
            ) -> list[dict[str, str]]:
    """One output row per event, carrying that event pool's clip position."""
    sheet = sheet_events()
    out: list[dict[str, str]] = []
    for row in rows:
        events = events_of(row)
        if not events:
            out.append(row)
            continue
        for ev in events:
            fresh = dict(row)
            fresh["event_ids"] = ev
            fresh["intent_gloss"] = f"{ev}: {sheet.get(ev, '[not in reference sheet]')}"
            if fresh.get("take_index") and fresh.get("source_file"):
                fresh["take_index"] = str(
                    spec_index[(row["heister"], row["bank"], ev, spec_of(row))])
            out.append(fresh)
    return out


def build(src: Path = SRC) -> list[dict[str, str]]:
    with src.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if list(reader.fieldnames or []) != FIELDS:
            raise SystemExit(f"{src}: header is not the voice schema")
        rows = list(reader)
    fixes = apply_audit_fixes(rows)
    stats, spec_index = renumber(rows)
    out = explode(rows, spec_index)
    # the explosion's own invariants: one event per row, one index per clip per pool
    for row in out:
        if len(events_of(row)) > 1:
            raise SystemExit(f"row still names several events: {row['stream_id']} {row['event_ids']}")
    seen: dict[tuple[str, str, str, tuple[str, str, str]], str] = {}
    for row in out:
        if not (row.get("take_index") and row.get("source_file")):
            continue
        for ev in events_of(row) or [""]:
            key = (row["heister"], row["bank"], ev, spec_of(row))
            prior = seen.setdefault(key, row["take_index"])
            if prior != row["take_index"]:
                raise SystemExit(f"clip {spec_of(row)!r} indexes {prior} and {row['take_index']} "
                                 f"in {key[:3]}")
    print(f"exploded {len(rows)} -> {len(out)} rows; fixes {fixes}; "
          f"{stats['pools']} event pools, {stats['renumbered']} take_index cells rewritten")
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    rows = build()
    if "--check" in args:
        with DST.open(newline="", encoding="utf-8") as f:
            have = list(csv.DictReader(f))
        if have != rows:
            print(f"{DST.name} differs from a fresh pass over {SRC.name}", file=sys.stderr)
            return 1
        print(f"{DST.name} matches a fresh pass ({len(rows)} rows)")
        return 0
    write_ledger(DST, rows)
    print(f"wrote {DST.relative_to(ROOT)} ({len(rows)} rows, {len(FIELDS)} columns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
