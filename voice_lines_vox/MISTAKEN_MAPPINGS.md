# Mistaken ID→line mappings in `voice_lines_vox/voices.csv`

Scope: all **6,762 data rows** of `voice_lines_vox/voices.csv` (6,763 lines incl. header).
Every row was examined. What could not be verified, and why, is in §5.

## 0. What counts as a "mistaken mapping"

A row is **mistaken** when the mapping it records (id ↔ line text, id ↔ event_ids, or
id/group ↔ intended spoken line) is contradicted by a source of truth: the shipped Wwise
bank graph (`Soundbanks.7z.001`, 143 banks — `Event → action → Play target → DirectParentID
chain → Sound → source id`, walked by `tools/vo/trace_events.py`), the take naming rule
(`source_file` == `slugify(clip_text)` + take index), or the reference sheet gloss of the
claimed event (`intent_gloss`).

Text variation alone is **not** a mistaken mapping: `en` vs `pack_line` paraphrase
(e.g. Hila "Downstairs!" / "Down!"), `community_line` spelling/auto-transcript variants
(1,187 rows where `community_line != en`), Whisper drafts vs clip text (660 rows) are
normalization, not mismaps.

## 1. Confirmed mistaken mapping — bank graph contradicts the table (1 row)

| heister | bank | kind | stream_id | table claims | bank graph actually links it to | en | pack_line |
|---|---|---|---|---|---|---|---|
| Hoxton | `regular_vox` | id | `112561212` | 22 events: `whistling_attention`, `f41_any`, `f38_any`, and 19 `f21*_sin` teammate calls (`f21a_sin`, `f21aa_sin`, `f21ab_sin`, `f21ac_sin`, `f21b_sin`, `f21c_sin`, `f21d_sin`, `f21l_sin`, `f21m_sin`, `f21n_sin`, `f21o_sin`, `f21p_sin`, `f21q_sin`, `f21r_sin`, `f21s_sin`, `f21t_sin`, `f21u_sin`, `f21v_sin`, `f21x_sin`, `f21y_sin`, `f21z_sin`) | **`f13b_sin` and `f21b_sin` only** (a name-call to Chains / teammate b) | `Oh chains` (garbled/truncated take text) | `Эй! \| Эй!` |

Why it is wrong: the id row claims the 22-event "follow me / hey you" pool, but the shipped
`regular_vox` bank plays this source id from the `f13b_sin`/`f21b_sin` named teammate-call
events only. The other 21 claimed events do not reach this id. Its take text
("Oh chains", pack line "Эй!") also matches a name-call ("Hey Chains"), not a follow-me.
All other 3,778 shipped id rows and 192 shipped take rows are graph-consistent: every
claimed event either reaches the id or targets the row's explicit `group_id` redirect
(Rust BeardLib route).

## 2. Confirmed wrong text on a correctly mapped take — Hila `29320553` (1 row)

| heister | bank | kind | stream_id | take / clip_text / Whisper | take's real line | pack_line (wrong) | event_ids / gloss |
|---|---|---|---|---|---|---|---|
| Hila | `regular_vox` | id | `29320553` | `excellent-work.1.mp3`, `clip_text`/`whisper_transcript` = "Excellent work!" | "Excellent work!" (Mission Success) | **"Are you ready? Showtime!"** | `g24` — Mission Success Lines |

