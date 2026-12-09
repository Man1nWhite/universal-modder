#!/usr/bin/env python3
"""Write the **Miranda ↔ Geralt cross-reference**: Rust's barks against Miranda's.

Rust (`Geralt_VO_over_Rust`) and Hila (`Miranda_Lawson_VO_over_Hila_Stream`) answer
one slot table (`voice_lines_vox/shared/slots.csv`), so every slot has two answers
already on disk. This script puts them side by side and writes the table a
recording session works from:

    voice_lines_vox/miranda_geralt_crossref.csv    one row per slot
    voice_lines_vox/GERALT_MIRANDA_CROSSREF.md     the same, grouped, with what to do

Per row: how many Rust lines the slot answers and how long they run, what Geralt
ships (or the line the recording brief asks for), what Miranda ships in the same
slot, whether the two say the same thing, and what that means for the *next*
take — "record new, Miranda's clip is the reference", "record new, no reference",
or "nothing to record".

    python tools/geralt_miranda_crossref.py            # write both files
    python tools/geralt_miranda_crossref.py --check    # exit 1 if they are stale

Reads only; builds nothing into `dist/` and touches no audio.

Two things this cannot say, and says so in the file:

* Geralt's `clip_text` is blank by design (the Russian TTS wording was never
  verified by ear), so the Geralt side is the slot's `cut_line` for a shipped take
  and the brief's suggestion for a missing one. `geralt_wording` marks which.
* Reuse is *not* shipping a Miranda clip in the Geralt pack: it would put Hila's
  voice (or the other teammate's name) in Geralt's mouth. What a matching Miranda
  line gives you is a **reference**: the same idea already recorded in the slot,
  in a different voice, at a usable length.

Two thresholds carry the verdicts, both tuned on this data and documented where
they are set: `TOO_LONG` (a pool whose every clip overshoots the slot) and
`SAME_IDEA` (content-word overlap). Everything else is a lookup.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
SLOTS_CSV = VOX / "shared" / "slots.csv"
EVENTS_CSV = VOX / "vo_master" / "heister_callouts.csv"
RUST_LINES_CSV = VOX / "vo_master" / "char_rust.csv"
IDS_CSV = VOX / "packs" / "rust_geralt" / "char_rust_ids.csv"
TAKES_CSV = VOX / "packs" / "rust_geralt" / "takes.csv"
MIRANDA_TAKES_CSV = VOX / "packs" / "hila_miranda" / "takes.csv"
MIRANDA_CUTS_CSV = VOX / "shared" / "cuts.csv"
BRIEF_CSV = VOX / "geralt_recording_needs.csv"

OUT_CSV = VOX / "miranda_geralt_crossref.csv"
OUT_MD = VOX / "GERALT_MIRANDA_CROSSREF.md"

CSV_FIELDS = [
    "priority", "slot", "slot_uses", "rust_lines", "rust_events", "rust_event_means",
    "rust_vanilla_len_s", "geralt_status", "geralt_line", "geralt_wording",
    "geralt_seconds", "miranda_takes", "miranda_ids", "miranda_clips",
    "verdict", "reference_for_geralt", "recommendation", "note",
]

#: A pool whose every take runs this much past the slot's 90th-percentile vanilla
#: length is too long for the event: PAYDAY 2 stops a bark when the event ends.
TOO_LONG = 1.50
#: Content-word Jaccard at or above which two lines count as "the same idea".
SAME_IDEA = 0.34

#: The teammate names either pack can say. A name on one side and not the other is
#: a name split: it is what the `call_teammate.*` slots exist for.
NAMES = [
    "arivus", "bodhi", "bonnie", "chains", "clover", "dallas", "dragan", "duke", "ethan",
    "geralt", "hila", "hoxton", "houston", "jacket", "jimmy", "jiro", "rust", "sangres",
    "sokol", "sydney", "tony", "wick", "wolf",
]
NAME_SLOTS = {"call_teammate.hila", "call_teammate.hoxton", "call_teammate.rust"}

#: Miranda clips that belong to another event (the pack's templates). `spot.generic`
#: deals four unrelated one-off lines ("What the hell?!", "Last chance!"), which is
#: why its clips can never be a spot reference.
TEMPLATE_SLOTS = {"spot.generic", "mark.generic"}

#: Hand-written notes for rows a rule cannot explain.
NOTES = {
    "call_teammate.hey_you": "Miranda ships the generic \"Hey!\"; the 18 names are a separate, "
                             "optional batch (one take per name), not what the slot's IDs need today",
    "call_teammate.hoxton": "Miranda names the player's teammate (Arivus = Old Hoxton); Geralt "
                            "ships the name of the heister he is calling (Hoxton)",
    "call_teammate.rust": "Miranda calls \"Geralt!\" when Rust is the teammate; the Geralt pack "
                          "skips a call a heister would make to himself (the game blanks it)",
    "spot.generic": "Miranda's four clips are unrelated one-off lines, not spot calls",
    "mark.generic": "Miranda's clips are the camera mark again; the events are generic look-out "
                    "warnings",
    "revive.critical": "Miranda's clip is a full sentence; the slot's Rust barks run 0.75-1.66 s",
}

#: Text normalisation: case, apostrophes, contractions, the packs' spellings.
_REWRITES = {
    "im": "i am", "ive": "i have", "i'm": "i am", "i've": "i have", "it's": "it is",
    "thats": "that is", "that's": "that is", "dont": "do not", "don't": "do not",
    "you're": "you are", "youre": "you are", "we're": "we are", "were": "we are",
    "lets": "let us", "let's": "let us", "they're": "they are", "cant": "cannot",
    "can't": "cannot", "what's": "what is", "whats": "what is", "gonna": "going to",
    "wanna": "want to", "gotta": "got to", "ok": "okay", "alright": "all right",
    "ya": "you", "yeah": "yes", "cmon": "come on", "c'mon": "come on",
    "esacpe": "escape", "escape's": "escape is",
}
#: Words that carry no intent on their own: a clip made only of these is generic, so
#: "Hey!" is not "Hey, you." and "Down!" is not "Down! Now!".
_FILLER = {"hey", "you", "there", "here", "down", "up", "go", "run", "wait", "stop",
           "what", "okay", "now", "yes", "no", "on", "off", "out", "in", "this", "that",
           "come", "move"}

_STOP = {
    "a", "an", "the", "and", "or", "but", "if", "then", "that", "this", "these", "those",
    "it", "is", "are", "was", "were", "be", "we", "us", "our", "you", "your", "they", "them",
    "their", "he", "she", "his", "her", "him", "i", "am", "me", "my", "on", "in", "at", "to",
    "of", "for", "from", "with", "by", "up", "down", "out", "off", "over", "into", "again",
    "now", "just", "so", "not", "no", "yes", "okay", "oh", "ah", "hey", "huh", "what", "who",
    "where", "when", "why", "how", "do", "does", "did", "done", "get", "got", "go", "going",
    "gone", "come", "came", "back", "let", "here", "there", "all", "any", "some",
    "more", "most", "much", "many", "one", "two", "give", "take", "put", "have", "s",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pctl(values: list[float], p: float) -> float:
    values = sorted(values)
    if not values:
        return 0.0
    return values[min(len(values) - 1, int(len(values) * p))]


def normalise(text: str) -> str:
    text = (text or "").lower().replace("’", "'")
    for word, replacement in _REWRITES.items():
        text = re.sub(rf"\b{re.escape(word)}\b", replacement, text)
    return " ".join(re.findall(r"[a-z']+", text))


def content_words(text: str) -> set[str]:
    return {w for w in normalise(text).split() if w not in _STOP and len(w) > 2}


def names_in(text: str) -> set[str]:
    normal = normalise(text)
    return {n for n in NAMES if re.search(rf"\b{n}\b", normal)}


def unique_clips(clips: list[str]) -> list[str]:
    return list(dict.fromkeys(c for c in clips if c))


def joined(clips: list[str]) -> str:
    return " | ".join(unique_clips(clips))


def classify(slot: str, gerald: str, miranda: str, p90: float, pool_long: bool) -> str:
    """How well Miranda's line fits Rust's slot: one of the VERDICTS."""
    gn, mn = normalise(gerald), normalise(miranda)
    if not gn or not mn:
        return "one side only"
    if slot in NAME_SLOTS and names_in(miranda) != names_in(gerald):
        return "name split"
    if gn == mn:
        return "same line"
    shorter, longer = sorted((gn.split(), mn.split()), key=len)
    if " ".join(shorter) in " ".join(longer):
        if len(shorter) > 1 or (shorter and shorter[0] not in _FILLER):
            return "same line"
    if slot in TEMPLATE_SLOTS:
        return "wrong slot"
    gw, mw = content_words(gerald), content_words(miranda)
    if not gw and not mw:
        return "same idea"
    if gw and mw and len(gw & mw) / len(gw | mw) >= SAME_IDEA:
        return "same idea"
    if pool_long and p90:
        return "too long"
    return "different words"


VERDICT_ORDER = ["same line", "same idea", "different words", "name split",
                 "wrong slot", "too long", "one side only"]
#: verdict -> can Miranda's clip serve as the reference for the next Geralt take?
REFERENCE = {
    "same line": "yes — the same words, already recorded in the slot",
    "same idea": "yes — the same intent in Miranda's words",
    "different words": "partly — same intent, a wording to follow",
    "name split": "no — the name belongs to the speaker",
    "wrong slot": "no — Miranda's clip answers another event",
    "too long": "no — it runs past the slot's vanilla barks",
    "one side only": "—",
}


def collect() -> dict:
    slots = {r["slot"]: r for r in read_csv(SLOTS_CSV)}
    meanings = {r["event"]: r["meaning"] for r in read_csv(EVENTS_CSV) if r["event"]}
    rust_spans: dict[str, list[float]] = defaultdict(list)
    for r in read_csv(RUST_LINES_CSV):
        try:
            rust_spans[r["slot"]].append(float(r["duration_s"]))
        except (TypeError, ValueError):
            pass
    rust_ids = Counter(r["slot"] for r in read_csv(IDS_CSV))

    geralt: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in read_csv(TAKES_CSV):
        geralt[r["slot"]].append(r)
    miranda: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in read_csv(MIRANDA_TAKES_CSV):
        miranda[r["slot"]].append(r)
    miranda_ids = Counter(r["slot"] for r in read_csv(MIRANDA_CUTS_CSV))
    brief = {r["slot"]: r for r in read_csv(BRIEF_CSV)}

    rows = []
    for slot, meta in slots.items():
        events = [e for e in meta["event_ids"].split("|") if e]
        if not events:
            continue
        g_takes, m_takes = geralt.get(slot, []), miranda.get(slot, [])
        g_clips = [t["clip_text"] for t in g_takes]
        m_clips = [t["clip_text"] for t in m_takes]
        b = brief.get(slot, {})
        if slot == "call_teammate.rust":
            g_line = ""
            g_wording = "vanilla kept"
        elif g_takes or slot == "call_teammate.hey_you":
            # the shipped take's wording is unverified (clip_text blank): intent = cut_line
            g_line = (joined(g_clips) or (g_takes[0]["cut_line"] if g_takes else "")
                      or meta["cut_line"])
            g_wording = "verified" if any(g_clips) else "intent only (TTS, unverified)"
        else:
            g_line = (b.get("suggested_geralt_line") or "").replace("“", "").replace("”", "")
            g_line = g_line.split(" — ")[0]
            g_wording = "to record"
        m_line = joined(m_clips)
        span = rust_spans.get(slot, [])
        p90 = pctl(span, 0.90)
        pool_long = bool(m_takes) and bool(p90) and all(
            float(t["duration_s"]) > TOO_LONG * p90 for t in m_takes)
        status = b.get("status") or ("done" if g_takes else "missing")
        verdict = "one side only" if status == "skip" else classify(slot, g_line, m_line, p90, pool_long)

        if status in {"done"}:
            recommendation = "nothing to record — Geralt already ships this slot"
        elif status in {"overlong"}:
            recommendation = "re-record the flagged take for length"
        elif status in {"skip"}:
            recommendation = "keep vanilla — a heister cannot call himself"
        elif status in {"addition"}:
            recommendation = "record new (BeardLib-only addition; Rust has no line here)"
        else:
            recommendation = "record new"
        if status in {"missing", "addition"}:
            if REFERENCE[verdict].startswith(("yes", "partly")):
                recommendation += "; Miranda's clip is the reference"
            else:
                recommendation += "; no usable Miranda reference"

        rows.append({
            "priority": b.get("priority", "—"),
            "slot": slot,
            "slot_uses": meta["uses"],
            "rust_lines": str(rust_ids.get(slot, 0)),
            "rust_events": str(len(events)),
            "rust_event_means": "; ".join(f"{e} = {meanings.get(e, '?')}" for e in events),
            "rust_vanilla_len_s": f"{pctl(span, 0.10):.2f}-{pctl(span, 0.90):.2f}" if span else "",
            "geralt_status": status,
            # a skipped slot's cut_line is its label ("Rust."), not something to say
            "geralt_line": "—" if status == "skip" else g_line,
            "geralt_wording": g_wording,
            "geralt_seconds": ", ".join(t["duration_s"] for t in g_takes),
            "miranda_takes": str(len(m_takes)),
            "miranda_ids": str(miranda_ids.get(slot, 0)),
            "miranda_clips": m_line,
            "verdict": verdict,
            "reference_for_geralt": ("—" if status in {"done", "overlong", "skip"}
                                     else REFERENCE[verdict]),
            "recommendation": recommendation,
            "note": (b.get("why") if status == "skip" else "") or NOTES.get(slot, ""),
        })
    return {"rows": rows, "slots": slots, "meanings": meanings,
            "geralt": geralt, "miranda": miranda, "brief": brief}


def table_rows(data: dict) -> list[dict]:
    status_rank = {"missing": 0, "addition": 1, "overlong": 2, "done": 3, "skip": 4}
    rows = [{k: r.get(k, "") for k in CSV_FIELDS} for r in data["rows"]]
    rows.sort(key=lambda r: (status_rank.get(r["geralt_status"], 9),
                             VERDICT_ORDER.index(r["verdict"]) if r["verdict"] in VERDICT_ORDER else 9,
                             r["priority"] if r["priority"] != "—" else "9", r["slot"]))
    return rows


def write_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def _block(title: str, intro: str, members: list[dict], lines: list[str]) -> None:
    lines.append(f"## {title}\n")
    lines.append(intro + "\n")
    if not members:
        lines.append("_None._\n")
        return
    lines.append("| Slot | Rust IDs | Rust vanilla | Geralt | Miranda | Verdict |")
    lines.append("|---|---:|---|---|---|---|")
    for r in members:
        lines.append(f"| `{r['slot']}` | {r['rust_lines']} | {r['rust_vanilla_len_s'] or '—'} | "
                     f"{_cell(r['geralt_line']) or '—'} | {_cell(r['miranda_clips']) or '—'} | "
                     f"{r['verdict']} |")
    lines.append("")


def render_markdown(rows: list[dict], data: dict) -> str:
    by_status = Counter(r["geralt_status"] for r in rows)
    todo = [r for r in rows if r["geralt_status"] in {"missing", "addition"}]
    with_ref = [r for r in todo if r["reference_for_geralt"].startswith(("yes", "partly"))]
    no_ref = [r for r in todo if not r["reference_for_geralt"].startswith(("yes", "partly"))]
    verdicts = Counter(r["verdict"] for r in rows)
    out: list[str] = []
    add = out.append

    add("# Miranda ↔ Geralt cross-reference\n")
    add("> Generated by `python tools/geralt_miranda_crossref.py`; do not hand-edit. "
        "The table is [`miranda_geralt_crossref.csv`](miranda_geralt_crossref.csv) — one row per "
        "slot, Miranda's clips beside Geralt's.\n")
    shipping = by_status.get("done", 0) + by_status.get("overlong", 0)
    add(f"Rust and Hila answer the same `shared/slots.csv`, so every slot already has two answers on "
        f"disk. `{shipping}` slots ship a Geralt take; "
        f"**`{len(todo)}` slots still need a take — `{len(with_ref)}` of them have a Miranda clip "
        f"that says the same thing and can be used as the reference, `{len(no_ref)}` have none.** "
        f"Miranda's `156` takes cover all `85` slots; Geralt's `36` takes cover the `30` slots these rows "
        "count (plus `call_teammate.hila`, which has no slot row of its own).\n")
    add("| Verdict | Slots | What it means |")
    add("|---|---:|---|")
    meanings = {
        "same line": "the same words in both voices",
        "same idea": "the same intent, worded for each character",
        "different words": "same intent, a different line for each voice",
        "name split": "a teammate is named by one side and not the other",
        "wrong slot": "Miranda's clip answers another event (a template)",
        "too long": "Miranda's clip runs past the slot's vanilla barks",
        "one side only": "one pack has no take in this slot",
    }
    for v in VERDICT_ORDER:
        add(f"| {v} | {verdicts.get(v, 0)} | {meanings[v]} |")
    add("")
    add("**Geralt's words are intent, not transcript.** The pack's `clip_text` is blank on purpose "
        "— the Russian TTS takes were never verified by ear — so the Geralt column is the slot's "
        "`cut_line` for a shipped take and the recording brief's suggestion for a missing one. "
        "Miranda's column is the Mira takes' own `clip_text` (Whisper `MATCH`/`PARTIAL`).\n")
    add("**A matching Miranda clip is a reference, not a swap.** Shipping Mira's audio in the "
        "Geralt pack would put her voice — and where the line names someone, the other teammate's "
        "name — in Geralt's mouth. `name split` is exactly that case: Miranda calls "
        "**Geralt!** for Rust and **Arivus!** for Hoxton; Geralt ships **Hila.** / **Hoxton.**\n")

    _block(f"Record next — Miranda's clip is the reference ({len(with_ref)} slots)",
           "Play the Miranda cell as the timing and energy reference, then record Geralt on the "
           "same words or the same intent. `Rust vanilla` is the window the take must fit "
           "(PAYDAY 2 stops a bark when the event ends).",
           with_ref, out)
    _block(f"Record next — no usable Miranda reference ({len(no_ref)} slots)",
           "Miranda's clip does not answer this slot: it is a template from another event, runs "
           "past the bark, or names a teammate. Record from the Rust lines instead.",
           no_ref, out)
    _block("Already covered — comparison only",
           "Geralt ships these, so the verdict is comparison only: it says how close the two voices "
           "came, not what to record. `too long` here is Miranda's clip, not Geralt's take.",
           [r for r in rows if r["geralt_status"] in {"done", "overlong"}], out)

    add("## The call slots, in full\n")
    add("| Slot | Miranda says | Geralt says | Note |")
    add("|---|---|---|---|")
    for r in rows:
        if r["slot"].startswith("call_teammate."):
            add(f"| `{r['slot']}` | {_cell(r['miranda_clips']) or '—'} | "
                f"{_cell(r['geralt_line']) or '—'} | {_cell(r['note'])} |")
    add("")
    add("Intended, not a defect: Miranda names the **teammate** she is calling and Geralt names the "
        "**heister he is calling**, so the same slot gets two different names in the two packs. "
        "`call_teammate.rust` is the clearest case: Mira calls **Geralt!** when Rust is the teammate, "
        "so the Geralt pack keeps vanilla there (the game blanks a call to yourself). The generic "
        "`hey_you` slot is what both packs fall back to, and that is why neither ships 18 names.\n")

    add("## `robbers_mission_gen` — not in this table\n")
    add("Miranda owns Hila's mission bank: `202` Hila IDs across `41` `mission.*` slots in "
        "`packs/hila_miranda/mission_cuts.csv` + `8` reused `regular_vox` slots, all `left_vanilla` "
        "false. Rust ships nothing there. He has `230` mission lines of his own "
        "(`vo_master/robbers_mission_gen.csv`), all transcribed; a text overlap puts roughly "
        "`71` of them near a `mission.*` clip, `159` near nothing. That is a lead list, not a "
        "mapping — no routing exists for Rust's mission bank and one text match is not an event "
        "match. Treat it as its own project.\n")

    add("## Caveats\n")
    add("- No audio was listened to. The text is the packs' own `clip_text` / `cut_line`, and the "
        "verdicts are word-overlap rules (`tools/geralt_miranda_crossref.py`), so `same idea` can "
        "be wrong in either direction on a short line.")
    add("- A cell can hold a whole pool (`Move out! | Time to leave! | …`): read it as what the "
        "slot *can* say, not what one ID says. Miranda deals her takes round-robin across her IDs; "
        "Geralt ships one clip per event.")
    add("- The slot table is Hila's and is unvalidated for Rust (D71/D76). This table inherits that "
        "open question and does not settle it.")
    add("- A `0` in `Rust lines` does not mean nothing to record: `civ.nophone`, `mark.captain`, "
        "`move.coming` and the rest ship or need a take with no `char_rust` line behind it. "
        "`call_teammate.hila` has no `slots.csv` row at all, so it is not in this table.\n")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the tracked files are stale")
    args = parser.parse_args(argv)
    data = collect()
    rows = table_rows(data)
    md = render_markdown(rows, data).encode("utf-8")
    table = write_csv(rows)
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, want in ((OUT_MD, md), (OUT_CSV, table))
                 if not p.is_file() or p.read_bytes() != want]
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        return 0
    OUT_MD.write_bytes(md)
    OUT_CSV.write_bytes(table)
    print(f"{len(rows)} slots: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(
        r["verdict"] for r in rows).items())))
    print(f"wrote {OUT_CSV.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
