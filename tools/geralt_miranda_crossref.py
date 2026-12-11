#!/usr/bin/env python3
"""Write the **Miranda ↔ Geralt cross-reference**: Rust's barks against Miranda's.

Rust (`Geralt_VO_over_Rust`) and Hila (`Miranda_Lawson_VO_over_Hila_Stream`) share
`voice_lines_vox/shared/slots.csv`, so their existing takes can be compared slot by slot;
missing Geralt takes remain explicit. This script puts them side by side and writes the table
a recording session works from:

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

* Geralt's `clip_text` holds Whisper-small (`ru`) transcripts of the 187 Russian v2
  takes (185 of them shipped; the 2 event-less `cop.drop` rows ship nowhere), while `rust_line_examples` holds Rust's English vanilla lines; `geralt_line`
  shows Geralt's Russian transcript for shipped takes (or the brief's English
  suggestion for missing ones), and `verdict` compares Miranda's English pool against
  Rust's English vanilla lines. These are machine transcripts, not ear verification;
  `geralt_wording` marks which source `geralt_line` uses.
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
    "rust_line_examples", "rust_vanilla_len_s", "geralt_status", "geralt_line", "geralt_wording",
    "geralt_seconds", "miranda_takes", "miranda_ids", "miranda_clips",
    "fit", "verdict", "verdict_note", "reference_for_geralt", "recommendation", "note",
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
#: Miranda's reference pack and the Geralt pack are judged slot by slot; no cross-pack
#: event aliasing is applied (the 2026-12-10 phrase matrix made f40_any canonical on
#: move.this_way in shared/slots.csv, so civ.talk's f46x_any is a plain missing take).

#: Slots whose cut_line is narrower than the events they serve. The verdict is computed
#: against what **vanilla Hila and Rust actually say** in the slot (`shared/cuts.csv`,
#: `vo_master/char_rust.csv`), not against these labels: `spot.generic`'s label is
#: "There." but both packs say a reaction ("What the hell?!", "That's it."), and
#: `mark.generic`'s label is "Camera." while its two event codes are Look Out!/Watch out!.
MISLEADING_LABELS = {"spot.generic", "mark.generic"}

#: Hand-written notes for rows a rule cannot explain.
NOTES = {
    "call_teammate.hey_you": "Hila has a generic shared-slot take (\"Hey!\"); Geralt v2 has a separate generic direct-event take (\"Эй, ты!\") for `whistling_attention|f41_any`. "
                             "It is not counted as covering the shared slot's 159 Rust IDs or 18 name takes; that mapping is unverified and needs review before any routing change.",
    "call_teammate.hoxton": "Miranda names the player's teammate (Arivus = Old Hoxton); Geralt "
                            "ships the name of the heister he is calling (Hoxton)",
    "call_teammate.rust": "Miranda calls \"Geralt!\" when Rust is the teammate; the Geralt pack "
                          "skips a call a heister would make to himself (the game blanks it)",
    "spot.generic": "the label says \"There.\" but both packs say a reaction here; Miranda's four "
                    "clips are her vanilla-spot lines, so they fit the slot even though none of "
                    "them points at anything",
    "mark.generic": "the label says \"Camera.\" and Miranda reuses the camera mark; the two event "
                    "codes are generic Look Out!/Watch out!, so both a camera warning and a "
                    "generic warning are in-register",
    "revive.critical": "Miranda's clip is a full sentence; the slot's Rust barks run 0.75-1.66 s",
    "move.this_way": "Geralt's v2 ‘Следуй за мной!’ take now answers the confirmed PlayerStandard civilian-escort events `f41_sin/plu` and `f40_any` (`escort_keep/escort_go`) on Rust only; teammate-follow `f21*` and generic squad `f38_any` remain untouched.",
    "move.generic": "The v2 source named `move.generic` says ‘Следуй за мной!’ and is routed to the confirmed civilian-escort slot `move.this_way`; the vanilla straight-ahead `g12/g19` slot therefore remains uncovered.",
    "civ.talk": "After the 2026-12-10 phrase matrix `civ.talk` answers `f46x_any` (Taxman Interrogation lines; the pool says “Answer me!”/“Talk!”), and `f40_any` is canonically `move.this_way`'s escort event. The v2 pack has no take for this pool, so the interrogation stays vanilla Rust until one is recorded — Miranda's “Talk. Now!” is the reference.",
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


def overlap(a: str, b: str) -> float:
    """Content-word Jaccard: 1.0 is the same idea, 0.0 shares nothing."""
    aw, bw = content_words(a), content_words(b)
    if not aw or not bw:
        return 0.0
    return len(aw & bw) / len(aw | bw)


def best_overlap(mira_clips: list[str], vanilla: list[str]) -> float:
    """The best-matching pair of (take, vanilla line).

    A slot is a pool on both sides — `curse.shit` has 40 Rust lines and 2 takes — so the
    union of every line would share a word with anything and say nothing. The question a
    recording session asks is "is there *a* take that fits *a* line?", which is a max.
    """
    return max((overlap(m, v) for m in mira_clips for v in vanilla), default=0.0)


def fit(slot: str, hila_vanilla: str, mira: str) -> str:
    """How Miranda's clip relates to what *Hila* says in the slot (the pack's own job)."""
    if not hila_vanilla or not mira:
        return "untested"
    if slot in NAME_SLOTS and names_in(mira) != names_in(hila_vanilla):
        return "rename"
    hn, mn = normalise(hila_vanilla), normalise(mira)
    if mn in hn or hn in mn or overlap(hila_vanilla, mira) >= 0.5:
        return "her line"
    if overlap(hila_vanilla, mira) >= 0.2:
        return "reworded"
    return "new script"


def reference(slot: str, mira_clips: list[str], rust_clips: list[str],
              hila_clips: list[str], pool_long: bool) -> tuple[str, str]:
    """(verdict, note): is this Miranda clip a usable reference for the next *Geralt* take?

    Three things decide it, in order: whether the pack is even in the right place (a rename
    or a template), whether Rust says something compatible in the slot, and how long the
    clip is. Word overlap alone cannot compare two writers' registers — Rust and Mira are
    written by the same sheet author in different voices — so a low overlap is *not* a
    defect and the note says which side it came from.
    """
    if not mira_clips:
        return "one side only", "Miranda has no take in this slot"
    mira = " | ".join(dict.fromkeys(mira_clips))
    rust_vanilla = " | ".join(dict.fromkeys(rust_clips))
    hila_vanilla = " | ".join(dict.fromkeys(hila_clips))
    if not rust_vanilla:
        # an addition: Rust has no line here, so the clip is the only reference there is
        return "same idea", "Rust has no line in this slot: the clip is the reference by default"
    if slot in NAME_SLOTS and names_in(mira) != names_in(rust_vanilla):
        return ("name split",
                f"Miranda says {sorted(names_in(mira)) or 'nobody'}, Rust says "
                f"{sorted(names_in(rust_vanilla)) or 'nobody'}: the name belongs to the speaker")
    if pool_long:
        return "too long", "every take in the pool runs past the slot's vanilla barks"
    if not hila_vanilla:
        return "same idea", "no Hila transcript to compare; judged on Rust's lines only"
    ov = best_overlap(mira_clips, rust_clips)
    if ov >= 0.5:
        return "same line", "both packs say the same thing in this slot"
    if ov >= 0.2:
        return "same idea", "the same intent, worded differently"
    return ("different words",
            "the same event, a different line: both packs are scripted to it, the overlap is "
            "low because the voices differ, not because the slot is wrong")


VERDICT_ORDER = ["same line", "same idea", "different words", "name split",
                 "too long", "one side only"]
#: verdict -> can Miranda's clip serve as the reference for the next Geralt take?
REFERENCE = {
    "same line": "yes — the same words, already recorded in the slot",
    "same idea": "yes — the same intent in Miranda's words",
    "different words": "partly — same event, a wording to follow (not a swap)",
    "name split": "no — the name belongs to the speaker",
    "too long": "no — it runs past the slot's vanilla barks",
    "one side only": "—",
}
FIT_ORDER = ["her line", "reworded", "new script", "rename", "untested"]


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

    # What the slot actually plays in vanilla. The verdict asks "does Miranda fit this
    # slot?", and the answer is about the vanilla lines, not about the cut_line: the
    # labels are Hila's shorthand and are wrong for Rust in a dozen slots (see
    # MISLEADING_LABELS). Rust was transcribed with Whisper; Hila's speech is in
    # cuts.csv. Where a side has no transcription the label stands in, and the note says so.
    rust_speech: dict[str, list[str]] = defaultdict(list)
    for r in read_csv(RUST_LINES_CSV):
        if r["whisper_transcript"]:
            rust_speech[r["slot"]].append(r["whisper_transcript"])
    hila_speech: dict[str, list[str]] = defaultdict(list)
    for r in read_csv(MIRANDA_CUTS_CSV):
        if r.get("hila_speech"):
            hila_speech[r["slot"]].append(r["hila_speech"])

    rows = []
    for slot, meta in slots.items():
        events = [e for e in meta["event_ids"].split("|") if e]
        if not events:
            continue
        g_takes, m_takes = geralt.get(slot, []), miranda.get(slot, [])
        # Keep the generic `whistling_attention|f41_any` direct callout separate from the
        # shared per-heister name slot until their equivalence is verified.
        if slot == "call_teammate.hey_you":
            g_takes = [t for t in g_takes if t["kind"] == "slot"]
        g_clips = [t["clip_text"] for t in g_takes]
        m_clips = [t["clip_text"] for t in m_takes]
        b = brief.get(slot, {})
        if slot == "call_teammate.rust":
            g_line = ""
            g_wording = "vanilla kept"
        elif slot == "call_teammate.hey_you" and not g_takes:
            g_line = "18 name takes pending; generic direct callout is separate"
            g_wording = "unverified shared-slot mapping"
        elif g_takes:
            spoken = " | ".join(dict.fromkeys(rust_speech.get(slot, []))) or meta["cut_line"]
            g_line = joined(g_clips) or spoken
            g_wording = ("whisper-ru" if any(g_clips)
                         else "intent only (no take)" if rust_speech.get(slot)
                         else "label (no transcript)")
        else:
            g_line = (b.get("suggested_geralt_line") or "").replace("“", "").replace("”", "")
            g_line = g_line.split(" — ")[0]
            g_wording = "to record"
        m_line = joined(m_clips)
        span = rust_spans.get(slot, [])
        p90 = pctl(span, 0.90)
        # Only a pool that overshoots with *no* usable take is "too long": one long take in a
        # two-take pool is a reference with a trim, not a slot that cannot be referenced.
        pool_long = bool(m_takes) and bool(p90) and all(
            float(t["duration_s"]) > TOO_LONG * p90 for t in m_takes) and len(m_takes) > 1
        # ... and a clip can be trimmed, so only flag a pool that *cannot* fit by cutting the
        # tail: the slot's longest vanilla line is the ceiling, not the 90th percentile.
        if pool_long and span and min(float(t["duration_s"]) for t in m_takes) <= max(span):
            pool_long = False
        status = b.get("status") or ("done" if g_takes else "missing")

        # Two questions, kept apart: how the Miranda clip relates to Hila's own vanilla line
        # (`fit`, the pack's job) and whether it can serve as the reference for Rust's take
        # (`reference`, what the session needs). Judged on what the vanilla packs say, never
        # on the cut_line, which is shorthand and narrow (see MISLEADING_LABELS).
        fit_verdict = fit(slot, " | ".join(dict.fromkeys(hila_speech.get(slot, []))), m_line)
        if status == "skip":
            verdict, verdict_note = "one side only", "one pack has no line in this slot"
        else:
            verdict, verdict_note = reference(slot, m_clips, rust_speech.get(slot, []),
                                             hila_speech.get(slot, []), pool_long)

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
            "rust_line_examples": " / ".join(
                sorted(dict.fromkeys(rust_speech.get(slot, [])), key=len)[:3]),
            "rust_vanilla_len_s": f"{pctl(span, 0.10):.2f}-{pctl(span, 0.90):.2f}" if span else "",
            "geralt_status": status,
            # a skipped slot's cut_line is its label ("Rust."), not something to say
            "geralt_line": "—" if status == "skip" else g_line,
            "geralt_wording": g_wording,
            "geralt_seconds": ", ".join(t["duration_s"] for t in g_takes),
            "miranda_takes": str(len(m_takes)),
            "miranda_ids": str(miranda_ids.get(slot, 0)),
            "miranda_clips": m_line,
            "fit": fit_verdict,
            "verdict": verdict,
            "verdict_note": verdict_note,
            "reference_for_geralt": ("—" if status in {"done", "overlong", "skip"}
                                     else REFERENCE[verdict]),
            "recommendation": recommendation,
            "note": "; ".join(x for x in (
                b.get("why") if status == "skip" else "",
                NOTES.get(slot, ""),
                "cut_line is narrower than the events; verdict is against the vanilla lines"
                if slot in MISLEADING_LABELS else "") if x),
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
    fits = Counter(r["fit"] for r in rows)
    out: list[str] = []
    add = out.append

    add("# Miranda ↔ Geralt cross-reference\n")
    add("> Generated by `python tools/geralt_miranda_crossref.py`; do not hand-edit. "
        "The table is [`miranda_geralt_crossref.csv`](miranda_geralt_crossref.csv) — one row per "
        "slot, Miranda's clips beside Geralt's.\n")
    shipping = by_status.get("done", 0) + by_status.get("overlong", 0)
    add(f"Rust and Hila share the same `shared/slots.csv`; coverage differs by slot. "
        f"`{shipping}` slots now have a Geralt take; **`{len(todo)}` still need one — "
        f"`{len(with_ref)}` of them have a Miranda clip worth playing as the reference, "
        f"`{len(no_ref)}` have none.**\n")

    add("## Two questions, not one\n")
    add("`fit` is about **Miranda's pack**: did her clip deliver Hila's own line in that slot? "
        "`verdict` is about **Rust's pack**: is her clip a usable reference for the next Geralt "
        "take? They disagree often, and that is the point — a clip can be perfectly faithful to "
        "Hila (a camera call, a calm `Loot secured!`) and still be the wrong length or the wrong "
        "name for Rust.\n")
    add("| `fit` | Slots | What it means |")
    add("|---|---:|---|")
    fit_means = {
        "her line": "her clip says Hila's vanilla line (or a close cut of it)",
        "reworded": "the same intent, her own wording",
        "new script": "a line written for her; Hila's slot had nothing like it",
        "rename": "she names the teammate (Arivus!), Hila names the heister (Hoxton.)",
        "untested": "no Hila transcript to compare against",
    }
    for f in FIT_ORDER:
        if fits.get(f):
            add(f"| {f} | {fits[f]} | {fit_means[f]} |")
    add("")
    add("| `verdict` | Slots | What it means |")
    add("|---|---:|---|")
    verdict_means = {
        "same line": "both packs say the same thing in this slot",
        "same idea": "the same intent, worded differently",
        "different words": "the same event, a different line in each voice",
        "name split": "the name belongs to the speaker, not the slot",
        "too long": "every take in the pool runs past the slot's longest bark",
        "one side only": "one pack has no line here",
    }
    for v in VERDICT_ORDER:
        add(f"| {v} | {verdicts.get(v, 0)} | {verdict_means[v]} |")
    add("")
    add("**`different words` is not a defect.** Rust and Mira are scripted to the same events by "
        "the same sheet author in different voices; ``curse.shit`` is ``Damn it.`` against "
        "``SHIT!``. A low overlap there means the writing differs, not that the slot is wrong.\n")

    add("## The two calls that matter most, in full\n")
    add("| Slot | Label says | Rust says | Miranda says | Verdict |")
    add("|---|---|---|---|---|")
    for r in rows:
        if r["slot"] in {"spot.generic", "mark.generic"}:
            add(f"| `{r['slot']}` | {_cell(data['slots'][r['slot']]['cut_line'])} | "
                f"{_cell(r['rust_line_examples']) or '—'} | {_cell(r['miranda_clips'])} | "
                f"{r['verdict']} |")
    add("")
    add("Both labels are narrower than the events they serve: `spot.generic`'s label is "
        "``There.`` but Rust's lines are a reaction (``That's it.`` / ``What's that?``) and so are "
        "Miranda's; `mark.generic`'s label is ``Camera.`` while its two event codes are generic "
        "Look Out!/Watch out! — Miranda reuses her camera call, which fits the camera reading and "
        "half-fits the generic one.\n")

    _block(f"Record next — Miranda's clip is the reference ({len(with_ref)} slots)",
           "Play the Miranda cell as the timing and energy reference, then record Geralt on the "
           "same words or the same intent. `Rust vanilla` is the window the take must fit "
           "(PAYDAY 2 stops a bark when the event ends).",
           with_ref, out)
    _block(f"Record next — no usable Miranda reference ({len(no_ref)} slots)",
           "The clip does not fit Rust's slot: it is too long for the bark, or it names the wrong "
           "person. Record from the Rust lines instead.",
           no_ref, out)
    _block("Already covered — comparison only",
           "Geralt ships these, so the verdict is comparison only: it says how close the two voices "
           "came, not what to record.",
           [r for r in rows if r["geralt_status"] in {"done", "overlong"}], out)

    add("## The call slots, in full\n")
    add("| Slot | Miranda says | Geralt says | Note |")
    add("|---|---|---|---|")
    for r in rows:
        if r["slot"].startswith("call_teammate."):
            add(f"| `{r['slot']}` | {_cell(r['miranda_clips']) or '—'} | "
                f"{_cell(r['geralt_line']) or '—'} | {_cell(r['note'])} |")
    add("")
    add("Miranda names the **teammate** she is calling and Geralt names the **heister he is "
        "calling**, so the same slot gets two names in the two packs. `call_teammate.rust` is the "
        "clearest case: Mira calls **Geralt!** when Rust is the teammate, and the Geralt pack keeps "
        "vanilla there because the game blanks a call to yourself.\n")

    add("## `robbers_mission_gen` — not in this table\n")
    add("Miranda owns Hila's mission bank: `202` Hila IDs across `41` `mission.*` slots in "
        "`packs/hila_miranda/mission_takes.csv` + `8` reused `regular_vox` slots, all `left_vanilla` "
        "false. Rust ships nothing there. He has `230` mission lines of his own, all transcribed. "
        "The mission bank is the recording plan's own project and a different question: "
        "[`GERALT_MISSION_SHEET.md`](GERALT_MISSION_SHEET.md) groups each of those 230 lines against "
        "Miranda's mission slots (104 group, 126 do not — a lead, not a routing decision), lists the "
        "exact take lengths, and carries the built recording queue in `geralt_recording_takes.csv`. "
        "This table deliberately does not repeat that lead list: its two sheets would disagree the "
        "moment either side changed, and the mission sheet is the one to read for the bank.\n")

    add("## Caveats\n")
    add("- No audio was listened to. Everything here is text: the packs' own `clip_text`, Rust's "
        "Whisper drafts and Hila's `hila_speech`. A Whisper draft can be wrong, and a wrong draft "
        "moves a verdict.")
    add("- Overlap is content-word Jaccard on the best-matching pair. It is a sorting rule, not a "
        "judgement: it cannot hear tone, and a two-word line (`Turret!`) is decided by that one "
        "word.")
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