This was the only row the first pass flagged where `pack_line != clip_text` **on an\nown-take row**: the mask-on line "Are you ready? Showtime!" was assigned to a Mission\nSuccess take ("It's fucking payday, guys!" / "Excellent work!"). The mapping id→event\n(`g24`) and id→take are correct; the `pack_line` cell is wrong. (The second pass, §7,\nthen found the wider class — Rust `pool-join` `pack_line` cells whose parts drifted\nfrom the pool's take inventory — so "only row in the whole file" held only for\nown-take rows.)

## 3. Confirmed inverted group/intent mapping — Rust `char_rust` teammate-call ↔ follow-me pools (113 id rows)

The `group_id` + its `event_ids` pool disagree in meaning with the Russian lines the rows
carry. The take text is a follow-me line («Следуй за мной!») or a named teammate call
(«Белый! | Аривус!», «Сисястая мамка! | Лоусон!»), and the vanilla English lines of the
pool show what the event is actually for:

* **A. `group_id=geralt_move_follow` (take: «Следуй за мной!») bound to named teammate-call
  pools** — the vanilla `en` lines are names ("Dallas!", "Chains!", "Wolf!", "Houston!",
  "Wick!", "Clover!", "Dragan!", "Jacket!", "Bonnie!", "Sokol!", "Jiro!", "Bodhi!",
  "Jimmy!", "Sydney!", "Tony!"), not "follow me" (106 id rows):

  | event_ids pool | vanilla `en` (sample) | rows (stream_ids) |
  |---|---|---|
  | `f13a_sin\|f21a_sin` | Dallas! / Hey, Dallas. | 6: `6242011`, `48950551`, `70084959`, `258138383`, `523916624`, `630055113` |
  | `f13b_sin\|f21b_sin` | Chains! / Jains! | 6: `66081143`, `106043947`, `113440151`, `209797103`, `283520421`, `460099350` |
  | `f13c_sin\|f21c_sin` | Wolf. / Hey Wolf! | 6: `15997777`, `161065115`, `232515982`, `274822758`, `355934410`, `433709889` |
  | `f13l_sin\|f21l_sin` | Houston. / Hey, Houston! | 8: `5539720`, `66854956`, `94349534`, `148666795`, `179680249`, `187329875`, `372290582`, `592939566` |
  | `f13m_sin\|f21m_sin` | Wick. / Hey, Wick! | 8: `19500643`, `67927670`, `103925018`, `124786224`, `320001870`, `411655032`, `472651930`, `615916166` |
  | `f13n_sin\|f21n_sin` | Clover! / Hey, Clover! | 8: `10547186`, `41699154`, `65941559`, `104644786`, `161759623`, `379932204`, `385501419`, `409287380` |
  | `f13o_sin\|f21o_sin` | Dragan! / Hey, Dragan! | 8: `35625170`, `51214092`, `72466929`, `109825479`, `134853658`, `218543380`, `401263056`, `706810948` |
  | `f13p_sin\|f21p_sin` | Jacket! / Hey, Jacket! | 8: `17006676`, `247879244`, `267685861`, `302565042`, `330829069`, `338227150`, `361108700`, `406303086` |
  | `f13q_sin\|f21q_sin` | Bonnie. / Hey, Bonnie! | 8: `45891581`, `68260662`, `72441052`, `90512576`, `90683160`, `104434718`, `142540558`, `338752050` |
  | `f13r_sin\|f21r_sin` | Sokol. / Hey, Sokol! | 8: `98871540`, `102770265`, `188163016`, `200227001`, `201419795`, `222872870`, `236605061`, `556436111` |
  | `f13s_sin\|f21s_sin` | Jiro. / Hey, Jiro! | 8: `51230372`, `87512666`, `115239015`, `186108152`, `187844512`, `224262456`, `296426378`, `350333375` |
  | `f13t_sin\|f21t_sin` | Bodhi. / Hey Bodhi! | 8: `846408`, `14443000`, `70661810`, `76626903`, `85342032`, `97839820`, `180892922`, `285147633` |
  | `f13u_sin\|f21u_sin` | Jimmy. / Hey, Jimmy. | 4: `98413187`, `247972493`, `356092730`, `507986921` |
  | `f13v_sin\|f21v_sin` | Sydney! / Hey, Sydney! | 8: `50230404`, `61867608`, `167026910`, `244711045`, `298698509`, `327542080`, `478962756`, `556735437` |
  | `f21x_sin` | Hey, Tony. / Tony! | 4: `122100947`, `260631660`, `316813768`, `560181126` |

  Total **106 id rows** (102 on the `f13*|f21*` pools + 4 on `f21x_sin`). The single
  `slot` row in this group (`следуй-за-мной.1.mp3`, bound to the 19-event follow pool in B)
  belongs with the follow-me side and is not counted as wrong. On top of the text mismatch,
  the claims are wrong for the graph too: the shipped `main.xml` redirects only the `f21*`
  follow pool to `geralt_move_follow`, while all `f13*` events are redirected to
  `geralt_silence` — so each of these rows claims `f13*` events whose redirect is silence,
  not its group.

* **B. `group_id=geralt_call_teammate_hila` (take: «Сисястая мамка! | Лоусон!», a call to
  Hila) bound to the 21-event follow-me pool + `f38_any`** — the vanilla `en` lines are
  "Follow me now.", "Follow me.", "Come with me!", "Follow me!", "Come on!",
  "Get a fucking move on.", "Come with me." The follow-me intent was mapped to a
  name-call take, while the follow-me take (§A) was mapped to the name-call events: the
  two mappings are inverted.

  | event_ids pool | vanilla `en` | rows (stream_ids) |
  |---|---|---|
  | `f21a_sin\|f21aa_sin\|f21ab_sin\|f21ac_sin\|f21b_sin\|f21c_sin\|f21d_sin\|f21l_sin\|f21m_sin\|f21n_sin\|f21o_sin\|f21p_sin\|f21q_sin\|f21r_sin\|f21s_sin\|f21t_sin\|f21u_sin\|f21v_sin\|f21x_sin\|f21y_sin\|f21z_sin\|f38_any` | Follow me now. / Follow me. / Come with me! / Follow me! / Come on! / Get a fucking move on. / Come with me. | 7: `1788679`, `1888220`, `2901370`, `4931463`, `12891035`, `26637498`, `119225123` |

  Total **7 id rows**. (The `f21ab_sin` callout rows and `f21d_sin` →
  `geralt_call_teammate_hoxton` rows are correctly mapped: they call Hila/Hoxton by name.)

## 4. Other problems found — not mistaken mappings (separate buckets)

* **Missing claim (empty `event_ids`, graph has the event)** — 483 mission rows:
  Clover `robbers_mission_gen` 259 + Sydney `robbers_mission_gen` 224. The bank event graph
  names their event, but the table leaves `event_ids` blank. Nothing false is claimed;
  the cells are simply not filled in. (Hila `1867386` → `v12` carries its claim and is
  correct.) **Filled in §10** — this bucket is closed.
* **Phantom ids (id present in none of the 143 shipped banks, inert)** — **428** id rows
  (428 distinct ids): Hila `regular_vox` 13 + mission 3; Hoxton `regular_vox` 211 + mission
  134; Rust mission 12; Clover mission 47; Sydney mission 8. None of the 143 banks has a
  `Sound` object playing any of them as a source id (including the banks outside the row's
  own `bank` column), so nothing in the game reaches them and the line text cannot
  contradict the game. 256 of the 428 carry an `event_ids` claim (trace_events reports
  these as "id not in the bank": `regular_vox` 211, `robbers_mission_gen` 45); the other
  172 claim no event (Clover 47 + Sydney 8 reference rows, Hila 13+3, Hoxton 7+40,
  Rust 12).
* **`community_line != en`** — 1,187 rows (Sydney 667, Hoxton 276, Hila 194, Clover 50):
  spelling / auto-transcript variants, not mismaps.

## 5. Lines NOT checked, and why

1. **Rust `char_rust` — 1,090 id rows; Sydney `char_sydney` — 1,078 id rows (2,168 rows):
   the bank files are not in the archive.** `Soundbanks.7z.001` holds 143 `.bnk` files and
   contains **no `char_rust.bnk`** and **no `char_sydney.bnk`**; the copies in
   `references/sheets/` (`char_hila.bnk`, `char_rust.bnk`, `char_sydney.bnk`) are 48-byte
   `BKHD`-only header stubs. So no `Event → … → source id` graph exists to trace: Rust's
   844 BeardLib event pairs and Sydney's 1,078 claimed pairs are **untraceable**. For Rust
   and Sydney the intent check was done on text only (`event_ids` gloss vs
   `en`/`pack_line`/`clip_text`), which is how §3 was found, but it cannot prove an
   id→event link. In addition Rust's 257 `mapped, no take (vanilla audio)` ids and its 74
   `left vanilla (unwritten)` mission ids have no pack audio to compare at all.
   (The 1,090 `char_rust` id rows split into 833 `shipped (BeardLib)` and 257 `mapped, no
   take (vanilla audio)`. The separate 200 `char_rust` take rows — 142 `slot` + 58
   `callout` — also have no bank graph; they were checked textually in §3 and the review
   dump, not against a soundbank.)
2. **Audio was never auditioned — all rows.** Line identity was checked from the CSV cells
   (take name, `clip_text`, `whisper_transcript`, `source_file` slug rule, `community_line`)
   and from the bank graph; no clip in `references/voice/*` was listened to. Where
   `whisper_transcript` disagrees with `clip_text` (660 rows) the transcript is an
   unverified ASR draft (REFERENCE.md rule R5), so the heard wording stays unverified.
3. **Hila `regular_vox` id→line text.** 0 of the 887 Hila pack-bank ids appear in the
   community `regular_vox` export (finding F1: it is a different bank). The id→event link
   is graph-verified, but the exact vanilla wording of these ids rests on the table's own
   `en`/`clip_text` cells and Whisper drafts, not on an independent sheet.
4. **Clover (306 rows) and Sydney (1,310 rows)** are `reference bank (no pack)` — they carry
   no pack payload by design. Their rows were checked for internal consistency (slug rule,
   non-empty claims, sheet event existence), but there is no shipped file to compare them
   with and no `char_sydney.bnk` in the archive.
5. **Columns not treated as authoritative for a mapping verdict**: `community_line`
   (community-sourced, R4), `whisper_transcript` (ASR draft, R5), `avg_logprob` /
   `no_speech_prob` / `audio_duration_s` (numeric evidence, not a mapping), and
   `ref`/`t_start`/`t_end`/`source_file` beyond the slug-rule check.

## 6. Row accounting

| bucket | rows |
|---|---|
| confirmed mistaken mapping (graph contradicts table) | 1 (§1 `112561212`) |
| confirmed wrong `pack_line` text on a correct id/take | 1 (§2 `29320553`) |
| confirmed inverted group/intent mapping (Rust teammate-call ↔ follow-me) | 113 (§3: 106 + 7) |
| missing `event_ids` claim (graph has the event, cell blank) | 483 |
| phantom id not in any shipped bank (inert) | 428 |
| `community_line != en` (text variant, not a mismap) | 1,187 |
| unverifiable bank graph, Rust `char_rust` | 1,090 |
| unverifiable bank graph, Sydney `char_sydney` | 1,078 |
| **total data rows examined** | **6,762** |

The buckets are not mutually exclusive: the 113 §3 rows sit inside the 1,090 Rust `char_rust`
id rows that have no bank graph, and the 428 phantom ids, 483 missing-claim rows and 1,187
`community_line` variants are diagnostics, not mapping errors. Every one of the 6,762 rows
was run through the applicable checks: bank-graph trace (graph banks), slug rule, sheet
event existence / gloss, phantom-id lookup across all 143 banks, `pack_line` vs `clip_text`,
and the text-only intent pass.

The sweep's scratch output lived under the gitignored `build/audit/` tree and is not
committed; the checks below are the durable record.
`python3 tools/vo/trace_events.py --check` exits 0 ("OK the shipped banks confirm the pinned
pairs"); `python3 tools/vo/ledger.py --check`, `python3 tools/build_voices_db.py --check` and
`python3 tools/audit_intents.py --check` were run earlier in this session and pass
(`--disagreements` prints `regular_vox confirmed 2229 unconfirmed 0 id not in the bank 211`
and `robbers_mission_gen confirmed 894 unconfirmed 0 id not in the bank 45`).

## 7. Second pass (line-by-line recheck) — `pack_line` pool-part drift (3 findings, 133 rows)

The first pass's §2 claimed the only `pack_line != clip_text` row was Hila `29320553`.
That held only for own-take rows. Rust `id` rows carry a **pool-join** `pack_line` (the
pool's Russian take texts joined by ` | `), so `pack_line != clip_text` there is by
design — the contract for such a cell is that **every part must be a take the pool
actually ships** (and, when the cell is a join, the parts must be the pool's full take
set). Every id row of every heister was re-checked against its group's take inventory
(`clip_text` of all rows in the group), and every own-take row against its own clip.

Confirmed and fixed (counts are post-explosion rows; `apply_audit_fixes` applies them
pre-split, `§7: 94`):

| # | group | rows | wrong cell | source of truth | fix |
|---|---|---|---|---|---|
| 1 | `geralt_kill_dozer` | 26 (12 ids × `g30\|g30x_any` + 2 slot rows) | pack part «Изда жирному!» | the slot row `пизда-жирному.1.mp3` has `clip_text` = «Пизда жирному!» (slug rule); `homophones.py` registers «Изда» as Whisper's mishearing of «пизда» — evidence, never the pack's line | part → «Пизда жирному!» (in place, slot order preserved) |
| 2 | `geralt_cop_hands` | 17 id rows | pack join contains «Сдавайся, Пидор!» | that take ships only in `geralt_cop_kneel` (`сдавайся-пидор.1.mp3`, `l02x_sin`); cop_hands' inventory is the other four takes | part removed |
| 3 | `geralt_civ_down` | 90 id rows | join lists 4 of the pool's 6 take texts (missing «ЛЕЖАТЬ БЛЯТЬ», «На землю!») | the group's six shipped takes | completed to the full six, slot-file order |

Both text errors were already present in `build/ref/voices_before.csv`, i.e. they predate
the first audit; §2's "only row" claim missed them because it compared `pack_line` to
`clip_text` per row instead of to the pool's take inventory. The two
`tests/test_intent_vocabulary.py` pins that quoted «Изда жирному!» now quote the take's
real line.

Re-verified clean in the same pass (not mistakes):

* the 115 first-audit fixes (§1: 2 rows, §2: 1, §3A: 2,014, §3B: 9) are all still in
  place — `apply_audit_fixes`' want-dict is the oracle;
* take-naming slug rule: 0 violations across all 14,141 rows (13,908 after §7);
* shipped-bank trace: `regular_vox` 2,229/0 unconfirmed, mission 894/0 unconfirmed;
* own-take `pack_line` rows (Hila, Hoxton, Sydney, Clover, and the Rust single-value
  packs: `geralt_cop_kneel`, `geralt_callout_open_door`, `geralt_civ_dontmove`,
  `geralt_call_teammate_hey_you`) — every part equals the row's own `clip_text` or a
  take the pool ships;
* Hoxton `pack_line` parts all match the shipped hey-you take texts («Эй!» = the two
  Mira takes `arivus.1.mp3` / `white-boy.1.mp3`);
* Rust id rows whose `en` is a vanilla name line while the pack takes are follow lines
  (the §3A rows seen through `f21a_sin`'s gloss): `en` is the id's vanilla reading, not
  the pack's line — §0 rules that a paraphrase, and `char_rust` has no bank graph to
  contradict the take+group evidence the §3 fix rests on;
* every redirect `to` target in the three built mods resolves to a shipped sound,
  random or `geralt_silence`, and every claimed event exists in its bank's event sheet
  (`sheet_events()`, 229 events).

Listed, not fixed (no false claim is made):

* empty `pack_line` on 10 Rust groups' id rows (`geralt_kill_medic`, `geralt_move_hold`,
  `geralt_move_on_me`, `geralt_move_this_way`, `geralt_tech_fix`, `geralt_inspire_move`,
  `geralt_downed_need_help`, `geralt_drop_body`, `geralt_mark_medic`,
  `geralt_assault_ready`) — `line_of` falls back to the row's own `clip_text`;
* single-value own-take packs inside multi-take pools — true lines, just not full joins;
  the first audit's §4 treats unfilled cells the same way.

## 8. Third pass — claims adopted from the parallel audit branch (18 fixes, 13,908 rows)

Branch `arena/276b43d6-universal-modder` ran the same line-by-line audit from the same
base with a different sweep. Its findings were re-verified here against the shipped
banks before adoption; its schema (group_id retired) and its reads of §3/§3B (below)
were **not** adopted.

Adopted (`apply_audit_fixes` §8:18 pre-split; 14,160 → **13,908 rows**, Hoxton
6,275 → 6,023, 673 event pools):

| finding | rows | was → now | evidence |
|---|---|---|---|
| 7 Clover name-calls (`134804651`, `14333153`, `203141979`, `436663540`, `446036735`, `58172029`, `61754072`) | 161 | 23-event generic-attention blanket → `f13n_sin\|f21n_sin` | the ids are absent from every shipped bank's play graph; the 154/162 in-bank name-call ids all wire to their own `f13X\|f21X` pair and no bank wires any name-call to a mega |
| 5 Wick name-calls (`5412565`, `89007072`, `147570009`, `185650650`, `244955231`) | 115 | same blanket → `f13m_sin\|f21m_sin` | same convention (m = Wick) |
| 3 generic help lines (`34870438`, `52731947`, `75264500`, en "Hey I need help") | 0 | same blanket → the 23-event `f11*` help-up family | a character-neutral help line answers any help-up, not attention/follow moments |
| 2 char_rust Bonnie name-calls (`181521952`, `394493997`) | 0 | `f41_any\|whistling_attention` → `f13q_sin\|f21q_sin` | text convention (q = Bonnie); group `geralt_call_teammate_hey_you`, not the §3 follow group |
| id `51911402` en | 0 | "Bye bye, Wolf!" → "Bye bye, wall!" | community sheet reads "Byebye wall!", the cut is "Wall is breached." (`were-through-the-wall.1.mp3`, `v14`) |

Not adopted — the two branches disagree on the untraceable `char_rust` reads, and this
audit's evidence stands: **§3** (106 follow-group ids → the 19-event follow pool; the
other branch would put the name-call *text* ids on their `f13X|f21X` pairs, which routes
name-call moments to «Следуй за мной!» takes) and **§3B** (7 ids → `f21ab_sin`; the
other branch left the original 22-event follow mega). The other branch's remaining 41
blanket ids (en "Follow me"/"On me"/"Over here"/crude attention calls) were adjudicated
clean there and match this audit's read: the blanket is the correct claim for them.

Gate note: `trace_events.py --check` counts an id *confirmed* when **any** claimed event
matches the bank, and skips ids the bank does not reach at all — all 18 ids above are
bank-absent, which is why neither branch's `--check` flagged them. They were found by
text/tag sweeps; `--disagreements` cannot see this class.

Row accounting: §6's 6,762 input rows are unchanged; the output is now 13,908 rows
(14,160 before §8). The three VO packs and InGameFolder were rebuilt after the retarget
(Hoxton `f13n/f21n/f13m/f21m/f11*` and Rust `f13q/f21q` pools moved; manifest rows
followed: Arivus regular manifest 4,948 → 4,696 id×event rows).

## 9. Fourth pass — twin-rule fills for the empty claim cells (105 ids, 14,141 rows)

Adopted from the same parallel branch (its pass 3), re-verified cell by cell: every
filled id exists in this table exactly once with an **empty** `event_ids` cell, and
every fill is the claim shape its same-bank, same-heister, same-text twins agree on
(a single shape across all twins — twins that disagree were left alone). Applied as
`apply_audit_fixes` §9:105.

| class | ids | events filled | rows |
|---|---|---|---|
| Hila `regular_vox` help-up singles (`r02a_sin`) | 10 | 1 each | +0 |
| Hila multi-event (cuffs `f13*` mega, two `f21*` follow megas) | 3 | 21/22/22 | +62 |
| `robbers_mission_gen` callouts (`v01`–`v56` singles and the `v33` manager quads) | 80 | mostly 1 | +0 |
| char_rust multi-event (`f11*`/`f13*`/`f21*` megas, `dsp_radio` and `stay_put` trios) | 12 | 3/21/22 | +171 |
| **total** | **105** | 90 singles + 15 multi | **+233** |

* 14,141 rows total (13,908 after §8): Hila 2,145 → 2,207, Rust 4,124 → 4,295;
  Hoxton/Clover/Sydney row counts unchanged (their fills are single-event).
* **All 105 ids are absent from the shipped banks' play graphs** — the fills are
  documentation of intent (what the line should answer), not bank facts; nothing in
  the game contradicts or confirms them. States before the fill: 13
  `shipped (.stream)`, 45 `shipped (.stream, mission bank)`, 35
  `left vanilla (unwritten)`, 12 `mapped, no take (vanilla audio)`.
* `trace_events` baseline moved exactly as the fills predict: regular_vox absent
  211 → 224 (+13 Hila), mission absent 45 → 125 (+80), unshipped 1,075 → 1,087
  (+12 char_rust); confirmed pairs unchanged (2,229 / 894).
* §4's 483 empty-claim mission rows (Clover 259 + Sydney 224) are **untouched** —
  the fills found unambiguous twins among the Hoxton/Hila/Rust empties instead;
  1,643 empty-claim id rows remain in total.
* Packs rebuilt: Arivus `b60adf8dcb94` (mission manifest 737 → 817 id×event rows),
  Miranda `f9928af70175` (+62 `r02a`/mega manifest rows), Geralt unchanged at
  3,635,882 bytes (its 12 fills are `mapped, no take` — they ship nothing),
  InGameFolder `13d83c668533`.

## 10. Fifth pass — every remaining empty claim cell judged against all 143 banks (483 filled, 1,160 left)

After §9, 1,643 id rows still claimed no event. Each was looked up as a source id in
all 143 archived bank graphs and classified three ways:

* **483 filled — the row's own bank plays it.** All `robbers_mission_gen` empties
  (Clover 259 + Sydney 224, all `reference bank (no pack)`): the mission bank's own
  `Event → … → Sound → source id` graph reaches every one of these ids. Single-event
  each, across 77 distinct events — `v*` callouts (338 rows: `v01` 25, `v09` 24, …)
  and `p*` pools (145: `p24` 27, `p32` 20, `p31` 16, …). This closes §4's
  "missing claim" bucket with the §0 top source of truth, applied as
  `apply_audit_fixes` §10:483 (fill-if-empty). All fills are single-event, so the
  table stays at 14,141 rows; the rows are reference-only (no pack ships them), so
  pack bytes are unchanged.
* **1,039 left blank — cross-bank evidence, own bank unarchivable.** All but 39 of
  the `char_sydney`-column empties are played — by `regular_vox` (one also by the
  mission bank): same-numbered sounds in a *different* bank, with event glosses that
  match the row's text (e.g. `703263` "Watch out, Sniper!" → `f34x_any`;
  `1738518` "Give me some bloody bullets!" → `g81x_plu`; 24 ids sit in the
  21/22-event blankets), and their `ref` is `Sydney.7z`. `char_sydney.bnk` is not in
  the archive (§5), so such a claim could never pass `trace_events --check` — a
  template-inference claim, weaker than every fill adopted so far (§9's twins were
  same-bank). Left blank pending a decision — **the decision was to fill: see §11.**
* **121 confirmed blank — nothing plays them.** Unreachable in all 143 banks: 79
  mission rows (Clover 47, Hoxton 17, Sydney 8, Rust 7 — true phantoms, §4's
  unclaimed half) plus 3 `char_rust` and 39 `char_sydney` rows whose own banks are
  unarchived (inert by §5). Blank is correct for all 121.

Numbers after: empty-claim id rows 1,643 → **1,160**; `trace --check` baseline
`robbers_mission_gen` (894, 0, 125) → **(1,377, 0, 125)** — the 483 are all
confirmed pairs (`regular_vox` 2,229 / 0 / 224 unchanged; untraced pairs 1,087);
cited events 278 → 279 (`p04` newly cited); the `v33` intent group gains its three
filled ids (`55751618`, `18418199`, `100805500`). Packs rebuilt byte-identically to
§9: Arivus `b60adf8dcb94`, Miranda `f9928af70175`, Geralt `aa7a585984e36eae`,
InGameFolder `13d83c668533`.

## 11. Sixth pass — cross-bank fills for the `char_sydney` empties (1,039 ids, 14,957 rows)

Decision (user): **fill all 1,039** from the cross-bank graph rather than leave them
blank. Each id is played by the archived `regular_vox` bank (one also by the mission
bank) with an event set whose gloss matches the row's text (`703263` "Watch out,
Sniper!" → `f34x_any`, `1738518` "Give me some bloody bullets!" → `g81x_plu`,
`386800` "Follow me." → the 21/22-event `f21*` blankets), and `ref` is `Sydney.7z`.
The own bank (`char_sydney.bnk`) is not in the archive, so `trace_events --check`
can never confirm these claims — the same untraced class as `char_rust`'s 1,087
pairs, with stronger evidence than those had (a bank graph plus gloss, not text
alone). Applied as `apply_audit_fixes` §11:1,039 (fill-if-empty).

Shape: 754 single-event, 198 ×2, 63 ×3, 12 ×21, 12 ×22 — **+816 rows** (the
multi-event fills split) → **14,957 rows**; +1,855 claimed pairs, all on reference
rows, so **pack bytes are unchanged** (the take-pool census stays 673 pools / 26
rewritten indices; oracles: Arivus `b60adf8dcb94`, Miranda `f9928af70175`,
Geralt `aa7a585984e36eae`, InGameFolder `13d83c668533`).

Numbers after: empty-claim id rows 1,160 → **121** (all confirmed blank — nothing
plays them); Sydney 1,310 → 2,126 rows; `reference bank (no pack)` state 1,616 →
2,432; `Sydney.7z` provenance 1,310 → 2,126 (pcm total 8,249 → 9,065); untraced
claimed pairs 1,087 → 2,126; `regular_vox` 2,229 / 0 / 224 and `robbers_mission_gen`
1,377 / 0 / 125 unchanged; cited events stay 279 (every filled event was already
cited); the `v33` group unchanged. README/REFERENCE totals repinned to 14,957.
