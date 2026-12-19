# pd2-las — decisions, and why

What was decided about the Source-model → LAS pipeline (`tools/pd2-las/`), and later about the
voice-line packs (`tools/*stream*.py`), when, and for what reason, so that nobody undoes a
decision by accident or argues one out again from scratch. For how to build, start at
[`README.md`](../../README.md); for the dated state of the packs,
[`HANDOFF.md`](HANDOFF.md).

**How to read it.** One entry per decision, under the section it belongs to. *Why* is what the
record says, not what seems plausible: where the repository never wrote the reason down, the
entry says "not recorded". *Source* names the commit or document the entry rests on, *Status*
says whether it still holds or what replaced it.

**How the sections work.** The five sections are the subject, not the date: an entry is filed by
what it decides, so the numbers jump between sections (D53 is in the packs, D61 in voice). Inside
a section they only ever go up, because that is the order they were appended in. Numbers are
cited from documents, tests and tools — `grep -rn "D61" .` finds every place — so **a number is
its identity: never reuse one, never renumber an entry that has been cited.** A new decision takes
the next free number, wherever it is filed. `python tools/check_decisions_index.py` checks all of
this, and `tests/test_decisions_index.py` runs it.

**One number, one entry.** D74 was used twice for a day — once for game-derived exports, once for
the Geralt re-key — which made every citation of it ambiguous. The re-key is now D76: the wrist fix
merged on `main` took D75 first, so when the branch merged, the re-key and the two voice-sheet
decisions after it moved up one (D76, D77, D78). Those are the only edits this record has made to a
number, both in the same week, and both before the moved entries were cited from outside the file.

**Where it comes from.** Reconstructed on 2026-11-11 from the commit messages
on `main`, the audits in `docs/audits/`, `HANDOFF.md` and
`tools/pd2-las/MODLOG.md`. Three reasons that the record lacked were asked of
the user that day; they are marked "the user, asked on 2026-11-11". A checkout
made by the sandbox is shallow, so read a cited commit with `gh api
repos/Man1nWhite/universal-modder/commits/<sha> --jq .commit.message`, or run
`git fetch --unshallow` first.

**How to add to it.** Append an entry with its date. When a decision is
replaced, mark the old entry "superseded by D<n>" and leave its text alone.

**Index.** Every entry, by number, with the section that holds it. The numbers are cited
from documents, tests and tools, so they never change; the headings are appendix-ordered.

*Product and routes* — [D1](#d1--ship-an-additive-las-outfit-do-not-replace-whole-heister-models), [D2](#d2--the-2b-pack-is-the-contract-and-the-skeleton-donor-not-an-oracle), [D3](#d3--the-two-las-pipelines-stay-separate-trees), [D4](#d4--no-public-release)

*Building and the build environment* — [D5](#d5--our-own-model-codec-byte-exact-no-blender-or-external-tool-in-the-build), [D6](#d6--retarget-by-anatomical-partition-not-per-bone-and-not-by-frame-deltas), [D7](#d7--geometry-conventions-are-the-2b-models), [D8](#d8--install-under-assetsmod_overrides), [D80](#d80--the-over-joy-zips-are-gone-the-assembly-that-wrote-them-is-the-over-hila-builder)

*Packs and characters* — [D9](#d9--built-packs-are-tracked-in-git-and-must-rebuild-byte-for-byte), [D10](#d10--a-variant-is-its-own-pack-with-its-own-las-id), [D13](#d13--the-skyrim-outfit-route-is-cancelled), [D36](#d36--the-honoka-pack-is-committed-to-dist-tracked-but-not-fresh-verified), [D37](#d37--the-tracked-honoka-pack-was-rebuilt-with-the-source-connector-filter), [D38](#d38--in-game-menu-captures-were-supplied-for-honoka-and-both-christie-packs-the-handoff-table-is-the-truth-for-what-was-in-game), [D40](#d40--the-tmc-only-honoka-pack-is-deleted-the-dae-build-honoko2-is-the-one-that-stays), [D41](#d41--hilas-head-packs-are-built-from-her-own-unit-and-only-they-wear-the-supplied-eye), [D42](#d42--honoko3-is-honoko2s-mesh-scaled-5-about-the-rigs-bones-both-packs-ship), [D43](#d43--the-supplied-eye-is-repainted-the-two-hila-packs-rebuild-at-a-re-measured-zoom), [D44](#d44--honoko4-is-honoko3-in-the-users-alternate-suit-honoko34-open-the-layer-gaps-the), [D45](#d45--honoko5-the-third-colourway-of-the-same-slim-build), [D46](#d46--revised-honoko5-colourway-and-miranda-nostril-normals), [D47](#d47--group-shipped-packs-and-consolidate-source-archives), [D48](#d48--match-romance-over-hila-head-skin-closer-to-the-honoko-body), [D49](#d49--christie-is-rebuilt-from-source-without-head-or-hands-christie_las_slim-is-removed), [D50](#d50--honoko5-fitjewelry-updates-christie_clover_las-glb-outfit-and-archived-menu-captures), [D51](#d51--dist-is-the-sole-tracked-home-for-built-zips-duplicate-buildpd2-laszip-copies-removed), [D52](#d52--honoko5-and-miranda-romance-directly-replace-hila), [D53](#d53--officesuite-ships-a-first-person-arms-unit), [D54](#d54--honoko5-is-renamed-to-officesuite), [D55](#d55--officesuite-ships-the-outfits-own-hands-the-hila-override-drops-the-stock-gloves), [D56](#d56--officesuite_head-is-a-separate-whole-character-pack-not-a-change-to-officesuite), [D57](#d57--honoko2-honoko3-and-honoko4-are-removed-officesuite-is-the-working-pack), [D58](#d58--an-outfit-with-its-own-modelled-hands-never-draws-a-default-glove), [D59](#d59--the-officesuite-packs-cut-the-hands-where-the-palm-begins-not-at-the-wrist), [D60](#d60--the-palm-cut-is-made-on-the-plane-and-a-handless-outfit-spawns-no-glove-and-no-forearm), [D62](#d62--the-palms-are-cut-4-cm-past-the-palm-line-so-the-arm-ends-inside-the-glove), [D63](#d63--the-extension-is-15-cm-as-far-into-the-glove-as-its-own-geometry-allows), [D64](#d64--the-arivus-shave-fills-from-grown-beard-matched-skin-and-real-structure--no-ring-no-seam-no-flat-panel), [D65](#d65--the-palm-cut-goes-back-to-125-cm-the-arms-fattest-half-centimetre-was-still-in-the-gloves-cuff), [D66](#d66--the-shave-fills-the-beard-not-the-face), [D69](#d69--arivus-the-shaved-area-takes-the-skins-chroma-not-a-new-one), [D70](#d70--the-palm-extensions-are-reverted-the-cut-is-on-the-crease-again), [D72](#d72--arivus-the-beard-is-found-the-rectangle-and-the-collar-gap-are-gone), [D79](#d79--arivus-the-neck-is-a-neck-again-and-the-head-is-skinned-to-its-own-palette), [D82](#d82--the-native-hila-override-is-retired-officesuite_head-carries-the-same-body-and-head), [D83](#d83--the-romance-line-is-retired-and-the-tracker-chain-that-only-it-used), [D84](#d84--the-supplied-eye-reaches-the-outfit-pack-too-and-the-head-pack-is-rebuilt-from-the-picture-it-names), [D85](#d85--officesuite_over_bunny-ships-officesuite-as-a-native-mod_overrides-replacement-of-hop-to-it-bunny), [D86](#d86--miranda_l4d2_over_hila-leans-forward-onto-the-female-heister-neck-and-eyewear-posture),  [D90](#d90--geralts-beard-is-a-tracked-pair-of-textures-and-both-the-pack-and-the-hand-out-read-it), [D91](#d91--the-ada-reference-archive-leaves-the-tree-128-bytes-of-its-icon-header-stay), [D92](#d92--the-two-2b-template-models-are-tracked-the-rar-is-provenance-not-a-build-step), [D96](#d96--geralt_over_rust-reads-the-supplied-1024x1024-face-dds-pair-as-build-inputs), [D97](#d97--arivus-v2-ships-the-owners-blender-scene-as-a-second-head-pack), [D98](#d98--the-arivus-atlas-is-the-file-not-the-name-and-both-packs-rebuild-from-one-diffuse), [D101](#d101--retire-arivus-v1--glb-packs-fix-three-diesel-model-defects-in-arivus_over_hoxton_v2), [D102](#d102--rescale-arivus_over_hoxton_v2-onto-vanilla-old-hoxtons-head-and-accessory-envelope), [D104](#d104--the-l4d2-las-pack-is-retired-its-outfit-is-a-build-intermediate-of-the-over-hila-head-pack), [D103](#d103--the-officesuite-las-pack-is-retired-its-body-is-a-build-intermediate-of-the-bunny-pack), [D105](#d105--the-over-hila-head-rises-125-cm-on-the-neck-and-is-squeezed-into-hilas-own-silhouette), [D106](#d106--the-hair-keeps-its-squeezed-silhouette-but-the-squeeze-is-relaxed-before-it-ships), [D107](#d107--a-contour-on-the-masked-geralt-head-renders-the-head-black-the-build-is-reverted), [D108](#d108--geralts-head-ships-as-vanillas-two-atom-head-pair-contoured-shell-plus-masked-cards), [D109](#d109--geralts-beard-ships-darker-than-the-supplied-art-because-it-read-as-frost-in-game), [D110](#d110--every-render-is-written-into-docsrenders-build-is-not-a-render-destination), [D111](#d111--the-strand-art-carries-the-separation-now-a-levels-remap-on-rusts-hair-an-orthonormal-tangent-frame-on-his-cards-a-gated-lift-on-hilas), [D112](#d112--d111-darkened-too-timidly-and-lifted-too-flatly-rusts-hair-drops-another-35--the-beard-drops-to-045-hilas-lift-becomes-a-linear-floor), [D113](#d113--the-two-xps-heads-are-one-reader-one-mapper-and-two-packs-that-differ-only-in-their-plans), [D114](#d114--mirandas-card-art-is-lifted-out-of-the-crush-and-her-lash-fan-is-cut-at-vanillas-own-coverage), [D115](#d115--the-las-line-is-retired-four-packs-the-2b-reference-and-every-input-that-existed-only-for-them-are-deleted)
, [D116](#d116--the-retired-las-chain-leaves-the-coverage-denominator-the-61-floor-stays)
, [D117](#d117--the-bunny-chains-build-inputs-are-tracked-again-2brar-stays-deleted)
, [D118](#d118--mirandas-xps-head-wears-miranda_eyes_diffzip-and-matte-raven-black-spec-infused-hair)
, [D119](#d119--mirandas-xps-head-is-accepted-in-game-and-ships-as-a-glb-interchange-pack)
, [D124](#d124--miranda_over_hila_v2-ships-the-owners-blender-hair-sculpt-over-hila-keeping-d118-atlases)
, [D125](#d125--miranda_over_hila_v2-matches-officesuite_over_bunny-skin-and-clears-neckcollar-clipping)
, [D126](#d126--mark-miranda_over_hila_v2-done-and-retire-miranda_custom_over_hila-preserving-its-glb-interchange)
, [D127](#d127--retire-and-delete-miranda_custom_over_hila_glb)
, [D128](#d128--arivus-uses-the-geralt-two-material-split-so-his-head-participates-in-wall-contours)
, [D134](#d134--officesuite_over_bunnys-first-person-arms-start-at-the-arm-joints-and-are-bound-to-the-arm-chains-alone), [D136](#d136--officesuite_over_bunnys-body-skin-is-stitched-shut-on-the-centre-plane), [D137](#d137--miranda_over_hila_v2s-neck-meets-the-body-without-a-tone-or-shading-step), [D140](#d140--head_menu_icons-ships-the-three-head-packs-menu-icons-as-one-dds-bundle), [D141](#d141--the-three-edited-head-packs-install-the-owners-edited-menu-icons)

*Voice lines and the stream packs* — [D61](#d61--only-the-id-keyed-stream-pack-ships-the-beardlib-voice-pack-is-dropped), [D67](#d67--call_teammatehey_you-is-one-shouted-word-not-a-phrase), [D68](#d68--the-hila-stream-pack-ships-61-slots-lawson-voice-takes-in-sub-8-slots-out), [D71](#d71--the-character-packs-write-the-shared-bank-and-only-one-pack-ships-at-a-time), [D73](#d73--the-stream-tables-are-tracked-and-the-rust-bank-question-stays-open), [D75](#d75--the-wrist-twists-on-forearmroll-and-its-ring-is-centred-on-the-glove-officesuites-cuff-fix), [D76](#d76--geralts-takes-are-re-keyed-to-char_rust-the-map-that-names-the-ids-is-the-one-open-input), [D77](#d77--the-community-voice-line-sheet-is-a-shared-bank-source-imported-not-trusted), [D78](#d78--tab-inventory-which-bank-each-community-sheet-actually-covers), [D81](#d81--the-three-sheet-tabs-are-imported-in-full-from-exports-that-were-already-in-the-tree), [D87](#d87--the-three-vo-guides-are-replaced-by-the-vo-workbook), [D88](#d88--the-sydney-docx-has-two-tables-the-second-one-is-her-robbers_mission_gen-lines), [D89](#d89--the-geralt-and-arivus-vo-stream-packs-are-retired-and-deleted), [D99](#d99--geralt_vo_over_rust-ships-via-beardlib-sounds-prefixrb16-plus-a-lua-soundmanager-lifecycle-fix), [D129](#d129--whisper-clip-check-transcribe-the-shipped-hila-clips-record-the-verdicts-recommend-re-cuts), [D130](#d130--apply-the-d129-re-cuts-swap-techfix-add-6-take-pools-generalize-the-whisper-checker), [D131](#d131--one-config-driven-vo-builder-and-a-parametrized-takes-suite-replace-the-per-voice-tools), [D132](#d132--correct-the-hila-slot-routing-re-key-the-sheets-two-mistyped-ids-and-leave-the-colliding-ids-vanilla), [D133](#d133--take-variety-six-more-hila-slots-get-verified-multi-take-pools), [D135](#d135--mira-202612057z001-restores-all-18-removed-hila-slots-and-upgrades-9-me2-slots-8080-slots-846-streams), [D138](#d138--wire-mira-20261205-27z-112112-takes-pure-mira-regular_vox--robbers_mission_gen-expansion), [D139](#d139--wire-mira-20261205-37z-31-files-30-take-rows-robbers_mission_gen-202202-and-the-call_teammateclover-lira-pool)
, [D142](#d142--the-clover-callout-is-the-generic-hey-you-again-the-lira-takes-do-not-ship),
  [D143](#d143--the-mission-bank-is-a-second-sheet-keyed-by-id-not-a-gap-in-the-bark-sheet) — **D73, D76, D77, D78 amended 2026-12-09:** the `char_rust`
  map is filled (1,085 rows), the `voice_lines_vox/targets/` path never existed, and the
  re-key's remaining blocker is a builder pruned in D120
, [D144](#d144--the-ledgers-say-what-the-pack-does-rust-state-and-pack_line-are-audited-and-corrected) — the ledgers' Rust `state` and `pack_line` now report what the pack ships
, [D145](#d145--the-ledgers-are-the-build-input-one-file-per-heister-states-every-ids-take-and-route) — every bank in one ledger, the per-id take is exact, and both packs build from it byte for byte
, [D146](#d146--intent-is-one-closed-vocabulary-every-heister-speaks-and-both-packs-follow-it) — 62 tokens declared once, filled for Hila/Rust/Sydney, and Miranda and Geralt follow the slot they voice
, [D147](#d147--intent-is-the-events-meaning-not-the-slots-name-every-take-is-read-against-the-sheet) — 86 tokens, one per event; the vents/van/wave split; every take read against the reference sheet
, [D148](#d148--a-mishearing-is-not-a-bad-take-and-no-recovery-path-throws-work-away) — HOMOPHONE verdicts (щиту/пизда/SWAT), unit naming measured per take, and no `reset --hard` recovery
, [D149](#d149--a-take-that-answers-another-event-moves-and-a-duplicate-does-not) — three «Хватай это…» orders leave `loot.secured` for `callout.loot_move`, and the duplicate takes that must stay
, [D150](#d150--when-the-slot-name-is-the-error-you-rename-the-slot-not-the-takes) — g27 becomes `civ.watch`, g41x becomes `nade.flash`, and the second reading pass over both packs
, [D151](#d151--the-ledger-carries-the-takes-so-packs-is-retired) — `packs/` deleted; the big tables carry every take, uniformly
, [D152](#d152--the-shared-voice-tables-are-deleted-the-ledgers-are-the-only-input) — `shared/` deleted; the ledgers are the only take input
, [D153](#d153--the-fold-rows-are-kindsheet-rows-the-loss-is-recorded-not-hidden) — fold rows are `kind=sheet`; the accepted loss is recorded in the record, not hidden
, [D154](#d154--arivus-moves-to-the-id-keyed-stream-route-exactly-as-mirandas-pack-builds) — Arivus over Old Hoxton builds as an id-keyed `.stream` pack, exactly as Miranda's does
, [D155](#d155--every-tracked-pack-is-a-deterministic-7z-and-ingamefolder-is-one-archive) — every `dist/` pack is a deterministic LZMA2 `.7z`, and `InGameFolder` is one archive
, [D156](#d156--the-retired-v2-miranda-head-the-icon-bundle-and-the-five-reference-voice-archives-are-deleted) — the v2 Miranda pack, the icon bundle and the five reference voice archives are deleted
, [D157](#d157--hoxtons-bank-walk-reclassifies-the-arivus-stream-ids) — the bank-event walk reclassifies Hoxton's Arivus stream IDs and re-deals takes against the selected pools
, [D158](#d158--one-readable-voice-database-over-the-five-ledgers) — the five ledgers get one generated, checked, readable view (`voice_lines_vox/voices.csv`)
, [D159](#d159--the-intent-audit-reads-every-bank-that-voices-a-position) — every bank's lines reach the intent audit, the mission positions first
, [D160](#d160--a-mission-position-names-the-event-it-stands-in-for) — a mission position states the vanilla event it stands in for, so the event column stops reading blank
, [D161](#d161--a-row-with-no-upstream-category-says-unclassified) — `intent` is a total column: no category upstream is `unclassified`, never an empty cell
, [D162](#d162--the-mission-banks-lines-name-the-position-they-answer) — 555 of the mission bank's 655 vanilla lines are read into the position they answer
, [D163](#d163--every-declared-intent-has-a-position) — the audit gains a row for each token no slot carries, so the vocabulary is covered both ways
, [D164](#d164--one-voice-table-the-five-ledgers-are-deleted) — the five `big_table_*.csv` files are deleted; `voices.csv` carries their 49 columns and derives the readable six
, [D165](#d165--the-lines-with-no-category-are-read-and-a-reading-is-not-a-slot) — the 207 `unclassified` rows are read off their own English lines into 23 tokens (three of them new); 13 leftovers say why
, [D166](#d166--retire-found_item-tighten-three-line-readings-and-add-four-event-stand-ins) — `found_item` retired (89 → 88 tokens), three line readings updated (195 read / 12 leftovers), and four event stand-ins added
, [D167](#d167--full-vo-audit-cleanup-across-arivus-geralt-miranda-and-sydney) — full 12-pass VO audit applied across Arivus, Geralt, Miranda, and Sydney (6,494 → 6,493 rows, `mission_question` retired 88 → 87, four packs rebuilt)
, [D168](#d168--round-2-vo-fixes-arivus-unmapped-wiring-and-silent-stubs-for-unvoiced-lines) — Round-2 mapping fixes, 29 promoted Arivus takes + 209 newly wired IDs, and deterministic silent stubs for unvoiced Arivus IDs (501 `.stream`s) and safe Geralt `rb16` events (123 redirects → `silence.ogg`)
, [D169](#d169--hirc-sequence-deduplication-f11-wiring-and-geralt-redirect-cleanup) — v145 HIRC 2-part sequence deduplication and follow/name-call reassignments on Arivus (549 `.stream` stubs), `f11*` slot-1/Rust wiring (+8 IDs), `v22` silence, Geralt 8 events promoted from `SILENCE_EVENTS` (`123 → 115`), and `move.go.1.Прочь!.mp3` archived as `unmapped.*`
, [D170](#d170--separate-canonical-intent-routes-from-numeric-id-provenance) — canonical slot/take routes are separated from numeric-ID provenance; direct callouts survive blank maps, token-only reference lines are not pack takes, and five computer-done IDs retain their evidence and review state
, [D172](#d172--trace-shared-vo-routes-without-retagging-their-neighbors) — exact switch-aware traces add eight Arivus IDs and scope Hila's shared assault exception without duplicate canonical ownership or blanket retagging
, [D173](#d173--every-arivus-clip-answers-the-event-it-names-and-the-blinded-slot-is-nadegeneral) — all 78 remaining Arivus clips placed by the event they name, `nade.flash` → `nade.general` with the 34th token `blinded`, the revive split, and three shouted stealth clips deleted
, [D174](#d174--the-bank-hash-is-fnv-1-five-invented-event-names-retire-and-markcaptain-has-no-event) — the HIRC hash is FNV-1, five cited event names (`l01x/l02x/l03x_plu`, `f41_sin`, `f41_plu`) exist in no shipped bank and retire, `mark.captain`'s `bri_*` names are a mis-transcribed `Play_loc_brb_*`, and a bank-coverage test pins the two remaining gaps
, [D175](#d175--intent_auditcsv-says-only-what-the-sheet-says) — `intent_audit.csv` loses the eleven invented columns and becomes one row per (slot, sheet event) with the sheet's own words as the gloss; slots the sheet does not name are listed as coverage holes instead of filled, [D176](#d176--voicescsv-keeps-the-audio-not-our-reading-of-it) — `voices.csv` drops the fifteen columns that were our own prose, verdicts, flags and counters (55 → 40) and keeps the audio, the ids, the routes and the edited ASR draft; the two tools that only wrote those cells retire, [D177](#d177--the-stream-id-event-pair-is-walked-out-of-the-bank-not-asserted) — `tools/vo/trace_events.py` walks `Event → action → container → Sound → source id` through `DirectParentID`, so the `(stream id, event)` pair is measured against the banks (781/586/211 and 102/35/45 confirmed/unconfirmed/absent, 844 untraceable in `char_rust`), [D178](#d178--full-wwise-bank-codec--event-id-audit-across-all-three-vo-packs) — HIRC codec and switch-gated event sync across Hila, Hoxton, and Rust (76 Vorbis hybrid IDs on Hila, 132 mission + 8 regular IDs on Hoxton, Geralt unmapped/l01x_sin/s13 wiring on Rust, 0 unconfirmed traced events), [D179](#d179--vo-routing-moves-off-the-removed-slot-mapping-onto-trusted-event-ids-and-cut-line-pools) — VO routing rebuilds on the trusted `event_ids` / `intent_gloss`: take pools keyed `group_id | cut_line | event_ids`, 169 relabelled take cells + 45 re-dealt ids, the scoped `f48x_any` redirect retargeted to `Hang tight.`, and the VO build gate removed, [D180](#d180--voicescsv-stores-only-what-cannot-be-computed-31-columns-become-23) — `voices.csv` stores only what cannot be computed (31 → 23 columns): `whisper_line` merges into `en`, `line`/`vorbis`/`sound_id`/`ogg_name`/`duration_s`/`fmt`/`source` become `vo.ledger` read-time helpers with the BeardLib names derived from `group_id` + `take_index`, `intent_gloss` stays derived-but-stored, and all 8 tracked archives rebuild byte-identically, [D181](#d181--take-files-are-named-slugtakeext-derived-from-the-line) — take files become `<slug>.<take>.<ext>` derived from `clip_text` (740 renamed; the fake slot labels and filename take numbers retire), D179's mission-batch rule moves off `mission.*` name parsing into `pack_slots.MISSION_POOLS`, and the four name-manifesting archives rebuild

*Environment, tests and documents* — [D14](#d14--inputs-live-in-models-and-references), [D15](#d15--the-2b-templates-are-unpacked-into-buildpd2-las2b-never-committed-unpacked), [D16](#d16--skips-have-a-budget), [D17](#d17--the-readme-is-the-entry-point-and-carries-no-dates), [D19](#d19--scratch-and-caches-live-under-build-nothing-names-a-fixed-temp-path), [D20](#d20--the-source-inventory-is-tracked-and-says-only-what-the-source-contains), [D21](#d21--each-invariant-has-one-test-named-after-it-that-reads-the-tracked-packs), [D22](#d22--one-entry-point-the-readme-agentsmd-routes-to-it-handoffmd-is-the-dated-record), [D23](#d23--a-units-object-is-written-from-the-model-beside-it), [D24](#d24--the-build-encodes-only-what-it-changed-and-its-mip-levels-are-judged-as-pictures), [D25](#d25--a-pack-built-from-another-pack-is-rebuilt-with-it), [D26](#d26--the-tracked-bytes-do-not-depend-on-the-cpu-that-builds-them), [D27](#d27--one-writer-for-the-files-that-register-a-pack), [D28](#d28--one-environment-script-and-the-pins-are-written-once), [D29](#d29--the-idstring-hash-is-written-once-the-two-model-readers-stay-two), [D30](#d30--one-command-per-question-one-instruction-file-and-no-figure-in-a-document-that-a-command-prints), [D31](#d31--runtime_verified-is-false-in-every-pack), [D32](#d32--no-pack-carries-a-redistribution-restriction), [D33](#d33--what-is-stale-is-deleted-not-kept-for-later), [D34](#d34--lawson_las-ships-no-creditstxt), [D35](#d35--the-projects-self-description-starts-from-the-present), [D39](#d39--unified-rules-for-renders-docsrendersprojectext-old-tracked-renders-deleted), [D74](#d74--game-derived-exports-may-be-committed), [D93](#d93--a-change-too-small-for-a-sheet-gets-its-own-close-up-render-and-the-beard-gets-one), [D94](#d94--geralts-face-maps-are-tracked-beside-the-beard-at-the-vtfs-own-size), [D95](#d95--the-drm-and-in-game-asset-restrictions-are-removed-anti-cheat-for-online-play-stays), [D100](#d100--the-over-hila-accessory-fit-is-measured-against-vanilla-hilas-own-head-envelope), [D120](#d120--full-prune-of-retired-builders-diagnostics-tests-and-stale-documentation), [D121](#d121--the-glb-export-conjugates-its-bone-matrices-and-the-beardlib-sound-fix-hooks-open-once), [D122](#d122--the-glb-skins-joints-hang-from-one-identity-root-because-gltf-requires-it), [D123](#d123--the-vtf-fixture-was-the-defect-and-the-readers-get-the-bounds-checks-they-lacked)
, [D171](#d171--type-the-validated-render-frame-calculation) — the validated render animation/headings values are cast for Mypy without changing runtime frame counts


## Product and routes

### D1 — Ship an additive LAS outfit; do not replace whole heister models

- **Decided:** 2026-10-18, by the user · `abd7219`, `62cdb5d`
- **Decision:** the product is a Legendary Armour Skins outfit that installs
  beside the game's content. The pipeline that edited shipped heister models
  in place was deleted.
- **Why:** in game, the replaced Clover model was visibly broken and the
  outfit packs crashed at menu spawn; the root cause was an unrigged source
  force-fitted to a heister skeleton, which later registration repairs could
  not fix. The old pipeline also needed a workspace outside the repository and
  did not reproduce from a clean checkout.
- **Not this:** the head-replacement packs of `tools/build_joy_head_mods.py`
  (from 2026-10-20) replace head units only, on the pattern of the reference
  Ada Wong over Joy package. They are a separate product, not a return
  to this route. (That package left the tree on 2026-11-27; what the head packs
  still take from it is the icon header, D86.)
- **Source:** `docs/audits/2026-10-18-route-change-audit.md`,
  `docs/audits/2026-10-18-old-model-retired-las-restart.md`
- **Status:** holds.

### D2 — The 2B pack is the contract and the skeleton donor, not an oracle

- **Decided:** 2026-10-18 · `abd7219`
- **Decision:** `references/2b.rar`, a working LAS outfit supplied by the
  user, defines the pack shape (a hook that creates `LegendaryArmours.<id>`,
  a third-person and a first-person unit, the hide/replace flags, BeardLib
  `main.xml`), and its two `.model` files are the templates every builder
  skins onto.
- **Why:** it is the one known-good example of the product. It was studied as
  a specification and never installed here.
- **Limit:** it has defects of its own that must not be copied: `ss.model` is
  shipped but registered nowhere, both `cooked_physics` files are empty, and
  `main.xml` says `<Hooks directory="Hooks">` where the folder is `hooks/`.
  Re-checked against the unpacked archive on 2026-11-11.
- **Source:** the two audits under D1;
  `knowledge/games/payday-2/las-armor-skin-outfit.md`
- **Status:** holds.

### D3 — The two LAS pipelines stay separate trees

- **Decided:** 2026-10-19 · `c5e5f14` (merge), `08648db`
- **Decision:** `tools/pd2-port/` (rigged COLLADA → LAS) and `tools/pd2-las/`
  (compiled Source model → LAS) are not merged. Methods may be ported from one
  to the other; files are not moved or unified.
- **Why:** the two were started in parallel sessions on 2026-10-18 from
  different sources and merged the next day. Same-job modules shared 2–5% of
  their lines; each codec encodes a different verified `.model` dialect, so a
  merged codec would put both byte-exact contracts behind one bug; and the
  release workflow of `tools/pd2-port/` is built on its paths.
- **Source:** `README.md`, "Why they are not merged"
- **Status:** holds. One small exception since 2026-11-11:
  `tools/pd2-port/preview_check.py` imports `extract_2b` from this tree to
  find the 2B model (D15), rather than spell its path a second time.

### D4 — No public release

- **Decided:** 2026-10-18
- **Decision:** the packs and their sources are for private use; nothing is
  published or redistributed.
- **Why:** the sources are fan rips (Mass Effect 2 by way of an L4D2 addon;
  Dead or Alive 5) whose redistribution rights are unresolved.
- **Source:** the route-change audit; `README.md`, "Status"
- **Status:** superseded by D32 (2026-11-13).

## Building and the build environment

### D5 — Our own `.model` codec, byte-exact; no Blender or external tool in the build

- **Decided:** 2026-10-18 · `51bc8d9`
- **Decision:** `diesel_model.py` reads and writes Diesel `.model` files in
  pure Python, and a build needs nothing but the venv.
- **Why:** the retired pipeline depended on Blender stubs and an external
  workspace, which is what made it unreproducible (D1). The codec was
  validated byte for byte against round trips of payday2-model-tool, and
  `ModelFile.read → write` is byte-exact on both 2B templates.
- **Source:** `51bc8d9`; `tests/test_diesel_model.py`
- **Status:** holds.

### D6 — Retarget by anatomical partition, not per bone and not by frame deltas

- **Decided:** in steps, 2026-10-18 to 2026-11-02 · `51bc8d9`, `6196b2b`,
  `2e73ef4`, `34eedeb`, `219a8a4`, `115b4c4`, `f0a5129`
- **Decision:** `retarget_maps` fits the torso, neck and head as one upright
  frame, each leg as one four-joint fit, and each arm as a chain of
  shortest-arc segment alignments whose fingers share the hand's transform.
- **Why:** its docstring names the three failures of unconstrained
  per-subtree fits that the partition avoids: bent forearms and thirty finger
  bones pitching the spine backward, a two-point fit rolling the foot, and
  twist along the arm.
- **Superseded on the way:**
  - 2026-10-18 (`51bc8d9`): one similarity fit per target bone over its
    subtree. It tore at the fingers (up to 40°) and gave the neck a 58° rogue
    frame.
  - 2026-10-19 (`6196b2b`): the same, plus three coherence rules — everything
    under a hand shares the hand's fit, a fit more than 30° off the global
    registration inherits its ancestor's, single-pair targets keep exact
    joint placement. **This is the design the README still described until
    2026-11-11.** The description was dropped from the README then, not moved,
    because the code no longer works that way; its text is in the message of
    `6196b2b`. The constant `FIT_MAX_DIVERGENCE_DEG` was left over from it in
    `build_models.py` until 2026-11-13; nothing read it, and it went with D33.
- **Dead ends, do not retry:** raw frame-delta transfer in any form shears
  the mesh into ribbons; one shared fit across both legs collapses the thighs
  onto one point.
- **Source:** the `retarget_maps` docstring; `HANDOFF.md`, "Dead ends"; the
  message of `6196b2b`. The commits from `2e73ef4` to `115b4c4` carry a
  subject line only, so the reason for each intermediate step is not recorded.
- **Status:** holds.

### D7 — Geometry conventions are the 2B model's

- **Decided:** 2026-10-18 and 2026-10-19 · `51bc8d9`, `401195b`
- **Decision:** UVs are stored as `(u, 1 − v)`; triangle winding is reversed
  from Source; positions are world-at-bind centimetres with the feet at
  `z = 0`; every vertex has three weights. No step multiplies by 2.54: the
  retarget fits carry the inch-to-centimetre scale.
- **Why:** each convention is copied from `2b.model`, which is known to work
  in game, and matches the GLTF import of payday2-model-tool. The UV
  convention was then proved offline by rendering our UVs and 2B's through
  the same sampler (`uv_check.py`).
- **Source:** the `build_models.py` module docstring; `401195b`
- **Status:** holds. Each convention has a test of its own on the tracked
  packs (D21).

### D8 — Install under `assets/mod_overrides/`

- **Decided:** 2026-10-19 · `f2d1dfd`
- **Decision:** the packs go into `PAYDAY 2/assets/mod_overrides/`, not
  `mods/`.
- **Why:** the 2B pack, the MOOG template, the ModWorkshop guide and the
  other pipeline all use it, and BeardLib loads complete `main.xml` mods from
  there. `mods/` would probably work as well; this is the documented
  convention.
- **Source:** `f2d1dfd`
- **Status:** holds.

## Packs and characters

### D9 — Built packs are tracked in git and must rebuild byte for byte

- **Decided:** 2026-10-19 and 2026-10-20 · `637b7a9`, `8564c91`, `fa798b2`,
  `5561380`, `6a1bd5f`
- **Decision:** every pack is committed under `dist/` with a `.sha256`
  sidecar. Zips are written with fixed timestamps and permissions, and
  pillow and numpy are pinned (in `tools/pd2-las/pins.txt` since D28; before that in `bootstrap.sh`, `recover_env.sh` and CI), so
  a rebuild of an unchanged tree gives the same bytes.
- **Why reproducible:** `zipfile` embedded modification times, so identical
  content produced a different zip on every build (`8564c91`); the pins exist
  so that "the byte check compares like with like" (`5561380`), and CI fails a
  push whose tracked pack differs from a fresh build (`fa798b2`).
- **Why tracked in git rather than only built:** so that a pack can be
  downloaded and installed straight from the repository, without building
  anything (the user, asked on 2026-11-11).
- **Source:** the commits above; `tests/test_dist_checksums.py`
- **Status:** holds, on any x86-64 Linux machine since 2026-11-12: D26.

### D10 — A variant is its own pack with its own LAS id

- **Decided:** 2026-11-04 · `73fbc85`
- **Decision:** `Miranda_Busty_LAS` registers `LegendaryArmours.miranda_busty`
  with its own unit paths, texture stems, icon and hook.
- **Why:** so that it installs beside `Miranda_LAS` instead of overwriting
  it, and the stock pack and its builder stay untouched.
- **Source:** `73fbc85`; `CHEST-VARIANT.md` for the morph, which was rebuilt
  on a subdivided chest on 2026-11-05
- **Status:** holds.

### D13 — The Skyrim outfit route is cancelled

- **Decided:** 2026-11-05, on the user's explicit request · `6ed6a23`
- **Decision:** the outfit, its source archives and every mention of its name
  and author were removed. The code that outlived it was kept and renamed
  after what it does (`build_skyrim_outfit.py`, `las_outfit_pack.py`,
  `skyrim_*.py`).
- **Why:** not recorded, and not to be reopened from here. Do not reintroduce
  the name or the author into any tracked file.
- **Consequence:** that builder cannot run in this checkout; its tests skip
  for the missing archives.
- **Source:** `6ed6a23`
- **Status:** holds; superseded in part by D33 (2026-11-13): the code that was kept is deleted.

### D36 — The Honoka pack is committed to `dist/`, tracked but not fresh-verified

- **Decided:** 2026-11-15, by the user. The publication options were put to them; they chose
  committing the built pack to the branch.
- **Decision:** `dist/Honoka_LAS.zip` (the DOAXVV "Secret Report" costume, `build_honoka_las.py`) and
  its `.sha256` sidecar are committed. `make honoka` rebuilds into `build/honoka-las/` and copies the
  zip into `dist/` with the sidecar rewritten to the `dist/` path; `fresh` does not rebuild it (the
  builder never writes `dist/`), so `status` reports `make: null`, as it does for the Christie packs.
  No release and no other publication is part of this decision. `runtime_verified` is false; the bytes
  have never been in game.
- **Why:** tracking follows the D9 discipline (a sidecar beside every zip) without claiming a rebuild
  path that cannot byte-verify the copy in `dist/`. A pinned-environment rebuild after a sandbox restart
  reproduced the previously delivered bytes exactly, but that check is not wired into `fresh`.
- **Status:** superseded by D40 (2026-11-15): the pack and its builder are deleted.

### D37 — The tracked Honoka pack was rebuilt with the source-connector filter

- **Decided:** 2026-11-15, by the user ("fix anything you want"), after the renders showed hairline
  streaks crossing the model (`build/honoka-las/previews-new/diagnostic_front.png`, untracked).
- **Decision:** `build_honoka_las.py` drops every triangle with an edge over 20 cm
  (`LONG_THIN_MAX_EDGE_CM`), per slice, after the wrist cut. 26 source strip-break connector
  triangles were removed; no other geometry changed. `dist/Honoka_LAS.zip` and its sidecar were
  re-committed; `make honoka` installs the new bytes. The previous bytes stay in git history
  (`2e49f14`). `runtime_verified` stays `false`; no release, no other publication.
- **Why:** the streaks are in the source TMC (pairs of slivers with a ~0.2 cm root edge and a far
  apex), not a decode, winding or normals defect, so nothing in the pipeline could repair them; they
  had to be dropped. The threshold sits in an empty gap of the edge-length distribution (longest
  legitimate edge 13.4 cm; smallest stray 23.7 cm), so no real geometry is cut. The pack still cannot
  be `fresh`-verified (the builder never writes `dist/`, see D36); a double build in a separate output
  directory reproduced the new bytes exactly.
- **Status:** superseded by D40 (2026-11-15): the pack and its builder are deleted; the connector filter
  itself lives on in `tools/pd2-las/tmc_las.py`.

### D38 — In-game menu captures were supplied for Honoka and both Christie packs; the HANDOFF table is the truth for what was in game

- **Decided:** 2026-11-15, by the user, who supplied six in-game screenshots and asked for the repository
  to be updated.
- **Decision:** `docs/renders/in-game-2026-11-15/` archives the six captures byte-identically with a
  `README.md` and a `manifest.json` (dimensions, sizes, SHA-256). They are all the outfit-menu
  armor-skin preview, not a heist: `Honoka_LAS` (the tracked pack, confirmed by the user),
  `Christie_LAS_Slim` with the white LAS gloves spawned, and full `Christie_LAS` with Christie's own
  hands — the Christie build identification is the user's, not hash-measured from the captured bytes.
  `docs/pd2-las/HANDOFF.md` (*Seen in game*) records all three packs as seen in game on 2026-11-15 and
  is the authority on what ran. `runtime_verified` in every pack's `BUILD_INFO.json` stays `false`
  (D31) — the flag is a builder constant, and the tracked pack bytes were not rebuilt or touched.
  Lobby/heist behaviour, the inner elbow under a rifle, movement, the cuff/glove stack in every pose
  and the crash logs remain open (`docs/pd2-las/in-game-checklist.md`). No release, no other publication.
- **Why:** the screenshots are the only in-game evidence that exists; deleting or ignoring them would
  leave HANDOFF saying "no record" for packs the user just ran. Archiving them with the install state the
  user reported keeps the record honest without pretending the checklist is done.
- **Status:** holds in part (the HANDOFF record stays); the archived captures were removed by D39
  (still reachable at `da891d7` in git history).

### D40 — The TMC-only Honoka pack is deleted; the `.dae` build (`Honoko2`) is the one that stays

- **Decided:** 2026-11-15, by the user: "delete Honoka_LAS.zip ... and tool and references to it.
  Honoko2.zip is much better — it was built from dae. keep it and upload screenshots that was made with it".
- **Decision:** `dist/Honoka_LAS.zip`, its `.sha256` sidecar, its builder (`build_honoka_las.py`), the
  `honoka` make target and that pack's renders and README are deleted; a decision, not a rebuild, so the
  bytes stay reachable in git history (`ce1d1c0`, and `2e49f14` before it). The handful of helpers the
  kept `.dae` builder still needs — the TMC frame map and bind matrices, the wrist cut, the long-thin
  triangle filter and the fallback icon — moved to `tools/pd2-las/tmc_las.py` unchanged, so `Honoko2`
  keeps its bytes, its `honokodae` target and its `fresh` verification. The eight in-game captures the
  user made with `Honoko2` are archived byte-identically in `docs/renders/honoka/in-game/2026-11-15/`
  with a `README.md` and a SHA-256 `manifest.json`; `docs/pd2-las/HANDOFF.md` records the pack as seen in
  game on 2026-11-15 and remains the authority on what ran.
- **Why:** the user compared both builds in game and judged the `.dae` one better. It keeps the six
  material slots the Collada export binds (body, suit, panties, bra, shoes, jewelry) and the buttoned
  suit, where the TMC build merged the raw meshes into three slots and overlaid the unbuttoned jacket
  shell on the buttoned one — the overlap that z-fights on the torso and back. Two packs of one costume
  also meant two builders, two sets of documents and a pack `fresh` could not verify (D36, D37); the
  worse one went.
- **Status:** holds. D36 and D37 are superseded. `runtime_verified` stays `false` in `Honoko2` (D31); the
  outfit-menu captures are the in-game record, not the flag.

### D41 — Hila's head packs are built from her own unit, and only they wear the supplied eye

- **Decided:** 2026-11-15, by the user ("make Miranda over Hila packs, both L4D and Romance version",
  and, asked which packs the attached `EYE_Diff.png` is for, "eyes of the new Hila packs").
- **Decision:** `dist/Miranda_L4D2/Miranda_L4D2_over_Hila.zip` and `dist/Miranda_Romance/Miranda_Romance_over_Hila.zip` are built by
  `_emit_hila_packages()` from `references/npc_criminals_ecp_female.7z`, the unit that ships the H3H3
  collaboration heister (DLC folder `ecp`): `g_head` (two atoms: head, 3D eyelashes) is replaced and the
  hair drawables `g_hair_mask_off` / `g_hair_mask_on` are collapsed to the hidden triangle and disabled
  in both object files, as for Sydney. The head material group runs `mtr_head` + the unit's own
  `mtr_lashes`. The eye quadrant of these two packs is the user's `references/EYE_Diff.png`
  (`load_hila_eye_texture()`); the nine other head packs do not read that file and stay byte-identical
  (the eight Miranda ones keep the synthesised eye, Geralt keeps Rust's own).
- **Why:** Hila is not in `Heister - FPS Gloves in TPS 2.zip` and has no Safe House (`*_chill`) unit, so
  her heist and menu models come from her own archive and no Safe House swap exists to emit. Her
  `mtr_head` is authored against a `*_head_gsma` gloss map for her own UVs, which the head atlas does not
  have, so the material becomes the same plain `DIFFUSE_TEXTURE:NORMALMAP` template the other heisters
  use and reads gloss from the diffuse alpha. The supplied eye is a 256x256 spherical eyeball map whose
  iris is small in the frame, while both pipelines re-project the eyeball as a planar pass over the
  palpebral opening, so it is magnified about its centre by a factor measured off the source - 2.8 for
  the first diffuse, 2.03 for the same day's repaint, whose iris is drawn 1.38x larger - to put the iris
  where the synthesised eye had it (r 0.156 of the quadrant in u,v, inside the 0.174 gloss iris disc, an
  ~11.7 mm iris in a ~30 mm opening; D43).
- **Carried by:** `references/EYE_Diff.png` and `references/npc_criminals_ecp_female.7z` are tracked, and
  `README.md` describes both.
- **Held to:** `tests/test_pd2_las.py::TestLasScaffold::test_hila_packs_replace_the_ecp_unit_and_use_the_supplied_eye`
  fails if the eyelash atom leaves `mtr_lashes`, if a hair drawable stays enabled, if `mtr_head` regains
  the GSMA slot, or if the eye quadrant stops being the supplied diffuse.
- **Source:** the user, 2026-11-15; `README.md`.
- **Status:** holds, as amended by D43: the same day's repaint of the supplied diffuse re-measured the
  zoom factor, and corrected the count of the other head packs above.

### D42 — `Honoko3` is `Honoko2`'s mesh scaled 5% about the rig's bones; both packs ship

- **Decided:** 2026-11-15, by the user ("make Honoko3 zip from dae with a bit smaller model — check
  screenshots"), who, asked what "smaller" means, chose *slimmer at the same height*, *~5 %*, and
  *keep both packs*.
- **Decision:** `tools/pd2-las/build_honoko2_dae.py` is driven by a `PackSpec` and `PACKS =
  (HONOKO2, HONOKO3)`: one build of the same Collada input, the same six materials, textures,
  registration, glove adapter and icon, writes `dist/Honoka/Honoko2.zip` and `dist/Honoka/Honoko3.zip` (plus
  sidecars) from one `make -sC tools/pd2-las honokodae`. `HONOKO3.slim = 0.95` is the only difference
  in geometry. The pass is `_slim_groups()`, after the wrist cut and its caps: every vertex is moved
  toward the weight-blended rest position of the bones in its palette —
  `out = anchor + 0.95 * (v - anchor)` — and the outfit is then re-seated so its lowest vertex is back
  at `z = -0.47`.
- **Why anchor the offsets instead of scaling the mesh:** the game animates the outfit through the 2B
  skeleton, so joints must stay where the rig puts them. Scaling in world space (or of the skinned
  bind pose) would drop the collar off the heister's head, leave the wrist cuts short of the vanilla
  gloves, move the feet off the floor and change bone lengths. Anchoring per bone, weighted the way
  the skin weights are, keeps height, joint placement, sleeve and skirt hems in place and shrinks
  only the distance from the bones: the girth.
- **Measured (built bytes, `dmodel` on the packed `.model`, both 31 577 vertices):** height
  167.76 → 167.43 cm, soles at `z = -0.47` in both, bbox depth 41.37 → 39.28 cm (**-5.05 %**, the
  factor), bbox width 97.46 → 96.60 cm (the arms are anchored at the shoulder and elbow bones, so
  their span barely moves). Per-slice widths through the torso read -3 to -6 %; the single +9.6 %
  slice at z = 140 and the -61 % depth at z = 60 are the crude ±1.5 cm windows catching the sleeve
  cuffs and the skirt hem at different heights, not geometry that grew. `dist/Honoka/Honoko2.zip` is
  byte-identical to the tracked pack after the refactor (`c56a76a3…`);
  `dist/Honoka/Honoko3.zip` is `e967cea4…`, 5,468,049 B.
- **Also:** `tools/render_mod_previews.py` renders `18_Honoko3.png` and puts both packs in the 18-cell
  `dist/` overview; `status.py` maps both names to `honokodae`; the tracked-zip count in the docs, the
  CI job and the tests goes 19 → 20 (18 packs), and the one-call `status` budget 2 KiB → 2.5 KiB, because a
  pack costs ~90 bytes of that JSON and the 17-pack output already sat at 2,015 of the 2,048.
- **Carried by:** `dist/Honoka/Honoko3.zip{,.sha256}`, `tools/pd2-las/build_honoko2_dae.py`,
  `docs/renders/honoka/model/dae/honoko3_las_sheet.png`.
- **Held to:** `tests/test_pd2_las.py::TestLasScaffold::test_honoko3_is_honoko2_slimmed_about_the_bones`
  (vertex count unchanged, height within 1 cm, soles at -0.47, palette unchanged, `slim` reported as
  0.95) and `tests/test_pd2_las_status.py` (both packs, one target).
- **Source:** the user, 2026-11-15; D40.
- **Status:** holds. Nothing of `Honoko3` has been in game; the in-game record stays `Honoko2` (D40).

### D43 — The supplied eye is repainted; the two Hila packs rebuild at a re-measured zoom

- **Decided:** 2026-11-15, by the user, attaching a 256x256 repaint: "Chance EYE_Diff.png to this one and
  rebuild Miranda over Hila packs".
- **Decision:** `references/EYE_Diff.png` becomes the repaint (the first diffuse stays in git history),
  `HILA_EYE_ZOOM` goes 2.8 -> 2.03, and `dist/Miranda_{L4D2,Romance}_over_Hila.zip` rebuild from it with
  fresh sidecars. Nothing else reads the file: the nine other head packs come out of the same
  `make heads` run byte-identical.
- **Why:** the repaint keeps the veined sclera and redraws the iris - rounder, with a catchlight, and
  1.38x the area-equivalent radius of the first diffuse (hole-filled blue-plus-limbal mask: r_eq 14.24
  -> 19.63 px of 256). The zoom is a measurement, not a preference: it exists to land the source iris at
  the radius the synthesised eye uses in the quadrant (r 0.156 in u,v, inside the 0.174 gloss iris disc).
  At the old 2.8 the repaint's iris would land at r 0.215 - an iris 1.38x too large in game, spilling out
  of its gloss disc - so the factor is the old one divided by the measured iris ratio (2.8 / 1.3788),
  and the in-game eye keeps its calibrated size while wearing the new art.
- **Carried by:** the swapped `references/EYE_Diff.png`, the `HILA_EYE_ZOOM` comment in
  `tools/build_joy_head_mods.py`, the rebuilt sidecars, and the renders in
  `docs/renders/miranda/model/over-hila/`.
- **Held to:** the D41 test, which rebuilds the expected quadrant from the reference at test time and so
  pins the new bytes without an edit; `make -sC tools/pd2-las green` rebuilds every tracked zip (13 at
  2026-11-26; 20 when this decision was written) and holds these two to the new sidecars and the rest
  to the old bytes.
- **Source:** the user, 2026-11-15.
- **Status:** holds.

### D44 — Honoko4 is Honoko3 in the user's alternate suit; Honoko3/4 open the layer gaps the

        close-ups showed

- **Decided:** 2026-11-15, by the user, attaching four in-game close-ups and the texture
  `references/Honoka/Tex_07(L_7) 2.dds`: "aply Tex_07(L_7) 2.dds texture ... to costume of Honoko3 and
  make it Honoko4? Also, any recomendations for the neck and nose? those recomendation you can aply to
  Honoko3 and Honoko4".
- **Decision:** `honokodae` builds a third pack: `Honoko4` is `Honoko3` vertex for vertex (same slim,
  same clearance pass) with the suit slot's diffuse read from the supplied alternate colourway (black
  jacket, orange shirt; `L_8.dds` stays its normal map). `Honoko3` and `Honoko4` are additionally built
  with `_clearance_pass`: the torso and neck skin sinks 2 mm along its own normals and the bra 0.5 mm,
  and their shadow-caster drawable drops the bra and panties shells. `Honoko2` keeps the old build, so
  its tracked bytes stand and the fix is scoped exactly where the user put it.
- **Why:** measured on the built mesh, the shells the flakes came from stood 0.2 mm (bra to skin),
  0.7 mm (necklace to skin) and 3.6 mm (collar to skin) apart, and the slim pass pressed each pair
  together a little more, which is why the close-ups of Honoko3 show what the Honoka captures of
  2026-11-15 do not. At those gaps the depth test and the shadow map alternate between the two
  surfaces and the engine draws one shell's unlit inside through the other; the fully enclosed bra and
  panties shells added nothing to the silhouette but did write shadow-map depth through them. The
  neck needed no geometry of its own: with the centroid axis measured, the pack's neck plug nests
  inside the head unit's neck and hair at every height, and the flakes on the throat were the same
  contact phenomenon at the collar. The nose in the close-ups is the Miranda head unit's, not this
  pack's: the body ends in a neck plug at z 167 and carries no head geometry, so nothing here can
  change it (the head packs are the place for that, and the user scoped this work to Honoko3/4).
- **Carried by:** `dist/Honoka/Honoko4.zip` + sidecar, the `clearance` block of both packs' `BUILD_INFO.json`,
  `honoko4_las_sheet.png` and the 19-pack `dist/` overview.
- **Held to:** `tests/test_pd2_las.py::TestLasScaffold::test_honoko4_is_honoko3_in_the_alt_suit` (the
  geometry is Honoko3's, the suit diffuse is the supplied file, every other slot is unchanged) and
  `...test_honoko3_and_4_open_the_layer_gaps_and_trim_the_shadow_caster` (>= 1 mm at every measured
  contact, four shells in the trimmed shadow caster, six in Honoko2's).
- **Source:** the user, 2026-11-15.
- **Status:** holds.

### D45 — Honoko5: the third colourway of the same slim build

- **Decided:** 2026-11-16, by the user: "Tex_07(L_7)3 - change texture to the costume, make honoko5,
  render agai with a head".
- **Decision:** `references/Honoka/Tex_07(L_7)3.dds` (uploaded to `main` as `7ea708e`, carried onto this
  branch) becomes the suit slot's diffuse of a fourth pack: `Honoko5` is `Honoko3`'s geometry vertex for
  vertex (same slim, same clearance) in the white-jacket-over-black-shirt colourway, and it is rendered
  both on its own sheet and combined with `Miranda_Romance_over_Hila`'s `g_head`, as Honoko4 was.
- **Why:** the same reason as D44: a colourway is a diffuse swap on one slot, not a new build - the
  geometry, the slim and the clearance passes are shared, and `BUILD_INFO.json` records which source
  DDS each slot's textures came from, with its sha256, so the pack carries the proof of its colourway.
- **Carried by:** `dist/Honoka/Honoko5.zip` + sidecar, `honoko5_las_sheet.png`,
  `honoko5_with_miranda_romance_over_hila_sheet.png`, the 20-pack `dist/` overview.
- **Held to:** `tests/test_pd2_las.py::TestLasScaffold::test_honoko4_and_5_are_honoko3_in_the_alt_suits`
  (both packs' geometry is Honoko3's, each suit diffuse is its supplied file, every other slot is
  unchanged) and the clearance test, which now covers Honoko5 as well.
- **Source:** the user, 2026-11-16; `references/Honoka/Tex_07(L_7)3.dds` via `main` @ `7ea708e`.
- **Status:** amended by D46: the user revised the source and Honoko5 was rebuilt.

### D46 — Revised Honoko5 colourway and Miranda nostril normals

- **Decided:** 2026-10-30, by the user, who replaced a texture on `main` and asked for the rebuild.
- **Decision:** the user replaced `Tex_07(L_7)3.dds` on `main` at `526480e` and requested Honoko5 be redone.
  The updated suit diffuse is black jacket over light shirt; Honoko3 geometry and clearance remain unchanged.
- Nose diagnosis: comparing offline close-ups with the original face diffuse showed the diffuse alone
  did not remove the dark splotches. The head builder's broad, strongly downward nostril vertex-normal
  override affected the visible nose wings. Remove that override while retaining the repaired source
  normals and UV-pocket cavity treatments. Both Miranda variants and their heister packs are rebuilt.
- **Status:** holds offline only. Verified in offline frontal and three-quarter renders, not yet in
  game. The renderer does not simulate PAYDAY 2 normal-map lighting, so in-game appearance still
  needs checking. The neck remains unchanged.

### D47 — Group shipped packs and consolidate source archives

- **Decided:** 2026-10-30, by the user (character folders inside `dist/`).
- **Decision:** the user requested character folders inside `dist/`, including a separate `Geralt/`,
  and moved the source archives from `models/` into `references/` (superseding D14).
- The three full-body ZIPs are now `Miranda_L4D2_LAS.zip`,
  `Miranda_L4D2_Busty_LAS.zip`, and `Miranda_Romance_LAS.zip`; their internal mod
  folder names and ZIP bytes are unchanged. The builders, status, previews, checksums,
  CI and release workflow use the new paths. Shared tools remain in `tools/`.
- **Status:** holds; no pack's bytes changed with the reorganisation.

### D48 — Match Romance-over-Hila head skin closer to the Honoko body

- **Decided:** 2026-10-30, by the user, from the render comparison.
- **Decision:** The user asked to bring the head texture colour closer to the body. The active combination is
  Honoko5 and Miranda Romance over Hila. Their exposed upper-neck texture samples differed markedly;
  the builder applies a deterministic, skin-colour-masked RGB gain to the face/scalp quadrants of the
  Romance Hila atlas only. Hair, eyes, gloss alpha, normal maps and all geometry are unchanged; the
  Hila character icon is regenerated from the adjusted atlas. Other head packs are not changed.
- **Status:** holds offline only; the tint is part of the Hila head pack, so it also appears when
  that head is used with other bodies.
  The head/body crossing is still geometry, and lighting differs across it: the adjustment reduces
  a colour mismatch rather than promising a seamless join. The result remains an offline render until
  the combination is checked in game.
- `tests/test_hila_skin_tone.py` checks the mask, unchanged eye/gloss and hair, and that sampled neck
  diffuse colours move closer to the Honoko5 body. `honoko5_head_skin_detail.png` shows two angles.

### D49 — Christie is rebuilt from source without head or hands; `Christie_LAS_Slim` is removed

- **Decided:** 2026-11-15/16 (`6f10770`, `632e25d`)
- **Decision:** `tools/pd2-las/build_christie_source.py` (`make -sC tools/pd2-las christie`) rebuilds
  `dist/Christie/Christie_LAS.zip` deterministically from `references/Christie.zip` onto the 2B PD2
  skeleton (`christie_fit_probe.py`, `christie_sleeve_gloss.py`) with head and authored hands cut off,
  registering `BODY_ONLY` + `glove_adapter.lua` alongside both third-person and first-person arm units.
  `dist/Christie/Christie_LAS_Slim.zip` (and its orphan model render) is removed at the user's request;
  its bytes remain reachable in git history.
- **Status:** holds.

### D50 — `Honoko5` fit/jewelry updates, `Christie_Clover_LAS` GLB outfit, and archived menu captures

- **Decided:** 2026-11-16..18 (`632e25d`, `d791361`)
- **Decision:** `Honoko5` adds targeted waist/hip/cuff clearance adjustments plus `Tex_07(L_7)3.dds`
  (suit) and `Tex_23(L_23)2.dds` (jewelry) diffuses (`build_honoko2_dae.py`), while
  `tools/pd2-las/build_clover_christie.py` (`clover_christie_glb.py`) builds an experimental TPP-only
  `BODY_ONLY` outfit `dist/Christie/Christie_Clover_LAS.zip` from the Christie primitives in
  `references/Clover-Christie.zip`, preserving glTF's OpenGL Y+ normal-map green channel (`corr > +0.99`
  against `Christie_LAS`) and full `BUILD_INFO.json` registration metadata. Offline model sheets for all
  20 packs live under `tools/render_mod_previews.py --unified`. User-supplied menu/lobby captures of
  `Christie_LAS` and pre-jewelry `Honoko5` are archived under `docs/renders/christie/in-game/2026-11-15/`
  and `docs/renders/honoka/in-game/honoko5/2026-11-15/`. `runtime_verified` stays `false` (D31).
- **Status:** holds.

### D51 — `dist/` is the sole tracked home for built zips; duplicate `build/pd2-las/*.zip` copies removed

- **Decided:** 2026-11-16 ("clean everything")
- **Decision:** the duplicate force-tracked archives `build/pd2-las/Miranda_LAS.zip` and
  `build/pd2-las/Miranda_Busty_LAS.zip` (and their `.sha256` sidecars), which duplicated
  `dist/Miranda_L4D2/Miranda_L4D2_{LAS,Busty_LAS}.zip` byte for byte inside gitignored `build/`, are
  untracked and removed. `dist/` holds every tracked pack and sidecar (20 then, 13 now);
  `build/*` is purely scratch.
- **Status:** holds.

### D52 — Honoko5 and Miranda Romance directly replace Hila

- **Decided:** 2026-11-18, by the user (body and head over Hila, explicitly not LAS).
- **Decision:** `dist/Honoka/Honoko5_Miranda_Romance_over_Hila.zip` is built by
  `tools/build_hila_body_mod.py` from the assembled `Honoko5` and `Miranda_Romance_over_Hila` ZIPs.
  Only `g_body` and `s_body` mesh blocks change on the Romance Hila model. The head, native hands,
  root, bones, attachments, and both object definitions are unchanged. There is no FPS or unit override.
- **Fit:** every weighted donor bone is resolved by hash on Hila's skeleton. Her knees sit ~2.4 cm
  farther back than the donor bind; the mesh follows that offset locally. A roughly 4 cm gap at the
  bare wrist cut required a tapered extension. The rim overlaps the unchanged gloves and follows
  the same hand bone so it doesn't pull apart when the hand rotates. The trimmed body caster gains
  the solid head and glove silhouettes on the existing one-weight shadow shader.
- **Why native:** `hila_texture_atlas.py` packs the six diffuse/normal pairs into Hila's existing
  `*_suite_df`/`*_suite_nm` slots. It preserves the wrapped UV islands and copies the donor BC3 blocks
  while the atlas gutters align. No new texture registration, Lua, LAS, or BeardLib is needed. Both
  material configs use the outfit's diffuse/normal shader on `mtr_suite_body`, not the old suit GSMA.
- **Held to:** `tests/test_hila_body_override.py` checks the ZIP and fit; `fresh.py` rebuilds this pack
  after its donors.
- **Status:** holds offline. The compiled-model preview it pointed at (`docs/renders/honoka/model/over-hila/README.md`)
  was removed with the retired packs on 2026-11-29; git history keeps it. Masks, armor, animation and
  performance are still unverified in the game.

### D53 — `OfficeSuite` ships a first-person arms unit

- **Decided:** 2026-11-22, by the user ("make FPS model for hands" for `OfficeSuite.zip`)
- **Decision:** `OfficeSuite` alone (the other three packs stay byte-identical) additionally ships
  `fps_officesuite.model` from the same slimmed, cleared outfit arms, cut at the wrist with the heister
  gloves spawning on top (`glove_adapter.lua` unchanged), registered with an `fps_unit`,
  `DEPTH_SCALING` materials and no head, the Christie pattern. The third-person body, the jewelry pass
  and the registration flags are unchanged; `Honoko2`..`Honoko4` reproduce their previous bytes.
- **Why:** the pack had `fps_replace_body` with no `fps_unit`, so LAS first-person had nothing of the
  outfit: the first-person view kept the heister's vanilla arms, not the outfit's sleeves. The
  slot list of the arms is the arm-weighted jewelry (the cuff) and bra straps, not the chest jewelry.
- **Held to:** the invariants (`tests/test_pd2_las_invariants.py`, `_stems`) read the `fps_officesuite`
  model; `fresh` rebuilds and compares the tracked bytes.
- **Source:** `tools/pd2-las/build_honoko2_dae.py`
- **Status:** holds, except where the cut is named: the arms unit is cut where the palm begins since
  D59 (not at the wrist as written above), and it registers the adapter again.

### D54 — `Honoko5` is renamed to `OfficeSuite`

- **Decided:** 2026-11-22, by the user ("change the name of Honoka5.zip to OfficeSuite. And change
  description to 'OfficeSuit \[LAS\]'", later confirmed as "OfficeSuite everywhere")
- **Decision:** the pack is renamed end to end — the ZIP (`OfficeSuite.zip`), the registration id
  (`LegendaryArmours.officesuite`), the hooks (`officesuite_las.lua`,
  `officesuite_glove_adapter.lua`), the unit paths (`units/officesuite/skins/officesuite/`), the
  material slots (`officesuite_<kind>`) and the fps stems (`fps_officesuite`), the localization keys and
  strings (`bm_askn_officesuite`, description `OfficeSuite [LAS]`, menu name `OfficeSuite`), and the
  native Hila override it feeds (`OfficeSuite_Miranda_Romance_over_Hila.zip`, the body donor it reads).
  The tracked zips are rebuilt, so the 2026-11-18 jewelry/colors/clearance bytes are the same.
  The third-person geometry, scale and clearance are untouched; only the identity moved.
- **Why:** the costume's name is no longer useful for the mod; the new name describes what the pack is.
- **Held to:** `tests/test_pd2_las_invariants.py` (`ITEMS`, `_stems`) and the invariants suite;
  `status.py` tracks `OfficeSuite` and `OfficeSuite_Miranda_Romance_over_Hila`; `fresh` rebuilds and
  compares the tracked bytes.
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`OFFICE_SUITE`), `tools/pd2-las/status.py`,
  `tools/pd2-las/dist_paths.py`
- **Status:** holds.

### D55 — `OfficeSuite` ships the outfit's own hands; the Hila override drops the stock gloves

- **Decided:** 2026-11-23, by the user ("can you change vanila hands in Hila?", then
  "Office Suite LAS too. Office suit donor hands. you just need to remove vanila wrist skin")
- **Decision:** `OfficeSuite` alone (`PackSpec.hands=True`; `Honoko2`..`Honoko4` stay byte-identical)
  no longer cuts the source at the PD2 wrists. The donor's palms, fingers and the outfit's bracelet
  stay in the body and shadow drawables on the PD2 `Hand` and finger bones, the `fps_officesuite`
  arms keep them too, and the pack registers **no** `glove_adapter.lua` (the adapter exists to give a
  handless pack the heister's handlers and changeable gloves back). The native Hila override inherits
  that body, turns Hila's stock `g_hands` node off and deletes the glove block from her unit model,
  and loses the cuff tuck (`Cuff`, `_measure_cuff`, `_pull_weights`): with hands in the mesh there is
  no cut rim to push inside a glove lip, and the donor's forearm seals the suit cuff itself.
- **Why:** the cut deleted the hands, so the wrists showed the heister's vanilla blue gloves with the
  donor's bare cuff rim poking out above them: the "vanilla wrist skin" in the screenshots. The
  source mesh already has complete hands; keeping them is cheaper and truer than retexturing a glove.
- **Also:** the pack's HUD/menu icon is a render of its own mesh, so it now shows the hands at the
  sleeve ends instead of the cut stubs; it changes with the geometry by construction, not by hand.
- **Held to:** `tests/test_pd2_las.py::…are_honoko3_in_the_alt_suits` (same vertex set plus the hands,
  `glove_adapter` false for `OfficeSuite` only); `tests/test_hila_body_override.py` (no glove sections
  survive, the hands reach the finger joints, both `.object`s have no `g_hands` node);
  `tests/test_one_implementation.py` (the writer emits no adapter for a pack that ships hands).
- **Rejected:** retexturing Hila's glove mesh to skin, and Miranda's black gloves (offered, not chosen);
  authoring new hand geometry (the donor's own hands are kept instead).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PackSpec.hands`, `build_pack`, `registration`),
  `tools/build_hila_body_mod.py` (`_fit_unit`, `_drop_hands`, `_object`),
  `tools/pd2-las/build_models.py` (`template`)
- **Status:** superseded by D59 (2026-11-25): the palms are cut again, at the palm's starting
  line rather than at the wrist joint, both LAS packs register the glove adapter again, and the
  Hila override keeps her stock `g_hands`. `runtime_verified` was never claimed.

### D56 — `OfficeSuite_Head` is a separate whole-character pack, not a change to `OfficeSuite`

- **Decided:** 2026-11-23, by the user ("Let's make office suite plus Miranda Head as a single LAS",
  then, asked which head and which scope, the ME2 Romance head and a new separate pack)
- **Decision:** a new tracked pack, `dist/Honoka/OfficeSuite_Head.zip`, registering
  `LegendaryArmours.officesuite_head`. It is the `OfficeSuite` body, hands and FPS unit plus the
  ME2 "Romance" head (`mtr_head` + `mtr_lashes`) that the Hila override already carries, both cut
  from the PD2 rig, in **one** `WHOLE_CHARACTER` unit: one model, `g_body` and `g_head` both enabled.
  `OfficeSuite.zip` and `Honoko2`..`Honoko4` are not touched.
- **Why whole character:** the registration says `replace_all` and `hide_mask`, so the game swaps
  the heister's head for the pack's and hides the mask that would otherwise sit over the new face.
  A `BODY_ONLY` registration (`OfficeSuite`'s own) would keep the stock head and give the outfit two
  faces' worth of geometry. The shape follows `Miranda_Romance_LAS.zip`: one unit, body and head,
  `WHOLE_CHARACTER`.
- **Why a separate pack:** the head is a second character, not a fix to the first. Folding it into
  `OfficeSuite` would change the bytes of a tracked pack and take the stock-head variant away; two
  packs in the menu let both exist. It also keeps `Honoko2`..`Honoko4` out of it by construction.
- **The head comes from the Hila override, not the full LAS-head port:** its own eyes and teeth stay
  Hila's (they are part of her stock head, which the pack does not replace), so no new eyeball or
  teeth work is in this pack.
- **The palette had to be mapped, not re-ordered:** the donor head's palette is its own order
  (`Hips`, `Spine2`, `Neck`, `Head`) and `Group.weights` indexes the *pack's* palette. Building the
  weights by enumerating the donor's influences bound the whole head to `Hips`, which travels with
  the hips; `las_head.load` now maps each donor influence to `HEAD_BONES.index(name)`.
- **Lashes** keep the donor's `opacity:DIFFUSE_TEXTURE:SKINNED_3WEIGHTS`, a single diffuse whose
  alpha is the cutout. The pack's material and gloss invariants name that shader explicitly instead
  of assuming every skin slot is a `generic` diffuse+normal pair.
- **Held to:** `tests/test_pd2_las_invariants.py::test_whole_character_packs_bring_their_own_head`
  (`replace_all` and `hide_mask` set, `replace_body` not, `g_body` and `g_head` in
  one model, the head bound above the collar and never to the hips, no FPS unit); the per-pack
  invariants now run over `OfficeSuite_Head` too. D59 put the glove adapter back on both packs: the
  body ships no hands for the adapter to double.
- **Rejected:** adding the head to `OfficeSuite` (offered; the user chose a separate pack); the full
  LAS-head port (offered; the user chose the existing Hila-override head); keeping the mask usable.
- **Status:** holds; `runtime_verified` stays `false` — the head fit is checked offline only.

### D57 — `Honoko2`, `Honoko3` and `Honoko4` are removed; `OfficeSuite` is the working pack

- **Decided:** 2026-11-23, by the user ("I want you to remove Honoko2.zip - Honoko4.zip. Only
  OfficeSuite.zip will be worked on from now on")
- **Decision:** the three packs stop being tracked and stop being built. `PACKS` is
  `(OFFICE_SUITE,)`, so `make -sC tools/pd2-las honokodae` writes one zip and CI has one to verify.
  `dist/Honoka/Honoko2.zip`, `Honoko3.zip` and `Honoko4.zip` and their `.sha256` sidecars are gone
  from the tree; their bytes stay in git history from the commits before this one. `OFFICE_SUITE`
  itself is untouched — same spec, same passes, same bytes.
- **Why:** the three were variants of the outfit the user no longer wants to carry: the base
  proportions, the 5% slim, and the alternate suit colourway. Work from here is on `OfficeSuite`
  alone (and its `OfficeSuite_Head` sibling), so keeping three near-identical zips means three
  rebuilds, three checksum entries and three sets of stale in-game records for pack nobody will use.
- **What was kept, because `OfficeSuite` uses it:** `SHADOW_DROPS`, the `slim` and `clearance` passes
  and the `PackSpec` fields they read. They were written for `Honoko3`/`Honoko4` but they are what
  builds `OfficeSuite`, so they stay and their comments now say so.
- **What moved rather than went:** the three tests that compared `Honoko4` and `OfficeSuite` against
  `Honoko3` (`test_honoko4_and_officesuite_are_honoko3_in_the_alt_suits`,
  `test_honoko3_and_4_open_the_layer_gaps_and_trim_the_shadow_caster`,
  `test_honoko3_is_honoko2_slimmed_about_the_bones`) are now
  `test_officesuite_carries_the_alt_suits_and_its_own_hands` (renamed
  `test_officesuite_carries_the_alt_suits_and_cuts_the_palms` by D59),
  `test_officesuite_opens_the_layer_gaps_and_trims_the_shadow_caster` and
  `test_officesuite_slims_about_the_bones_and_stays_on_the_floor`. They assert the same properties —
  the override diffuses and their source hashes, the hands and the absent glove adapter, four shadow
  shells, the measured neck and chest gaps, the 5% factor, the soles on the floor and the height —
  against `OfficeSuite`'s own tracked bytes instead of against a sibling that no longer exists.
- **Held to:** `tests/test_pd2_las.py` (the three tests above); the pack registry
  (`tests/test_pd2_las_invariants.py` `ITEMS`, `tools/pd2-las/status.py` `LAS_TARGETS`) and the
  tracked-zip counts in `tests/test_dist_layout.py` and `tests/test_determinism.py`.
- **Rejected:** keeping the three as unbuilt-but-tracked files (they would go stale and fail
  `fresh`), and folding them into `OfficeSuite` as alternate colourways behind one registration.
- **Record kept:** the 2026-11-15 in-game captures are of `Honoko2`, so their folder and manifest
  keep that name; `HANDOFF.md` labels the packs as removed rather than deleting the evidence.
- **Status:** holds; nothing about `OfficeSuite`'s bytes changed with this decision.

### D58 — An outfit with its own modelled hands never draws a default glove

- **Decided:** 2026-11-23, by the user ("For office suit with head LAS - I don't want to use
  vanilla gloves. Only hands from the model"), scoped by them to **every** pack this builder
  produces, with a deliberately equipped glove still allowed to win.
- **Decision:** a pack that models hands into its unit (`PackSpec.hands`, i.e. both `OfficeSuite`
  and `OfficeSuite_Head`) ships an `<item id>_own_hands.lua` hook on
  `lib/tweak_data/blackmarkettweakdata`. It sets the outfit's `default_glove_id = false`, so
  "Default" gloves resolve to no glove unit, and keeps `body_replacement.hands` and
  `third_body_replacement.hands` **true**, so the heister's stock hands stay hidden. The modelled
  hands are therefore the only hands on screen. A glove the player picks by name (`bonemittens`
  and the like) still resolves to its unit and replaces them.
- **Why a hook at all, when it already works:** it works *by accident*. LAS 4.1.9's loader sets
  `output.default_glove_id = output.default_glove_id or false` off the fresh output table
  (`tests/fixtures/las_loader_4.1.9.lua:30`), and BeardLib's `get_glove_value` returns `false`
  for "Default" gloves when that field is `false` — so no glove unit spawns today. That is an
  upstream bug the pack was relying on silently. If LAS ever reads the outfit's own field, the
  default becomes `heist_default`, a real glove unit spawns over the modelled hands, and nothing
  in the pack would have said otherwise. `tests/test_glove_behavior_lua.py` runs both cases
  against the real loader: with a *fixed* LAS and no hook, a glove spawns (the regression, pinned
  as a test); with the hook, it does not.
- **Why `hands = true` and not `false`:** BeardLib hides the stock hands while that flag is true
  and spawns nothing when no glove unit resolves — which is exactly the wanted state. The
  `hands = false` line belongs to the *adapter* hook, where the pack has no hands and the stock
  ones are the fallback. Copying that line here would put the heister's bare stock hands beside the
  modelled ones: the double-hands failure the adapter hook warns about.
- **The two hooks are opposites and must never both ship.** The adapter hook exists so a pack with
  **no** hands gets the heister's gloves back; this one exists so a pack with hands keeps them.
  `BUILD_INFO.registration.own_hands` records which, and the invariant fails if both are present.
- **What is deliberately not done:** gloves are not removed from the menu for these outfits, the
  glove exclude list is not touched, and the glove entries are not edited. The user's rule is about
  the *default*, not about taking the choice away.
- **Held to:** `tests/test_pd2_las_invariants.py::test_own_hands_packs_never_draw_a_default_glove`
  (hook present and wired, `default_glove_id = false`, `hands = true` in both replacements, no
  adapter hook, the hook names its own style); `tests/test_glove_behavior_lua.py` (the behaviour
  against the real LAS loader, including the fixed-LAS regression and the chosen-glove case).
- **Rejected:** removing the glove option for these outfits (offered; the user chose to let a
  chosen glove win); leaving the guarantee implicit in LAS's bug.
- **Status:** holds, and since D60 it is the hook the handless packs ship too: `default_glove_id =
  false` plus stock hands hidden is exactly what an outfit with no hands in its mesh wants, and it
  is what `OfficeSuite` and `OfficeSuite_Head` register. `runtime_verified` stays `false` — this is
  modelled against the verbatim LAS loader and the ported BeardLib logic, not seen in the game. The
  in-game checklist has the step.

### D59 — The OfficeSuite packs cut the hands where the palm begins, not at the wrist

> **Superseded in part by D60 (2026-11-25).** The plane, its landmark on the rig and the 28 cm
> radius stand. What does not: the whole-triangle drop (it stopped 2.2 cm short of the plane), the
> `kept_to_cm` numbers below, and the glove-adapter registration, which produced a vanilla bare
> forearm at the wrist in game.

- **Decided:** 2026-11-25, by the user ("remove the palms from the OfficeSuite packages and make
  explicit where the palm begins"), scoped by them to `OfficeSuite`, `OfficeSuite_Head` and the
  native Hila override.
- **Decision:** `PackSpec.hands` is a mode, not a flag: `"own"` (the D55 build, kept for a future
  pack) or `"palm_cut"`. Both `OfficeSuite` and `OfficeSuite_Head` are `"palm_cut"`, and the native
  override inherits that body. The cut plane is defined on the PD2 rig and per side: **origin** =
  the `Hand` joint (`ARM_JOINTS`' wrist, the pivot the game animates), **axis** = the mean of the
  four knuckle bases (`Hand{Index,Middle,Ring,Pinky}1`) minus that joint, normalised, pointing from
  the wrist towards the fingers. A triangle goes if any of its vertices is distal to the plane,
  inside a 28 cm radius of the axis (the radius is what stops the half-space from also cutting the
  legs — see D55's dead end), and the rim is capped. On the 2B rig that axis is **3.98°** off the
  forearm axis: that wedge is the heel of the hand, i.e. exactly the geometry a wrist-plane cut
  leaves behind. The plane, the margin, the removed triangle count, the rim cap count, the vertices
  removed per bone and how far short of the plane the shipped mesh now ends are all written into
  `BUILD_INFO.json` under `palm_cut` (per side: origin cm, axis, `deg_from_forearm`, `kept_to_cm`).
- **Why the palm line and not the wrist joint:** the user's earlier complaint (D55) was the vanilla
  blue glove showing under a bare cuff rim. Cutting at the wrist joint leaves the palm's own heel
  on the sleeve, so the sleeve end is neither a cuff nor a hand; cutting where the palm begins makes
  the sleeve end exactly a sleeve, and the heister's own glove — which the game sizes to a hand —
  covers the capped rim. It also gets the outfit's bracelet and cuff back to being jewellery rather
  than part of a modelled hand.
- **Why the register flips back to the adapter:** with no hands in the mesh, the pack needs the
  `_glove_adapter.lua` hook (`default_glove_id`, `hands = false`) that gives the heister the stock
  hands and changeable gloves, which is the opposite of D58's `_own_hands.lua`. `registration.own_hands`
  is `false` and `registration.glove_adapter` is `true` again, and the "never both" invariant covers
  this direction too.
- **The Hila override is a replacement, not a LAS pack,** so it has no hook to flip: it keeps Hila's
  stock `g_hands` drawable, its node enabled in both `.object` files, and its glove block in the
  unit model, all byte-identical to the game's. `build_hila_body_mod.py` no longer deletes that node
  or those sections, and the cuff tuck that D55 removed stays removed (with a capped rim inside a
  glove there is nothing to tuck).
- **Measured, not asserted:** the shipped `g_body` of both LAS packs has 31,577 vertices (61,347
  after the 5% slim); the cut removes 2,276 triangles and adds 25 rim-cap triangles; the removed
  vertices are dominated by `Left`/`RightHand` (209/211) and by every finger segment, with 17 per
  side on the forearm edge. What survives ends 2.22 cm (left) and 2.27 cm (right) **short** of the
  plane, because a triangle that straddles the crease goes with the palm; the cap closes the ring
  that is left. The Hila override's `g_body` carries the same cut, and Hila's own glove covers it.
- **Held to:** `tests/test_palm_cut.py` (the landmark is the `Hand` joint and the knuckle axis, the
  recorded plane is the rig's plane, both packs record `removed_tris`/`rim_cap_tris`/`kept_to_cm`,
  the shipped body has no vertex dominated by a hand bone and none distal to the plane, the Hila
  override carries the same cut with `g_hands` present and enabled);
  `tests/test_pd2_las.py::TestLasScaffold::test_officesuite_carries_the_alt_suits_and_cuts_the_palms`;
  `tests/test_pd2_las_invariants.py::test_whole_character_packs_bring_their_own_head`;
  `tests/test_hila_body_override.py` (the two models and two material configs are the only changed
  files, the glove block survives, the hands are absent from the body).
- **Rejected:** cutting at the wrist joint (D55's earlier geometry — leaves the palm heel and takes
  the bracelet); a bare half-space without the radius limit (it cuts the legs); retexturing Hila's
  glove mesh to skin, and Miranda's black gloves (offered under D55, not chosen); deleting Hila's
  glove drawable and letting the sleeves end bare.
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PackSpec.hands`, `_last_kept_cm`,
  `_cap_cut_rims`, `_dominant_bones`, the build loop's cut and its stray-bone guard),
  `tools/pd2-las/build_models.py` (`PALM_KNUCKLES`, `palm_planes`, `is_hand_bone`),
  `tools/pd2-las/tmc_las.py` (`cut_group_at_planes`, `cut_group_at_palm_bases`),
  `tools/build_hila_body_mod.py` (`GLOVE`, `_fit_unit`)
- **Status:** superseded in part by D60: the plane and the measured landmark hold, the whole-triangle
  drop and the `BUILD_INFO` numbers do not, and the glove-adapter registration was wrong in game (a
  vanilla bare-forearm piece at the wrist). `runtime_verified` stays `false` — the cut is checked
  offline (renders and the shipped bytes) only. The in-game checklist has the wrist and glove steps.

### D60 — The palm cut is made on the plane, and a handless outfit spawns no glove and no forearm

> **Restored by D70 (2026-11-25).** D62's extension and its D63/D65 reductions are reverted: the
> tracked packs cut on this plane again, with the registration as decided here.
>
> **Amended by D62 (2026-11-25).** The registration half stands unchanged: no glove adapter, no
> default glove, a chosen glove still spawns. What moves is where the cut sits — 4 cm *past* the palm
> line, inside the palm — because the game showed the capped end stopping short of the heister's glove
> cuff. The `clipped_to_cm: 0.0` / `kept_to_cm` / vertex-count numbers below describe the D60 bytes.

- **Decided:** 2026-11-25, by the user, after the first D59 build was seen in game: *"Forbid using
  the previous method. Go back to previous version. AND ONLY REMOVE the palm and fingers. So the
  standard skin should have no hands. You should remove exactly where palm begins. But choosing
  another gloves would give those gloves."*
- **What was wrong in game.** A third-person screenshot of the D59 build showed, from the sleeve
  down: bare forearm, then a salmon-pink band with a seam in it that the outfit does not have, then
  the black heister glove. That band is `hnd_forearms` — the vanilla *bare forearm* the glove
  adapter spawns to bridge a glove cuff and a short sleeve. It is a second, vanilla skin at the
  wrist, spawned by the `_glove_adapter.lua` hook D59 added, and no material or geometry of ours can
  hide it because it is drawn outside the outfit. The same screenshot also showed the cut itself
  leaving a ring: the D59 drop took a whole triangle as soon as one vertex was distal, so the sleeve
  stopped 2.22 cm (left) / 2.27 cm (right) short of the crease, i.e. the cut was near the palm line
  but not on it.
- **Decision, geometry:** the same plane as D59 (through the `Hand` joint, perpendicular to the palm,
  3.98° off the forearm axis, 28 cm radius), cut *on* the plane. `tmc_las.clip_group_at_planes`
  splits a straddling triangle where its edges cross, interpolates position, normal, UV and skin
  weights at the crossing, drops the distal part and leaves the proximal one. Crossing points are
  cached per *edge*, so neighbouring triangles share them and the rim stays one watertight loop,
  which is what lets the existing rim cap close it. `cut_group_at_planes` (whole-triangle drop) stays
  for the Christie builds, whose tracked bytes reproduce unchanged.
- **Decision, registration:** the packs go back to D58's `_own_hands.lua` and drop the adapter hook:
  `default_glove_id = false` and `body_replacement.hands = true`, so the game spawns no glove unit
  and hides the stock hands, and what the pack models is all there is on the arm. A glove the player
  picks by name still spawns and replaces the hands - that is the "choosing another gloves would give
  those gloves" half of the rule, and it is why the Hila override keeps its stock `g_hands` drawable
  and glove block: a chosen glove needs something to land on.
- **Why not keep the adapter off but still spawn a default glove:** it would put a vanilla glove
  hand on a pack whose whole point is that the outfit models no hands; "the standard skin should
  have no hands" is the default, not the fallback.
- **Measured, not asserted:** `BUILD_INFO.palm_cut` now records `exact: true`, `clipped_to_cm: 0.0`
  per side (the cut lands on the plane), `tris_split` 64 and `verts_added` 66 (crossing points that
  are shared between the triangles either side of an edge), `removed_tris` 2,276 and `rim_cap_tris`
  68. The shipped `g_body` has 31,643 vertices (61,479 after the 5% slim) - D59's 31,577 plus the 66
  the clip adds - and its most distal vertex is 0.76 cm (left) / 0.79 cm (right) **proximal** of the
  plane, which is the slim pulling the arm in towards its bones, not the cut: without the slim the
  number is 0.00.
- **Held to:** `tests/test_palm_cut.py` (the box test pins split-on-the-plane against
  drop-a-whole-face: crossing vertices exactly on the plane, one watertight rim loop, slice blocks
  intact; the pack tests pin `exact`/`clipped_to_cm`/`kept_to_cm` and that no hand bone survives);
  `tests/test_pd2_las.py::TestLasScaffold::test_officesuite_carries_the_alt_suits_and_cuts_the_palms`
  (vertex counts, `glove_adapter false`, `own_hands true`);
  `tests/test_pd2_las_invariants.py::test_whole_character_packs_bring_their_own_head` and
  `::test_own_hands_packs_never_draw_a_default_glove` (no adapter hook beside an own-hands hook, the
  hook's own body); `tests/test_glove_behavior_lua.py` (a chosen glove still spawns).
- **Rejected:** the glove adapter (the `hnd_forearms` band); a default glove unit on the handless
  outfit; keeping the whole-triangle drop and calling the 2.2 cm stop "the palm line"; adding a
  sleeve extension or a substitute wrist material to cover the seam - the user has rejected invented
  wrist geometry twice, and with the cut on the plane and no adapter there is nothing left to cover.
- **Source:** `tools/pd2-las/tmc_las.py` (`clip_group_at_planes`, `clip_group_at_palm_bases`,
  `_plane_distances`), `tools/pd2-las/build_honoko2_dae.py` (`registration`, the build loop,
  `_last_kept_cm`), `tools/pd2-las/las_outfit_pack.py` (`render_own_hands_lua`),
  `tools/render_mod_previews.py` (the sheets' captions).
- **Status:** holds; `runtime_verified` stays `false` - the D59 build is the one that was seen, and
  these bytes have not. The in-game checklist's hand step now asks for three things: no vanilla skin
  at the wrist, no glove by default, and the player's glove choice appearing when one is equipped.

### D62 — The palms are cut 4 cm past the palm line, so the arm ends inside the glove

> **Superseded by D70 (2026-11-25): the extension is reverted to 0 cm.** The plane, mechanism and
> measurements below remain the record of the D62 bytes; the tracked packs no longer use them.
>
> **Amended by D63 (2026-11-25): the extension is 1.5 cm, not 4.** Everything else here stands
> — the plane, the margin mechanism, `extend_cm` in the record, the no-adapter registration.
> The 4 cm number was answered by the game the same day: it put the palm through the glove. The
> `clipped_to_cm` / vertex-count numbers below describe those bytes.

- **Decided:** 2026-11-25, by the user, after looking at the D60 build in game: two wrist
  screenshots showing the capped end of the arm sitting in mid-air, above the heister's black glove
  cuff, with a gap between them. Their instruction: *"you need to extend forearms a bit"*.
- **What was wrong.** D60 cut exactly where the palm begins, which is the right *landmark* and the
  wrong *place for a glove*. A PD2 glove is modelled around a hand, so its cuff starts below the
  outline of one — the sleeve's cap and the glove's rim do not meet, and the arm visibly stops before
  the glove. The geometry was correct and the wrist was still broken.
- **Decision, geometry:** keep D60's plane (through the `Hand` joint, along the knuckle axis, 3.98°
  off the forearm, 28 cm radius) and push the cut `PALM_EXTEND_CM = 4.0` cm along its own normal,
  into the palm: `tmc_las.clip_group_at_palm_bases(..., margin=PALM_EXTEND_CM)` splits where the edges
  cross *that* plane, and the rim cap runs in a window of `margin − 1.5 .. margin + 0.5` cm. The arm
  therefore continues down into the glove instead of ending above it. `BUILD_INFO.palm_cut` records
  it twice: `margin_cm` (the plane the split used) and `extend_cm` (what the module asked for), both
  4.0, so a build cannot silently drift from the number in the source.
- **Why 4 cm.** It is under two thirds of a palm's length, so no finger geometry comes back and the
  cut stays inside hand territory; it overlaps a glove cuff by a centimetre or two at worst, i.e. the
  cap is hidden, not merely close; and it is short enough that the fist still reads as a fist under a
  glove made for a full hand. Nothing was added to the mesh — the same arm, cut later.
- **What the extension changes about the *bones*.** At 0 cm the cut took 17 forearm-dominated
  vertices per side along the sleeve rim; at 4 cm it takes none (the `ForeArm` entries are gone from
  `removed_bones`), because the whole cut is now inside the hand. What survives at the rim is
  `Hand` (152/153 vertices) and the thumb's base — the thenar, `Thumb1`, 15 vertices per side — which
  is the palm's own proximal few centimetres and is exactly what makes the end continuous with the
  wrist. The thumb's phalanges and every finger segment are still gone.
- **Measured, not asserted:** `BUILD_INFO.palm_cut` has `exact: true`, `margin_cm`/`extend_cm` 4.0,
  `clipped_to_cm` 4.0 per side, `kept_to_cm` 3.97 (left) and 3.99 (right), `tris_split` 76,
  `verts_added` 78, `removed_tris` 2,070 and `rim_cap_tris` 88. The shipped `g_body` has 31,804
  vertices (61,801 after the 5% slim). Packs: `OfficeSuite` 5,766,633 B, `OfficeSuite_Head`
  10,384,852 B, `OfficeSuite_Miranda_Romance_over_Hila` 14,855,124 B.
- **Held to:** `tests/test_palm_cut.py` (both packs record `margin_cm == extend_cm == 4.0`, the
  shipped mesh reaches 3.8–4.0 cm past the palm line and no further, the only hand-dominated
  vertices left are `Hand` and the thenar, and the Hila override carries the same body and cut);
  `tests/test_hila_body_override.py::test_the_outfits_hands_end_where_the_palm_begins` (the override's
  body reaches 3.8–4.0 cm into the palm, keeps `Hand` and the thenar, and no finger);
  `tests/test_pd2_las.py::TestLasScaffold::test_officesuite_carries_the_alt_suits_and_cuts_the_palms`
  (vertex counts and `clipped_to_cm`). D60's registration tests are untouched: an own-hands pack still
  draws no default glove and still has no adapter hook.
- **Rejected:** reverting to the D55 modelled hands or the D59 glove adapter to make the wrist meet
  the glove (both were rejected by the user once already); lengthening the sleeve or the cuff instead
  of the arm (that is invented wrist geometry, rejected twice); a smaller extension (2–3 cm still
  leaves the cap above the cuff); a per-arm margin (the two planes are mirrored, and the game's glove
  is the same on both hands).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PALM_EXTEND_CM`, the clip call, `_cap_cut_rims`,
  the `palm_cut` record), `tools/pd2-las/tmc_las.py` (`clip_group_at_palm_bases`'s `margin`),
  `tests/test_palm_cut.py`, `tests/test_pd2_las.py`.
- **Status:** holds; `runtime_verified` stays `false`. The D60 build is the one that was seen in game,
  and this is the answer to what it showed — the in-game checklist's wrist step now asks that the cap
  sit inside the glove with no gap above it, and re-cutting is measured against that, not against the
  crease.

### D63 — The extension is 1.5 cm: as far into the glove as its own geometry allows

> **Superseded by D70 (2026-11-25): the extension is reverted to 0 cm.** The glove measurements
> below still describe the glove in the references archive; the tracked packs cut on the crease.

- **Decided:** 2026-11-25, by the user, after looking at the D62 build in game. Two wrist
  screenshots, and three words: *"Too much."* The arm now reached the glove, but it also came out
  of it — the palm's surface showed through and around the black glove at the wrist.
- **Why 4 cm was too much, measured.** The glove the game draws is `g_hands`, and it is in the
  same rig space as this body (its `Hand` joint is at `[-45.98, 18.69, 124.47]`, the body's palm
  origin at `[-45.99, 18.70, 124.47]`). Measured along this body's palm axis, that glove **starts
  0.42 cm past the crease** and is **3.5 cm in radius at its rim**, widening to 4.0 at 2 cm and
  4.3 at 3 cm. This outfit's wrist is 3.46 cm in radius and its palm passes 4.4 cm at 2 cm and
  5.6 at 3. So the arm can be tucked in until the palm meets the glove's interior, and no
  further: at 4 cm the rim sat 3.5 cm inside the glove, in territory the glove does not have room
  for, and the surface came through it. Renders of the same body at 1.0, 1.5, 2.0 and 2.5 cm with
  the glove composited over it show the silhouette breaking between 1.5 and 2.0.
- **Decision:** `PALM_EXTEND_CM = 1.5`. That is a centimetre past the glove's rim after the slim,
  which is what closes the gap, and it is the largest whole step that stays inside the glove.
- **Measured, not asserted:** `palm_cut` has `margin_cm`/`extend_cm` 1.5, `clipped_to_cm` 1.5 per
  side, `kept_to_cm` 0.90 (left) and 0.83 (right) — the 5% slim pulls the arm's end back about
  half a centimetre here, which is why the shipped numbers are not 1.5 — `tris_split` 67,
  `verts_added` 69, `removed_tris` 2,224 and `rim_cap_tris` 71. Both are still past the glove's
  0.42 cm rim, so the cap is inside the glove. The shipped `g_body` has 31,674 vertices (61,541
  after the slim) and **no vertex dominated by a hand or finger bone at all**: 1.5 cm into the
  wrist is still arm territory, so D62's kept thenar is gone with the rest of the palm. Packs:
  `OfficeSuite` 5,739,451 B, `OfficeSuite_Head` 10,357,873 B,
  `OfficeSuite_Miranda_Romance_over_Hila` 14,830,470 B.
- **Held to:** `tests/test_palm_cut.py` (1.5 cm in the record, `kept_to_cm` between 0.6 and 1.5
  **and past the glove's 0.42 cm rim**, the mesh reaching 0.6–1.5 cm and no further, no
  hand-dominated vertex, the rim allowed to take a handful of forearm-dominated ones);
  `tests/test_pd2_las.py` (31,674 / 61,541 vertices, `clipped_to_cm` 1.5);
  `tests/test_hila_body_override.py` (the same cut on the override's body).
- **Rejected:** keeping 4 cm and shrinking the palm so it fits inside the glove (invented
  geometry at a place the user can see, and it would have to be tuned against a glove the pack
  does not ship); 2.0 cm (the render shows the palm through the glove); 1.0 cm and below (the
  slim pulls the mesh back to 0.27–0.33 cm, short of the glove's 0.42 cm rim — the D60 gap
  returns); a per-heister margin (every glove is authored on the same hands and the same rig).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PALM_EXTEND_CM` and the measurements in its
  comment), `tests/test_palm_cut.py`, `tests/test_hila_body_override.py`.
- **Status:** holds; `runtime_verified` stays `false`. D60 and D62 are what was seen in game; this
  is the third answer to the same wrist. The glove measurements above come from
  `references/npc_criminals_ecp_female.7z` (`g_hands`), which is the glove this rig draws, not a
  photograph of the user's session — so the in-game checklist still decides.

### D64 — The Arivus shave fills from grown beard, matched skin and real structure — no ring, no seam, no flat panel

- **Decided:** 2026-11-25, by the user: *"And improve Arivus more."* The evidence base is the
  offline portrait (`docs/renders/arivus/model/over-hoxton/`), which showed three things reading
  wrong on a clean-shaven ped: a **black crescent around each ear**, a **straight seam** down each
  side of the face and across the jaw, and a **flat, slightly too-bright lower face**.
- **Why they were there, measured on the source raster.** (1) The ear ellipses `(110,210,21,34)` /
  `(419,210,21,34)` are smaller than the painted sideburn over them, and the "ring" pass inpainted a
  band *around* the protected ellipse with `MaxFilter(9)` — so the beard between ellipse and cheek
  stayed dark on a flat skin field. (2) The Laplace relaxation ran only inside `y 130:356, x 128:400`
  and started from **one** median skin tone (`lum 146.8` against the chin's `98.5`), so it ended in a
  hard rectangle and the jaw came out as a single shade. (3) The mask stopped at the geometric
  U-shaped hairline while the painted beard edge is soft, which left a reddish stipple at 30–40%
  coverage across the jaw: the "5 o'clock shadow" a clean shave must not have.
- **Decision:** grow the mask along the beard, then fill it and give it skin.
  `shave_arivus_face` now (a) grows the geometric U through every pixel darker than **90%** of this
  raster's own skin level (`0.90 x 143.5`), limited to the face box and never through a protected
  feature, so the mask follows the stubble to where it fades and stops at the ear's lighter rim
  instead of at an ellipse; (b) relaxes a harmonic fill over that region from the clean skin ring
  around it; (c) matches the fill's level to the mean of that ring, **capped at ±15% gain** so it
  cannot invent shading; (d) adds the high-frequency structure of the raster's cleanest skin patch
  (forehead, mirrored on both axes before tiling so it does not repeat as a grid) at 1.10x; and
  (e) blends the result into the untouched raster over 2.5 px. Lips, nostrils, ears and eyebrows
  are pasted back byte for byte, and the lips are found by measurement, not by a box: the lip
  colour is `redness 52..64` against the moustache's `~35`, occupying `x 210..298, y 252..292`,
  so each column keeps the span from its top lip pixel to its bottom one — lips, mouth slit and
  corners together — with **no dilation**, because one pixel of dilation pasted a dark lip liner
  back on.
- **Measured, not asserted.** In the beard box (`y 250..340, x 145..385`, mouth excluded), pixels
  darker than 72% of skin fall from **73.0%** to **0.48%**. The jaw's high-pass structure is
  **6.40** against the clean cheek's **9.62** (0.67 of it, where before it was zero) and the
  untouched beard's 19.1. The seam check at the mask's bottom row (344) steps **no more than the
  rows inside the face**. The shaved raster is `1a4fa5b16ee25e58` and is identical across runs; the
  pack is **8,436,333 B**, `7056d2476ab5`.
- **Held to:** `tests/test_arivus_shave.py` — the source really is 73% dark in that box, less than
  2% is left after the shave, the jaw keeps 0.4–1.4 of the cheek's structure, the boundary row
  steps no more than twice the interior, the ears, brows and lips change by at most four pixels, the
  alpha channel and the 512x512 layout are untouched, and two runs are byte-identical.
- **Rejected:** the `MaxFilter(9)` ring around the protected ellipses (it rings the feature instead
  of covering the beard outside it); a relaxation confined to a smaller box (the seam moves, it does
  not go); one median tone for the whole U (that *is* the flat jaw); a colour flood fill from the
  mouth's centre (the chin beard matches the lips' redness and `lum 55..165`, so it leaked and
  pasted a goatee back); row-span fills through the mouth oval (they carried the under-lip stubble
  with them); dilating the lip mask (a one-pixel beard ring reads as a drawn outline around the
  mouth); and the closing/opening variants tried between them, which all trade a pale mouth for a
  dark one.
- **Source:** `tools/build_joy_head_mods.py` (`shave_arivus_face`, `ARIVUS_SKIN_PATCHES`,
  `ARIVUS_DETAIL_PATCH`), `tests/test_arivus_shave.py`,
  `docs/renders/arivus/model/over-hoxton/`.
- **Status:** holds offline only. `runtime_verified` stays `false`; the offline render is a software
  Z-buffer with diffuse textures and no lighting rig, so the checklist's Arivus step is what settles
  whether the shave reads as skin in game.

### D65 — The palm cut goes back to 1.25 cm: the arm's fattest half-centimetre was still in the glove's cuff

> **Superseded by D70 (2026-11-25): the extension is reverted to 0 cm.** Only the history below
> remains; the shipped body no longer carries the extra 1.25 cm of forearm.
>
- **Decided:** 2026-11-25, by the user, looking at `OfficeSuite_Head` in game (two first-person
  screenshots with the black FPS-gloves glove): *"pretty close, just need to cut a bit more."*
  The hand was gone and the cuff covered the wrist, but a wedge of skin still showed through the
  glove's cuff at the wrist bend.
- **Why.** D63's 1.5 cm kept a centimetre and a half of the palm, which is where the arm is still
  growing: 3.46 cm in radius at the crease, 4.0 at 1.25, 4.4 at 2.0. The glove's cuff is 3.5 cm at
  its rim and widens more slowly, so the last half-centimetre of the arm is the fattest part of it
  and the part that finds its way through the cuff. Cutting a little more takes that back.
- **Decision:** `PALM_EXTEND_CM = 1.25`.
- **Measured, not asserted:** `clipped_to_cm` 1.25 per side, `kept_to_cm` **0.61** (left) and
  **0.53** (right) after the 5% slim - both still past the glove's 0.42 cm rim, so D60's gap does
  not return - `tris_split` 68, `verts_added` 70, `removed_tris` 2,242, `rim_cap_tris` 74. The
  shipped `g_body` is 31,666 vertices (61,525 after the slim), still with no hand-dominated vertex.
  Packs: `OfficeSuite` 5,737,727 B `d9438879522d`, `OfficeSuite_Head` 10,356,127 B `b21084a4c8d3`,
  `OfficeSuite_Miranda_Romance_over_Hila` 14,828,794 B `77082170d623`.
- **Held to:** `tests/test_palm_cut.py` (1.25 in the record, `kept_to_cm` between 0.45 and 1.25
  **and past 0.42**, the mesh reaching 0.45–1.25 cm, no hand-dominated vertex);
  `tests/test_pd2_las.py` (31,666 / 61,525, `clipped_to_cm` 1.25);
  `tests/test_hila_body_override.py` (the same cut on the override's body).
- **Rejected:** 1.0 cm and below (the slim pulls the mesh back to 0.27–0.33 cm, short of the
  glove's 0.42 cm rim: D60's gap returns); going back to D63's 1.5 (that is the build the user is
  looking at); sliming the wrist itself (inventing geometry at the one place the user can see, and
  the outfit's arm is the donor's).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PALM_EXTEND_CM`), `tests/test_palm_cut.py`.
- **Status:** holds offline only; `runtime_verified` stays `false`. The next lever, if a wedge of
  skin is still visible, is the arm's radius at the cut rather than the cut's depth.

### D66 — The shave fills the beard, not the face

- **Decided:** 2026-11-25, by the user, from the in-game portrait: *"Arivus still need work on
  textures."* The face read washed out and flat, with a faint rectangle around it.
- **Why.** D64's mask grew from the beard through every pixel darker than 90% of this raster's own
  skin level. That raster's *whole face* is darker than its own skin level - cheeks, the nose's
  flank, the eye sockets - so the flood ran straight through the face and repainted all of it: the
  nose lost its shading, the cheeks their structure, and the growth's bounding box left a soft
  rectangle from temple to jaw. The fill itself was never the problem; the mask was.
- **Decision:** the growth is a **rim**, not a search: `dark` pixels only within 8 px
  (`MaxFilter(17)`) of the geometric beard - wider than the painted edge, far narrower than a
  cheek. Two consequences were then handled explicitly: (a) the hairs the ped paints onto the skin
  under the lower lip are reddish enough to pass the lip test and were being pasted back as a
  "soul patch", so below the mouth slit (`y > 276`) any pixel darker than 70% of skin is returned
  to the mask; (b) single hairs stranded by the rim limit are swept: inside the filled area (plus a
  2 px skirt), a pixel darker than 80% of the local fill becomes that fill.
- **Measured, not asserted:** the shave now changes 18.9% of the raster instead of 100% of the
  face, the nose and eye sockets keep their original shading, the chin's hair patch goes from
  luminance **94.3 to 123.4**, and the lips/upper-lip/slit pixels are unchanged (≤4). The pack is
  8,433,226 B `6b356c19e0d8`.
- **Held to:** `tests/test_arivus_shave.py` (beard gone, jaw structure, no seam, features intact,
  the chin patch brightened, alpha and layout untouched, reproducible).
- **Rejected:** keeping the face-wide growth and fixing the tone afterwards (the shading it
  destroys cannot be put back); protecting the whole mouth oval as D64 did (it pasted the hair
  under the lip on with it); a red-channel test to separate lip from chin hair (this raster's
  skin sits at redness 44–50 against the lips' 50–64 - too close to threshold).
- **Source:** `tools/build_joy_head_mods.py` (`shave_arivus_face`, `LIP_ROWS`),
  `tests/test_arivus_shave.py`.
- **Status:** holds offline only. Known and left alone: the hairline is the hair mesh's own alpha
  edge, which no texture here can soften, and the ped's painted skin carries compression mottling
  on the cheeks.

### D69 — Arivus: the shaved area takes the skin's chroma, not a new one

- **Decided:** 2026-11-25, by the user, from the offline portrait: *"Work more on Arivus texture - check
  renders."* D66 removed the beard, and the portrait still read as soot on the cheeks and jaw.
- **Why.** Two things were still in there. (1) The fill's chroma came from `ARIVUS_SKIN_PATCHES`, whose
  median is the *pale forehead* — (172, 134, 123) — while the clean skin the jaw meets is
  (148, 105, 90): a meter of red that reads as grey next to its neighbours. (2) The rim could only
  follow the painted edge, and the mirrored detail pass re-added the clean patch's grain at 1.1×, so
  what survived of the stubble read as dirt rather than as a shadow.
- **Decision:** the shaved area keeps its own luminance — every wrinkle, every shadow — and is pulled
  **68% of the way to this raster's own skin chroma**, measured from a ring of clean skin just outside
  the mask rather than from the whole-face patches. The level is then matched to that same ring
  (±10%), and the mask is feathered over 5 px rather than 2.5. The first attempt flattened the field
  instead and the result was worse: a grey, airbrushed rectangle against untouched skin, which the
  portrait showed immediately — so the flattening was reverted to this blend.
- **Measured, not asserted:** jaw patch luminance **64.8 ± 41.4 → 110.5 ± 6.1**, its redness
  **31.1 → 41.6** (the clean ring's own is ~40), and the shaved field's mean colour
  **(136.9, 101.1, 89.5)** against the jaw ring's measured **(148, 105, 90)** and the pale patch
  **(172, 132, 123)** the D66 code had been matching — one skin, not a patch, and nine points under
  the pale one rather than a flood of it. The lips, brows, nostrils and ears are pasted back verbatim.
- **Held to:** the twelve tests in `tests/test_arivus_shave.py` (beard gone, jaw structure, no seam,
  features intact, chin brighter than the beard, alpha and layout untouched, reproducible).
- **Rejected:** flattening the field to one tone (grey rectangle); keeping D66's whole-face skin median
  as the chroma (a shade cooler than the cheeks); a global blur (it takes the wrinkle structure with
  it).
- **Source:** `tools/build_joy_head_mods.py` (`shave_arivus_face`, the "one even skin field" pass).
- **Amended the same day, from the render.** Three follow-ons, each from looking at the sheet rather
  than at the numbers. (1) The blend is **faded** outward from the mask over ~9 px instead of stamped
  on a mask grown by `MaxFilter(9)`: the grown zone is binary, so it leaves a soft rectangle of its own
  — the same failure by another route. (2) The sideburn boxes (`xx 318..396`) stopped short of the ear,
  which left a strip of painted stubble in front of it; they now reach the ear (`318..414`, mirrored on
  the other side to `118`, `yy 140..344`) and rely on `protect` to stop at the ear's rim. (3) The dark
  band that is *still* in front of the ear on the 3/4 view is **not** texture: the ped's hair half of
  the atlas carries 5,952 triangles whose vertices reach down to z ≈ 169.5, i.e. modelled sideburn
  cards, and the shave only touches the painted beard. They stay — the user's rule for this pack is
  texture, not mesh.
- **Status:** holds offline; the in-game face check is still the user's call. Known and left alone: the
  hairline is the hair mesh's own alpha edge, the forehead's shadow band is the hair mesh's shadow, and
  the sideburn cards in front of the ears are geometry.

### D70 — The palm extensions are reverted: the cut is on the crease again

- **Decided:** 2026-11-25, by the user, from a first-person screenshot of
  `OfficeSuite_Head`: *"I want you to revert extensions, before 4 cm (D62)"*. The shot showed
  a wedge of bare arm on the far side of the white glove at the wrist; the D65 cut had left
  skin inside the cuff and it still read as skin over the glove.
- **Why.** D62 put the cut 4 cm past the palm line to close the gap D60 showed in game.
  D63 reduced that to 1.5 cm when the arm came through the glove, D65 to 1.25 cm when a
  wedge still showed. Each step kept some of the forearm's skin past the wrist crease, and
  the user's answer to all three is to keep none of it: return to D60's landmark and let
  the cut end where the palm begins.
- **Decision:** `PALM_EXTEND_CM = 0.0`. `clip_group_at_palm_bases` splits on the plane
  through the rig's `Hand` joint, perpendicular to the palm axis, and `_cap_cut_rims` caps
  the ring there. No new geometry, no adapter and no change to the registration: the packs
  still hide the stock hands and a glove the player picks is what puts hands on them
  (D58/D60). The Hila override inherits the same body and keeps its own `g_hands`.
- **Measured, not asserted:** the rebuild reproduces D60's cut on all three packs:
  `margin_cm`/`extend_cm` 0.0, `clipped_to_cm` 0.0 per side, `kept_to_cm` -0.76 (left) and
  -0.79 (right) after the 5% slim — the surface stops just *short* of the crease because
  the slim pulls it towards the bones — `tris_split` 64, `verts_added` 66,
  `removed_tris` 2,276, `rim_cap_tris` 68, and a shipped `g_body` of 31,643 vertices
  (61,479 after the slim). The cut removes both hands' fingers and a handful of
  forearm-dominated rim vertices; no hand- or finger-dominated vertex survives.
- **Held to:** `tests/test_palm_cut.py` (0.0 in the record, the clip on the plane, the
  shipped mesh at or proximal of the crease, no hand-dominated vertex),
  `tests/test_pd2_las.py` (the body and slim vertex counts, `clipped_to_cm` 0.0),
  `tests/test_hila_body_override.py` (the same cut on the override's body).
- **Rejected:** keeping any positive extension, including D65's 1.25 cm (the reported
  wedge); shrinking the arm's radius to fit a glove the pack does not ship; changing the
  registration or spawning a glove by default (D58/D60).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`PALM_EXTEND_CM`),
  `tools/pd2-las/tmc_las.py`, `tests/test_palm_cut.py`, `tests/test_hila_body_override.py`.
- **Status:** holds offline only; `runtime_verified` stays `false`. The D62 and D65 builds
  are the ones that were seen in game, these bytes have not been. The D60 gap that
  motivated D62 is the known trade-off of this choice; the wrist step of the in-game
  checklist records what to look for now.

### D72 — Arivus: the beard is found, the rectangle and the collar gap are gone

- **Renumbered:** drafted as D70 on the parallel branch; main uses D70 for the palm
  reversion and D71 for the character VO packs.

- **Decided:** 2026-11-25, by the user: *"I want you to improve Arivus head mod. Check renders for
  mistakes."* The compiled-portrait sheet was the evidence. Three mistakes were visible in it: a
  dark rectangular field over the lower face with its top edge across the cheeks, a painted dark
  strip in front of each ear, and a strip of skin with a jagged top edge showing through the back
  of Old Hoxton's collar. A fourth showed up only in the atlas: pale blobs beside the nose and a
  straight inpaint edge at each temple.
- **Why.** (1) D64's "geometric U" is not the beard's outline: its anchors run from `(135, 148)`
  diagonally to the moustache at `y ≈ 235`, and the sideburn boxes were 88 px wide (`118..206`,
  `318..414`, `y 140..344`). Between them they masked the clean cheeks, eye corners and nose bridge;
  the feature ring dilated another 8 px over that. Feathering 9 px cannot hide a mask that big, so the
  face came out as one rectangle under a pale forehead. (2) The ear ellipses (`cx 110/419`, `rx 21`)
  covered the painted hairs in front of the ears, so those hairs were pasted back byte for byte.
  (3) The neck is cut at `z ≈ 159.4` cm; from behind, the suit's collar rim has an opening through
  which the *front* of that neck was visible as skin with a jagged top.
- **Decision:** stop drawing the beard by hand. `shave_arivus_face` now seeds on the raster's own
  dark hairs (`lum < 0.70 × skin`) and floods through the softer stubble (`0.86 × skin` on the jaw,
  a tighter `0.78 × skin` at the temples), **only inside the zone a beard can occupy** — the lower
  face and narrow strips in front of the ears. A close/open pass bridges the gaps between hair
  strokes, the feature ring is confined to that zone, and only the cheek-facing edge of each ear
  ellipse is given up: ear pixels are kept by their pink chroma (redness ~37..49) while the darker,
  low-redness hairs overlapping the ellipse are inpainted. The two dark ticks the lip column-span
  used to protect at the mouth's corners are given back too, without touching the central slit.
  For the collar, the extracted neck's cut edge is lowered 6 cm with a smooth fade out by `z = 166`,
  then the neck below `z = 168` is shortened 4 cm so no surface sits inside the back opening while
  the throat still reaches the front of the collar. Face and hair vertices are untouched.
- **Measured, not asserted:** in the beard box (mouth excluded) pixels under 72% of skin fall from
  **73% to 1.1%**, and the hair strokes' high-pass energy from **18.2 to 7.2**. The eyes and nose
  bridge are byte-identical to the source; the jaw fill goes from **(91, 62, 52)** to
  **(152, 110, 95)**, i.e. skin at the level of the cheeks it meets. The shaved raster is
  `9083aa578e2eb6ac`; the pack is **8,429,027 B**, `ad4cb8afafdc` (was 8,420,283 B, `55cc0fc55b35`).
  In all three shipped models the head's lowest vertex is now at **z ≈ 157.4 cm** and there is no
  back-half neck vertex below z 164 inside the collar opening, while ≥3 throat vertices remain
  below z 160 in front.
- **Held to:** `tests/test_arivus_shave.py` (16 tests: beard gone, jaw structure, no seam, features
  intact, the clean upper face repainted in <10% of any reference box, alpha and layout untouched,
  reproducible) and `tests/test_arivus_neck_fit.py` (the collar fit on the heist, menu and chill
  models). Sheets re-rendered with `--unified`.
- **Rejected:** widening the sideburn zone to `x 185/345` (a flood through the temple's own shadow
  left a *wider* straight edge); shrinking the ear ellipse (it erased the ear's inner detail along
  with the hair); clipping low neck triangles (the teeth survived in the triangles that straddled
  the opening); raising the neck on its own (it closed the back gap but opened one at the throat);
  raising the suit's collar mesh (a change to shared body geometry for a defect in the donated head).
- **Source:** `tools/build_joy_head_mods.py` (`shave_arivus_face`, `extract_arivus_part`),
  `tests/test_arivus_shave.py`, `tests/test_arivus_neck_fit.py`,
  `docs/renders/arivus/model/over-hoxton/`.
- **Status:** holds offline; the in-game face and collar checks in
  [`docs/pd2-las/in-game-checklist.md`](in-game-checklist.md) are still the user's call. Known and
  left alone: the hair cards' triangular shading and the hair mesh's alpha hairline are geometry,
  and this pack changes texture and neck fit only.


### D79 — Arivus: the neck is a neck again, and the head is skinned to its own palette

- **Decided:** 2026-11-26, by the user: *"What's with the neck of the Aivus head mod. Check renders"*,
  then *"Fix everything"*. The evidence was the tracked sheet: a hard angular line across the
  collarbones in the front and three-quarter panels, a short throat, and from behind either a strip
  of skin or a jagged patch depending on which build you looked at.
- **Three defects, not one.**
  1. **D72 squashed the neck.** `extract_arivus_part` pushed every vertex below `z 166` down by up to
     6 cm and lifted every vertex below `z 168` by up to 4 cm — with `z` re-evaluated *after* the
     first move — so a net −3.0 to −4.3 cm displacement turned a smoothstep into a shear. That
     squashed ~10 cm of neck into half its height, kinked it at z 166–168 (the crease across the
     throat) and still left the ped's cut edge in the collar opening.
  2. **The cut is a V, and the collar only reaches the front of it.** The Random4 ped's neck ends at
     `z 159.4` across the throat but at `z ≈ 164.9` at the back, while the suit's collar rim tops out
     at `z ≈ 159.8–160.5`. From behind, the back of the V stands *above* the collar, and the
     opening looks straight into the neck — the skin band is the throat's own far wall, i.e.
     back-facing interior geometry, not a strip of the near surface.
  3. **The head weighed the wrong bones.** `bone_offset=1` assumed a palette beginning at `Hips`,
     but this drawable's `SkinBones` section lists exactly `[Spine2, Neck, Head]` (ids 40, 41, 42)
     with root 37. 4,595 of 4,596 vertices therefore carried `BLENDINDICES 3`, one past the end of a
     three-entry palette. D73's GLB exporter saw this and repaired it on its own copy; the shipped
     pack was untouched, and no render can see it because bind-pose cancels the skinning matrices.
- **Decision:** leave the ped where it lands and close the neck from below.
  - `bone_offset=0`, so every vertex indexes a palette slot that exists.
  - `push_neck_rim` drops the cut rim's vertices to `z 159.0`, at full weight from 60° either side of
    the back and fading to nothing across the throat, so the back of the V ends under the collar and
    the throat keeps its length. Only the neck's own ring is touched: the loop that also runs up the
    back of the head to `z 186` is split off first.
  - `extend_neck_into_collar` welds the extracted part (the extraction is triangle soup, so the rim
    only exists as an open edge after `deduplicate_mesh`), takes the connected boundary loop owning
    the neck's lowest vertex, and stitches one skirt ring: each rim vertex moves radially inward
    about the ped's neck axis `(0, 1)` to 0.35 of its own radius, down to `z 148.0`. Inward, not
    outward — the suit closes around the neck below the collar, so a skirt that widens pushes
    *through* it, while one that tucks goes inside.
- **Measured, not asserted.** A ray-parity test against the suit's own `g_body` (odd crossings along
  ±x and ±y, i.e. genuinely enclosed) says **23 of 23** skirt vertices are inside the suit on all
  three shipped models, and all four rendered views are clean. The ped's own neck height is back:
  the throat's front reaches `z 166` again instead of 163.4. The pack is **8,543,738 B**,
  `c1630f56289b` (was 8,540,550 B, `31127712ab92`).
- **Held to:** `tests/test_arivus_neck_fit.py` (12 tests, three models × four properties: no cut-rim
  edge above the collar, the skirt enclosed by the suit, the throat not squashed, every blend index
  inside the palette). All 12 pass on these bytes and **8 of them fail on the D72 bytes** — the neck
  test now measures what the renderer would show, not how many vertices sit at a given height, which
  is what let D72 regress quietly. `tests/test_arivus_glb_pack.py` asserts the GLB's skin has **3**
  joints and no repair warning; it said 4, which was the bug.
- **Rejected:** welding positions only (it merges the seam across two UV islands — the D72-era note in
  `HANDOFF.md`); clipping the low neck triangles (the teeth survive in the triangles that straddle
  the opening); widening the skirt outward (measured: 15% of columns always end outside the suit);
  dropping the skirt to `z 146.5` (the suit stops surrounding the neck at ~148, so the ring leaves
  its lower half in the open); rebuilding the three models with a taller neck (the donation has no
  more neck to give).
- **Source:** `tools/build_joy_head_mods.py` (`extract_arivus_part`, `push_neck_rim`,
  `neck_skirt_ring`, `extend_neck_into_collar`, `_neck_rim_loop`), `tests/test_arivus_neck_fit.py`,
  `tests/test_arivus_glb_pack.py`, `docs/renders/arivus/model/over-hoxton/`.
- **Status:** holds offline. Still not seen in game — the neck's motion under the `Neck`/`Head`
  bones and the way the game's own culling treats the skirt are the in-game checks in
  [`in-game-checklist.md`](in-game-checklist.md).

### D82 — The native Hila override is retired; `OfficeSuite_Head` carries the same body and head

- **Decided:** 2026-11-26, by the owner: *"You can delete `OfficeSuite_Miranda_Romance_over_Hila.zip`"*
- **Decision:** `dist/Miranda/OfficeSuite_Miranda_Romance_over_Hila.zip` is gone, with its sidecar, its
  table row, its `hila` make target, its `tasks.py` entry, its builder (`tools/build_hila_body_mod.py`)
  and its render. Tracked zips go from thirteen to twelve.
- **Why:** it was the only pack that combined OfficeSuite's body with the ME2 Romance head on Hila's
  own unit with no LAS, and both halves of that already ship: `OfficeSuite_Head` is the same body,
  the same palm cut (D70) and wrist pass (D75) and the same head as one registered `WHOLE_CHARACTER`
  unit, and `Miranda_Romance_over_Hila.zip` is the head on its own. What the retirement cost is the
  no-LAS install route, not any content.
- **The head donor moved with it, and provably changed nothing.** `OfficeSuite_Head` read its head from
  the retired pack. The two over-Hila replacements carry a byte-identical `g_head` `MODEL_DATA`
  payload (sha256[:16] `8125a6c6cb6066f7`), name the same `npc_criminal_ecp_female_head_df/_nm` and
  `_lashes_df` maps, and those four textures hash identically, so
  `tools/pd2-las/build_honoko2_dae.py` now reads `Miranda_Romance_over_Hila.zip`. Rebuilt from it,
  `OfficeSuite_Head` differs from its previous bytes in **one member and two lines** —
  `BUILD_INFO.json`'s `head.donor` and `head_donor` strings; all 28 other members are byte-identical.
- **What survives in code:** `las_head.read()` reports its donor as a parameter (`donor_name`) instead
  of a literal, so no report names a pack that is not there. The `heads` target no longer depends on a
  `hila` target; `honokodae_head` depends on `heads`, which is where its donor is built.
- **Kept:** the renders of the retired pack.
  `docs/renders/honoka/model/over-hila/officesuite_miranda_romance_over_hila_sheet.png` is deleted
  with the sheet that produced it, and that folder's README is now the record of what the pack was
  and why it went; dated records (`docs/audits/`, earlier MODLOG entries) keep the old name, as they
  keep every name the repository used at the time.
- **Rejected:** keeping the pack as an unmaintained second route (it would have kept a builder, a
  make target and a donor dependency alive for content `OfficeSuite_Head` already serves); deleting
  `Miranda_Romance_over_Hila.zip` too (it is the head donor, and a pack in its own right); rewriting
  the retired name out of dated documents.
- **Source:** `docs/pd2-las/ADD-A-PACK.md` §"Retire a pack"; `tools/pd2-las/{packs,status,fresh}.py`;
  `tools/pd2-las/Makefile`; `tools/build_honoko2_dae.py`; `tools/pd2-las/las_head.py`;
  `tests/test_one_implementation.py`.
- **Status:** superseded by D83: the pack it kept, `OfficeSuite_Head`, is retired too.

### D83 — The Romance line is retired, and the tracker chain that only it used

- **Decided:** 2026-11-26, by the owner: *"You can delete Miranda_Romance, … Miranda_Romance_over_Hila.zip
  and … OfficeSuite_Head.zip"*, choosing both Romance packs and confirming the head pack goes too.
- **Decision:** `dist/Miranda_Romance/Miranda_Romance_LAS.zip`, `dist/Miranda/Miranda_Romance_over_Hila.zip`
  and `dist/Miranda/OfficeSuite_Head.zip` are gone with everything that existed only to build, verify,
  render or document them: the `lawson` and `honokodae_head` make targets and their `tasks.py` entries,
  `tools/pd2-las/lawson-las.yml`, the Romance builder in `tools/build_joy_head_mods.py`, `las_head.py`,
  `tests/test_las_pack.py`, five render paths, and the Romance-only half of `tools/pd2-port/`
  (`build_las_pack.py`, `rig_target.py`, `las_model.py`, `preview_check.py`, `shade_check.py`,
  `check_guide_compliance.py`, `check_nm_convention.py`, `check_test_suite_mutations.py`). Tracked zips
  go from twelve to nine.
- **Why:** the owner asked for the packs to go. `Miranda_L4D2_LAS` is the LAS outfit the project ships,
  the ME2 Romance character has no LAS route left to serve, and `OfficeSuite_Head` existed to give the
  OfficeSuite body a head on its own — a route D82 had already reduced to a donor of the pack that is now
  gone as well.
- **What the head donor proved on its way out:** the `g_head` `MODEL_DATA` payload in
  `OfficeSuite_Head` and in `Miranda_Romance_over_Hila` was byte-identical (sha256[:16]
  `8125a6c6cb6066f7`) and their four head textures hashed identically, so D82's donor swap changed
  only two `BUILD_INFO.json` lines. Deleting both costs no content that is not also in
  `Miranda_L4D2_over_Hila` or `Miranda_L4D2_LAS`.
- **What survives:** `Miranda_L4D2_over_Hila` is the only over-Hila head and the only pack that carries
  the supplied `EYE_Diff.png`; `Miranda_L4D2_LAS` is the only LAS outfit. `tools/pd2-port/` keeps the
  archive reader (`dds.py`, `dmodel.py`, `me2_dae.py`), the link gate, the skip budget and the geometry
  check — `check_all.py` now runs on whatever pack it is pointed at, with no default. `status.py`'s
  `LAS_TARGETS` is `("build", "honokodae")`, one outfit.
- **Kept, as history:** `docs/audits/`, earlier `DECISIONS` and `MODLOG` entries and the two READMEs
  under `docs/renders/*/model/over-hila/` keep the names they were written with; live documents are
  rewritten to the nine packs. The retired sheets are in git at `5272168` (LAS, head) and `c26b990`
  (render tree before this change).
- **Rejected:** keeping `OfficeSuite_Head` as the head donor for a pack that no longer exists; keeping
  `pd2-port`'s Romance-shaped checks as a record (their subject was one pack, and the link gate, the skip
  budget and the geometry gate carry the checks that still apply); rewriting the retired names out of
  dated records.
- **Source:** `tools/pd2-las/{packs,status,dist_paths,fresh,tasks}.py`; `tools/pd2-las/Makefile`;
  `tools/render_mod_previews.py`; `tools/pd2-port/{README,STATUS}.md`; `docs/pd2-las/HANDOFF.md`;
  `tests/test_agent_docs.py`, `tests/test_pack_paths_resolve.py`.
- **Status:** holds; `dist/` is nine zips and every one of them rebuilds. D82 is superseded: neither the
  native override nor the pack that replaced it is tracked.

### D84 — The supplied eye reaches the outfit pack too, and the head pack is rebuilt from the picture it names

- **Decided:** 2026-11-28, by the user, who asked for "the eye texture of `Miranda_Lawson_VO_over_Hila_Stream.zip`"
  to be replaced with `references/textures/EYE_Diff.png`, and, told that pack is audio only, chose both
  Miranda packs.
- **Why the request could not be taken literally:** the stream pack is 699 Wwise `.stream` files, a
  `main.xml`, a `mod.txt` and a README, and nothing else (§7/§8 of `docs/pd2-voice-mod-install.md`). It has
  no unit and no texture, so a texture cannot replace anything in it. The two packs that do carry Miranda's
  eyes are the outfit (`Miranda_L4D2_LAS`) and the head over Hila (`Miranda_L4D2_over_Hila`).
- **What was found on the way:** the head pack's eye quadrant was **not** the tracked `EYE_Diff.png`. Its
  shipped `head_df` was built from an earlier repaint of the picture - smaller iris, no catchlight - while
  the builder reads the file as it is now, so `build_joy_head_mods` at `9614623` could no longer reproduce
  its own tracked zip, and `test_hila_packs_replace_the_ecp_unit_and_use_the_supplied_eye` was failing on
  the merged tree (mean |diff| 23.67 against the picture, where it allows under 4). Rebuilding the pack
  from the picture the builder names fixes both: the quadrant is now the 2.03 crop of it (mean |diff| 1.28,
  DXT5 between).
- **Decision, the outfit pack:** `Miranda_L4D2_LAS`'s `miranda_eyes.texture` is the supplied picture, not
  the eye drawn by `build_las`. `supplied_eye_values()` crops the picture and resizes the crop with the
  same Pillow call the head packs use (`load_hila_eye_texture`), so one picture reaches both packs through
  one resampler; `supplied_eye_texture()` makes its levels the same way as before (`mip_levels`,
  `eye_weights`). `EYE_ZOOM = 2.7` is measured, not chosen: the eyeball's own planar map
  (`u = -0.2834 x + 1.399`, `v = 0.283 z - 48.91` over the 3.17 cm sphere) draws the blue disc of the
  source's iris map (`miranda_eyes.vtf`, drawn by Source's `EyeRefract` shader) out to 0.205 of the
  texture, and the supplied picture's disc ends at 0.075, so 0.205 / 0.075 = 2.7 puts the supplied iris
  where the game's own was. `eye_weights` follows that disc, since it exists to keep the iris a small
  block still holds.
- **What it costs, measured:** by `mip_audit`, the pack's levels are closer to the picture they stand for
  than the drawn eye's were on every limit (level 0: colour mean 1.26 against 1.49, iris 0.06 against
  0.37; level 5: iris 2.90 against 4.56). The picture's sclera carries veins and shading where the drawn
  eye had a smooth field, so the per-texel colour limit is now missed from 128x128 down rather than
  64x64, and the iris limit at 16x16 and 4x4, where a texel is the rim or the pupil beside it; every other encoder
  that was tried misses the same levels, and `KNOWN_MISSES` says so exactly.
- **Retired with it:** `eye_values`, `draw_eye` and `eye_texture` in `build_las` - the drawing the pack no
  longer ships - with their docstrings' rounding argument, and the text in `eye_weights`, `mip_audit`,
  `tests/test_mip_audit.py` and `tests/test_determinism.py` that described judging that drawing. The gloss
  stays the drawn eye's three bands (4/8/10), so the audit's limits still say what they said. The drawing
  is in git history at `9614623`.
- **Carried by:** `references/textures/EYE_Diff.png` (already tracked, `README.md`), and the
  rebuilt `dist/Miranda_L4D2/Miranda_L4D2_LAS.zip` and `dist/Miranda/Miranda_L4D2_over_Hila.zip` with
  their sidecars.
- **Held to:** `tests/test_pd2_las.py::TestMirandaTextures::test_eye_keeps_a_blue_iris_at_every_size` (the
  shipped eye's levels are the picture's, iris still blue), `::test_hila_packs_replace_the_ecp_unit_and_use_the_supplied_eye`
  (the head quadrant is the picture), `tests/test_mip_audit.py` (every level against `LIMITS`, the misses
  exactly `KNOWN_MISSES`) and `tests/test_determinism.py` (the sampling is whole numbers from the picture,
  not drawn values).
- **Rejected:** putting a texture into the audio pack (it has nowhere to put one); leaving the head pack's
  stale quadrant alone because "it was already the supplied eye" (it was the supplied eye from an earlier
  repaint, and the builder no longer reproduced it); keeping `draw_eye` beside the new sampler (nothing
  would read it, and D33 deletes what is stale).
- **Source:** the user, 2026-11-27; `tools/pd2-las/build_las.py`, `tools/pd2-las/mip_audit.py`,
  `tools/build_joy_head_mods.py`; `README.md`; D41, D43.
- **Status:** holds; neither pack has been seen in game since, and `runtime_verified` stays false (D31).


### D85 — `OfficeSuite_over_Bunny` ships `OfficeSuite` as a native `mod_overrides` replacement of Hop to It (`bunny`)

> Update 2026-11-28: the asset replacement is unchanged, but the pack now includes a separately
> installed SuperBLT companion to suppress Bunny’s vanilla forearm adapter. The original no-Lua
> behavior described below is historical; see the in-game checklist for current installation.

- **Decided:** 2026-11-27, from the user's supplied `references/templates/ccmt_acc_bunny.7z` template and
  request for an `OfficeSuite` outfit replacement mod.
- **Decision:** `dist/Miranda/OfficeSuite_over_Bunny.zip` (`make -sC tools/pd2-las bunny`,
  `tools/pd2-las/build_bunny_body_mod.py`) packages the tracked `dist/Miranda/OfficeSuite.zip` body, shadow
  caster, first-person arms and menu icon over the vanilla **Hop to It** (`player_styles.bunny`,
  `units/pd2_dlc_ccmt/characters/ccmt_acc_bunny/`) outfit for installation directly under
  `PAYDAY 2\assets\mod_overrides\` with no SuperBLT, BeardLib or Legendary Armour Skins dependency.
- **Why all five TPP models + FPS arms must be patched together:** in vanilla PAYDAY 2 (`playerstyletweakdata.lua`),
  `self.player_styles.bunny` maps `characters_female` → `female_average`, `characters_female_big` →
  `female_fat`, `characters_male` → `male_average`, `characters_male_big` → `male_big`, and `ecp_male` →
  `male_fat`, and every one of those five `.model` files binds `shared_materials/ccmt_acc_bunny.material_config`
  (`mtr_body` → `units/pd2_dlc_ccmt/characters/ccmt_acc_bunny/acc_bunny_df` + `acc_bunny_nm`). Patching only
  `female_average` would make every male or big-rig heister equipping Hop to It sample the OfficeSuite atlas
  through vanilla bunny UVs. All five third-person `.model` files therefore receive the remapped single-atom
  `g_body` (`mtr_body`) and 2-weight `s_body` (`shadow_caster`) bound to each target `.model`'s own
  `Object3D` skeleton, while `ccmt_acc_fps_bunny_male.model` receives `fps_officesuite`'s `g_arms`
  (`mtr_fpsarms` → `acc_bunny_fps_df` + `acc_bunny_fps_nm`).
- **Atlas & FPS rig alignment:** vanilla `mtr_body` and `mtr_fpsarms` each bind one diffuse/normal pair, so
  `hila_texture_atlas.py` packs `OfficeSuite`'s six DXT5 tiles (`body`, `suit`, `panties`, `bra`, `shoes`,
  `jewelry`) into one 4096×2048 13-mip BC3 diffuse and normal atlas by copying compressed 4×4 blocks at
  levels 0–8 and decoding/re-encoding only the four coarsest mips (exact 0-RGB-diff texel identity across all
  six slices). In first person, `ccmt_acc_fps_bunny_male.model` holds `Hips` at `[0, 0, -59.9]` (with `Head`
  near the FPS camera origin and `g_arms` at world identity), a pure translation from the third-person / `fps_2b`
  bind pose (`[0, 5.33, 101.78]`); shifting `fps_officesuite`'s vertices by `Hips_bunny - Hips_source`
  preserves exact bone-local coordinates across every joint and keeps `g_arms` inside `co_box`. The BlackMarket
  icon at `guis/dlcs/ccmt/textures/pd2/blackmarket/icons/player_styles/bunny.texture` reuses
  `OfficeSuite`'s 256×256 BC3 `officesuite.texture` directly (identical format and dimensions to `bunny.dds`).
- **Gloves without Lua:** because a pure `mod_overrides` asset pack carries no Lua hooks (and skips `.unit`
  overrides per repository policy), equipping Hop to It with "Default" gloves spawns vanilla
  `suit_default_gloves.bunny = "heist_default"` and `hnd_forearms` (`glovestweakdata.lua`), whereas picking
  any dress/short glove in the BlackMarket Gloves tab pairs cleanly with the D70 palm cut and D75
  `ForeArmRoll` wrist twist inherited from `OfficeSuite.zip`.
- **Carried by:** `tools/pd2-las/build_bunny_body_mod.py`, `dist/Miranda/OfficeSuite_over_Bunny.zip` (+
  `.sha256`), `references/templates/ccmt_acc_bunny.7z`, and the preview sheets under
  `docs/renders/honoka/model/over-bunny/`.
- **Held to:** `tests/test_bunny_body_mod.py`, `tools/pd2-port/check_all.py --pack
  dist/Miranda/OfficeSuite_over_Bunny.zip`, and `fresh.py check`.
- **Source:** `references/templates/ccmt_acc_bunny.7z`, `tools/pd2-las/build_bunny_body_mod.py`,
  `tools/pd2-las/hila_texture_atlas.py`; D70, D75, D82.
- **Status:** holds; not yet seen in game (`runtime_verified: false`, D31).

### D86 — `Miranda_L4D2_over_Hila` leans forward onto the female heister neck and eyewear posture

> Update 2026-11-28: after the user reported clipping, a conservative continuous face and crown
> clearance trial follows the D86 transform. The original measurements below describe the prior
> build; the trial has not been validated against accessory meshes or in game.

- **Decided:** 2026-11-27, by the user ("fix the lawson head mod by tilting the head forward"), from two
  side-profile menu captures in the same Tailor Pack turtleneck coat and `a_head` sunglasses: vanilla Joy as
  the posture reference and Hila wearing `Miranda_L4D2_over_Hila` with green forward-tilt arrows from the
  collar base and a red chin-to-throat contour.
- **Diagnosis, measured:** L4D2 Zoey's source head stands upright (`Eye` centres at `(±3.05, 12.00, 174.72)`
  cm, `chin -> brow` `-0.42°`), whereas PAYDAY 2's female heister rig (`Joy`, `Hila`, `Sydney`) leans
  `Neck (0, 2.29, 159.33) -> Head (0, 5.33, 166.76)` forward by `+22.25°`, placing vanilla Joy's eyeballs at
  `(±3.1, 16.06, 174.79)` cm (`chin -> brow` `+4.42°`) and Hila's at `y ~ 16.43, z ~ 174.50` cm. Because
  `shape_neck_and_hair_for_suit_collar` previously pushed only the collar rim (`z < 162`) forward while
  leaving the head behind, Miranda's face sat ~4 cm behind the `a_head` sunglasses, her brow cleared the top
  of the frames, and her throat leaned **backwards** from `y = 10.18` cm (`z = 156.1`) to `y = 8.65` cm
  (`z = 162.2`) before jumping to the chin (`y = 14.84` cm).
- **Decision:** `build_l4d2_hila_head` (`for_suit=True`) applies an exact rigid forward posture transform
  (`rigid_l4d2_head_posture`, `+10.5°` pitch via rational half-angle `tan(5.25°) = 0.09188709102124269` so no
  `libm` `sin`/`cos` enters the build, mapping L4D2's recessed eyeball hemisphere centre `(12.00, 174.72)` cm
  — cornea apex `13.59` cm — to `(15.70, 173.80)` cm so Miranda's cornea apex lands at `y = 17.29` cm,
  strictly inside `[Joy 17.00, Hila 17.43]` cm behind `a_head` eyewear) to the face, eyes (after planar
  `project_me2_eye_uv_img` so iris UVs do not roll), mouth/teeth, 3D eyelashes, and all scalp/hair vertices
  at `z_raw >= 163.2` cm (below every `Face <-> Scalp` seam vertex at `z >= 163.49` cm, keeping all `65/65`
  seam vertices bit-exact welded). Across `z = 156.0..163.2` cm, `blend_l4d2_scalp_and_neck_posture`
  smoothsteps directly from the collar-shaped, skirted base (`p_skirted`) to `rigid(p_raw)` with a `+0.90` cm
  physical-height throat arch on the neck-skin island and a `1.55` cm lower-hair clearance so the side hair
  curtains sit behind the exposed throat profile, while keeping all collar-rim and skirt vertices at
  `z <= 156.0` cm untouched (`4,508` verts, `7,305` tris, `min_z = 142.98` cm, `0` of `114` rim edges exposed
  and `0.0 %` see-through over both `OfficeSuite.zip` and `Miranda_L4D2_LAS.zip`). Both heist and menu
  `g_head` meshes also switch to `tangents.tangent_frames` (`orthonormal_tangents=True`), eliminating the
  legacy `|U·V|` shear (`max |U·V| = 6.35e-8`). `Miranda_L4D2_LAS.zip`, `Geralt_over_Rust.zip`, and
  `Arivus_over_Hoxton.zip` are untouched.
- **Measured after the pass:** `cornea_max_y = 17.29` cm (Joy `17.00`, Hila `17.43`), `chin = (17.06, 165.69)`
  cm, `nose = (19.86, 169.78)` cm, `brow = (18.89, 176.56)` cm, `chin -> brow = +9.54°`, `lash mean = (17.22,
  173.47)` cm, and the exposed throat centreline rises monotonically `10.06 -> 10.42 -> 10.62 -> 10.97` cm
  from `z = 156.5` to `163.3` cm (`7,283,895` B, `e004ce8ee1ca`). Moving the jaw forward past `y = 9.5` cm
  also activates `compute_joy_head_weights`'s `jaw_lift` term so the chin and submental jaw lock `100 %` to
  `Head` under menu/heist animations.
- **Held to:** `tests/test_pd2_las.py::TestLasScaffold::test_l4d2_hila_head_is_tilted_forward_to_heister_posture`
  and `::test_neck_skirt_is_on_the_l4d2_head`; `neck_junction.py` (`0` exposed edges, `0.0 %` see-through).
- **Source:** the user, 2026-11-27; `tools/build_joy_head_mods.py`;
  `docs/renders/miranda/model/over-hila/miranda_l4d2_over_hila_sheet.png`;
  `docs/renders/miranda/model/over-hila/miranda_l4d2_over_hila_posture_before-after.png`;
  `docs/renders/overview/model/all_dist_mods_sheet.png`.
- **Status:** holds; the D84-era posture was seen in game on 2026-11-27 (driving this fix), and the rebuilt
  D86 bytes are offline-verified only (`runtime_verified` stays false, D31).

### D90 — Geralt's beard is a tracked pair of textures, and both the pack and the hand-out read it

- **Decided:** 2026-11-27, by the owner, who asked to "replace Geralt beard textures from references"
- **Renumbered:** D87 on the branch -> D90 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
  and, asked where the beard should come from, chose the tracked `references/textures/` files.
- **What was wrong:** `tools/extract_beard_textures.py` cut the beard out of the *built* pack,
  `dist/Geralt/Geralt_over_Rust.zip`, and ``tests/test_beard_textures.py`` held the two to each other.
  The pack is downstream of its sources, so the hand-out said nothing a second build could not change:
  the two `.dds` files committed on 2026-11-27 (`382f7a7b…`, `e72218a9…`) decode to a flat, fully
  transparent image, and the test was failing on the merged tree (``geralt_beard_df.dds is stale``).
- **Decision:** the beard's source is the port archive's own maps, `references/characters/Geralt.7z`'s
  `beard_d.vtf` / `beard_n.vtf` (1024x512). `tools/extract_beard_textures.py` reads them from the
  archive, keeps the VTF's coverage as a 0/255 cutout at the material's own `alpha_ref` threshold
  (`>= 12`, the builder's rule, not a 50 % cut - a 50 % cut erases 4.6 % of the beard's faint ends),
  packs the normal map with the builder's helper and its same Y flip, and writes PNG + DXT5 DDS.
  `build_geralt_rust_mod` now reads `references/textures/geralt_beard_{df,nm}.dds` instead of the VTF
  pair, so the texture handed out and the texture in the pack cannot drift apart.
- **Cost, measured:** the shipped beard quadrant changes by mean |diff| 0.16 of 255 (colour) and 0.02
  and 0.00 (normal green and alpha); the cutout is identical pixel for pixel. The difference is DXT5
  re-encoding of the same picture - the builder's own gain (0.90) and atlas alpha (24) are unchanged.
  `dist/Geralt/Geralt_over_Rust.zip` is rebuilt: 8,121,550 -> 8,120,780 bytes, `0dfb5806…` -> `20b26e81…`.
- **Held to:** `tests/test_beard_textures.py` (the tracked PNG/DDS are what the tool writes from the
  archive; the pack's quadrant is the tracked diffuse times the builder's gain, its normal the tracked
  normal, and it never loses a texel the tracked cutout draws).
- **Not verified:** nothing here has been seen in game; the beard is unchanged to the eye at 0.16/255.
- **Source:** the user, 2026-11-27; `tools/extract_beard_textures.py`, `tools/build_joy_head_mods.py`,
  `tests/test_beard_textures.py`, `README.md`.
- **Status:** holds.

### D91 — The Ada reference archive leaves the tree; 128 bytes of its icon header stay

- **Decided:** 2026-11-27, by the owner, who asked whether "Ada Wong over Joy" could be removed if it was
- **Renumbered:** D88 on the branch -> D91 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
  safe, and chose to try when told what still read it.
- **What still read it:** `ensure_ada_reference` unpacked the whole 11.7 MB archive for the head builder, and
  the builder used exactly one thing out of it: the first 128 bytes of
  `guis/dlcs/joy/textures/pd2/blackmarket/icons/characters/joy.texture`, used as the DDS header of the
  character icons the three head packs draw (an uncompressed BGRA8 128x128 header). Nothing else in the
  archive - its Joy model, its 24 textures - was touched by any code path.
- **Decision:** those 128 bytes are `references/textures/icon_header_128x128_bgra8.dds`, written once by
  `tools/extract_icon_header.py` (kept so the bytes can be re-derived, and tested against the archive while
  it existed in history); `build_joy_head_mods.make_character_icon_dds` reads the tracked header, and the
  archive is deleted. The three builders lose their `ada_root` parameter, which only ever reached the icon.
- **Held to:** with the archive moved out of the tree and `build/head-mods/` emptied, a full `heads` build
  wrote all three packs byte for byte as tracked - `Miranda_L4D2_over_Hila` and `Arivus_over_Hoxton`
  identical to their committed bytes, and `Geralt_over_Rust` identical to the bytes this same change rebuilt
  (`20b26e81…`, see D90). That is the proof, not a reading of the imports.
- **Not this:** the `2b.rar` question, answered separately (D92). Ada's model and textures are still in git
  history at `f54c41a` if a future pack wants the reference back.
- **Source:** the user, 2026-11-27; `tools/build_joy_head_mods.py`, `tools/extract_icon_header.py`,
  `README.md`, `docs/audits/2026-11-26-references-inventory.md`.
- **Status:** holds.

### D92 — The two 2B template models are tracked; the RAR is provenance, not a build step

- **Decided:** 2026-11-27, by the owner, told that freeing `2b.rar` meant committing the two
- **Renumbered:** D89 on the branch -> D92 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
  template models, and choosing to try it.
- **What the archive was for:** `references/templates/2b.rar` (6.3 MB, RAR5) is the working LAS pack
  the pipeline was modelled on. Every builder skins onto two files out of it - `2b.model` (3,897,376 B)
  and `fps_2b.model` (527,171 B) - and until today those were unpacked out of the archive at every
  fresh clone with `node-unrar-js`, i.e. node, npm and a pinned npm package stood between a clone and
  its first build. The extraction was also the one thing that could make a build depend on an
  unpacker's bytes rather than on a committed input.
- **Decision:** the two models are tracked in `references/templates/2b/` (D14 lets tracked game-derived
  inputs live under `references/`, and D74 lets them be committed), and `extract_2b.TEMPLATES` points at
  them, so `--templates` needs no argument and `tests/conftest.py` has no bootstrap. `extract_2b.py`
  keeps the archive as the provenance record it is - `main.xml`, the hook, the material configs, its two
  textures and the `ss.model` sidecar - and keeps `read_member()`, which reads any single member out of
  the archive with node-unrar-js for the diagnostics that still want one (`uv_check.py`'s `base_df.texture`).
  `recover_env.sh` checks the two tracked models instead of unpacking; CI runs
  `python tools/pd2-las/extract_2b.py --check` where it used to unpack.
- **Why the split and not a bigger commit:** the whole unit is 35 MB (the body atlas alone is 22 MB),
  and only the models are build inputs. The textures stay in the archive and are read out on demand.
- **Held to:** `tests/test_pd2_las_status.py::test_the_2b_templates_have_one_home_inside_the_repo`
  (the models are the tracked files, at the path `extract_2b` names), `tests/test_pd2_build_caches.py::
  test_the_tracked_models_are_what_the_archive_holds` (their sha256 against the archive's extraction),
  and `make -sC tools/pd2-las fresh` - the independent rebuild of every tracked pack, which is the
  statement that the tracked models are what the packs were made with.
- **Not this:** deleting `2b.rar`. It is the pack-shape contract D2 and D42 rest on, and the only place
  the 2B textures are.
- **Source:** the user, 2026-11-27; `tools/pd2-las/extract_2b.py`, `tools/pd2-las/build_models.py`,
  `tools/pd2-las/uv_check.py`, `tools/pd2-las/recover_env.sh`, `.github/workflows/test.yml`; D14, D15, D74.
- **Status:** holds.

### D96 — Geralt_over_Rust reads the supplied 1024x1024 face DDS pair as build inputs

- **Decided:** 2026-11-28, by the user (`fa06f5a` / PR #80 uploaded the edited `.dds` pair;
  *"Rebuild the Geralt head mod using the face textures in references."*)
- **What the supplied files are:** `references/textures/geralt_head_df.dds` and
  `references/textures/geralt_head_nm.dds` (each 1,048,704 B, single-level 1024x1024 DXT5,
  65,536 BC3 blocks with `c0 > c1`). Both repaint the lower face behind the 3D beard cards:
  `geralt_head_df.dds` paints crisp silver-white beard and moustache hair strands over the
  muddy grey stubble of `Geralt.7z`'s `geralt_head_bm.vtf`, and `geralt_head_nm.dds` adds
  matching tangent-space strand relief already in Diesel's packed normal layout
  (`R~255, G=Y+, B~0, A=X`).
- **Decision:** `build_joy_head_mods.build_geralt_rust_mod` reads `geralt_head_df.dds` and
  `geralt_head_nm.dds` directly into `[0:1024, 0:1024]` of `npc_criminal_wild_1_head_df.texture`
  and `npc_criminal_wild_1_head_nm.texture`:
  - level 0 of `head_df`'s face quadrant splices the supplied BC1 colour halves
    (`face_blocks[:, :, 8:16]`) verbatim with constant low-specular alpha `18`
    (`[18, 18, 0, 0, 0, 0, 0, 0]`), avoiding a second BC1 quantization pass while keeping the
    solid-half specular contract (`16 <= alpha <= 32`), and builds the mip chain with
    `encode_cutout_head_df_dds`;
  - `head_nm` reads `geralt_head_nm.dds` without re-flipping Y (it is already Y+ in green and
    X in alpha), clamps RGB-compressor bleed (`R=255, B=0`), and encodes the 2048x2048 normal
    atlas;
  - `geralt_head_{df,nm}.png` stay the unedited 2048x2048 VTF archive extracts (D94), and
    `tools/extract_face_textures.py` skips overwriting `references/textures/geralt_head_{df,nm}.dds`
    unless `--dds` is passed;
  - `render_geralt_beard_closeup` in `tools/render_mod_previews.py` switches `is_cut=True`
    (matching the `ALPHA_MASKED` shader on `g_head` and `render_heister_head_sheet`) so transparent
    hair/beard card backgrounds no longer occlude the underlying painted face strands.
- **Held to:** `tests/test_face_textures.py` (level-0 BC1 block equality on `head_df`, channel
  agreement on `head_nm`, loader validation, and `.dds` preservation in `extract_face_textures`),
  `tools/pd2-las/status.py` (`INPUTS`), and `make -sC tools/pd2-las green`
  (`dist/Geralt/Geralt_over_Rust.zip`: `8,208,044` B, sha256 `48f4a5bc43aa…`; the Miranda and
  Arivus head packs remain byte-identical).
- **Source:** PR #80 (`fa06f5a`), `tools/build_joy_head_mods.py`, `tools/extract_face_textures.py`,
  `tools/render_mod_previews.py`, `tests/test_face_textures.py`; D90, D93, D94.
- **Status:** holds; runtime_verified false until seen in game.

### D97 — Arivus v2 ships the owner's Blender scene as a second head pack

- **Decided:** 2026-11-28, by the user: *"Make Arivus v2 over Hoxton.zip"* from the tracked
  `references/templates/Arivus Head BLEND.7z`, and *"Re-save it in the repo"* for the scene itself.
- **Decision:** `Arivus_over_Hoxton_v2.zip` is its own pack, built by
  `tools/build_arivus_v2_mod.py` through `build_arivus_hoxton_mod` with the head handed in instead of
  cut from `Random4.dff`. The mesh comes from the tracked digest `references/arivus_v2/head_v2.json`,
  which `tools/pd2-las/arivus_v2_from_blend.py` wrote once from the scene. v1 stays exactly as it
  was: same builder, same bytes.
- **Why a second pack and not a replacement:** the scene is the owner's edit of the same head, and
  the edit is small. Against v1's shipped drawable it is 0.03 cm median, 0.26 cm p95, 0.68 cm max,
  with every move above z 168.6 cm (the crown and the back of the skull); the neck, the UVs and the
  weights are unchanged. Replacing v1 would have thrown away a pack that works for a change a player
  cannot see at gameplay distance. Shipping both lets the owner pick, and the v2 sheet shows the two
  side by side so the difference is visible before install.
- **What the pipeline had to learn, measured rather than assumed:** the scene's coordinates are
  already Diesel's (`(x, −z, y)·100` was wrong by the bbox, and its UVs need no `1−v` flip — pairing
  the corners with the shipped head matches them to 1.3e-8). The scene already carries v1's D79 neck
  skirt (22 vertices at z 148.001), so the builder gets `close_neck=False` instead of stitching a
  second one; and its corner normals are the scene's own, carried in the digest rather than derived
  from the triangles.
- **The scene is re-saved into the repo with Blender 4.2.23** (the version
  `docs/audits/2026-11-14-christie-rebuild-redo.md` pins), because the tracked file was saved by
  5.1 and 4.2 refuses it outright. Opening it in 5.x and saving does *not* fix that:
  `bpy.data.version` inherits the opened file's stamp, so the re-save still says 501 (measured).
  `tools/pd2-las/resave_arivus_blend.py` therefore dumps the scene's data with 5.0.1 and rebuilds it
  in a fresh 4.2 document — armature, pose, mesh, UVs, vertex groups, material nodes, packed images —
  copying every value, with no importer on the path. The rebuilt scene's evaluated mesh matches the
  original to 8e-6 cm, and the pack rebuilt from it is byte-identical to the one built before the
  re-save.
- **Held to:** `tests/test_arivus_v2.py` (22 tests) measures the digest, the archive's version stamp,
  the files that are v1's byte for byte, the topology and weights, the re-sculpt's size and height,
  and the neck ring's enclosure on all three models. The full suite and `make -sC tools/pd2-las green`
  pass; `status` reports the pack `tracked`.
- **Source:** the user, 2026-11-28; `references/templates/Arivus Head BLEND.7z`,
  `references/arivus_v2/head_v2.json`, `tools/build_arivus_v2_mod.py`.
- **Status:** holds.

### D98 — the Arivus atlas is the file, not the name, and both packs rebuild from one diffuse

- **Decided:** 2026-11-28, by the user: *"I want you to use references/textures/old_hoxton_head_df.dds
  and rebuild it."*
- **Decision:** `ARIVUS_DIFFUSE` reads `references/textures/old_hoxton_head_df.dds`, and v1 and v2
  both build from it. `status.py`'s INPUTS and the preview caption name the same file.
- **Why the name needed a decision at all.** The path has carried two different images. It was the
  *first* Arivus atlas edit, deleted on 2026-11-26 as superseded by `old_hoxton_head_df(1).dds`; it
  was then re-uploaded (commit `d33c035`) and `(1).dds` deleted in turn. So the surviving *name* is
  not the surviving *image*, and anyone reading the 2026-11-26 notes will assume the file is gone.
  The identity is the sha256 (`c1397b75…`, against the retouch's `c8dea3e9…`), which is what the
  builder comment and `README.md` now say.
- **What the new upload is, measured:** the same single-level 2048² BC3 layout and the same alpha
  cutout, byte-identical; 73,493 texels (1.75%) repainted inside one face box (x 171–851,
  y 328–734), max channel delta 42, and nothing outside the face cell touched — tidier than the
  retouch, which also moved 100 texels on two cell seams.
- **Why one diffuse and not two:** v2 reuses v1's nine non-model members byte for byte (D97), so a
  texture change is a change to both packs or to neither. Splitting the input would make v2's
  "same atlas" claim false for no gain.
- **Held to:** `tests/test_arivus_diffuse.py` pins the new base blocks inside the shipped pack, with
  the cutout mips regenerated over them; the changed members are exactly the three textures, and
  Miranda_L4D2_over_Hila and Geralt_over_Rust rebuild byte-identical. v1 is `a232ec137f0f`,
  8,540,877 B; v2 is `f300c551c411`, 8,510,982 B; the GLB export is `a5073995b52e`, 3,429,204 B.
- **Source:** the user, 2026-11-28; `references/textures/old_hoxton_head_df.dds`,
  `tools/build_joy_head_mods.py`, `README.md`.
- **Status:** holds.

### D101 — Retire Arivus v1 & GLB packs; fix three Diesel `.model` defects in `Arivus_over_Hoxton_v2`

- **Decided:** 2026-11-28, after the user reported a PAYDAY 2 (`1.0.0-159542`) startup crash with
  `Arivus_over_Hoxton_v2.zip` installed (`Access violation reading address 0x00000009fdddff08` on thread
  `Main` at `lib/setups/menusetup.lua:76`, `MenuSetup:load_packages()`) and requested retiring the old
  v1 Arivus pack, its Random4 `.dff` source archive, its v1 render sheet, and the standalone GLB pack
  while keeping the Arivus voice reference files (`references/voice/ARIVUS VOICE (PAYDAY 2).zip` and
  `voice_lines_vox/arivus/`).
- **Decision:** remove `dist/Arivus/Arivus_over_Hoxton.zip` (+ `.sha256`),
  `dist/Arivus/Arivus_Head_over_Old_Hoxton_GLB.zip` (+ `.sha256`),
  `references/characters/1581859199_135363.rar`, `tools/pd2-las/build_arivus_glb_pack.py`,
  `tools/pd2-las/rw_dff.py`, the `glb` make target, the v1 `Random4.dff` extraction and beard-shave code
  in `tools/build_joy_head_mods.py`, `tests/test_arivus_glb_pack.py`, `tests/test_arivus_shave.py`, and
  `docs/renders/arivus/model/over-hoxton/` (preserving the archived v1 `.glb` inside
  `references/templates/Arivus Head BLEND.7z` as provenance and test baseline), and rebuild
  `dist/Arivus/Arivus_over_Hoxton_v2.zip` with three Diesel `.model` fixes in
  `patch_female_heister_model` / `build_arivus_hoxton_mod`.
- **Why (measured on the shipped bytes):**
  1. **Hybrid `0xFFFFFFFF` / `DODB` v1 container crash (`menusetup.lua:76` `load_packages()`):**
     vanilla `npc_criminals_suit_1.model` and `npc_criminals_suit_menu_1.model` in
     `references/templates/npc_criminals_suit_1.7z` are cooked `DODB` v1 containers (`magic = 0x42444F44`,
     348 sections, 42 `GEOMETRY` sections) whose vertex channel headers use `DODB` v1 codes (`disk_type`
     `17, 19, 22, 23` and packed normal/tangent `item_size` `8, 9`). `dm.ModelFile.write()` always writes
     a legacy `0xFFFFFFFF` container header, and `patch_female_heister_model` only re-encoded the single
     patched `g_head_old_hoxton` `GEOMETRY` (`id=64`) while copying the other 41 `GEOMETRY` sections raw.
     At boot, Diesel's legacy `0xFFFFFFFF` reader parsed those `DODB` channel headers with its legacy
     stride table and faulted out of bounds during `MenuSetup:load_packages()`. Re-encoding every
     unpatched `dm.GEOMETRY` section via `dm.encode_geometry(..., dm.decode_geometry(s.payload))` when
     `model_bytes[:4] == b"DODB"` converts all 42 `GEOMETRY` sections to valid legacy channel headers
     (matching `build_bunny_body_mod.py`), while leaving already-legacy `0xFFFFFFFF` inputs
     (`Miranda_L4D2_over_Hila`, `Geralt_over_Rust`, `npc_criminals_suit_chill.model`) byte-identical.
  2. **Shared `MATERIAL_GROUP` (`id=29`) clobbering:** in `suit_1` and `suit_menu_1`,
     `g_head_old_hoxton` (`MODEL_DATA` `id=131`) shares `MATERIAL_GROUP` `id=29` (`[30, 31]` =
     `[mtr_hair, mtr_head]`) with 16 other drawables (`id=100` uses slot `0` `mtr_hair`; 15 other heads
     use slot `1` `mtr_head`). `patch_female_heister_model` had overwritten `id=29` in place to `[31]`
     and left `g_head_old_hoxton`'s atom at `material_id=0`, putting `material_id=1` out of bounds on all
     15 sibling head drawables and swapping `id=100` from `mtr_hair` to `mtr_head`. When a target
     `MATERIAL_GROUP` is referenced by multiple `MODEL_DATA` sections and already contains every wanted
     material ID, `patch_female_heister_model` now leaves the shared `MATERIAL_GROUP` untouched and
     remaps the patched drawable's `atom["material_id"]` to `existing_mats.index(wanted_mats[k])` (`1` in
     `suit_1`/`suit_menu_1`, `0` in `chill`'s private `matgroup=10102`).
  3. **Safe House (`npc_criminals_suit_chill.model`) `SkinBones` `bone_offset=1`:** `suit_1` and
     `suit_menu_1` bind `g_head_old_hoxton` to 3-bone `SkinBones` `id=304` (`[Spine2, Neck, Head]`,
     `bone_offset=0`), whereas `npc_criminals_suit_chill.model` binds `g_head_old_hoxton` to 4-bone
     `SkinBones` `id=10101` (`[Hips, Spine2, Neck, Head]`, `bone_offset=1`). Reusing the `bone_offset=0`
     payload in `chill` weighted the lower neck to `Hips` (slot `0`) and the crown to `Neck` (slot `2`).
     `build_arivus_hoxton_mod` now packs `chill` separately with `bone_offset=1`.
- **Held to:** `tests/test_arivus_v2.py` (including explicit regression tests for all three `.model`
  defects), `tests/test_arivus_neck_fit.py`, `tests/test_arivus_diffuse.py`, byte-for-byte preservation
  of `Miranda_L4D2_over_Hila.zip` and `Geralt_over_Rust.zip`, and `make -sC tools/pd2-las green`.
- **Source:** user crash logs (`2026-11-28`); `tools/build_joy_head_mods.py`,
  `tools/build_arivus_v2_mod.py`, `tools/pd2-las/diesel_model.py`.
- **Status:** holds (startup boot verified in-game by the user on 2026-11-28; head scale and landmark
  placement updated the same day in D102).

### D102 — Rescale `Arivus_over_Hoxton_v2` onto vanilla Old Hoxton's head and accessory envelope

- **Decided:** 2026-11-28, after the user verified in-game that the D101 build booted cleanly and
  supplied three BlackMarket screenshots (dealer visor front & side, aviator sunglasses three-quarter)
  reporting *"head is too small"*.
- **Decision:** keep `references/templates/Arivus Head BLEND.7z` and its lossless digest
  `references/arivus_v2/head_v2.json` unchanged, and apply `fit_positions_to_old_hoxton` in
  `tools/build_arivus_v2_mod.py` before packaging: a uniform `1.17x` similarity transform mapping eye
  reference `(0.12, 12.64, 176.10)` cm to vanilla `g_head_old_hoxton`'s eyeball midpoint
  `(0.00, 15.40, 174.54)` cm across the entire head (`orig_z >= 165.0` cm — chin, jaw, face, ears,
  skull, hair, and the owner's crown re-sculpt), blended via cubic `smoothstep` below the jawline
  (`NECK_BLEND_Z_CM = (160.2, 165.0)`, `SKIRT_BLEND_Z_CM = (148.5, 158.5)`, `COLLAR_X_TAPER = 0.92`)
  onto the suit collar and the 22-vertex D79 skirt ring at `z = 148.0` cm, with BlackMarket icon framing
  `z_center = 175.0, scale = 8.4`.
- **Why (measured against all 10 vanilla shared-suit male heads and the in-game screenshots):**
  1. `head_v2.json` inherited the legacy v1 `0.8325x` shrink (`1 / 1.2012`) plus an off-centre,
     recessed, high placement: ear-to-ear skin width was `15.09` cm vs vanilla Old Hoxton `18.28` cm
     (vanilla male range `17.62–19.58` cm), eyeball midpoint sat `2.76` cm behind and `1.56` cm above
     vanilla Old Hoxton (`(0.215, 12.64, 176.10)` vs `(0.00, 15.40, 174.54)`), nose tip sat at
     `(0.28, 16.55, 173.03)` vs `(0.00, 19.81, 170.91)`, and lowest chin sat at `z = 166.18` vs
     `162.45`, leaving `a_head`-parented hats/visors and sunglasses floating forward and wide around the
     head.
  2. At `HEAD_SCALE = 1.17` anchored on `(0.12, 12.64, 176.10) -> (0.00, 15.40, 174.54)`, ear-to-ear
     skin width is `17.65` cm (centred to `0.04` cm), visor-band width at `z in [178, 181]` is `17.71` cm
     (inside vanilla male `16.47–17.73` cm and the `~18.06` cm visor inner rim measured from the
     front screenshot), forehead visor `y` is `17.23` cm (matching vanilla Old Hoxton `17.16` and Dallas
     `17.23`), nose tip is `(-0.02, 19.98, 170.95)` (`0.18` cm from vanilla Old Hoxton), and lowest chin
     is `z = 162.58` (`0.13` cm from vanilla Old Hoxton).
  3. Below the jawline, continuing `z` uniformly down to the collar rim (`z = 154.5..155.4` cm) avoids
     any vertical throat compression while blending `(x, y)` keeps the front clavicle behind `g_body`'s
     tie knot (`y <= 9.95` cm vs `10.68` cm) and all 22 `z = 148.0` skirt vertices enclosed across
     `suit_1`, `suit_menu_1`, and `suit_chill`. Only IEEE-754 `+ - * /` and clamping enter (D26).
- **Held to:** `tests/test_arivus_v2.py::test_head_scale_and_landmarks_match_vanilla_old_hoxton`,
  `tests/test_arivus_neck_fit.py`, `tests/test_arivus_diffuse.py`, and `make -sC tools/pd2-las green`.
- **Source:** user in-game screenshots (`2026-11-28`); `tools/build_arivus_v2_mod.py`,
  `tools/build_joy_head_mods.py`, `references/templates/npc_criminals_suit_1.7z`.
- **Status:** holds; awaiting the user's in-game check of the rescaled `Arivus_over_Hoxton_v2.zip`.

### D104 — The L4D2 LAS pack is retired; its outfit is a build intermediate of the over-Hila head pack

- **Decided:** 2026-11-28, by the owner: *"delete LAS version of l4d2 but keep head replacement over
  Hila."* The same day's D103 retired the other LAS outfit, so both registered outfits are gone and
  both native head packs stay.
- **Decision:** `dist/Miranda_L4D2/Miranda_L4D2_LAS.zip` and its `.sha256` are gone with the row in
  `packs.py`, the `build` make target and `tasks.py` entry, the `fresh.py` builder, the `--out`
  promotion to `dist/`, the `Miranda_L4D2` folder in `dist_paths.py` (and the `Miranda_LAS.zip`
  builder alias), and `status.LAS_TARGETS`, which is empty now and deleted. The **outfit is not
  deleted**: `build_models.py` writes it to `build/pd2-las/Miranda_LAS.zip` (untracked, no sidecar),
  and `ensure_outfit()` builds it there when it is missing.
- **Why:** the pack was a BeardLib `LegendaryArmours.miranda` registration — a full-body LAS outfit
  and its first-person arms — and the owner does not want the LAS route at all. What is still wanted
  is `Miranda_L4D2_over_Hila.zip`, the head replacement, and that pack never reads the registration:
  it takes Miranda's face, head and hair out of the outfit's own models. So the outfit has to keep
  being built, and nothing else about it does.
- **Proved, not assumed:** from an empty `build/`, `build_models.py --no-previews` wrote
  `5,944,292 B`, sha256 `14485fcb…` — byte for byte the archive the retired pack carried — in 12 s,
  and `make -sC tools/pd2-las heads` on top of it rebuilt both head packs byte-identically
  (`fresh.py check --builders heads`: *same*). Retiring the pack therefore costs no shipped byte; it
  costs the LAS registration, which is the thing being retired.
- **What moves with it:** the sheets that depicted the pack (`01_Miranda_LAS`, `31_Miranda_LAS_fps`)
  stay as provenance and now read the outfit build through `miranda_outfit_zip()`; their captions say
  so. The overview grid loses the pack's cell (four model packs left). The dev tools whose default
  input was the pack (`audit_metrics.py --outfit`, `check_mesh_geometry.py`, `diagnose_mesh.py`,
  `mip_audit.py`, `neck_junction.py`, `uv_check.py`) point at `build/pd2-las/`, and `uv_check.py`
  builds it when the default is missing. `docs/pd2-las/in-game-checklist.md` marks its LAS install
  retired and points at the head pack instead.
- **Tests:** the suite reads the outfit through one `OUTFIT` constant per module and skips with *"the
  L4D2 outfit is a build intermediate (D104)"* when it is absent — the determinism, geometry, pack
  and invariant modules included, since all of them decode that outfit. The `test` job of
  `.github/workflows/test.yml` builds the outfit before pytest (12 s), because those modules carry
  enough of the coverage floor to matter: without it the suite reports 56.8 % against a 61 % floor,
  with it 61.2 % locally and more on CI (which also installs ffmpeg). `test_pd2_las`'s tracked-pack
  test became an "installable and self-consistent, no sidecar" test; `test_dist_layout` and
  `test_pack_inventory` assert the retired name raises in `dist_paths` and that no pack claims it;
  `test_one_implementation` compares the writer against the build.
- **Not this:** keeping the pack as an unmaintained second route (it is the thing being deleted);
  deleting the outfit build with it (the head pack is baked from it); teaching `heads` to read the
  L4D2 source archive directly (the outfit's retarget, palm/UV/eye passes are the model the head
  needs, and re-deriving them inside the head builder would be a second implementation of them).
- **Source:** `docs/pd2-las/ADD-A-PACK.md` §"Retire a pack"; `tools/pd2-las/{packs,tasks,fresh,status,
  dist_paths}.py`; `tools/pd2-las/build_models.py` (`ensure_outfit`); `tools/build_joy_head_mods.py`
  (`find_miranda_las_zip`); `tests/test_pd2_las_invariants.py`.
- **Status:** holds; the head pack over Hila is unchanged in bytes and is now the only shipped route
  to anything from the L4D2 port.

### D105 — The over-Hila head rises 1.25 cm on the neck and is squeezed into Hila's own silhouette

- **Decided:** 2026-11-28, after the second in-game report of the day on the same pack: *"Still not
  quite there yet. Maybe just a bit longer neck. But glasses don't sit right."* Two screenshots
  (`build/uploads-2026-11-28b/`) showed the aviator lenses centred below the pupils with the top rims
  cutting the brow, the temple arms vanishing into the hair curtain a centimetre past the hinge, and
  the chin sitting close to the collar.
- **Decision:** D100's front-envelope tuck stays exactly as it is. The two side-corridor floors are
  replaced, and the head group moves on the neck:
  1. **raise** — `raise_l4d2_head_on_neck` lifts every head-group vertex (face, scalp/neck sheet, hair,
     eyes, lashes, skirt) by `L4D2_HEAD_RAISE_CM = 1.25`, fading to nothing between z 177 and 184.
  2. **side squeeze** — in place of the floors, every surface wider than Hila's own measured **head+hair**
     silhouette (plus 5 mm) is compressed back to it, keeping a seventh of the excess
     (`L4D2_SIDE_SQUEEZE_KEEP = 0.15`, gate `|x| 7.0..7.6` so the face shell at 6.68 never moves,
     y `-0.5..15.5`, z `161..180`). The ceiling is floored at 8.6 cm only behind the jaw, where her
     head really does end (3.7 cm wide) and no curtain can be squeezed into it; in front of the ear
     her own profile rules.
- **Why the raise:** the eyewear is vanilla `a_head` on Hila's rig, and its lens centres were authored
  at her pupil height — her 3D lashes span z 173.53-175.45, Miranda's sat at 172.27-174.24, 1.23 cm
  lower. A rigid lift puts the pupils back on the lens centres and pulls 1.25 cm of the neck sheet out
  of the collar, which is the longer neck the owner asked for; the suit is untouched (`g_body` is
  byte-identical to vanilla Hila's, collar top z 165.66, and the skirt's lower rim still rides at
  144.23, 21 cm inside the torso). The crown fade keeps the D86 hat clearance where it was validated
  (crown z 188.18 unchanged) and shortens the skull by the same 1.25 cm, which a face sitting that low
  needed anyway.
- **Why the squeeze replaces the floors:** the D100 floors pushed the hair *outward* (9.45 at the
  temple, 10.6 at the jaw) to keep the arms under the sheets, and the screenshots show what that looks
  like: hair 11.75 cm wide at z 171 where Hila's own silhouette is 9.11, arms buried, frames reading as
  floating. Hila's silhouette is what her arms were authored around — the tip crosses open space
  because her head ends there. Now every cell in the arm band is within 6 mm of hers (temple 9.44 vs
  9.11, in front of the ear 7.28-7.58 vs 6.68-7.13), so the arms ride outside the hair as they do on
  her.
- **Measured, not assumed:** the front profile in the tuck corridor now tracks Hila's within ±0.3 cm
  from z 170 to 182 (was up to +0.5 clamped and +1.4 above the band); lashes 173.52-175.49 against her
  173.53-175.45; cornea max y 16.89 (D86's range), crown 188.18, chin->brow 7.45°, throat monotone
  from 157.25 to 164.75. Rebuild is byte-identical (`d73a8af9…`), `Geralt_over_Rust` unchanged
  (`48f4a5bc…`).
- **Not this:** moving or rescaling the eyewear (it is vanilla, and the pack ships no accessory); a
  uniform head scale (the face would lose its likeness — the lift and the squeeze only move what the
  accessories touch); deleting the hair in the arm band (the curtain is the hairstyle, the squeeze
  keeps its layering).
- **Held to:** `tests/test_miranda_accessory_fit.py` (squeeze + raise unit pins, the numeric-Jacobian
  normal check extended into the squeeze band), the posture pins (`tests/test_pd2_las.py`, probe
  windows moved up by `L4D2_HEAD_RAISE_CM`, skirt floor 144.23), the mask-pivot pin
  (`tests/test_render_rules.py`), and `make -sC tools/pd2-las green`.
- **Source:** the user's 2026-11-28 in-game screenshots (`build/uploads-2026-11-28b/`); measurement
  scripts `build/compare_heads.py`, `build/compare_feature_depth.py`, `build/probe_slab.py`.
- **Status:** holds; awaiting the user's in-game check of the rebuilt bytes.

### D106 — The hair keeps its squeezed silhouette, but the squeeze is relaxed before it ships

- **Decided:** 2026-11-28, on the owner's word for the D105 bytes — *"Good now fix hair."* The four
  screenshots (`build/uploads-2026-11-29/`, aviators and wayfarers) show the glasses seating correctly
  and the hair wrong: creased, plastered facets over both temples, a flap standing off the jaw, and a
  curtain that reads as flat cards pasted on the face.
- **Decision:** D105's raise and its side squeeze both stay — the silhouette the arms were checked
  against does not move. What changes is *how* the squeeze is applied:
  1. **relax the displacement field** — `relax_hair_clearance_creases` (`L4D2_HAIR_RELAX_ITERATIONS =
     16`, rate 0.6) takes the per-vertex lateral displacement the squeeze computed and averages it over
     the mesh edges *before* applying it. Vertices the warp did not move hold the field at zero, so the
     band's mean is preserved and only the jump between neighbours is removed. Normals of every vertex
     whose displacement moved more than 0.2 mm are blended half way to the relaxed sheet's geometric
     normal, so the shading follows the surface the warp actually produced instead of the slope of a
     map that was never rendered.
  2. **the map itself is unchanged** — `L4D2_SIDE_SQUEEZE_KEEP 0.15`, margin 0.15, gate `|x| 7.0..7.6`,
     y `-0.5..15.5`, z `161..180`, softness 0.3, one silhouette blur. D105's numbers are the ones the
     in-game glasses were accepted against, so D106 corrects the mesh, not the fit.
- **Why:** the clamped map's *slope* collapses to nearly zero at the ceiling, so vertices 2-4 cm apart
  in x end up 2-3 mm apart and the triangles between them fold. Measured against `d73a8af9…`, the D105
  pack carried **41 inverted and 117 >60° triangles** in the arm band, 11 triangles crushed below 15 %
  of their old area, with the first-percentile area ratio at 0.142 — all of it clustered in two patches
  at x ±7-9, y 6-14, z 162-178, which is exactly the crease and the flap in the screenshots. A
  parametric sweep (softness, gate, keep, blur) moved that count only between 3 and 40 and never
  reached a clean mesh at D105's silhouette; the relaxer does it without touching the fit.
- **Measured, not assumed:** the shipped pack now has **3 inverted and 24 >60° triangles**, a
  first-percentile area ratio of 0.24 and no triangle below 15 %; the silhouette moves by +0.09 cm in
  front of the ear (6.55 vs 6.46) and +0.30 cm over it (8.63 vs 8.33), both still inside the corridor
  D105 was accepted on. Against the seated `Glasses.7z` eyewear the head now stands *less* far outside
  the arms than the D105 bytes did in every model that has an arm at all (hearts +2.30 -> +1.61,
  groucho +2.12 -> +1.72, party_01 +1.50 -> +0.76, office +2.11 -> +1.21), so the fix does not spend
  the fit it was given. Rebuild is byte-identical (`b1af20e4…`), `Geralt_over_Rust` unchanged
  (`48f4a5bc…`).
- **Not this:** widening the hair back out for volume (that is the D100 floors again — the arms sit
  inside Hila's own silhouette, and every centimetre the curtain gains pushes the arm back under it);
  cutting the curtain out of the arm band (the arm rides on skin there because Hila has no hair there,
  but a cut bob leaves a hard edge and exposes the ear); a second, wider gate to soften the crease
  (measured: it trades flips for a wider silhouette, which is the one thing the pack may not spend);
  smoothing the blur passes instead (with the envelope cache reset per variant, 1/3/5/8 passes move
  the flop count by one or two triangles).
- **Held to:** `tests/test_miranda_accessory_fit.py` (the two new relaxer pins: an untouched sheet is
  byte-identical, and a folded sheet loses 25 % of its displacement jump without moving its mean or its
  outermost point), the D105 squeeze/raise pins unchanged, and `make -sC tools/pd2-las green`.
- **Source:** the owner's 2026-11-29 in-game screenshots (`build/uploads-2026-11-29/`); measurement
  scripts `build/hair_health.py`, `build/hair_sweep.py` and `build/arm_clearance.py` (both untracked
  build scripts).
- **Status:** shipped in the D106 bytes; awaiting the owner's in-game check.

### D107 — A contour on the masked Geralt head renders the head black; the build is reverted

- **Decided:** 2026-11-28, from the user's in-game screenshots of the attempted build: the whole head —
  face, hair and beard — draws unlit black in the lobby and in the menu still, while the sunglasses frame,
  the chain and the suit keep their materials.
- **What was tried:** the user reported no wall outline on the head and a bright speckled beard. The head
  is one atom on one material (face + cards), and that material was the render template of Bonnie's
  `mtr_hair`, so no contour pass could see it (all 20 vanilla `mtr_head` blocks in the tracked
  `Heister - FPS Gloves in TPS 2.zip` are `generic:CONTOUR:...:RL_PLAYERS` with both contour variables).
  The attempt added `CONTOUR` and `RL_PLAYERS` plus `contour_color` / `contour_opacity` to that material
  and turned the atlas' cutout quadrants from 0/24 into a 0/255 mask (0/24 sat only 1.9x above the 0.05
  cut, which speckles the strands under filtering).
- **What it says:** the texture is not the cause — the face quadrant's alpha was left at 18/28 and the
  face went black too — so the *material template* is. Every token added is attested, but only inside
  vanilla's full set: `npc_criminal_female_1`'s `mtr_hair_2` is `generic:ALPHA_MASKED:CONTOUR:
  DIFFUSE_TEXTURE:DOUBLE_SIDED:EXTERNAL_ALPHA_REF:NORMALMAP:OPACITY_TEXTURE:RL_PLAYERS:SIMPLE_TINT:
  SKINNED_3WEIGHTS`. The subset that leaves out `DOUBLE_SIDED`, `OPACITY_TEXTURE` and `SIMPLE_TINT` is not
  a permutation the game renders: it draws solid black, which is the failure the LAS guide warns about
  ("hand-combining keywords the game does not support yields black materials"). `CONTOUR` with
  `ALPHA_MASKED` being *possible* in shipped content does not make every subset of that combination valid.
- **Decision:** revert. `dist/Geralt/Geralt_over_Rust.zip` is the D96 bytes again (its size and sha256 are
  what `make -sC tools/pd2-las status` prints), the builder, the tests and the documents are back, and the
  revert commit is `1bc1d8f`. Two changes had been made at once; that is the cost of it, and the next
  attempt changes one thing.
- **The fix this rules in:** stop merging the face and the cards onto one material. Atom 0 `mtr_head`
  (face, teeth, eyes) takes vanilla's `generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:
  SKINNED_3WEIGHTS` with the two contour variables; atom 1 `mtr_hair` (hair, beard, lashes) takes Bonnie's
  masked template unchanged. The machinery exists and is used by `Miranda_L4D2_over_Hila` today
  (`_prepare_combined_head_arrays(single_atom=False)` + `patch_female_heister_model(hair_mat_name=...)`),
  so this is a geometry/material-group change to `build_geralt_rust_mod`, not a config experiment.
- **Not retried:** the 0/255 cutout alone. It was shipped together with the template change, so the
  screenshots cannot clear it, and the face going black with an untouched alpha says it was not the cause.
- **Held to:** the reverted suite (`1104 passed`) and `make -sC tools/pd2-las green`; every tracked zip
  rebuilds to its tracked bytes.
- **Source:** the user, 2026-11-28 (three in-game frames of the attempted build, then "revert back");
  `tools/build_joy_head_mods.py`, `references/templates/Heister - FPS Gloves in TPS 2.zip`.
- **Status:** reverted; the head still has no wall outline and the beard still has the 0/24 cutout, both
  open until the head is split.

### D108 — Geralt's head ships as vanilla's two-atom head pair, contoured shell plus masked cards

- **Decided:** 2026-11-29, the day after the D107 revert, on the user's instruction to render the pack and
  fix both symptoms again in one build. D107 established that a merged masked head material cannot carry
  a contour; this changes the *layout* instead of the keyword subset, and ships the atlas' cutout change
  with it because the two are now separable in a way they were not before (atom 0 is opaque, atom 1 is
  masked, and only atom 1 has an alpha test at all).
- **What changed in `dist/Geralt/Geralt_over_Rust.zip`:** `g_head`'s geometry is cut into two atoms on two
  materials instead of one — atom 0 is 7,529 triangles of face, teeth and eyes on `mtr_head`, atom 1 is
  26,172 triangles of hair, beard and lash cards on `mtr_hair`. The material group holds both, the model's
  custom hashlist names `mtr_hair`, and the skinbones section carries 3 maps over 6 objects. That is
  vanilla's own shape for this head: measured in the tracked
  `references/templates/Heister - FPS Gloves in TPS 2.zip`, `npc_criminal_bonnie(_menu).model`'s `g_head`
  is 2 atoms on 2 materials with 3 skinbones maps, and `npc_criminal_joy_1.model`'s is 3 atoms / 3
  materials / 4 maps. The rule is one map per atom plus one.
- **Decision:** ship it. Geralt's head is two atoms on vanilla's two head materials, with the contour on the shell only, and the card cutout at 0/255 in the same build — the outline and the speckled beard are two symptoms of one wrong layout (one masked material for everything), so they are fixed in one build and judged in one in-game session.
- **The materials:** `mtr_head` is `generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:
  SKINNED_3WEIGHTS` with `contour_color` and `contour_opacity` — the template all 20 vanilla `mtr_head`
  blocks in that template archive use, unchanged, not a combination invented here. `mtr_hair` is the
  masked template this pack shipped for its whole head until now
  (`generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS`, `alpha_ref`
  `0.05`), which is attested by the bank of screenshots of the earlier builds. Both read the same
  `npc_criminal_wild_1_head_{df,nm}` atlas and each atom samples its own quadrants.
- **The atlas:** the card quadrants (hair, beard, lashes) are a 0/255 mask again and mips keep a texel
  when at least a quarter of it is covered, written 255. The 0/24 that shipped was 1.9x above the 0.05
  cut, so any filter averaging more than 47 % background deleted strand texels — the bright speckled mass
  in the screenshots. The face quadrant stays solid (`18`, eyes `28`), which is why the shell's alpha is
  not the cause of anything.
- **Why this is not D107 repeated:** D107 added `CONTOUR`/`RL_PLAYERS` to the one material that also drew
  the face and the cards, which is a keyword subset the engine does not render (black head). Here the
  contour is on a material that is vanilla's, verbatim, and the cards are on their own material. The
  earlier merge existed only because the whole head was one atom; splitting the atom is the fix.
- **The render that showed it:** `docs/renders/geralt/model/over-rust/geralt_contour_sheet.png`
  (`.venv/bin/python tools/render_mod_previews.py --unified --only-contour`) — the sheet was removed with
  the retired Geralt line on 2026-11-29, git history keeps it — resolved every atom's
  material through the shipped `.material_config` and paints the two groups apart, in three panels:
  *before* (no `CONTOUR` on the head, so the pass sees the suit, the gloves and the bags and no head at
  all), *now* (the shell is in the pass, the 26,172 card triangles are not), and the head close up. The
  lit sheets are unchanged by the split and cannot show an outline, which is why this one exists.
- **And the render tree's own index:** [`docs/renders/overview/model/all_renders_sheet.png`](../renders/overview/model/all_renders_sheet.png)
  (`.venv/bin/python tools/render_mod_previews.py --only-all-renders`, written last in a
  run) is a contact sheet of every PNG tracked under `docs/renders/`, captioned with its path.
  It exists because the tree had grown to 53 images across a dozen projects with no single place to see
  them, and because a regenerate-everything run changes no bytes — the index is what makes the tree
  legible, not what proves a fix. It is derived output, not evidence about any pack.
- **The beard, separately:** still not settled. The tangent handedness across the card UVs
  (`cross(uvdir_u, uvdir_v) . n` is -0.159 on the hair, -0.088 on the beard, 0.000 on the lashes, with a
  50/50 sign split, against -0.852/-0.995/-0.916 on the face, teeth and eyes) is a real lighting defect
  and it is *not* fixed by this build. The cutout change removes the pin-holes; it does not make the
  strands lit coherently. One thing at a time: the outline and the speckling are what the user asked for
  in this build.
- **Held to:** the suite (`107 passed` on the three touched test files, then the full `make green`), the
  new `geralt_contour_sheet.png` in `UNIFIED_PATHS` (so the tracked-sheet rule still passes), and every
  other tracked zip rebuilding to its tracked bytes.
- **Source:** the user, 2026-11-29 (*"Render it and try to fix both again"*), on the D107 revert record;
  `tools/build_joy_head_mods.py`, `references/templates/Heister - FPS Gloves in TPS 2.zip`.
- **Status:** shipped in the tracked zip, **not seen in game**. The check is in
  [in-game-checklist.md](in-game-checklist.md): a heist, behind a wall, outline up the suit and onto the
  head, and the beard at the same moment.

### D109 — Geralt's beard ships darker than the supplied art, because it read as frost in game

- **Decided:** 2026-11-29, by the user, picking the second of four shading candidates the assistant
  rendered from the shipped bytes after the D108 build went in game.
- **What the screenshots showed:** D108 fixed what it was for — the head draws in the lobby and in a
  heist with face, hair, beard, sunglasses and suit all on their own materials, so the split head is
  confirmed in game and the beard is a continuous mass instead of a perforated one. What was left read
  as *frost*: dense white grains rather than hair.
- **What it is not:** the material. `mtr_hair` is Bonnie's masked template verbatim and the beard's
  normal map is the tracked D90 map passed through unchanged. A shading pass built for this question —
  per-pixel normals from the shipped map, tangent frame from the card UVs, alpha test at 0.05 — puts
  the normal map at about 7 % of the high-frequency energy of the beard region (Laplacian std 78.8 with
  it, 73.4 without), so dropping `NORMALMAP` would have bought almost nothing and cost the strand
  relief.
- **What it is:** the art's own brightness. The supplied beard diffuse is thin, dense strands at mean
  RGB 164 on transparency; PD2's `generic` material has no specular and nothing that shadows one strand
  against its neighbour, so the strands were driven to near 255 and the beard became the brightest thing
  on the character — white on white, with no dark separation to read as hair.
- **Decision:** keep the material and darken the quadrant. The builder already scaled it by 0.90 (and
  the hair card by 0.86, unchanged here); the beard becomes `BEARD_RGB_GAIN = 0.65`, which is 0.72 of
  the shipped value — the factor the user picked off the four-panel test (shipped / 0.72× / 0.72× warm /
  normal map off). Mean RGB in the shipped quadrant is now 104, against 148 before.
- **Why a gain and not a repaint:** the tracked `geralt_beard_df.dds` stays the source of truth and the
  repository's copy of it stays untouched; the gain is one constant in `build_geralt_rust_mod`, visible
  in the diff, and reverting it is one number. A repaint would have baked a colour choice into an input
  the hand-out reads.
- **Cost:** a darker beard is a judgement, not a measurement. It is the one change in this pack that
  rests on the user's eye rather than on an attested template or a byte-level fact, which is why it ships
  alone — nothing else changed with it.
- **Shows up offline:** unlike the material split, this one moves pixels. The beard close-up, the pack
  sheet and both overview sheets changed; the wall-outline sheet did not (it draws silhouettes, and the
  colour of the quadrant is not part of them).
- **Held to:** the beard test now asserts the pack's quadrant is the tracked diffuse times `0.65`, and
  `make -sC tools/pd2-las green` (12/12) plus every tracked zip rebuilding to its tracked bytes.
- **Source:** the user, 2026-11-29 (*"Do 2"*, on the four-panel shading test); in-game frames of the
  D108 build; `tools/build_joy_head_mods.py`, `references/textures/geralt_beard_df.dds`.
- **Status:** shipped in the tracked zip, **not seen in game**. The check is in
  [in-game-checklist.md](in-game-checklist.md).

### D110 — Every render is written into `docs/renders`; `build/` is not a render destination

- **Decided:** 2026-11-29, by the user: *"Since I can't see renders in /build I want all renders to be
  done in /docs in the future."* That is the whole argument — a render under `build/` is untracked, does
  not appear in the diff, and does not survive a workspace restore, so it is a render nobody can look at.
  Two of this pack's own decision aids (the four-panel beard shading test and the wall-outline before /
  after) had to be re-run because they had been written there.
- **What a render is, for this rule:** anything a tool draws from a pack, a source asset or a texture —
  sheets, comparisons, diagnostics — as opposed to `docs/media/` branding, `knowledge/**/media/` figures
  and `examples/` mod assets, which keep their own homes.
- **Decision:** every render — sheet, comparison or diagnostic — is written into `docs/renders/` and
  committed, and no tool defaults to a `build/` destination again.
- **What changed:** `tools/render_mod_previews.py` and `tools/pd2-las/render_honoka.py` now default to
  `docs/renders/<project>/model/...` (their `--unified` flag still parses and does nothing); the ad-hoc
  inspection tools — `uv_check.py`, `render_mesh_skeleton.py`, `elbow_before_after.py` — write into
  [`docs/renders/pd2-las/diagnostics/`](../renders/pd2-las/diagnostics/README.md), which is a new
  `diagnostics` ext in the render-tree schema and the only place a tool's scratch output may land;
  `--out` still overrides the root for a genuine one-off.
- **What it costs:** the tree now holds a diagnostics folder whose contents are not evidence about a
  shipped zip, which is why it carries its own batch README saying exactly that. It also means every
  re-render is visible in `git status` — which is the point: a sheet that does not change bytes still
  tells you the pack did not move, and a sheet that does change is now in the diff instead of in a
  directory nobody opens.
- **`build/` is not retired:** it remains the home of pack build trees, extraction caches and the
  `build/fresh` verification tree. It just no longer holds renders.
- **Held to:** `tests/test_render_rules.py` now fails if any render tool names a `build/` destination,
  if any tracked document tells a reader to look in `build/previews/`, `build/pd2-las/previews/` or
  `build/pd2-las/renders/`, or if `docs/renders/README.md` stops saying where renders go.
- **Source:** the user, 2026-11-29; `docs/renders/README.md`, `tests/test_render_rules.py`.
- **Status:** holds; every render from here is committed.

### D111 — The strand art carries the separation now: a levels remap on Rust's hair, an orthonormal tangent frame on his cards, a gated lift on Hila's

- **Decided:** 2026-11-29, on the user's ask (*"Fix hair and beard"*, five screenshots, the same day
  as D107–D110): the over-Hila bob reads as one flat black mass, the over-Rust hair as a bright
  sheet with no strand structure, and the beard as frost. Scope set with the user first: both packs'
  hair and Geralt's beard, in the shipped bytes; v2.a/v2.b out of scope (the screenshots are the v1
  look); the beard's colour question stays D109's (this build's beard tile is byte-identical to D109's).
- **What the measurements said:**
  - Rust's hair tile (the `mtr_hair` cutout) shipped at mean RGB [137.9, 137.8, 135.0] — the supplied
    strand art is nearly flat and bright (max-channel p1/p99 ≈ 33/192, median ≈ 163) and D108's flat
    `0.86` gain left it at 118–165: crests drove to near 255 under the game's key light with no dark
    trough between strands, i.e. a white sheet, hue a uniform grey (saturation max 17).
  - The basis those cards stored was sheared: `|U·V|` measured **max 0.195** (~11.3° from the
    orthonormal frame vanilla cards keep, |U·V| ≤ 1e-7), because `compute_tangents` never
    orthogonalised V against U — so the shader's binormal came from an inconsistent V on the strand,
    beard and lash cards. This is the tangent half of the "frost" alongside D109's brightness half.
  - Hila's strand art is authored crushed (max-channel p1/p50/p99 ≈ [21, 41, 82], mean ≈ 11–12),
    so in a pack whose head material has no specular term the whole bob rendered as one black mass.
- **Decision:** three coordinated changes, one build per pack.
  1. **Rust's hair tile carries a levels remap, not a flat gain** (`geralt_hair_levels` in
     `build_joy_head_mods.py`, replacing the `0.86`): the art's low anchor (30) maps onto 6 and its
     high anchor (195) onto 156 with a gamma 1.3 through the mids. One scalar per texel — hue ratios
     preserved exactly; troughs land far down while crests stay under 160; the tile now measures
     mean [117.5, 117.6, 115.4], p50 120, p99 150, saturation max 17 (the test gate allows 30).
     Cutout alpha is untouched ({0, 255}).
  2. **Rust's head now packs with `orthonormal_tangents=True`** — the same `tangents.tangent_frames`
     path the L4D2 head uses, with the handedness sign accumulated from the UV map per vertex.
     Measured on the shipped model: `|U|, |V| = 1` to ≤ 4.4e-8, `|N·U|, |N·V|, |U·V|` ≤ 7.2e-8
     (was max 0.195), per atom — the beard, strand and lash cards now get a consistent binormal
     and their strand normal relief reads as one direction instead of sparkle.
  3. **Hila's strand art carries a gated lift** (`lift_l4d2_hair`): gamma 0.62 on the normalised
     value wherever max-channel < 48, blended out by a cubic smoothstep across 48..110, so the teeth,
     the neck strip and the skin islands (all above the band) are untouched and the hair-to-neck
     boundary crosses no seam. One scalar per texel. Measured on the shipped atlas: `m < 48` texels
     mean 9.8 → 28.9; hair-upper mean 12.2 → 35.8, hair-mid 11.1 → 30.2, neck strip 93.7 → 99.3.
     The mouth-interior/teeth pocket (quadrant-local x 0–270, y 420–800) is authored near-black like
     the hair and is *not* strand art; an `exclude` box keeps it **byte-identical** to the previous
     bytes. The face, body and eye quadrants, and the whole alpha channel, are byte-identical.
- **Why a remap and not a repaint or a bigger flat gain:** the tracked source DDS stays the source
  of truth (the hand-out copy and the pack ship the same pixels); a levels remap is one visible
  constant set in the diff and is exactly revertable. A deeper flat gain (D109-style) cannot create
  trough/crest separation — it scales the already-bright sheet down, leaving it a grey sheet. A
  repaint would bake a judgement into an input the hand-out reads.
- **Bytes:** `dist/Geralt/Geralt_over_Rust.zip` → **8,206,781 B**, sha256 `1cc9abac44c5941c923552e195c8135cc4a2c98e4c3ebe407b4f21ebac76bb44` (model, menu model, head_df, icon changed; `head_nm` and the beard tile are byte-identical to D109's). `dist/Miranda/Miranda_L4D2_over_Hila.zip` → **7,322,681 B**, sha256 `d261420a26207314f3446c0e87725a5d9312699606164e5c621250e281787ea1` (head_df and the icon changed; model untouched — the L4D2 head was already on orthonormal frames). The Geralt v2 builder pin moves `fd92d279…` → `1cc9abac…`; v2.a/v2.b rebuild **byte-identical** to the tracked packs (`f3d12cbc…`, `e85057f3…`) and `GERALT_V2.md` names the new pin — their atlas is built from the No Beard NIF source, so this fix does **not** reach them; if the v2 hair is wanted in the same treatment, that is one more explicit decision.
- **Branch note:** the tracked v1 at the branch point was `fd92d279…` (8,197,315 B); the `48f4a5bc…`
  / 8,208,044 B figures still present in older MODLOG/DECISIONS text predate the PR #96 merge and
  were already stale there. This entry and `GERALT_V2.md` carry the figures that apply now.
- **Offline limits:** the offline renderer cannot reproduce PD2's `mtr_hair` specular path; it shows
  the strand separation now present in the diffuse and nothing about the game's highlight. The sheets
  regenerated: `geralt_over_rust_sheet.png`, `geralt_beard_closeup.png`, `geralt_beard_shading.png`,
  `miranda_l4d2_over_hila_sheet.png` (plus glasses, mask-attachment, posture-before-after, bunny-posed
  and both overview sheets, all of which draw the rebuilt heads). The user's in-game check is the gate.
- **Held to:** `tests/test_pd2_las.py` — the hair-tile saturation gate (≤ 30, measures 17), the
  cutout alpha gate ({0, 255}), the top-half alpha gate (∈ [16, 32]), the eye-quadrant gate, the
  orthonormal-basis gates; and the full suite: **1097 passed, 19 skipped**; `make -sC tools/pd2-las
  fresh` rebuilds both head packs to the tracked sidecars.
- **Source:** the user, 2026-11-29 (*"Fix hair and beard"*; scope settled in the same-day ask);
  `tools/build_joy_head_mods.py` (`geralt_hair_levels`, `lift_l4d2_hair`, `orthonormal_tangents=True`);
  in-game frames of the D108/D109 build.
- **Status:** superseded in part by D112 (the constants and Hila's curve), which landed the same day.

### D112 — D111 darkened too timidly and lifted too flatly: Rust's hair drops another ~35 %, the beard drops to 0.45, Hila's lift becomes a linear floor

- **Decided:** 2026-11-29, on the owner's in-game screenshots of the hair state (`build/uploads-2026-11-29c/`):
  *"Pretty bad."* Miranda's bob renders as glossy dark ribbons over a helmet of near-black (image shows
  lum ~12–22 on the crown); Geralt's hair renders near-white against a mid-dark face with the beard as
  silver grains — under the game's key light, D111's crest cap (156) was nowhere near tight enough.
- **Evidence note:** measured pixel statistics of the five screenshots match the pre-D111 bytes (Hila's
  hair at lum 12–22 is the crushed source art; the D111 build reads brighter), i.e. the round judged the
  PR #96 build, not PR #98 — but the direction is unambiguous either way and D112 is built to be visibly
  different from both.
- **Decision:** three coordinated constant changes in one rebuild, nothing else — Rust's hair levels
  drop (OUT_HI 156 → 108, gamma 1.3 → 1.35), the beard gain drops (0.65 → 0.45), and Hila's gamma
  compression lift is replaced by a linear floor remap (26..96, hard pivot, one scalar per texel).
  Rust's tangent frame (D111) and Hila's mouth-pocket/face/body/eye/alpha bytes are untouched.
- **What changed (one constant family per symptom, nothing else):**
  - **Rust hair levels** — `HAIR_LEVELS_OUT_LO` 6 → **4**, `HAIR_LEVELS_OUT_HI` 156 → **108**,
    `HAIR_LEVELS_GAMMA` 1.3 → **1.35**. The shipped tile is now mean [79.7, 80.2, 77.9], p1/p50/p99
    [4, 82, 105], saturation max 16 (gate ≤ 30).
  - **Rust beard gain** — `BEARD_RGB_GAIN` 0.65 → **0.45** (D109's frost verdict stands; the in-game
    captures of that build still read silver). Shipped beard quadrant mean 104 → **71.3**.
  - **Hila strand lift** — the D111 gamma-0.62 compression lift is replaced by a direct **linear floor
    remap**: texels with max channel ≤ `L4D2_HAIR_LIFT_PIVOT` (96) are mapped linearly into
    `L4D2_HAIR_LIFT_FLOOR` (26)..96 (contrast inside the strand range preserved, crush gone); everything
    above 96 is byte-identical. The mouth/teeth pocket keeps its byte-identical exclusion; face, body,
    eye quadrants and the entire alpha channel remain byte-identical to D106/D111 (all verified in the
    build log and by decode).
- **Bytes:** `Geralt_over_Rust.zip` → **8,112,391 B**, sha256 `37946e66a29e8c80bec221df2c10f2c4759e65c1da6517fafe9238d81fd87032` (icon, head_df; model identical to D111 — the tangent frame stays). `Miranda_L4D2_over_Hila.zip` → **7,308,027 B**, sha256 `b75f94bc12783ad138e7bc078c0ccf3ba1a39dccaad19976f2525fd84d622231` (icon, head_df; model identical to D106). Geralt v2 pin moved `1cc9abac…` → `37946e66…`; v2.a/v2.b rebuild byte-identical (`f3d12cbc…`, `e85057f3…`); `GERALT_V2.md` updated.
- **Still open, deliberately:** whether `generic`'s gloss lobe on the smooth card normals is the residual
  "wet" driver on Hila's hair (her `g_head` renders with `mtr_head`, no GSMA); the next lever, if the
  owner still sees ribbons, is the strand NM amplitude or a separate matte hair atom — both are larger
  steps and were not taken without a round of in-game evidence.
- **Source:** the user, 2026-11-29 ("*Pretty bad*", five in-game screenshots); D111's build and
  `tools/build_joy_head_mods.py`.
- **Status:** shipped in the tracked zips (PR #98 branch), **not seen in game**. The acceptance loop is
  the same two checklist sections; if the Hila strands now read too dark, raise `L4D2_HAIR_LIFT_FLOOR`;
  if Rust still blows out, lower `HAIR_LEVELS_OUT_HI`.

### D113 — The two XPS heads are one reader, one mapper, and two packs that differ only in their plans

- **Decided:** 2026-11-29, by the user: *"make another set of replacement mods. Geralt armor set over
  Rust. And Mirage Lawson Custom Outfit over Hila. Only heads"*
- **Decision:** `dist/Geralt/Geralt_Armor_over_Rust.zip` and `dist/Miranda/Miranda_Custom_over_Hila.zip`
  replace the target's `g_head` drawable and nothing else — no body, no outfit, no first-person arms,
  no voice. Both are built by one script, `tools/build_xps_head_mods.py`, from one reader
  (`tools/pd2-las/xps.py`), one mapper (`xps_import.py`), one tile table (`xps_head_atlas.py`) and two
  tables of which meshes are the head (`xps_head_plans.py`). A third XPS head is a plan entry, not a
  builder.
- **Why one builder:** the pack shape is fixed by the engine, not by the character — the target's
  `g_head` has two atoms (opaque `mtr_head`, masked cards), one material group and one atlas pair
  (`_head_df`/`_head_nm`). Everything character-specific is either geometry (which meshes, where they
  sit) or a name; both are data.
- **Why the mapper exists:** XPS bakes UV repeats into the coordinates and Y-up space, uses
  fixed-or-variable skin weights and winds clockwise. Each of those is a silent failure if a builder
  handles it locally: the eye mesh really does span u −1.6..2.4 (four copies of one image), so folding
  per triangle — measured exact for every triangle these scenes keep — is the difference between one
  pair of eyes and a striped band across the face.
- **The fit is measured on the eye pair, not on the crown.** Both shipped head packs put the eyeballs
  6.1 cm apart at z 174.9 with the midpoint at y 15.5; that is the landmark the player sees, and the
  two sources bracket it (Geralt's authoring is 6.62 cm, Miranda's 5.75). A skull-height fit gives 7.1 cm
  for Geralt and pushes the eyes to y 15.0 — visible as a wide-eyed stare — because the two scenes'
  heads are 33 cm and 30 cm tall before scaling. The resulting crown heights (185.8, 186.5) are printed
  and asserted as a *check*, not used as an input.
- **What the sources cost:** every scene-only map is repacked into the one atlas at 2048², so the face
  loses resolution against its 1024² original (Geralt's is already 1024², Miranda's 512² gains). Source
  specular maps are dropped: PD2 reads gloss from the diffuse alpha, as every shipped head pack does.
- **Miranda's mask-off hair is not collapsed again.** Hila's own `g_hair_mask_off/_on` are collapsed
  (they are her bob); the pack draws Miranda's hair and lashes as one masked atom over `mtr_hair`,
  because a third material would need a third atom for nothing and both are alpha-masked cards.
  `mtr_head` and `mtr_hair` are rewritten to read the atlas; the vanilla GSMA gloss map is dropped.
- **Not this:** merging the masked cards into the opaque atom (a contour on masked cards renders black,
  D107); one shared fit for both heads (the scales are 0.92 and 1.06); taking the source skin weights
  (three palette bones is all the target head has); shipping the source's red eye texture (the XPS
  author's red iris is not the character).
- **Source:** the user, 2026-11-29; `tools/pd2-las/{xps,xps_import,xps_head_atlas,xps_head_plans}.py`;
  `tools/build_xps_head_mods.py`; `tests/test_xps_heads.py`.
- **Status:** holds; awaiting the user's in-game check of the first build.

### D114 — Miranda's card art is lifted out of the crush and her lash fan is cut at vanilla's own coverage

- **Decided:** 2026-11-29, on the owner's in-game screenshots of the D113 build: *"С Лоусон относительно
  нормально. Волосы чрезмерно бликуют. А ресницы просто черные крылья."* In the same message the owner
  marked `Geralt_Armor_over_Rust` **done** — that pack is unchanged by this entry.
- **Decision:** two changes to `Miranda_Custom_over_Hila`'s atlas only; no geometry, no material template,
  no fit, and Geralt's pack untouched. (1) The hair and lash tiles are lifted out of the near-black crush
  they are authored in. (2) The lash tile is cut at 0.5 coverage instead of 0.25.
- **Why the glare:** the report named the source format — *"видимо, дело в том, что текстуры для их альфы и
  нормалей были в tga формате"* — and that is half right. The two card textures are the only 32-bit TGAs of
  the head (`HMF_HIR_PROMiranda_Diff Brown.tga`, `HMF_HED_PROMiranda_Lashes.tga`), but the format is not the
  fault: an independent hand-written 32-bit RLE TGA decode reproduces Pillow's RGBA arrays **byte for byte**
  on both files (`np.array_equal` true, all four channels). What the format *does* carry is a crushed
  albedo, and that is the fault: her hair diffuse never leaves 0..36 across the covered area (p50 6/4/3,
  p99 23/15/9), and her lash art is exactly `(0, 0, 0)` over the whole tile with the fan living in the
  alpha. A near-black albedo under a `generic` specular lobe has nothing to modulate but its highlight, so
  the highlight *is* the material — glossy black ribbons in game. The accepted packs bracket what the tile
  should read as: Geralt's hair tile sits at p50 74, the L4D2 bob at 151.
- **Why the wings:** at the 0.25 cutout threshold the lash fan keeps 0.302 of its tile, against 0.231 for
  vanilla Hila's own `lashes_df` (`≥ 64` of 255). The fan's authoring is a spray of soft strands (56.5 % of
  its covered texels are between 8 and 192), so a low threshold fills the gaps between strands and the cards
  draw as one solid shape. At 0.5 the same tile keeps 0.232 — vanilla's number to the thousandth.
- **The lift** is the over-Hila bob's, unchanged (`L4D2_HAIR_LIFT_FLOOR` 26 / `_PIVOT` 96, D112): one scalar
  per texel, `26..96` mapped linearly over texels at or below 96, everything above untouched, the alpha
  never touched. So both Hila heads now answer to one lever. The first attempt used `floor 40 / pivot 120`
  and was rejected on the render: it put the hair at p50 44 and the face read mid-brown, which is a colour
  change the report did not ask for. At 26/96 the hair lands at p50 30 and is still unmistakably black.
- **The lashes cannot be lifted**, because a multiplicative remap cannot move a texel that is exactly 0.
  They take `(16, 12, 8)` instead — vanilla's own lash albedo, read out of its shipped `lashes_df`, the
  darkest colour the game's own lashes carry.
- **What this is not:** a material change (vanilla's own `mtr_hair` for `old_hoxton`, `wolf` and `sokol` is
  the same `generic:ALPHA_MASKED:…EXTERNAL_ALPHA_REF…` this pack ships, so the template is not the glare);
  a normal-map change (her card normal measures more slope than Geralt's accepted one, 0.060 vs 0.042 at
  p50); a `GSMA`/specular-slot change (adding a slot is a bigger step and needs its own in-game round); a
  repaint of the source (the lift scales the authored strand separation up, it does not invent one); or a
  change to Geralt's pack, which is done.
- **Held to:** `tests/test_xps_heads.py` — the lash fan keeps 0.20..0.26 coverage and beats the 0.25 cut by
  more than 0.05; the hair stays in 18..45 at p50 and below 80 at p99; the lash colours are exactly
  `[[16, 12, 8]]`; the cutout alpha is unchanged. Both packs still rebuild byte for byte.
- **Source:** the user, 2026-11-29 (the screenshots and the TGA note); `tools/build_xps_head_mods.py`
  (`lift_crushed_art`, `dress_cards`, `_diffuse_atlas`), `tools/pd2-las/xps_head_atlas.py`
  (`cutout_coverage` per tile), `tools/pd2-las/xps_head_plans.py` (`card_art`, `cutout_coverage`).
- **Status:** shipped in `Miranda_Custom_over_Hila.zip` (`2855b5a4…`); **not seen in game**. If the hair now
  reads too light, lower `card_art["hair"]["floor"]`; if it still glares, the next lever is the strand
  normal amplitude or a specular-slot decision, not a further albedo lift.

## Voice lines and the stream packs

### D61 — Only the id-keyed stream pack ships; the BeardLib voice pack is dropped

- **Decided:** 2026-11-25, by the user: *"remove the BeardLib voice pack from dist, keep only the
  stream one."*
- **Why:** the BeardLib `SoundsModule` pack (`dist/Hila/Miranda_Lawson_VO_over_Hila.zip`) was
  installed on 2026-11-24 and vanilla Hila still played. Its keying was then re-verified against
  BeardLib's `SoundManager`/`SoundsModule` and the game Lua (`ecp_female` is `rb21` in both the
  player and the team-AI path, and `<Sounds prefix="rb21">` is what `ComparePrefixes` matches), so
  the packing was right and the route still did not produce a line. The id-keyed `.stream` pack
  (`..._Stream.zip`) was built on the same picks the next day, installed, and reported working. Two
  routes, one of them verified in game: ship that one.
- **Decision:** `dist/Hila/` holds `Miranda_Lawson_VO_over_Hila_Stream.zip` and nothing else. The
  `voices` make target, the `voices` stage in `fresh.py`, `status.TARGETS`' entry and the builder
  itself are gone; `tools/build_hila_voice_mod.py` became `tools/hila_voice_clips.py`, which keeps
  the half the stream pack *does* use — archive listing, picks and splits, `cut_ogg`/`cut_ogg_ranges`,
  `match_level` at `-1.5 dBFS` — and whose `main()` now only refreshes the tracked
  `hila_slot_pieces.csv` build manifest (`python tools/hila_voice_clips.py`; it builds no pack, so it
  has no make target of its own).
- **What stays, and why:** `slot_picks.csv`, `hila_intent_cuts.csv`, `ogg_phrase_splits.csv` and
  `slot_event_ids.csv` are the picks and the intent table the stream pack cuts from — the event table
  no longer keys anything, but it is the record of which PD2 bark each slot stands for.
  `docs/pd2-voice-mod-install.md` §1–§6 stay as the record of the dropped route (marked as such),
  because a future pack on that route would start there.
- **Held to:** `tests/test_hila_voice_picks.py` (the pick table is complete and clean for every slot,
  the packs' window/splits are real, `dist/Hila` holds no BeardLib zip, no make target or `fresh`
  stage builds one, and the builder file is gone); `tests/test_hila_cut_edges.py` (the re-cut edges,
  now importing `hila_voice_clips`); `tests/test_hila_stream_pack.py` (the packed ids and bytes).
- **Rejected:** keeping both packs "just in case" (the user asked for one, and a route that has never
  played a line is not a fallback); keeping the builder as dead code behind an unused target.
- **Source:** `tools/hila_voice_clips.py`, `tools/build_hila_stream_mod.py`,
  `tools/pd2-las/Makefile`, `tools/pd2-las/fresh.py`, `tools/pd2-las/status.py`,
  `docs/pd2-voice-mod-install.md`, `README.md`.
- **Status:** holds; the stream pack is the one whose clips were heard in game, and the two re-cut
  clips still await a listen (see the in-game checklist).

### D67 — `call_teammate.hey_you` is one shouted word, not a phrase

- **Decided:** 2026-11-25, by the user, after hearing the re-picked line: *"She just needs to
  shout 'you'."* The slot had shipped 0.667 s of "you take point" and the report heard "just you".
- **Why.** The clip was not cut short — decoded out of the shipped `.stream` it is 0.29 s with three
  syllables intact — so the game is stopping the line well before the file ends, and any line longer
  than a word will be heard as its first word. The slot is a call-out (*Call* summons a teammate), so
  one emphatic "You" is the whole correct answer, and a short one cannot be truncated into anything
  else. The pack has no "hey" in its 866 transcripts (`hila_call_hey_you.csv`, README), so "Hey, you."
  was never available as such.
- **Decision:** the pick is the **"You" of "You don't know what my father wants for her."** -
  `twrvxl_oldfriend_d_S_INT.043.ogg`, `0.000-0.300` - measured at 10 ms: the /j/ onset at 0.06, the
  stressed /u/ within 3 dB of the file's peak at 0.16-0.20, and the decay into the /d/ closure at
  0.29-0.31, which is where the cut ends ("don't" starts at 0.33). Chosen over "You'll die for that,
  bitch!" (same delivery, but the /l/ is audible) and over "You ass." (the word is 60 ms there, too
  short to be a call).
- **Measured, not asserted:** the shipped clip is **0.289 s at -1.4 dBFS peak**; the pack rebuilds to
  12,608,121 B `6b7d827dfe93` (was 13,926,249). 158 ids carry it.
- **Held to:** `tests/test_hila_cut_edges.py::test_the_hey_you_line_is_one_shouted_word` (silent head,
  the vowel at the loudest point, the tail inside the closure, "don't" still at 0.33 s, 0.20-0.40 s).
- **Rejected:** keeping three words and trusting the game to play more of it (it does not);
  synthesising a "you" (the pack is one voice, unprocessed); skewing the clip's length (a shorter file
  does not make the game play more of it).
- **Source:** `voice_lines_vox/miranda_lawson/hila_stream_takes.csv`, `tools/fit_hila_intents.py`,
  `tools/build_hila_stream_mod.py`.
- **Status:** holds offline only; heard by the user only after the next in-game pass.

### D68 — The Hila stream pack ships 61 slots: LAWSON VOICE takes in, sub-8 slots out

- **Decided:** 2026-11-25, by the user, after the semantic-fit round: *"remove everything that is worse
  fit than 8. Use LAWSON VOICE (PAYDAY 2).7z"* and, on the scope question, "every slot with a take in the
  archive — including slots that scored 8+ — gets it".
- **Why.** `hila_semantic_fit.csv` scored all 78 slots against game intention (engine event from
  `slot_event_ids.csv` plus the dominant PD2 category), not against Hila's wording; 36 scored below 8.
  19 of those had a take in the new archive; 17 did not, and for those the pack had only closest-ever
  compromises. The new archive exists precisely for the slots the source pack could not carry
  (`references/LAWSON VOICE (PAYDAY 2).7z`, purpose-authored Mira Lawson barks).
- **Decision:** (a) every slot with a take in the archive — all 36 that map onto picks, ≥8 scorers
  included — ships that take, whole, with 30 ms of the file's own leading silence and 50 ms of its
  trailing silence kept, peak-matched to −1.5 dBFS with the existing clamps; the 5 call-tagged takes
  map as `uffs..` → `cop.cuffs`, `nees..` → `cop.kneel`, `Tazer` → `mark.taser`, `gun_` → `cop.drop`,
  `Now._.` → `tech.fix`. (b) The 17 slots below 8 with no take are **removed from the pack entirely**:
  their ~162 ids are absent from `soundbanks/streamed/regular_vox/`, so vanilla Hila plays them —
  recorded in `removed_slots.csv` with the clip each slot used to play. (c) The semantic-fit table now
  carries a `status` column (`kept` / `replaced_tts` / `removed`).
- **Measured, not asserted:** the pack rebuilds to **14,405,864 B `3779f6a969f8`** — 699 `.stream`
  files (885 ids − 27 Vorbis − 162 removed, the three shared counted once), 661 s of audio, 61 slots,
  ids sharing a slot sharing identical bytes. `hila_slot_pieces.csv` is the re-picked window record;
  `removed_slots.csv` carries the 17 slots.
- **Held to:** `tests/test_hila_voice_picks.py` (picks ∪ removed covers the cut table, no slot in both,
  no rank names), `tests/test_hila_stream_pack.py` (699 streams, removed ids recorded `removed:` in the
  manifest with `stream_bytes 0`), `tests/test_hila_cut_edges.py` (`civ.down` and `civ.nophone` are now
  the whole TTS takes, verified against the archive). `tools/hila_voice_clips.py`,
  `tools/fit_hila_intents.py` and `tools/build_hila_stream_mod.py` all read `removed_slots.csv`.
- **Rejected:** keeping the sub-8 takes and shipping them anyway (the user's explicit instruction);
  substituting takes from `ARIVUS VOICE (PAYDAY 2).zip` / `GERALT VOICE (PAYDAY 2).zip` (not sanctioned);
  deleting the removed slots from the cut table (the table is the authoritative ID → slot map; removal
  is enforced at pick/build time, so a take recorded later can revive a slot); folding D67's one-word
  rule away (unaffected).
- **Source:** `voice_lines_vox/miranda_lawson/hila_stream_takes.csv`, `removed_slots.csv`,
  `hila_semantic_fit.csv`, `tools/build_hila_stream_mod.py`.
- **Status:** holds offline only; the rebuilt pack has NOT been heard in game — the user's call.

### D71 — The character packs write the shared bank, and only one pack ships at a time

- **Renumbered:** drafted as D70 on the parallel branch; D70 is the palm-reversion entry on main, so this one is D71.
- **Decided:** 2026-11-25, by the user, after the Hila rounds: *"I also want VO mod for Geralt over Rust
  and Arivus over Hoxton (not the brother to Dallas - Huston)"*, then choosing from the options: Rust =
  the punk heister (`npc_criminal_wild_1`, the `Geralt_over_Rust` head-pack target); Arivus over **Old
  Hoxton** (`mtr_old_hoxton`, the `Arivus_over_Hoxton` head-pack ped) — not Victor Hoxton, Dallas's
  brother; the **same route as Hila** (the id-keyed `.stream` pack, not the BeardLib prefix route);
  uncovered slots stay **vanilla**; the name-callout takes wire into `call_teammate.hey_you`.
- **Why.** The purpose-authored sets (`references/GERALT VOICE (PAYDAY 2).zip`, "Геральт", CP866 file
  names; `references/ARIVUS VOICE (PAYDAY 2).zip`) cover only part of the slot taxonomy — shipping a
  closest-available compromise for the rest was rejected by the user, and forcing coverage via
  unrelated takes is what produced the sub-8 problem D68 cleaned up. Both sets are authored for their
  slots, so their takes ship without a scoring round.
- **Decision:** one pack per set, built by `tools/build_character_stream_mod.py` (`--pack
  geralt-rust|arivus-old-hoxton`), same container/format as D68: IMA ADPCM `.stream` per **shared
  `regular_vox` id** — the same ids the Hila pack writes, which makes the three **alternatives, not
  companions** (install one; last loaded wins). Ids of uncovered slots stay vanilla; the 27 Wwise
  Vorbis ids stay vanilla as before. The ARIVUS pack borrows the GERALT set's 'Hoxton.' callout for
  `call_teammate.hey_you` (per the user's mapping; that one slot is Geralt's voice); the GERALT pack
  leaves `hey_you` vanilla — no Rust name take exists yet. The Hila pack and its builder are
  untouched, and the sub-8 removal (D68) is per-archive: it does not transfer (the Geralt pack ships
  `kill.taser`/`mark.taser`).
- **Measured, not asserted:** `Geralt_VO_over_Rust_Stream.zip` — 315 streams, 584 s, 49 slots uncovered
  (546 ids), `737f1fb13616…`; `Arivus_VO_over_Hoxton_Stream.zip` — 324 streams, 442 s, 59 slots
  uncovered (540 ids), `9e04ccfde24b…`; both reproducible byte for byte; 885-row manifests agree with
  the zips; peaks within −1.97…−0.32 dBFS after the −1.5 dBFS match.
- **Held to:** `tests/test_character_stream_packs.py` (coverage invariants, the alternatives-not-
  companions README line, manifest vs streams, ADPCM headers).
- **Rejected:** the BeardLib `<Sounds prefix="rbXX">` route for per-heister targeting (it failed silently
  for Hila, D61); a `char_wild` bank guess (no evidence it exists; the user chose the shared route);
  borrowing Geralt takes to fill the Arivus gaps beyond the mapped callout; scoring the purpose-authored
  takes against game intention (they exist to be the answer).
- **Source:** `voice_lines_vox/geralt/slot_picks.csv`, `voice_lines_vox/arivus/slot_picks.csv`,
  `tools/build_character_stream_mod.py`, `docs/pd2-voice-mod-install.md` §8.
- **Status:** holds offline only; neither pack has been heard in game. **Whether Rust barks from
  `regular_vox` is unknown** — if his voice is vanilla in game, he is not on the shared bank and this
  route cannot cover him; the fix is a dedicated-bank variant once the bank is known.

### D73 — The stream tables are tracked, and the Rust bank question stays open

- **Decided:** 2026-11-26, by the user: *"find stream tables for Rust and Hoxton for the VO mod"*,
  in the session that had just shipped the two character packs (D71) with the shared-bank keying
  and no table to read the ids from.
- **Why.** A `.stream` pack's whole contract is a file name: `soundbanks/streamed/<bank>/<id>.stream`.
  The fork had the *event* table (`slot_event_ids.csv`, D61's failed route) and the shared id list
  (`hila_intent_cuts.csv`), but nothing that said, per target heister, which bank folder and which
  numeric ids its lines live in. That is exactly the question a "rust stream table" or a "hoxton
  stream table" asks, and answering it by hand once is how a pack drifts from its zip.
- **Found.** Two banks, never interchangeable: `regular_vox` (shared, one id set, every heister's
  pack on it replaces everyone's line) and `char_<module>` (dedicated, its own ids —
  `char_rust`, `char_sydney`, `char_joy` … in the community Wwise bank dump, `Javgarag/pd2-mods`,
  `resources/wwise-ids/`). `references/Marine VO for Rust.7z.001+.002` is a reference Rust pack
  carrying 1,046 `char_rust` ids plus a `<Sounds>` module whose only entry is `g36x_any`
  (`prefix="rb16"`) → four `rust_med_kill` OGGs. Measured overlap between `char_rust`'s ids and the
  shared `regular_vox` ids (the 885 the packs write): **0**. The `rb` numbers are Wwise switch
  values, not folder names. No `char_hoxton` exists in the bank dump, so Old Hoxton stays
  shared-bank.
- **Decision:** `tools/build_stream_tables.py` (make `voices_tables`) writes the shared table per
  target (`build/vo/rust_shared_regular_vox.csv` and `build/vo/old_hoxton_shared_regular_vox.csv`
  since the correction below) — 885 rows each, `written=yes` on exactly the 315 / 324 ids
  the tracked zips carry, the 27 Vorbis ids and unpicked slots marked vanilla, and
  `dedicated_bank` naming the folder a heister's own bank would be. A `dedicated` table is only
  ever *measured* from a reference pack (`--bank dedicated --dedicated <mod>`); it is not generated,
  because ids of a dedicated bank cannot be derived. One is tracked:
  `voice_lines_vox/shared/char_rust_dedicated.csv`, measured from the 1,085 `char_rust` ids of
  `references/voice/Rust-20261204T164847Z-1-001.7z.*` (it superseded an earlier 1,046-id table from
  the Marine reference pack, `references/Marine VO for Rust.7z.001` + `.002`).
- **Measured, not asserted:** `tests/test_stream_tables.py` — the id sets equal `hila.load_ids()`,
  `written` equals each zip's `.stream` file names, no Vorbis id is claimed, the dedicated-table test
  skips when no measured table is tracked, and the doc names the tables, the folders and the
  switches. The 0-overlap figure is from the reference archive, not from a document.
- **Rejected:** deriving the bank from the switch (`rb16` → `char_rb16`: a folder the game does not
  read); treating the reference Rust pack's `char_rust` as proof that Rust's *heister barks* stream
  from there (it also carries objective callouts; nobody documents which lines move); writing an
  empty `char_hoxton` table (no such bank is listed anywhere); re-keying the tracked packs onto a
  dedicated bank before the question is settled (the shared pack works for the crew and is inert
  for Rust at worst).
- **Source:** `tools/build_stream_tables.py`, `voice_lines_vox/targets/`,
  `docs/pd2-voice-stream-tables.md`, `tests/test_stream_tables.py`, `references/Marine VO for Rust.7z.001`.
- **Status:** holds offline; **which bank Rust barks from is still an open question** (D71), and the
  in-game check that settles it is `docs/pd2-las/in-game-checklist.md` 1e.
- **Corrected 2026-12-09:** the `voice_lines_vox/targets/` path in this entry and in D76's source
  list has **never existed in a commit** (checked with `git log --all -- voice_lines_vox/targets/`).
  The generated *shared* tables do go to `build/vo/` as the entry says, but the measured
  *dedicated* table is `voice_lines_vox/shared/char_rust_dedicated.csv` — `SHARED`/`OUT` in
  `tools/build_stream_tables.py`, and `tests/test_stream_tables.py` asserts it against
  `SHARED.glob("*_dedicated.csv")`, which is what keeps the test green while the prose was wrong.
  `voice_lines_vox/targets/rust_dedicated_char_rust.csv` therefore never existed either; see D76's
  amendment for the id counts.

### D75 — The wrist twists on `ForeArmRoll`, and its ring is centred on the glove: OfficeSuite's cuff fix

- **Decided:** 2026-11-26, by the user, from four in-game captures: *"I like Combine Idea 1 + a
  gentle Idea 2."* The captures show `OfficeSuite` in first person with white buttoned dress
  gloves: a sliver of the outfit's own wrist stands through the glove's cuff in the weapon poses
  (`image-1`, `image-4`), while the menu's third-person turntable (`image-2`, `image-3`) looks
  nearly clean.
- **Why the gloves are not at fault.** The outfit's wrists are cut on the rig's palm plane (D59/D60,
  extended and reverted at D62-D70), and the pack ships no hands, so what a glove does at the cuff
  decides everything. Measured on the built mesh, the circle of skin the cut leaves is the right
  size but sits off-centre: its centroid is 0.28 cm from the rig's `Hand` joint on the left wrist
  and 0.54 cm on the right, because `retarget_maps` fits *one* rigid matrix per segment to both of
  the source forearm's joints - on a 20 cm forearm a 1.75 deg angular error does that, and it lands
  Honoka's wrist 3.4 cm from where the 2B rig's is. The widest sector of that offset ring faces the
  dress gloves' button slit, which is the sector the captures show. On top of it the forearm was
  still 100% `ForeArm` right up to the crease, where vanilla Sydney's own body has been handing the
  distal forearm to `ForeArmRoll` since `u = 0.37` (full by `u = 0.80`) - so the outfit's wrist
  stayed rigid while a glove's cuff turned with the forearm.
- **Decision: one pass, after the slim** (`build_honoko2_dae._wrist_pass`). Three things, none of
  them on the cut:
  1. **Twist.** Over `u` 0.35 -> 0.95 of the forearm, `ForeArm`'s weight hands over to
     `ForeArmRoll` (the rig's twist bone, a child of `ForeArm` halfway down it), which is vanilla
     Sydney's own curve. The gold bracelet rides the forearm *and* its roll, so it rotates with the
     wrist like a ring does - it is never bent.
  2. **Hand.** Over `-3.2 .. -0.6 cm` of the palm's own axis, the wrist skin blends up to 0.30 of
     `Hand` - the bone a glove is bound to - so in a bent-wrist pose the skin goes where the cuff
     goes instead of lagging into it. It stops at 0.30, not 0.48: measured against four gloves, a
     larger majority of `Hand` *increases* protrusion, because the skin then swings on the glove's
     pivot and its rim flares out of the cuff. Under 0.5 also keeps every wrist vertex dominated by
     `ForeArmRoll`, which `tests/test_palm_cut.py` and `tests/test_hila_body_override.py` require.
  3. **Tuck and centre.** Over the same stretch the skin is pulled in 0.35 cm towards the palm's
     axis (gentle Idea 2 - it is a 5 cm-wide wrist, not a rope), and the ring the cut leaves is
     re-centred on the palm's axis by exactly the offset measured on that ring. The tuck fades out
     over the last half centimetre of radius so the rim's cap vertices never cross the axis.
  Both run on the outfit and the shadow caster, are restricted to the skin's own slice (the
  bracelet only takes the twist), and keep every vertex at four influences or fewer.
- **Ordering, and why it matters.** The pass runs *after* `_slim_groups`. The slim pulls each vertex
  towards the rest point of the bones carrying it, and `ForeArmRoll`'s rest point is 10 cm down the
  forearm from `ForeArm`'s: re-weighting first moved the slim's own anchors and with them
  `kept_to_cm` (-0.76 affected nothing) and the floor shift every test pins.
- **Measured, not asserted.** Rebuilt all three packs. `BUILD_INFO.json` now carries a `wrist`
  block: ramp, blend, tuck, and per group `vertices_reweighted` 1,839, `vertices_tapered` 102,
  `max_shift_cm` 0.88, `max_hand_weight` 0.297, palette + `Left/RightForeArmRoll`. The cut is
  untouched: `kept_to_cm` -0.76 / -0.79, `clipped_to_cm` 0.0, body 31,643 vertices, slim 61,479.
  Posed against the game's own gloves (`npc_criminal_sydney`, `joy`, `chill`'s Clover), the worst
  sector where the skin's wall stands outside the glove's cuff across six wrist poses fell from
  **+2.67 mm to +1.63** (Sydney), **+3.19 to -1.79** (Joy - inside the cuff now in every pose) and
  **-2.61 to -5.51** (Clover). The capture-driven render, and the tool that prints that table:
  [`docs/renders/honoka/model/wrist/`](../renders/honoka/model/wrist/README.md).
- **Held to:** `tests/test_wrist_twist.py` (the recorded curve, the curve on the shipped mesh, no
  hand-dominated vertex, the rim and the bracelet where they were, the shadow caster in step, and
  the posed protrusion under 0.20 cm against three gloves).
- **Rejected:** any change to the cut or to `PALM_EXTEND_CM` (D70 stands: an extension is what put
  skin *inside* the glove); a `Hand` majority (it made the protrusion worse in the sweep, and it
  would break the palm-cut tests); a rigid radial shrink of the whole wrist (it narrows the bare
  stub in third person, where nothing was wrong); moving the bracelet (it is the outfit's own ring);
  registering `glove_adapter` (D59/D60).
- **Source:** `tools/pd2-las/build_honoko2_dae.py` (`TWIST_RAMP`, `HAND_BLEND_CM`,
  `HAND_BLEND_MAX`, `TAPER_CM`, `TAPER_MAX_CM`, `CENTRE_WRIST`, `_wrist_pass`),
  `tools/pd2-las/wrist_compare.py` (the offline comparison render), `tests/test_wrist_twist.py`,
  `docs/renders/honoka/in-game/officesuite/2026-11-26/`.
- **Status:** holds offline only; `runtime_verified` stays `false`, and these bytes have not been
  seen in game. The dress gloves' own tightness at the cuff is still the limit: the pass removes
  what the outfit contributed, not what the glove's material does.

### D76 — Geralt's takes are re-keyed to `char_rust`; the map that names the ids is the one open input

- **Decided:** 2026-11-26, by the user: *"redo Geralt VO with numbers from the Marine mod"* — the
  re-key option (not "both banks", not "tables only"), the same 29 Geralt takes
  (`voice_lines_vox/geralt/slot_picks.csv`, unchanged), and *"work around it"* for the id → line
  mapping: ship only what the evidence supports rather than wait for a source.
- **Why.** D71 shipped `Geralt_VO_over_Rust_Stream` on the shared `regular_vox` ids and recorded
  the open question — whether Rust barks from that bank at all. The reference Rust pack answers a
  large part of it: `references/Marine VO for Rust.7z.001` + `.002` (kzn's "Houshou Marine VO for
  Rust", the current release) holds **no `regular_vox` folder at all**; it writes 1,046 ids under
  `char_rust` and 220 under `robbers_mission_gen`. Its changelog says so in the author's words:
  the 2026-08-17 build is *"Now Diesel 3.0 ver"* and the 2026-09-27 one *"Removed some useless
  regular_vox and robbers_mission_gen lines from U247"*. A working Rust voice pack on the 64-bit
  build is therefore dedicated-bank only, which is why the shared pack changes every heister on
  `regular_vox` except, most likely, Rust.
- **What blocks a full re-key.** Wwise keeps no name for a streamed file, and the Marine pack
  carries no id → line list: its only named entry is a `<Sounds>` redirect of the medic-kill bark
  (`g36x_any`, `prefix="rb16"`) to four OGGs — an *event*, not a numeric id. Measured, its
  `char_rust` ids share **0** with the 885 shared ids, so a slot take cannot be moved across by any
  arithmetic. Appending the same 29 takes to the first 29 measured ids would play the wrong line 29
  times; that is the one thing this route must not do.
- **Decision:** `tools/build_character_stream_mod.py` grows `--bank shared|char_rust` (make
  `voices_char_rust`). On `char_rust` it writes the *same picks* to
  `soundbanks/streamed/char_rust/<id>.stream`, taking every id from
  `voice_lines_vox/packs/rust_geralt/char_rust_ids.csv` (a template with no rows on the day this
  was decided — **superseded**, the map now holds 1,085 rows; see this entry's amendment),
  validating each
  against the measured bank table. It raises while any picked slot lacks a named id, and raises for
  an id that is not in the measured `voice_lines_vox/shared/char_rust_dedicated.csv`. The tracked
  `dist/Geralt/Geralt_VO_over_Rust_Stream.zip` is **not** rewritten: the shared pack stays the only
  shipped Geralt pack, and the re-keyed one ships the day the map is filled.
- **Measured, not asserted:** the route was run end-to-end on a throwaway synthetic map (29 ids from
  the measured bank, deleted afterwards): 29 `.stream` members under `char_rust/`, **0**
  `regular_vox` members, ADPCM headers valid at 44.1 kHz mono, manifest carrying `slot`, `id`,
  `named_by` per row. `tests/test_character_stream_packs.py` pins the refusal (it must fire before
  any encoding), the empty tracked template, and that the two banks share no id.
- **Rejected:** guessing the mapping by size, order or count (the measured bank's sizes span 676 B
  to 486 KB and the Marine takes are unrelated lengths); shipping a keyed-to-`char_rust` pack with
  the ids left as the shared ones (inert at best); replacing the tracked shared pack now (it is the
  only Geralt pack that works for the crew on `regular_vox`); re-keying Arivus/Hoxton the same way
  (needs `char_hoxton`, which no bank dump lists).
- **Source:** `tools/build_character_stream_mod.py`, `voice_lines_vox/packs/rust_geralt/char_rust_ids.csv`,
  `voice_lines_vox/shared/char_rust_dedicated.csv`, `references/voice/Rust-20261204T164847Z-1-001.7z.*`,
  `voice_lines_vox/vo_master/char_rust.csv`, `tests/test_stream_tables.py`, `tests/test_vo_schema.py`.
  (Corrected 2026-12-09: this list named a `voice_lines_vox/geralt/` copy of the map and a
  `voice_lines_vox/targets/` copy of the measured table, plus two files deleted since
  — `docs/pd2-voice-stream-tables.md` in D87 and `tests/test_character_stream_packs.py` in D120.
  **None of those paths has ever been committed**, which is D73's correction; the map is
  `packs/rust_geralt/char_rust_ids.csv` and the measured table is `shared/char_rust_dedicated.csv`.)
- **Status:** the route holds offline and refuses to guess; **the map is filled, so it is no longer
  the open input.**
- **Amended 2026-12-09 — the map arrived, and two things this entry expected are gone.**
  1. **"No rows yet" is no longer true.** `voice_lines_vox/packs/rust_geralt/char_rust_ids.csv`
     (written by `tools/map_char_rust_slots.py`) holds **1,085 rows over 75 of the 85 slots** in
     `shared/slots.csv`, named `whisper-small-semantic` on 910 ids and `whisper-small-manual` on 175
     (homophone overrides). `shared/char_rust_dedicated.csv` holds the same 1,085 ids, and both id
     sets equal the `char_rust` tab of the master workbook exactly. So the blocker this entry
     describes — "Wwise keeps no name for a streamed file" — was solved by transcribing the
     reference bank, not by finding a name index.
  2. **The named "open input" is now a different one, and one is *smaller* than this entry feared.**
     What remains is (a) **in-game ear/event verification** of the bank (D71/D76, checklist 1e) —
     the 910 semantic assignments are a machine read, not an ear transcript — and (b) **a builder**:
     `tools/build_character_stream_mod.py`, the `--bank char_rust` path and the `voices_char_rust`
     make target were **pruned in D120**, so `make -sC tools/pd2-las voices_char_rust` no longer
     exists and the re-key needs a new builder even though the map is ready.
  3. **Concretely, for the 146-take bark sheet:** 48 of its 56 slots map to real `char_rust` ids —
     **731 ids** — so a re-key covers them today. **8 slots have no id at all** (`ack.copy`,
     `kill.medic`, `mark.captain`, `mark.medic`, `move.coming`, `move.down`, `move.over_there`,
     `move.wrong_way`): Rust has no line there, so those takes are additions and a re-key has
     nothing to overwrite. That is the decision the re-key still needs, and it is not a missing map.

### D77 — The community voice-line sheet is a shared-bank source, imported not trusted

- **Decided:** 2026-11-26, by the user, who supplied the sheet and said *"add this info"*.
- **Context:** the user supplied a Google Sheets export, tab `regular_vox`, as the id → line source
  the re-key (D76) had been waiting for. Shape: a 6-row status block (99.88%, 20,293 complete,
  50 partial, 0 incomplete, 32 marked `(?)`), then a `Who | What | Notes` header whose id column is
  unlabeled to its left, then 20,343 data rows. Its speakers are the vanilla shared cast (Clover,
  Bain, Chains, Dallas, Hoxton, Houston, Wolf, Wick, the cop/security/civilian voices) — **no Rust
  row on the pages that were read, and the tab is not titled `char_rust`**.
- **Decision:** ingest it as a tracked, reproducible table, and treat every slot suggestion it
  yields as a *lead*, not a mapping. `tools/import_voiceline_sheet.py` (make `voices_sheets
  SHEET=… [WANT=Rust] [LEADS=1]`) strips the status block, keeps ids as digits, keeps `notes`,
  carries the sheet's `(?)` as `needs_review`, dedupes nothing (a repeated id is printed, not
  silently merged), and writes `voice_lines_vox/sheets/<tab>.csv`; `--keys` additionally writes
  `<tab>_keys.csv` (`slot, id, score, what, who`) by word overlap against `cut_line`.
- **Why a lead is not a mapping:** the sheet gives the line text, not which heister says which id.
  "Help me up!" scores as `downed.need_help` for Hoxton *and* Dallas, and a line that is a
  sentence ("Lemme uh, just, just gimme a minute here umm, thanks") shares a word with many slots.
  Scoring is therefore the F1 of word overlap in both directions, not recall against the slot's
  line — recall alone scored "I need a medic bag" as a perfect `downed.need_help`. A false mapping
  plays the wrong bark forever, which is worse than a missing one (D74).
- **Rejected:** paging the export through the page reader 138 times (136 chunks unread; the reader
  normalizes every `gid=`/`sheet=`/`tq=select` variant back to page 1, and this sandbox has no
  outbound HTTPS to `docs.google.com`), so a full ingest waits on a one-click `File ->
  Download -> CSV`; writing `voice_lines_vox/geralt/char_rust_ids.csv` from these ids (wrong bank);
  writing shared-bank ids as if they were dedicated ones; auto-appending leads to any tracked table.
- **Source:** `tools/import_voiceline_sheet.py`, `tests/test_voiceline_sheet_import.py`,
  `tests/fixtures/regular_vox_head.csv` (first 25 real rows, preamble included),
  `voice_lines_vox/sheets/`, `docs/pd2-voice-stream-tables.md` §"The voice-line sheet".
- **Status:** the importer, its fixture and 9 tests are in. The 25-row head this entry shipped was
  replaced by the full tab on 2026-11-26 (D81). The re-key is **no longer blocked on the map**
  (D76, amended 2026-12-09): the community sheet turned out to be the wrong source for Rust —
  it is the shared `regular_vox` bank and carries no Rust rows — and the dedicated map was
  filled by transcribing the reference bank instead. The productive use of
  the full export is the shared-bank reconciliation described in the note: join it against
  `voice_lines_vox/targets/*_shared_regular_vox.csv` on id, then confirm the line each slot claims.

### D78 — Tab inventory: which bank each community sheet actually covers

- **Decided:** 2026-11-26, by the user, who asked the same four links again as a coverage question.
- **Context:** D77 recorded the `regular_vox` tab of `196bzO0M…` as the only sheet read, and a
  wrong access note (that tab selection did not work). Four tabs across two documents have now been
  read, and the note needs correcting: **`&gid=<number>` selects a tab; `&sheet=<name>` does not**
  (it silently returns the first tab, which is what D76 saw).
- **Read:** `196bzO0M…` → `regular_vox` (`gid=0`, 20,293 complete, 32 `(?)`);
  `robbers_mission_gen` (`gid=1280565535`, 1,720 complete / 93 partial / 2,407 incomplete);
  `char_sydney` (`gid=1647606386`, 1,037 complete, 0 outstanding). `1c3uXGyH…` → `regular_vox`
  (`gid=0`, 887 rows / 885 ids, `PD2 ID | Speech | Category`).
- **Findings that change what can be claimed:**
  - `1c3uXGyH…` is exactly `voice_lines_vox/hila_regular_vox.csv` (all 885 ids, first, middle and
    last rows byte-identical). So the ids the repo calls Rust's and Old Hoxton's "shared" lines are
    **Hila's line list**, separated per heister by Wwise's `robber` switch only — not by a
    per-heister table. D73's classification stands; its evidence is now explicit.
  - `robbers_mission_gen` **does name Rust lines by id** (`3115131` It's delivered, `6480123` Find
    him!, `10609593` Delivered, `11367917` Found it), and those four ids are in the Marine pack's
    221-file `robbers_mission_gen` folder. That is a real id → line source for the objective-callout
    bank — but it is a different bank from `char_rust`, and none of the shared slots' ids live there.
  - A **dedicated-bank community sheet exists** (`char_sydney`, 100% covered), which rules out the
    assumption that only shared tabs get written up. `char_rust` is not a tab of either document
    (`&gid=` on it returns page one of `regular_vox`), so no such sheet is known for Rust.
- **Decision:** track the tab inventory in `voice_lines_vox/sheets/README.md` and leave D76's refusal
  in place. Nothing here names a `char_rust` id, and a `robbers_mission_gen` id must not be written
  to `char_rust` (0 ids in common with the measured `char_rust` table; the banks are not
  interchangeable).
- **Rejected:** treating `1c3uXGyH…` as new information (it is already imported, in full);
  re-keying onto `robbers_mission_gen` to "unblock" the objective callouts (a third bank, and D76
  is about the heister barks); paging all 138 chunks of `regular_vox` before the tabs it is being
  compared against are actually wanted.
- **Source:** `voice_lines_vox/sheets/README.md` (inventory), `tools/import_voiceline_sheet.py`
  (access note), `voice_lines_vox/hila_regular_vox.csv`,
  `build/vo/rust_shared_regular_vox.csv` (generated on demand — this entry first cited it under a
  `voice_lines_vox/targets/` path that has never existed; see D73's correction),
  `references/Marine VO for Rust.7z.001`/`.002`.
- **Status:** holds; every count here is the sheet's own status block, re-read on
  every import, and no tab of either document is `char_rust`.

### D81 — The three sheet tabs are imported in full, from exports that were already in the tree

- **Decided:** 2026-11-26, by the user, who chose *"Yes, import them"* from the audit of `references/`.
- **Context:** `voice_lines_vox/sheets/COVERAGE.md` had been reporting three tabs as held at 0.1 % and
  page 1, and asking for a one-click `File → Download → CSV` that would fill them. The exports were
  already in `references/`: somebody had made that download and nobody had imported it, so the
  document said the repo was missing data it held. D78's tab inventory was right about the sheets and
  wrong about the tree.
- **Decision:** import every tab in full, from the exports already tracked in `references/sheets/`
  (no network, so the import is reproducible from a clone). What that puts in `voice_lines_vox/sheets/`:
  `regular_vox` 20,404 rows / 20,403 ids (22 speakers, 29 `needs_review`, one repeated id
  `1052460785`); `robbers_mission_gen` 5,499 rows, of which 1,813 carry a speaker and a line and
  3,686 are bare ids the sheet has not filled in; `char_sydney` 1,037 rows, all Sydney, none marked.
  Leads for the intent slots: 3,994 over 65 slots and 22 speakers, plus the `--who Hoxton` slice
  (1,550 rows, 434 leads) as the worked example of a per-heister import.
- **The status block is a snapshot, not a count.** `regular_vox` declares 20,343 rows and holds
  20,404; `robbers_mission_gen` declares 4,220 and holds 5,499. The importer prints both and compares
  them, which is why it never trusts the block alone; where they disagree the block is stale, and
  `--require-full` would refuse a *short* file, not a longer one.
- **What it does not change:** D76's refusal. No tab of either document is `char_rust`; the
  `robbers_mission_gen` Rust ids are a third bank (D78). The **shared**-bank reconciliation is now
  unblocked, which it was not before: join the tab against
  `voice_lines_vox/targets/*_shared_regular_vox.csv` on id, take the rows whose `who` is the heister,
  and check the line each slot claims. A lead still becomes nothing until a line is confirmed.
- **Kept as it was:** `char_sydney.csv` carries the tab's first four columns, so `Type` lands in
  `notes` and `Sub-Type`/the second `Notes` column are not carried. Changing the importer's schema
  would invalidate D77's fixtures for a column no build reads; the export in `references/sheets/`
  keeps every column.
- **Rejected:** paging the tabs through the page reader; treating the status block as the row count;
  merging the repeated id silently; writing the `robbers_mission_gen` ids into `char_rust` (D78);
  dropping `references/sheets/*.csv` after importing them (they are what makes the import
  reproducible, and the audit's deletion pass had to be told they are inputs, not leftovers).
- **Source:** `tools/import_voiceline_sheet.py`; `voice_lines_vox/sheets/{README,COVERAGE}.md`;
  `references/sheets/`; `docs/pd2-voice-stream-tables.md` §"The voice-line sheet";
  `tests/test_voiceline_sheet_import.py`; `docs/audits/2026-11-26-references-inventory.md` §2.
- **Status:** holds; the four tabs are held in full and the coverage table now says so.

### D99 — `Geralt_VO_over_Rust` ships via BeardLib `<Sounds>` (`prefix="rb16"`) plus a Lua `SoundManager` lifecycle fix

- **Decided:** 2026-11-28, by the user (`route = beardlib_patched`, `takes = all_36`, `uncovered = vanilla`).
- **Decision:** `dist/Geralt/Geralt_VO_over_Rust.zip` (`make -sC tools/pd2-las voices_geralt`, built by
  `tools/build_geralt_vo_mod.py` from `voice_lines_vox/geralt/rust_beardlib_takes.csv` and
  `references/voice/GERALT VOICE (PAYDAY 2).zip`) ships all 36 Geralt takes as trimmed, `-1.0 dBFS`
  level-matched, 44.1 kHz mono Ogg Vorbis clips in `Geralt VO over Rust/voicelines/*.ogg`:
  - 29 combat/stealth bark slots mapped via `voice_lines_vox/hila_stream/slot_event_ids.csv` with
    `<random>` multi-take rotation on `civ.down` (4 takes), `inspire.faster` (2 takes), and `mask.go`
    (2 takes), mirroring `Marine VO for Rust`'s `<sound>` / `<random>` / `<redirect ... prefix="rb16"/>`
    XML layout (`min_lib_ver="3.38"`).
  - 2 character-specific squad summon callouts (`PlayerStandard` `voice_type == "come"`):
    `Геральт-Hila.mp3` -> `f21ab_sin` (`ecp_female`, `ssuffix = "ab"`) and `Геральт-Hoxton.mp3` ->
    `f21d_sin` (`old_hoxton`, `ssuffix = "d"`), both gated on `prefix="rb16"`.
  - Uncovered Rust lines remain vanilla (zero `.stream` stubs), and non-Rust heisters (`rb21`, `rb5`,
    etc.) are untouched, so `Geralt_VO_over_Rust` coexists cleanly alongside
    `Miranda_Lawson_VO_over_Hila_Stream`.
- **Root cause of D61 (why unpatched BeardLib 5.2.0 `<Sounds>` stayed silent in heists) and the fix:**
  Inspecting BeardLib 5.2.0 (`95eb1c0c`) and `PAYDAY2-SuperBLT-Lua` revealed three lifecycle bugs:
  1. `Setup:unload_packages` (`Hooks/GeneralHooks.lua:39`) calls `BeardLib.Managers.Sound:Close()`,
     which wipes `self.buffers = {}` and sets `self.Closed = true` (`SoundManager.lua:280-292`) when
     leaving `MenuSetup` to load a heist, while `Sound:Open()` (`SoundManager.lua:326`) returns early
     on `if self.Closed then return end` — leaving `self.buffers` empty and `Closed = true` inside
     every heist.
  2. When `_G.XAudio` is `nil` at `Core.lua` load time, `BeardLibSoundManager:init()` sets
     `self.Closed = true` and `Classes/MixedSoundSource.lua` returns at line 1 (`if not XAudio then return end`)
     before `SoundsModule` initializes XAudio, so `AddBuffer` drops every registered sound.
  3. If SuperBLT resets `blt.xaudio` across state transitions, `Sound:Open()` never calls
     `blt.xaudio.setup()`; additionally, `MixedSoundSource` only applies 2D/3D `is_relative` /
     `set_position` on the second `update` tick and `MixedSoundSource:stop()` leaves `_queue` open.
  `hooks/beardlib_sound_fix.lua` (loaded via `core_class="hooks/beardlib_sound_fix.lua"` before
  `<Sounds>` runs and via `<Hooks>` on `lib/setups/setup`) fixes all three idempotently: ensures
  `blt.xaudio.setup()`, loads `MixedSoundSource` if skipped and primes frame-1 positioning + clean
  `stop()`, records persistent (`not data.unload`) sound specs in `AddBuffer`, and restores
  `self.Closed = false` + `self.buffers` + `StoreFloat` redirect IDs inside `Sound:Open()`.
- **Held to:** `tests/test_geralt_vo_pack.py`, executing BeardLib 5.2.0's verbatim `SoundManager.lua`,
  `MixedSoundSource.lua`, and `SoundsModule.lua` (`tests/fixtures/beardlib_sound/`) inside LuaJIT 2.1
  both without the fix (reproducing the failures) and with the shipped `main.xml` +
  `beardlib_sound_fix.lua` across all 45 redirected events and repeated `unload_packages` ->
  `init_finalize` cycles.
- **Source:** the user, 2026-11-28; `tools/build_geralt_vo_mod.py`,
  `voice_lines_vox/geralt/rust_beardlib_takes.csv`, `tests/test_geralt_vo_pack.py`.
- **Status:** holds (offline-verified in LuaJIT; pending in-game ear check).

### D142 — The Clover callout is the generic "Hey, you." again; the "Lira!" takes do not ship

- **Decided:** 2026-12-08, on the user's ask: "remove from Miranda VO Clover callout
  'Lyra'. I don't expect a mod soon, so keep it generic 'you'."
- **Decision:**
  1. **The slot goes away.** The 8 `"Call Clover"` ids in `shared/cuts.csv` go back to
     `call_teammate.hey_you` (`cut_line="Hey, you."`, `words=2`, `overlap_with_original`
     recomputed) and the `call_teammate.clover` row leaves `shared/slots.csv`
     (`86 -> 85` slots). The 142 generic call ids now deal the slot's 2-take `"Hey!"` pool
     round-robin, which is what every other named teammate already gets (D67, D138).
  2. **`f21n_sin` returns to `move.follow`.** The 20th `come` code is listed beside the
     other 19 again (`move.follow` `19 -> 20` event names, note reworded), so exactly one
     slot claims each bark event and no event is left without a slot.
  3. **The 2 `"Lira!"` takes leave `takes.csv`** (`158 -> 156` rows). They are not
     re-labelled, moved or re-cut: the words are a friend's name, and the user does not
     expect Clover to be modded soon, so the call is generic. The 3 `Lira!` MP3s stay in
     the tracked `Mira 20261205 3.7z` archive and in `shared/transcripts.csv`; they simply
     ship nowhere, which the workbook's `sources` tab now says.
  4. **The heuristic matcher loses the slot too:** `PATTERNS` in `tools/vo/hila.py` no
     longer maps `\b(lira|lyra|clover)\b`, so no future ME2 re-fit can propose a name call.
- **Measured, not asserted:**
  - `voice_lines_vox/shared/slots.csv` `86 -> 85` rows (`call_teammate.hey_you` `uses`
    `134 -> 142`, `move.follow` `event_ids` `19 -> 20`); `shared/cuts.csv` still `887`
    ids, 0 `left_vanilla`, `call_teammate.clover` gone.
  - `voice_lines_vox/packs/hila_miranda/takes.csv` `158 -> 156` rows, `85` slots
    (`144 MATCH`, `12 PARTIAL`, `0` ME2 OGGs), `42` pools (`call_teammate.clover` gone).
  - `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`: `27,732,776 ->
    27,721,769` B, SHA-256 `b072b9b142dd…`, still `1,062` `.stream` (`860` `regular_vox`
    + `202` `robbers_mission_gen`) `+ 7` `.ogg` and `225 -> 223` take rows: the 8 ids keep
    their `.stream` files, now holding the `"Hey!"` takes dealt to them. `vo_master.xlsx` +
    `vo_master/*.csv` regenerated.
- **Not this:** no new recording, no re-cut of the `"Lira!"` takes into "you", and no
  per-heister split of the remaining 17 named calls — those are one recording batch, not a
  routing change (see `MIRANDA_RECORDING_BRIEF.md`).
- **Held to:** `tests/test_vo_{schema,takes,stream_pack,cut_edges,beardlib_pack}.py`,
  `tests/test_decisions_index.py`, `tools/build_vo_master.py --check`, `sha256sum -c`.
- **Source:** `voice_lines_vox/shared/{cuts,slots}.csv`,
  `voice_lines_vox/packs/hila_miranda/takes.csv`, `tools/vo/hila.py`,
  `tools/build_vo_master.py`; D67, D138, D139.
- **Status:** shipped in `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`; offline
  verified; **not yet ear-verified in game**. D139's point 2 is superseded by this entry —
  its record, and the `robbers_mission_gen` completion it decided, stand.

### D143 — The mission bank is a second sheet, keyed by id, not a gap in the bark sheet

- **Decided:** 2026-12-09, on the user's ask: "No mission lines? Keycard, crowbar, getaway car?"
  (asked after the bark sheet shipped 146 takes over 56 slots).
- **Decision:**
  1. **Two banks, two sheets.** The bark sheet (`geralt_recording_takes.csv`) is keyed by slot,
     and a slot is reached by `<redirect id=EVENT>` — one clip per event code. Rust's
     `robbers_mission_gen` bank is 230 files keyed by numeric id with no event at all, so the
     `<Sounds>` route cannot reach it. `tools/geralt_mission_sheet.py` writes the second sheet,
     `geralt_mission_takes.csv`, one row per mission line.
  2. **All 230 lines are covered.** 126 of them do not group against a Miranda `mission.*` intent;
     they are emitted as `grouping=ungrouped` with the reason, never dropped and never given an
     invented slot. 104 group on 25 of Miranda's 41 mission slots by content-word overlap >= 0.5 —
     a **lead** for review, explicitly not a routing decision.
  3. **196 takes, not 230.** Identical lines share a recording ("Got it." x4, "That's all" x3,
     "We're in" x3); `take_group`/`shares_take_with` express that, so the session is not asked to
     say the same words twice.
  4. **Length is measured, not estimated.** Every row carries `bytes / (rate_hz x 2)` from
     `shared/reference_audio_inventory.csv` (PCM, 16-bit mono); the formula reproduces all 1,085
     durations `char_rust` already measures to within 1 ms.
  5. **The route is scoped in writing, not built.** `docs/pd2-las/MISSION_VO_ROUTE.md` records that
     a mission bank needs a second `ExtraStreamBank` (the wiring the Hila pack already does for
     its 202 ids), and that a **mission-only pack needs no `char_rust` re-key (D76)** — the builder
     writes exactly the one `cuts_csv` it is given. No builder change ships in this decision.
- **Held to:** `tests/test_geralt_mission_sheet.py` (row coverage, measured length vs the 1,085
  known durations, the >= 0.5 grouping threshold and the empty slot on ungrouped rows, no
  duplicate take), `tests/test_vo_schema.py` (`EXPECTED_CSVS`), and the generator's `--check` in
  `python tools/pd2-port/check_all.py green`.
- **Source:** `tools/geralt_mission_sheet.py`, `vo_master/robbers_mission_gen.csv`,
  `packs/hila_miranda/mission_takes.csv`, `shared/reference_audio_inventory.csv`,
  `tools/pd2-las/MODLOG.md` ("the mission lines"); D76, D139, D142.
- **Status:** sheets generated and gated; route documented, pack not built; grouping needs the
  owner's review before any mission slot is wired.

### D144 — The ledgers say what the pack does: Rust `state` and `pack_line` are audited and corrected

- **Decided:** 2026-12-11, on the user's ask: "search for mistakes in" the five
  `voice_lines_vox/big_table_*.csv` ledgers, then "fix everything".
- **Decision:**
  1. **Rust `state` is derived from the pack, not from the slot's event list.** It used to say
     `shipped (BeardLib)` whenever `shared/slots.csv` carried an event name, so 237 ids in 17 slots
     claimed a shipped line while their `mp3`/`take_index`/`t_start`/`t_end`/`verdict` were all empty
     and the zip holds no `.ogg` for them. Now a slot ships only if it has a **routable** take
     (`event_ids` non-empty — the same filter `vo.takes.load_takes(beardlib=True)` applies); the rest
     are `mapped, no take (vanilla audio)` with a `notes` line naming the slot's events. `event-less
     (unshipped)` stays for the 8 recorded-but-unroutable `cop.drop` ids. Split: **840 shipped / 237
     mapped / 8 event-less**.
  2. **`pack_line` is the line the pack plays, in both packs.** Hila already was (assigned Miranda
     take `clip_text`, 887/887). Rust was the English reference line (`shared/slots.csv.clip_text`,
     1,085/1,085) — a different meaning under the same column name. It is now the slot's Russian take
     pool joined by ` | `, blank when the slot ships nothing. `shared/slots.csv` remains the place the
     English reference line lives.
  3. **Sydney's silent source preferences are recorded.** Four ids where the `.docx` and the community
     CSV name different heisters ("Bonnie" vs "Bodhi" — both real) now say so in `notes` with the
     Whisper draft's reading, and the 64 ids whose category is empty in both sources say
     `category empty in the .docx and in the community CSV (unclassified upstream)` instead of
     looking unclassified.
  4. **The prose stops saying "57 shared slots + 30 direct groups".** The shipped zip holds 185 takes
     over **87 slots = 59 named in `shared/slots.csv` + 28 direct callout groups** (117 redirects).
     `kill.medic` and `mark.medic` are in `slots.csv`, hence shared, not direct; the total already
     reconciled (57 + 2 = 59, 30 - 2 = 28), so this is a bucket label, not a count. Fixed in
     `voice_lines_vox/REFERENCE.md`, `docs/pd2-las/MISSION_VO_ROUTE.md`, `README.md`
     and `tests/test_vo_beardlib_pack.py`'s docstring.
- **Measured, not asserted:**
  - `python tools/build_big_table.py --check` → `up to date (3828 rows)` after the rebuild; only
    `big_table_rust.csv` and `big_table_sydney.csv` changed. Rebuilds byte-identically.
  - `tests/test_big_table.py` (10 tests, two new: `test_pack_line_names_the_line_that_actually_ships`,
    `test_sydney_unclassified_and_name_disagreement_rows_are_marked`) + `tests/test_vo_schema.py`
    (25) + `tests/test_stream_tables.py` + `tests/test_decisions_index.py` pass.
  - Clean on re-audit and unchanged by this decision: Hila 887/887 against `shared/cuts.csv`,
    `packs/hila_miranda/takes.csv` and the shipped `hila_stream_map.csv` manifest; Rust 1:1 with
    `packs/rust_geralt/char_rust_ids.csv`; byte-exact `whisper_line`; unique sorted ids; the
    Hoxton/Clover "243 of 244" note in `README.md` reconstructs (96 + 148 community
    lines, `87311280` the one summary).
- **Not this:** no pack is rebuilt (the zips are untouched — the ledgers describe them), no take is
  re-cut, and the Sydney `.docx`/CSV text is not edited: the ledger records the disagreement, it does
  not resolve which heister the line names (that is an ear check).
- **Held to:** `tests/test_big_table.py`, `tests/test_vo_schema.py`, and the builder's `--check`.
- **Source:** `tools/build_big_table.py` (`SYDNEY_NAME_DISAGREEMENTS`, `SYDNEY_UNCATEGORISED`),
  `voice_lines_vox/big_table_{rust,sydney}.csv`, `voice_lines_vox/REFERENCE.md`,
  `docs/pd2-las/MISSION_VO_ROUTE.md`; D76, D99, D131.
- **Status:** ledgers and prose corrected; offline verified; no in-game change.

### D145 — The ledgers are the build input: one file per heister states every id's take and route

- **Decided:** 2026-12-11, on the user's ask: "I want `event_ids`, `sound_id`, `group_id`,
  `prefix` or `ogg_name` in every big table for consistency … I really want as little documents
  as possible and ready to redo tools. So I want big table to serve that purpose" — answered with
  scope "the ledger is what the builder reads", "one ledger, all banks", and "one exact take per id".
- **Decision:**
  1. **One row per (bank, id), every bank a pack touches.** `kind=id` rows carry a
     `stream_id`; `kind=clip` rows (Rust only) carry no id and exist because a BeardLib pack
     ships clips grouped by event, and 30 of its groups are reached by no numeric id. New
     rows: Hila `robbers_mission_gen` (202), Rust `robbers_mission_gen` (230, all vanilla),
     Sydney `robbers_mission_gen` (232, the .docx's second table). Totals: Clover 306,
     Hila 1,089, Hoxton 472, Rust 1,500, Sydney 1,310 — **4,677 rows**.
  2. **The schema gains the routing columns** (`bank, state, route, event_ids, prefix,
     take_index, source_file, sound_id, group_id, ogg_name, cut_line, kind`) next to the
     reference ones; `whisper_line`/`community_line` stay. `pack_line` still means "the line
     the pack plays".
  3. **`take_index` is exact and per id.** The ledger computes the round-robin deal itself
     (`deal()`: the id files' lexicographic order, a pool cycling, only a written id consuming
     one) and `vo.stream` now *applies* it instead of re-deriving it. For Hila that means the
     ledger reproduces all 1,089 shipped manifest rows (take, source, t_start, t_end) exactly.
  4. **`vo.stream` and `vo.beardlib` read the ledger** (`tools/vo/ledger.py`): ids, slots,
     vanilla/Vorbis flags and the per-id take come from it; `packs/*/takes.csv` keeps the clip
     metadata (source, trim, splits) and the clip ORDER. The BeardLib builder walks the
     ledger's 185 `kind=clip` rows and refuses to build if `takes.csv` records a sound the
     ledger does not ship, or the reverse.
  5. **The `.stream` config loses its sidecars.** `StreamMod.cuts_csv`/`vorbis_csv`/
     `vanilla_csv`/`removed_csv` are gone; `ledger_csv` replaces them, and an
     `ExtraStreamBank` names a ledger `bank` instead of a cuts table. `shared/cuts.csv`,
     `slots.csv` and `packs/hila_miranda/mission_cuts.csv` are still tracked as the ledger's
     sources (and `cuts.csv` feeds the intent fitter), but no builder reads them.
- **Measured, not asserted:**
  - **Both packs rebuild byte-identically from the ledgers**, on this machine, from the
    tracked archives: `dist/Geralt/Geralt_VO_over_Rust.zip` `7b7a13b3c52a…` and
    `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` `beea2b001104…` — the same digests
    as before the change, so nothing in `dist/` moves.
  - `python tools/build_big_table.py --check` → up to date (4,677 rows; banks: Clover 306,
    Hoxton 472, char_rust 1,270, char_sydney 1,078, regular_vox 887, robbers_mission_gen 664).
  - `tests/test_big_table.py` (11 tests) now reads the shipped manifests and `main.xml` as the
    oracle for routes, names and takes; `tests/test_vo_stream_pack.py` (33) drives the builder
    from a ledger fixture and pins the ledger-schema refusal.
- **Not this:** no pack is rebuilt into `dist/` (the digests prove the builds agree, so there
  is nothing to change); the take-level metadata tables stay as they are; and the ledgers are
  still *generated* by `tools/build_big_table.py` from the tracked sources — they are the build
  input, not the hand-edited source.
- **Held to:** `tools/build_big_table.py --check`, `tests/test_big_table.py`,
  `tests/test_vo_stream_pack.py`, `tests/test_vo_beardlib_pack.py`, and equality of the two
  rebuilt packs' SHA-256 with the tracked ones.
- **Source:** `tools/vo/{ledger,stream,beardlib,config,hila,geralt}.py`,
  `tools/build_big_table.py`, `voice_lines_vox/big_table_*.csv`; D76, D99, D131, D144.
- **Status:** builders driven by the ledgers; both packs reproduce byte for byte; offline
  verified; no in-game change.

### D146 — `intent` is one closed vocabulary every heister speaks, and both packs follow it

- **Decided:** 2026-12-11, on the user's ask after the D145 audit: "Yes, add intent for
  everyone. Then check if Miranda and Geralt follow it" — answered for Sydney with "map her
  categories to the shared tokens" and for mission slots with "one token per mission slot".
- **Decision:**
  1. **One declared list, `tools/vo/intents.py`.** 28 base tokens (the 27 the builder had been
     emitting on Hila's `regular_vox` rows, plus `unclassified`) and 34 `mission_*` tokens, one
     per mission/callout slot, **62 in all**. The list is the only place a token is spelled; a
     gloss per base token says what it is for. `tools/build_big_table.py` raises `SystemExit` on
     a token that is not in it, so a typo in `shared/cuts.csv` fails the build, not the pack.
  2. **Hila is complete (1,089/1,089).** `regular_vox` takes its slot's token via
     `shared/cuts.csv`; `robbers_mission_gen` takes one `mission_*` per slot — including the 8
     mission slots she shares with Rust, which is why the token is per slot and not grouped.
  3. **Rust inherits, it does not author (1,268/1,500).** A `char_rust` row carries the token of
     the shared slot it re-voices, so an intent comparison between the packs is a comparison of
     the same barks. Its own `callout.*` slots get their own token. The 230 vanilla
     mission-bank ids and 2 ids of the event-less `call_teammate.hila` group stay blank: they
     ship nothing, and a token there would describe a line nobody hears.
  4. **Sydney is mapped, not copied (1,310/1,310).** Her 280 distinct free-text `.docx` labels
     reduce to a stem (every `(A)`/`(C)`/`(?)` marker anywhere in the string, every `?`, the
     second half of `X/Y` and `X or Y`, a leading `cop `) and resolve through
     `SYDNEY_CATEGORY_INTENTS` (130 stems) then `SYDNEY_MISSION_INTENTS` (39 second-table
     labels), with a longest-prefix fallback and the 16 crew names → `call_teammate`. The bare
     pointer label `Command` resolves to `inspire`; `Name` is not an intent and stays blank —
     no row has it as its category.
  5. **Hoxton and Clover stay blank.** Their ledgers have no category upstream at all, and no
     pack ships. An invented token would be a claim about a line that does not exist.
- **Measured, not asserted — Miranda and Geralt follow their intent.** Over the 59
  `regular_vox` slots both packs voice, every take carries the slot's token and every take of a
  `.unit` slot names that unit in its own language (Taser/Тейзер, shield/Щитовик, …). The two
  packs diverge in register, not in meaning: `kill.medic` Miranda "MEDIC DOWN!" vs. Geralt
  "Подорожник приложи!" (sarcasm, still a medic kill confirm); `assault.incoming` "Well, let's
  show them what we're capable of." vs. "SWAT подкатил!"; `win.generic` "Nicely done!" vs.
  "Вот так-то, блять!". Four Russian kill confirms name the unit only by insult
  ("Изда жирному!", "Считу, пизда!") and are pinned as such, not hidden.
  - A keyword-overlap audit ("does the line's vocabulary match its token?") was tried and
    **abandoned as a gate**: it scores `Down!` as a downed state, `Hold on!` as a revive and
    `Appreciate it!` as not a thank-you. Slot semantics, not word lists, decide, so the tests
    check structure and unit naming.
  - A test is deliberately absent: nothing compares the *words* of the two packs. They are
    allowed to sound different; they must not mean different.
- **Not this:** `intent` is metadata — no builder reads it, no pack byte changes (the two
  digests below are unchanged); rows are not re-keyed; and Sydney's `.docx` labels are not
  rewritten upstream.
- **Held to:** `tests/test_intent_vocabulary.py` (10 tests: closed list, ledger tokens ⊆
  vocabulary, one token per slot across heisters, coverage per bank, Rust inherits the slot
  token, Sydney's spellings collapse, unit slots name their unit, one-sided slots are
  `callout.*`/`mission.*` only), `tools/build_big_table.py --check`, and the two packs'
  SHA-256.
- **Source:** `tools/vo/intents.py`, `tools/build_big_table.py`, `voice_lines_vox/REFERENCE.md`
  §4, `voice_lines_vox/big_table_*.csv`; D76, D99, D131, D144, D145.
- **Status:** all five ledgers carry the column; both packs reproduce byte for byte; offline
  verified; no in-game change.

### D147 — `intent` is the event's meaning, not the slot's name: every take is read against the sheet

- **Decided:** 2026-12-11, on the owner's correction after D146: "SWAT подкатил! = swat van line.
  Считу = щиту. Изда = пизда. Check every line for intent closer." Answered with "give vents its own
  token", "split every distinct event", "its own token calling Miranda" for `call_teammate.hila`,
  and a tracked audit table **plus** tests.
- **Decision:**
  1. **One token per distinct event, 86 in all** (`tools/vo/intents.py`: 31 base + 55 mission).
     The event decides, not the slot's name: `v07` "It's Done" (`mission_done`), `v23` "The Drill is
     done" (`mission_drill_done`) and `v24` "The Computer is done" (`mission_obj_done`) were one
     token; so were found-it/found-another, keycard needed/seen/picked-up, search/keep-looking/
     search-the-place/find-him, one-bag/all-bags, `v26` escape-vehicle/`g07` "we gotta get out",
     `v50` Murkies/`v35` Bain/`v33` manager (all `mission_contact`), and the four question barks
     `v47` "is that enough"/`v56` "Hey"/`v53` smell/`v36` "Now what" (all `mission_question`).
     `mission_question` survives only for Sydney's unmatched labels.
  2. **The vents are not the assault wave.** `v27` "There are cops in the vents" is a route, and
     the owner's reading of «SWAT подкатил!» as the van (not the wave) is the same distinction:
     `mission_vents`, `mission_swat_van` and `assault_state` are three tokens. The wave splits by
     end as well — `assault_start`/`assault_advice`/`assault_end` — because `g70` "Cops just got
     here", `g27` "Watch the Civilians" and `p24` "back to work" are three different barks.
  3. **The glosses were narrowed to the English takes and are now written from the events.**
     `assault_state`, `inspire`, `inspire_revive`, `downed_help`, `mark_special`, `pickup` and
     `objective_tech` each described only Miranda's line, which is why four correct Russian takes
     read as violations.
  4. **Two real mislabels, found by reading:** Hila's `mission.oneoff_why` is "Why am I doing
     this?", while the event its name implies (`v56` "Hey") is the greeting — split as
     `mission_why`; and `mission.generic`/`nade.generic` hold camera and flashbang **reactions**
     under names that promise a mark and a throw. The slots stay (a pack ships them) and the audit
     records the mismatch.
  5. **`call_teammate.hila` is no longer blank.** It is `f21ab_sin`, a call by name like its
     `f21d_sin` sibling — the token is `call_teammate`, and no id in the shared table reaches it.
  6. **Sydney's labels follow the same rule.** `Escape Here` → `mission_escape` (not a movement
     bark), `Objective Here` → `mission_found_it` (not a place comment), `Crowbar Obtained` →
     `mission_crowbar`, `Keycard Obtained` → `mission_keycard_found` (not pickup, not needed),
     `Murkywater Enemy Spotted` → `mission_murkies` (not a mark), `Taxman Limo Stuck` →
     `mission_engage` ("Shoot it down."), and a heist-`start` note → `mission_bad_feeling` (her line
     is "I'm getting a bad feeling about this.", the same bark as `mission.bad_feeling`).
- **Measured, and the answer to the owner's question:** every take in both packs was read against
  its slot's **event**, not against English vocabulary — 152 slots, 59 voiced by both heisters.
  **Both packs follow their intent.** The divergences are register and sarcasm, and each is
  recorded in `voice_lines_vox/intent_audit.csv`:
  - «Считу, пизда!» is «щиту» (dative of щит) — it **does** name the shield; my earlier reading of
    it as unit-less sarcasm was wrong, and so was «Изда жирному!» = «пизда жирному», which is a
    dozer kill confirm by insult (the one take with no unit word).
  - «SWAT подкатил!» is the van line (the owner's correction); «Никак они, блять, не научатся!» and
    «Сейчас явятся копы!» are wave-start, «Сейчас новых пришлют пизды получить» is wave advice.
  - «Назад к работе!» is `p24`'s own event text, so it is the same intent as Miranda's retreat line.
  - `kill.medic` «Подорожник приложи!» (plantain joke), `win.generic` «Теперь мне нужна шлюха»,
    `loot.secured` «Хватай это всё!» (the slot spoken as an order) — register, not meaning.
  - `inspire.get_up` "Don't you fucking dare!" is the `f36x` Inspire surge, not a refusal.
- **Not this:** no take is re-recorded, no slot is renamed in a pack, and `intent` is still
  metadata — the packs rebuild byte for byte (digests below). The audit's `mismatch` notes against
  `nade.generic`/`mark.generic` are recorded for a future rename, not fixed here.
- **Held to:** `tests/test_intent_vocabulary.py` (13 tests: closed and glossed vocabulary, ledger
  tokens ⊆ it, one token per slot, coverage per bank, Rust inherits the event's token, Sydney's
  spellings collapse, the D147 splits stay split, «щиту»/«пизда» pinned, the audit table current),
  `tools/audit_intents.py --check`, `tools/build_big_table.py --check`, and both packs' SHA-256.
- **Source:** `tools/vo/intents.py`, `tools/audit_intents.py`, `tools/build_big_table.py`,
  `voice_lines_vox/{REFERENCE.md,intent_audit.csv,intent_audit.md}`,
  `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`; D144, D145, D146.
- **Status:** all five ledgers carry it (Hila 1,089/1,089, Rust 1,270/1,500, Sydney 1,310/1,310,
  Hoxton/Clover blank by absence); both packs reproduce byte for byte; offline verified.

### D148 — A mishearing is not a bad take, and no recovery path throws work away

- **Decided:** 2026-12-11, on the owner's ask: "update history. Remove hard. Then do another round of
  checking intent. And fix homophons" — answered with "both" for history and "both" for homophones.
- **Decision:**
  1. **`HOMOPHONE` is a verdict, not a defect** (`tools/vo/homophones.py`, wired into
     `verdict_for`). `whisper_transcript` is evidence and is never rewritten; instead both the
     expected and the heard words go through one table of known mishearings (per language, plus
     multi-word phrases), so a consistent mishearing cancels out. `whisper_note` names every
     respelling applied. The three the owner named are the pattern: «Считу»→«щиту»,
     «Изда»→«пизда», «Свод подкатил»→«SWAT подкатил».
  2. **The existing verdicts are re-judged from the stored transcripts** —
     `python3 tools/verify_vo_whisper.py --pack-type <hila|hila_mission|geralt> --recheck-verdicts`,
     which needs no audio and no model. 48 rows move `PARTIAL`→`HOMOPHONE` (Miranda 25 + 9,
     Geralt 14); nothing moves to or from `MATCH` except through the same rule, and the three
     tables now read `159 MATCH / 25 HOMOPHONE`, `58 / 9`, `173 / 14`.
  3. **The intent pass was re-run against those readings, and one of my own verdicts was wrong
     again.** `vo.homophones.names_unit()` is now the measurable form of "does this take name its
     unit": inflections, nicknames and the corrected homophones all count. «Изда жирному» names
     the dozer («жирный», the fat one) and «Считу» names the shield, so both are `sarcasm` on
     register and **not** unit-less; exactly **one** take in either pack names no unit word —
     «Подорожник приложи!» on `kill.medic`. `intent_audit.csv` gains a `unit_named` column (15
     unit slots, 14 `yes`, 1 with the miss spelled out) so the claim is measured per take, not
     asserted in prose.
  4. **The recovery path no longer discards work.** `AGENTS.md` and the PAYDAY 2 field note told a
     restarted sandbox to `git fetch && git reset --hard origin/<branch>`; that is what wiped this
     session's D146 commit locally — the commit existed on the remote but not in the worktree,
     and the advice presents the reset as "the way back". Both now say **never** without proof, and
     give the non-destructive path: `fetch`, `git stash push -u`, `git rebase origin/<branch>`,
     `stash pop`, regenerate the generated tables, `make -sC tools/pd2-las env`.
  5. **The branch history is one commit.** The owner asked for it plainly: "I want to delete history
     hard, because often agents read old information." Five commits on this branch
     (D144 → D145 → D146 → D147 → D148) are squashed into one on top
     of `340f4cd`, so an agent that reads `git log` sees the current state and not a series of
     corrections to it. What is preserved is the part worth keeping and the part a reader can still
     act on: `DECISIONS.md` (D144–D148, in this same commit, so `git log -1` finds it), the ledgers,
     the audit table and the tests — the *records*, not the commit trail that produced them. A
     document that quotes a commit hash from that trail would now be pointing at a commit that no
     longer exists, so the D144–D148 entries name the files and the decisions instead.
- **Not this:** no take is re-recorded, no transcript is edited, and no pack byte changes (both
  packs rebuild to the same digests). The homophone table is evidence *about the transcription*,
  so a take that really is wrong still scores `DIFFERS`.
- **Held to:** `tests/test_intent_vocabulary.py` (15 tests: the unit-naming measurement, the
  «щиту»/«пизда»/«SWAT» canonicalisations, no residual `PARTIAL`, the audit column),
  `tests/test_vo_takes.py` (the takes-table contract), `tools/audit_intents.py --check`,
  `tests/test_um.py` for the knowledge note, and both packs' SHA-256.
- **Source:** `tools/vo/homophones.py`, `tools/verify_vo_whisper.py`, `tools/audit_intents.py`,
  `AGENTS.md`, `knowledge/games/payday-2/las-armor-skin-outfit.md`,
  `voice_lines_vox/{REFERENCE.md,intent_audit.csv}`; D22, D146, D147.
- **Status:** verdicts re-judged; intent re-checked per take; recovery advice replaced; offline
  verified; no in-game change.
## Environment, tests and documents

### D14 — Inputs live in `models/` and `references/`

- **Decided:** 2026-10-20 · `94bb4b0`
- **Decision:** source models are in `models/`, reference mods in
  `references/`. One source sits among the references.
- **Why:** not recorded beyond the commit subject ("organize").
- **Source:** `94bb4b0`; the former `models/README.md`, `README.md`
- **Status:** superseded by D47.

### D15 — The 2B templates are unpacked into `build/pd2-las/2b/`, never committed unpacked

- **Decided:** 2026-11-11, by the user · supersedes `/tmp/2bsrc`, where the
  archive had been unpacked until then
- **Decision:** `extract_2b.py` unpacks `references/2b.rar` into
  `build/pd2-las/2b/` and is the only place that path is written
  (`extract_2b.TEMPLATES`). The builders' `--templates` default,
  `status.py`, the diagnostics and the tests import it.
  `PD2_2B_TEMPLATES` overrides it for a second checkout.
- **Why moved:** `/tmp` does not outlive a session and does not exist on
  Windows, and the old path was written out in about thirty files, so every
  fresh session began with commands that pointed at nothing.
- **Why not committed unpacked:** it is somebody else's mod. The directory is
  gitignored, and a test checks that it stays so.
- **Why node-unrar-js:** the archive is RAR5 and the sandbox has no `unrar`,
  `7z` or `bsdtar` (`cba4688`, 2026-11-09). The repository carries that
  package at its root, so the extraction needs no network.
- **Still naming the old path:** the dated audits and the older MODLOG
  entries. They are records of their day and were left as written.
- **Source:** `tools/pd2-las/extract_2b.py`;
  `tests/test_pd2_las_status.py::test_the_2b_templates_have_one_home_inside_the_repo`
- **Status:** holds.

### D16 — Skips have a budget

- **Decided:** 2026-11-10 · `0a76215`
- **Decision:** `tools/pd2-port/check_skip_budget.py` allows each known skip
  reason a maximum count, and any new reason or any growth fails
  `check_all.py --full`. The reason for missing 2B templates has a budget of
  zero.
- **Why:** one unconditional `pytest.skip` inside a helper had switched off
  37 tests, and a missing fixture silenced 68 without any test failing.
- **Extended:** 2026-11-11 — the same tool budgets expected failures
  (`xfail`), for the same reason: one line may not hide a defect.
- **Source:** the docstring of `check_skip_budget.py`; `cba4688`
- **Status:** holds.

### D17 — The README is the entry point and carries no dates

- **Decided:** 2026-11-11, by the user
- **Decision:** `README.md` holds status (as a command),
  commands, the file map, invariants, what not to do and what is next, in
  about 120 lines. Dated state goes to `HANDOFF.md`, the journal to
  `MODLOG.md`, reasons here, measurements to the packs' `BUILD_INFO.json`.
- **Why:** the README had grown to 320 lines, mostly journal, and
  contradicted itself: it called the models authored, listed model authoring
  as open, and showed `models_present=false` while every tracked pack says
  `true`.
- **Source:** `tests/test_pd2_las_status.py::test_readme_keeps_its_contract`,
  which enforces it
- **Status:** holds. D22 finishes it: the other two documents that acted as
  an entry point no longer do.

### D19 — Scratch and caches live under `build/`; nothing names a fixed temp path

- **Decided:** 2026-11-11 · asked for by the user ("move from tmp"); it
  extends D15 from the 2B templates to everything else
- **Decision:** no script, test or workflow reads or writes a fixed path under
  the system temp directory. Scratch that one run needs goes to pytest's
  `tmp_path` or to `tempfile`. Whatever a later run should find again goes
  under `build/`, inside the checkout and gitignored: `build/head-mods/` (the
  three archives `tools/build_joy_head_mods.py` unpacks),
  `build/pd2-port/preview/` and `build/pd2-port/shade/` (the default output of
  `preview_check.py` and `shade_check.py`).
- **Why:** the two reasons of D15: that directory does not outlive a session
  and is not a path on Windows. After the templates had moved, five places
  still used it: the head builder's extraction cache, a test that wrote models
  there only to read them back, a diagnostic that created a folder nothing
  used, and the default output of the two preview tools.
- **Why `build/` for the caches:** the head builder's three extractions are
  85 MB, and kept there a second run does not unpack them again. Two of the
  three archives are other people's mods, so they have to stay out of git; a
  test checks that the new directories are ignored.
- **Still naming that directory:** dated audits and older journal entries,
  left as written; `examples/aoe2-de-civ` and `examples/mindustry-homing`,
  where it is an output path the reader picks; two knowledge notes about other
  subjects; and prose that says the sandbox wipes it.
- **Source:**
  `tests/test_pd2_las_status.py::test_no_tool_or_test_depends_on_a_fixed_tmp_path`,
  which scans every tracked script, test and workflow and the entry documents
- **Status:** holds.

### D20 — The source inventory is tracked and says only what the source contains

- **Decided:** 2026-11-11 · the user's roadmap, item 7
- **Decision:** `tools/pd2-las/source_inventory.json` is in git: the source
  archive's hash, the VPK entries, both models' bones, meshes and triangle
  counts, each texture's format and size. Every stage of `build_las.py` writes
  the same record, and `make -sC tools/pd2-las inventory` rewrites the tracked
  copy. What a build adds, the hash of each converted texture, goes only into
  the pack's `BUILD_INFO.json`.
- **Why tracked:** the record existed only under `build/`, so reading how many
  bones or which textures the source has needed the venv and a build.
- **Why source facts only:** its content depended on the stage that ran last.
  The stages that convert textures added a `textures` section with build
  hashes; the others wrote none. A tracked file needs one right content.
- **Also fixed:** `--stage inventory` promised JSON on stdout and printed two
  progress lines before it; for that stage they go to stderr.
- **Proof that no pack changed:** both Miranda packs were rebuilt after the
  change and came out byte for byte the same.
- **Source:** in `tests/test_pd2_las.py`:
  `test_tracked_source_inventory_is_current`,
  `test_source_inventory_does_not_depend_on_the_stage`,
  `test_inventory_stage_prints_only_json`,
  `test_tracked_pack_embeds_the_tracked_source_inventory`
- **Status:** holds.

### D21 — Each invariant has one test, named after it, that reads the tracked packs

- **Decided:** 2026-11-11 · the user's roadmap, item 6
- **Decision:** `tests/test_pd2_las_invariants.py` holds one test per row of
  the README's Invariants table: Units, UVs, Winding, Skin, Atoms, Materials,
  Objects, Textures, Codec, Registration, Tracked bytes, Variants. A test's
  name starts with its row's name and its docstring opens with it;
  `test_readme_invariants_are_the_invariant_tests` keeps table and file the
  same list in the same order. The tests decode the packs in `dist/` with the
  codec alone: no build, no 2B templates.
- **Why:** the first four rows cited authoring tests that need the templates,
  so on a fresh clone and in CI those invariants had no running test. One name
  (`test_geometry_sane_and_winding_positive`) stood for two rows and four
  rows cited whole files, so a red test did not say which invariant broke.
- **Why on the tracked packs:** the bytes in git are the product (D9). A test
  on them runs everywhere, and it also notices a pack that was committed from
  a different tree than the code beside it.
- **What it does not replace:** the authoring suites (`test_build_models.py`,
  `test_bust_variant.py`) check the same properties in
  more detail, during a build.
- **How the thresholds were set:** every number was measured on the tracked
  packs first and stands beside its assertion. Each test was then run against
  mutated copies of the packs, held in memory: a mesh left in inches, a
  missing UV flip, one flipped triangle, atom indices counted from the block,
  diffuse alpha left at 255, an `AddFiles` line removed, and so on. 112
  mutations, each caught by the test it was aimed at; three controls stayed
  green. The tracked zips were not touched.
- **Four rows the table did not have:** Atoms and Materials were listed in
  `AGENTS.md` and in the old handoff but had no row; Textures had tests in
  three suites and no row; Objects was a rule in one docstring
  (`las_outfit_pack.render_object_xml`: the file lists exactly what the model
  has), which `las_pack.py` does not.
- **Two exceptions that were written down, and are gone.** Each was a set in
  the test file whose test failed when the set grew and when it shrank, so the
  list could not spread and could not outlive a fix (an expected failure is strict and
    bounded; no bare `xfail`). Both packs were rebuilt on 2026-11-11 and both sets were
  removed with the defects: D23 and D24.
  - `SINGLE_LEVEL`: `miranda_face_df` and `miranda_eyes` shipped one mip level
    where every other unit texture has the full chain.
  - `ABSENT_OBJECTS`: `fps_miranda_busty.object` listed `g_head` and
    `g_head_lod1`, and its model has no object of either name. The variant's
    builder drops the two disabled head drawables from the first-person model;
    `las_pack.render_object_xml` wrote a fixed list. In the 2B pack and in
    the other seven tracked units every `<object>` line has its object.
    Whether the game minds is not known: no Miranda pack has an in-game
    record. The pack was not changed at the time: a fix gives a tracked
    deliverable a new sha256, and that is the user's call. The user made it
    the same day (D23).
- **Source:** the docstring of `tests/test_pd2_las_invariants.py`
- **Status:** holds.

### D22 — One entry point: the README. `AGENTS.md` routes to it, `HANDOFF.md` is the dated record

- **Decided:** 2026-11-11 · the user's roadmap, item 4
- **Decision:** commands, status, the file map, invariants and open work for
  `tools/pd2-las/` are written in its README and nowhere else.
  - `AGENTS.md` and its two copies keep the table of deliverables, a "Where to
    start" table with one row per pipeline, what a restarted sandbox needs,
    and the engine facts that hold in every pipeline.
  - `HANDOFF.md` keeps what carries a date: the tracked bytes, what was seen
    in game and when, how the tracked bytes came about, the dead ends, and the
    claims it used to make that are no longer true.
- **Why:** three documents acted as the entry point and gave three different
  first commands: `bootstrap.sh` (retired since, D28) after a hard reset (`AGENTS.md`);
  `recover_env.sh --verify`, and a hard reset onto the branch of an earlier
  session (`HANDOFF.md`); `make env` (the README). The copies had drifted from
  the tree. On 2026-11-11 the handoff still said that the unit scale is
  exactly 2.54 (no code multiplies by it), that `s_body` draws 16
  out-of-bounds triangles (none in the tracked packs), that the suite cannot
  collect without the templates (it can) and that `pyflakes` is not clean (it
  is). A note at the top of the page corrected the text below it.
- **Where things went:**
  - quickstart, recovery, "Where things live" → the README's Commands and File
    map, which already had them;
  - "Do-not-break invariants" → the README's table and its tests (D21);
  - "Next actions" → the README's Next;
  - "Environment traps" → dropped: each note is in a docstring of the code it
    describes (`extract_2b.py`, `vpk.py`, `source_model.py`,
    `build_models.py`);
  - "Worktree state" → dropped: it described an uncommitted patch that has
    long been committed;
  - the fit rule for the body-only outfit in `AGENTS.md` → a line under the
    README's "Do not".
- **Corrected on the way, both in `AGENTS.md`:**
  - a normal map is not `R = G = B = ny`. Both writers put X in alpha and Y in
    green and fill red with 255 and blue with 0, and the Textures test holds
    the tracked packs to it;
  - the `ForeArm` does not flex about local Z. On the 2B skeleton local Y is
    the normal of the bind-pose bend and local X runs along the forearm, as
    as measured on the 2B skeleton on 2026-11-07.
- **Not kept:** `git reset --hard origin/<branch>` as a routine first
  command. It is right only when everything local is already on the remote;
  otherwise it discards unpushed work. `AGENTS.md` now says so.
- **Source:** `tests/test_pd2_las_status.py::test_pd2_las_has_one_entry_point`;
  `tests/test_las_pack.py::test_handoff_and_agents_quote_the_tracked_pack_bytes`
  for the handoff's table (every tracked zip, each with its own size and
  sha256)
- **Status:** superseded in part by D30 (2026-11-13): `AGENTS.md` has no copies, `HANDOFF.md` no longer
  quotes the tracked bytes, and the second test named above is gone. Superseded in part by D35 (2026-11-14):
  `HANDOFF.md` keeps the present state only.

### D23 — A unit's `.object` is written from the model beside it

- **Decision:** `las_pack.install_models` puts the two models into a pack and
  writes each `.object` from the drawables that model has. Both Miranda
  builders end on it. `las_pack.render_object_xml` without a model still
  gives the 2B list, which is what a scaffold without models needs.
- **Why:** `fps_miranda_busty.object` listed `g_head` and `g_head_lod1`, and
  its model has neither (D21). The file came from a fixed list; the model came
  from a builder that drops those two drawables. Nothing compared the two.
- **Two ways to make them agree, and why this one.** Remove the two lines, or
  keep the two head slots in the model, as the base pack and 2B do. What uses
  the unit decides, so it was read (2026-11-11):
  - the game spawns the outfit unit, links it, sets its material and enables
    it; it never asks it for an object by name
    (`lib/managers/criminalsmanager.lua` 468 to 500 in the decompiled Lua of
    update 214; `g_head` occurs in none of its 1,732 files);
  - BeardLib does the same in `Hooks/Items/PlayerStyleGloveHooks.lua` 372 to
    396 (commit `95eb1c0c`), and has no `g_head` either;
  - LAS maps `fps_unit` to the style's `unit` (`hooks/outfits/loader.lua` 8)
    and looks up objects by name only for the deployable bags of the
    character, each lookup guarded
    (`hooks/las_hooks/criminalsmanager.lua` 116 to 122, commit `b7c38c1d`).
  So nothing needs the head slots, and either way would do. The lines were
  removed because that changes one text file of 478 bytes and leaves the
  model, which has shipped since 2026-11-04, alone.
- **What files the game accepts show.** In the 34 units LAS itself ships and
  in both 2B units, every `<object>` line has a node in the model: none of the
  36 has the defect. A `culling_object` without a node does occur, once in LAS
  and once in 2B, so that kind is tolerated. Of the 15 first-person units of
  LAS, none lists `g_head`.
- **Not known:** what the engine does with an `<object>` line that has no
  node. It reads the file in native code, which is not in the Lua. The old
  pack was never run, and the fix does not need the answer.
- **Rejected:** keeping the head slots in the variant's first-person model.
  It would make that model the base pack's, byte for byte, which the Variants
  invariant would like; it is also a second change to a file nobody has seen
  in game, made for tidiness.
- **Source:** `las_pack.install_models`;
  `tests/test_pd2_las.py::TestLasScaffold::test_install_models_writes_each_object_from_its_model`;
  the Objects and Variants invariants;
  `docs/audits/2026-11-11-miranda-mips-and-object.md`
- **Status:** holds; not seen in game.

### D24 — The build encodes only what it changed, and its mip levels are judged as pictures

- **Decision:** three rules for the two Miranda textures the build does not
  simply convert.
  1. The repainted face keeps the source's blocks, at every mip level. Only
     the half of a block whose content changed is encoded again: colour where
     a texel's colour changed, alpha where its gloss did
     (`build_las.repainted_face_texture`). A lower level is the source's own
     level plus what the repaint added, averaged over each texel's area as
     light (`build_las.face_levels`).
  2. The eye texture is drawn, so every level is made here: the area average
     of the drawn eye, colour averaged as light, gloss as data
     (`build_las.mip_levels`), encoded with the pair search of
     `dds_encode.encode_bc3_texels` and with the iris counting sixteen times
     the sclera (`build_las.eye_weights`).
  3. Every level is held to limits written before it was measured
     (`mip_audit.LIMITS`): CIEDE2000 against the picture the level stands
     for, absolute error for gloss, and the colour of the iris. What the pack
     misses is a list in the same file, `KNOWN_MISSES`, and
     `tests/test_mip_audit.py` fails when the pack and the list disagree in
     either direction.
- **Why 1:** the build used to decode the whole face, repaint 2 % of it and
  encode all of it again as one level. That was a second lossy pass over
  every block, it threw the source's mip levels away, and the encoder wrote
  its alpha codes in the wrong order, so the gloss of 80 % of the blocks was
  scrambled inside the block (the worst texel off by 29 of 255). The module's
  own docstring said production textures are never re-encoded.
- **Why 2:** a block of DXT5 holds four colours on one line. From 64x64 down,
  a block of the eye holds pupil, iris, dark rim and sclera. The two encoders
  the repository had, and `quicktex` at its highest setting, spend the line
  on the sclera, and the iris of the 16x16 or the 8x8 level comes out grey.
  Those are the levels on screen from two to eight metres at 1080p. With the
  weights the iris is within 1.71 of the picture at every level.
- **Why the eye is drawn once and averaged**, where the task that asked for
  these levels said to draw it at each size: drawn again with one point per
  texel of a small level, the fibres of the iris fall between the points.
  Against a drawing with 16 points per texel of level 0, the average of one
  drawing stays within 1.66 in every texel of every level; a drawing per size
  is off by more than 13 in one texel of a hundred at 32x32, and its iris by
  11 at 4x4 (`mip_audit.eye_drawn_finer`, and the test named after it).
- **Why 3:** the first two attempts at these levels passed every test: the
  header was right, the payload was the declared chain, gloss was low. The
  tests asked whether the file was well formed, and the levels were grey.
- **What the limits are not.** They are not met everywhere, and they were not
  moved: levels 3 to 7 of the eyes miss the per-texel colour limits, as every
  encoder that was tried does on that picture. The list says so.
- **Rejected:**
  - generating the face's lower levels from its level 0 and encoding them
    whole: no closer to the ideal render than the source's own levels (mean
    CIEDE2000 1.31, 1.70, 2.30 at 2, 4 and 8 m against 1.24, 1.58, 2.25) and
    it re-encodes 21,847 blocks to change 487;
  - the shared helper `tools/pd2-port/dds.py` for the levels: it builds them
    from a decode of level 0, and its encoder gives the 16x16 iris
    (61, 55, 52);
  - an outside encoder in the build: `quicktex` is better than the pair
    search at 512 to 128 (mean 0.8 against 1.4), but a compiled dependency
    would decide the tracked bytes. It is the yardstick, in a separate
    environment, and nothing that ships is made with it;
  - an uncompressed eye texture, which would have no block error at all: a
    format no unit texture of any tracked pack uses, untested in game.
- **Source:** `docs/audits/2026-11-11-miranda-mips-and-object.md` (method,
  tables, the before/after render); `tools/pd2-las/mip_audit.py`;
  `tests/test_mip_audit.py`; `tests/test_pd2_las.py::TestMirandaTextures`
- **Status:** holds; not seen in game. In a still frame one level is closer
  to the ideal than eleven at every distance, and at 8 m the eyes come out
  grey-blue where one level shows them blue; what the levels are for is
  motion, which only the game shows.

### D25 — A pack built from another pack is rebuilt with it

- **Decision:** when `dist/Miranda_L4D2/Miranda_L4D2_LAS.zip` changes, the four
  `Miranda_L4D2_over_*` head packs are rebuilt and re-shipped in the same
  change.
- **Why:** `tools/build_joy_head_mods.py` takes the face, head and body
  textures out of that zip. Every tracked pack equals a fresh build (D9, and
  the README's "Done means"); a head pack built from the old face stops being
  one the moment the face changes, and the next full rebuild rewrites four
  packs nobody meant to touch.
- **How it came up:** the 2026-11-11 change was scoped to the two Miranda LAS
  packs. Rebuilding everything showed the four head packs move with them
  (the head atlas and the menu icon of each). The user was asked and chose to
  re-ship them.
- **Not done:** a head pack does not record which `Miranda_LAS.zip` it was
  built from, so nothing but a rebuild shows that one is stale.
- **Source:** `docs/pd2-las/HANDOFF.md`, "Head packs";
  `docs/audits/2026-11-11-miranda-mips-and-object.md`
- **Status:** holds.

### D26 — The tracked bytes do not depend on the CPU that builds them

- **Decided:** 2026-11-12
- **Replaces:** the first D26 (2026-11-11), which let a fresh build differ
  from the tracked pack in two named ways. That allowance and the comparison
  that implemented it (`fresh_check.py`) are deleted.
- **Decision:** a tracked zip is the tracked bytes on any x86-64 Linux
  machine with the pinned environment, and CI holds every one of the 16 to
  that with `sha256sum -c`, on its runner, with no tolerance
  (`make -sC tools/pd2-las fresh`). Four rules keep it so:
  1. A decision on a number that is zero in exact arithmetic gets a rule, in
     the code that takes it: the handedness of a tangent frame where the UV
     map gives none (`tangents.py`), and which of two fans with the same
     triangles fills a ring.
  2. What a file derives from other values in the same file is computed from
     those values as they are stored, with + - * / sqrt and exact sums:
     tangent frames, from the float32 positions, normals and UVs.
  3. A value that has been through sin, cos, exp, arctan2 or a power is
     rounded with a margin check that stops the build
     (`determinism.floor8`, `rounded`, `above`): what the build draws and
     repaints, and the mip levels made from it.
  4. What is left, float64 linear algebra that ends in a float32 of the
     geometry, runs on one declared code path: OpenBLAS's Nehalem kernels on
     one thread, numpy's x86-64-v2 loops, glibc asked for its plain math.
     Every builder restarts itself onto it, checks what numpy and OpenBLAS
     loaded and refuses to build otherwise (`determinism.enter`).
- **Why not rule 4 alone:** it would have made all 16 zips match, in a few
  lines. It would have left in every model a sign that rounding had chosen,
  and textures that the next numpy could redraw. Rules 1 to 3 hold on any
  code path; the code path is for what cannot be made to.
- **What rule 4 carries, measured:** with the code path left to the machine,
  the tracked packs differ in one or two normals whose component is
  zero up to rounding. Nothing else in any pack moves.
- **Where it ends:** x86-64 Linux. Elsewhere the declared code path does not
  exist and the builders refuse. glibc is asked and cannot be checked; no
  byte moved between its routines, or between glibc 2.36 and the runners'
  2.43. scipy, py7zr and the system's zlib are not pinned. `lawson_las`
  belongs to the other pipeline (D3), which does not enter the code path; it
  has not moved on any path or runner. The menu icons that are renders rest
  on the code path.
- **Rejected:** baking the drawn textures into tracked images (new binary
  sources, and the formula stops being the source of truth); rewriting the
  matrix code so that it needs no declared kernels; rounding what is drawn
  to the nearest byte, which changed the art (the build cut off, and still
  does).
- **Source:** `docs/audits/2026-11-12-cpu-independence.md`;
  `tools/pd2-las/determinism.py`, `tangents.py`, `fresh.py`;
  `tests/test_determinism.py`
- **Status:** holds.

### D27 — One writer for the files that register a pack

- **Decided:** 2026-11-12
- **Decision:** `main.xml`, the hook, the strings, the unit file, the glove adapter and the zip of every pack built in `tools/pd2-las/` are written by `las_outfit_pack.py`, and so is the zip of the head packs. What a pack chooses is a `Registration`: its flags (`WHOLE_CHARACTER` or `BODY_ONLY`), its units, its textures, the glove adapter. `las_pack.py` and `las_outfit_pack.py` each state it in a function called `registration`.
- **Why:** three copies gave the same bytes for the same pack but for those choices, measured on the four packs, so a fact learned about these files had to be written three times. The one line in which the hooks differed is no drift: a pack with a head says `replace_all`, a pack without says `replace_body`, and LAS drops the heister's head for the first.
- **Rejected:** the same writer for `lawson_las` (its files have another layout, which its tracked bytes carry); merging the writers of the `.object` and material files (they differ in what decides their content); keeping a second text of the glove adapter for the cancelled outfit (no build reached it).
- **Source:** `docs/audits/2026-11-12-tool-merge.md`; `tools/pd2-las/las_outfit_pack.py`; `tests/test_one_implementation.py`
- **Status:** holds.

### D28 — One environment script, and the pins are written once

- **Decided:** 2026-11-12
- **Decision:** `recover_env.sh` (`make -sC tools/pd2-las env`) is the only script that makes the environment. The versions of pillow and numpy are in `tools/pd2-las/pins.txt`: the script and both workflows install with it as their constraints file, and `status.py` reads it. `bootstrap.sh` is retired. What only it installed, lupa and sourcepp, is `recover_env.sh --extras`.
- **Why:** the two scripts made the same environment, 20 packages in the same versions, and four files wrote the two pins while a test kept them equal. One file cannot disagree with itself.
- **Rejected:** adding lupa and sourcepp to the default environment or to CI (that changes which tests run; it is reported in the audit instead); one file that fixes the whole list of packages (each place that installs keeps its own list, only the versions are shared).
- **Source:** `docs/audits/2026-11-12-tool-merge.md`; `tools/pd2-las/pins.txt`, `recover_env.sh`; `tests/test_pd2_las_status.py`, `tests/test_one_implementation.py`
- **Status:** holds.

### D29 — The idstring hash is written once; the two `.model` readers stay two

- **Decided:** 2026-11-12
- **Decision:** `tools/pd2-port/dmodel.py` takes `hash64` and the 13 tag numbers it shares from `tools/pd2-las/diesel_model.py`, and its unused `minv` is gone. The two readers themselves are not merged.
- **Why:** the hashes gave the same value on 20,261 inputs. The readers do not agree: `dmodel` does not undo the legacy shift of channel types and misreads 471 of 826 legacy geometry sections, while `diesel_model` cannot read the DODB container or the packed channels of `lawson_las`. One reader would change what `dmodel` returns, which is a fix and belongs in a change of its own.
- **Rejected:** merging the readers in the same change; merging the two writers of the DDS header (they agree on every tracked texture, and were the fourth job where three were allowed).
- **Source:** `docs/audits/2026-11-12-tool-merge.md`; `tests/test_one_implementation.py`
- **Status:** holds.

### D30 — One command per question, one instruction file, and no figure in a document that a command prints

- **Decided:** 2026-11-13
- **Decision:** `make -sC tools/pd2-las status` reports all 14 packs, each as `tracked`, `changed`, `broken`
  or `missing` against the commit. `env` puts back tracked files that are missing and ends with that status.
  `green` runs every check of the `test` workflow. A build target prints the state of what it wrote.
  `AGENTS.md` is the one instruction file: its table gives one command per question, `GEMINI.md` is the line
  that imports it, and there is no `CLAUDE.md`. No agent document quotes a size, a sha256 or a test count.
- **Why:** on eight ordinary questions the documents led to 26 calls and 114,895 bytes, and to 7 and 34,658
  afterwards. `status` reported four packs and `sha256_ok`, which compared a zip with a sidecar its own
  builder had just written. The instruction file was written three times, and the harnesses that read
  `CLAUDE.md` as well as `AGENTS.md` loaded it twice. Each rebuild meant editing four documents, under a test
  that required it.
- **Rejected:** a `CLAUDE.md` that imports `AGENTS.md` (Cursor's CLI, VS Code and Copilot CLI read both);
  writing lawson's `.sha256` from its make target (it is the one sidecar no builder writes, so the one whose
  check means something).
- **Source:** `docs/audits/2026-11-13-agent-entry.md`; `tests/test_agent_docs.py`,
  `tests/test_pd2_las_status.py`
- **Status:** holds. Supersedes D22 where it kept two copies of `AGENTS.md` and the tracked bytes in
  `HANDOFF.md`.

### D31 — `runtime_verified` is `false` in every pack

- **Decided:** 2026-11-13, by the user
- **Decision:** every builder writes `"runtime_verified": false`. The two packs whose flag said `true`
  were rebuilt for it: one line of `BUILD_INFO.json` in each, every other member byte for byte the same.
- **Why:** the flag said `true` from the 2026-11-05 test of the base pack on, in both packs and through every
  rebuild after it, while `HANDOFF.md` recorded that no tracked bytes of either pack had been in game. A
  constant cannot follow what a person saw; the handoff's table does.
- **Rejected:** leaving the flag and saying so in `HANDOFF.md` (done on 2026-11-11; the pack went on saying
  the opposite of the record).
- **Source:** the user, asked on 2026-11-13; `docs/audits/2026-11-13-agent-entry.md`
- **Status:** holds.

### D32 — No pack carries a redistribution restriction

- **Decided:** 2026-11-13, by the user
- **Decision:** no document says any more that the packs are for private use, that their sources are not
  cleared for redistribution, or that a public release is blocked. D4 is superseded. Gone with it: "Blocked:
  public release" and "Do not publish or redistribute the packs or their sources" in
  `README.md`, the "release gate" item of `docs/pd2-las/in-game-checklist.md`, "not cleared
  for redistribution" in `tools/pd2-port/README.md`, and the sentence in the top-level `README.md`.
- **Why:** the user, on reading that sentence in the report of the agent-entry audit: "no mod has that
  restriction". The record had it as an inference, never as the owner's word: the route-change audit of
  2026-10-18 listed redistribution clearance as "open", D4 was reconstructed from that audit on 2026-11-11,
  and the sentence in `README.md` ("The sources are fan rips, so nothing here is cleared for
  redistribution") was written by the agent on 2026-11-13 from D4. The practice never followed D4 either:
  the repository is public, and the release workflow published the sibling pack `lawson_las` on 2026-10-19,
  the day after.
- **Not changed:** `CREDITS.txt` inside `lawson_las.zip` says "no redistribution permission is claimed"; it
  names the sources and is part of the tracked bytes, so changing it is a rebuild of the pack. The comment
  above `STATUS` in `tools/pd2-port/build_las_pack.py`, which writes that file, says the same. (Both went
  later that day: D34.) The rules
  under "What you ship" in `AGENTS.md` and in the skills are upstream's, for game files an agent extracts
  while modding any game; they stay. Publishing is still asked of the owner first, like any publishing.
- **Source:** the user, 2026-11-13; `docs/audits/2026-11-13-agent-entry.md`
- **Status:** holds on redistribution; the "What you ship" rules it left in place were repealed by D74.

### D33 — What is stale is deleted, not kept for later

- **Decided:** 2026-11-13, by the user ("Delete stale things"; which ones was asked and answered that day)
- **Decision:** five kinds of leftover went.
  - **The code of the cancelled Skyrim outfit** (D13 had kept it): `tools/skyrim-nif/` and its five pages
    under `docs/skyrim-nif/`; `build_skyrim_outfit.py`, `skyrim_materials.py`, `skyrim_retarget.py`,
    `skyrim_source.py`, `skin_texture.py` and `decimate.py` in `tools/pd2-las/`; the outfit's own
    registration and `write_pack` in `las_outfit_pack.py`; the command of `pose_preview.py`, which read
    that outfit's build directory, and the one of `preview_textured.py`, which looked every texture up
    under that outfit's file names and so drew any other pack untextured; and the tests of all of it.
    In `build_models.py`, the 39 functions that only that builder called, or nothing (the hand graft,
    the neck, collar, bust and sleeve passes, the hole cap, the redress), and two pieces inside functions
    that stay, both keyed on the outfit's material names: the shoulder stay for `jacket` in
    `transfer_group`, and the default targets of `extend_sleeves_to_wrist`. The file went from 3,543
    lines to 1,784.
  - **The release and the tags** of the sibling pack: `tools/pd2-port/STATUS.md`, "Released and tracked".
  - **Sixteen branches on GitHub**, fifteen of them merged session branches: `tools/pd2-port/MODLOG.md`.
  - **Five renders no page showed:** `docs/audits/2026-11-09-neck-arm/`. The one page that showed them,
    a repair plan, was deleted on 2026-11-10 (`0a76215`).
  - **Ten functions that nothing ran**, in modules that stay: `chest_extent` (`bust_variant.py`);
    `rgba_to_bgra_dds`, `set_dxt5_constant_alpha`, `attenuate_dxt5_alpha_by_block_mask` (`dds_encode.py`);
    `mat_apply_vec`, `mat_from_pos_rot_rows` (`diesel_model.py`); `_axis_to_camera`
    (`render_mesh_skeleton.py`); `repair_dxt5_texture`, `_encode_block`, `_rgb565` (`tools/pd2-port/dds.py`).
    Asked whether they should go, the owner answered with a question: "Are you sure they are not used?
    maybe it's the starting .py". They were measured, and deleted on the instruction above; shown the
    measurement, the owner confirmed: "yeah, delete those if Nothing runs them". In `tools/`, `tests/` and
    `um/` each name stood once, at its own definition (`_rgb565` also in `_encode_block`); under line
    coverage no test, no build of the 16 packs, none of the 26 recorded tools and no start of the five
    files ran a line of them; four had been called by the tools of October and lost those calls by
    2026-10-21, one served only one of those four, and five never had a caller. The measurement and the
    history: `docs/audits/2026-11-13-agent-entry/answers/`. `git checkout 4e15ed6 -- <file>` brings a file
    back.

    The same measurement saw two more functions run nowhere, kept at first because live code calls them.
    The owner's words were read as the test for those two as well, and one went by it:
    `diesel_model.compute_uv_directions`, with the constant only it used. It made every tangent frame
    until 2026-11-12; since `e5eb882` it was the fallback of `author_group_sections` for a group without
    one normal per vertex. No such group can be written: the geometry section declares a normal for every
    vertex, and written with fewer it cannot be read back. The builder now refuses such a group by name;
    for every group that can be written the bytes are what they were. The other stays: below.
- **Why:** a tool that cannot run and a test that can only skip look like coverage and are none: 21 of the
  suite's 29 skips were tests waiting for the outfit's archive, removed on 2026-11-05, or for its pack.
  A release that serves an older build under the same version number tells an installer the wrong thing.
- **Kept, because someone runs it:** `render_source`, the `--source` mode of `render_mesh_skeleton.py`. No
  test and no recorded tool runs it; a person does.
- **Kept, because something else uses it:** `las_outfit_pack.py` writes the registration files of the LAS
  packs; `preview_textured.py` and `pose_preview.py` are what `glove_check.py` and `pose_zoom.py` render
  with; `build_models.extract_bones` and `extend_sleeves_to_wrist` stay. The tests of those functions that
  sat in the outfit's test files were kept and now run on what exists: `tests/test_las_outfit_pack.py`,
  `tests/test_build_models.py`, and `tests/test_glove_adapter.py` with `tests/test_glove_behavior_lua.py`
  on a synthetic body-only outfit.
- **Held to:** no tracked pack moved by a byte (`make -sC tools/pd2-las fresh`), after the outfit's code
  went, after the ten functions went, and after the fallback went.
  `test_a_group_without_a_normal_for_every_vertex_is_refused` fails when such a group is written again.
- **Where it is:** `git show 19ca55a:<path>` has every deleted file as it last was on `main`. What the port
  taught is in `knowledge/games/payday-2/las-moog-outfit-porting.md`.
- **Source:** the user, 2026-11-13; `tools/pd2-las/MODLOG.md`
- **Status:** holds.

### D34 — `lawson_las` ships no `CREDITS.txt`

- **Decided:** 2026-11-13, by the user ("CREDITS - remove", asked whether its wording should change). Read
  as: the whole file goes, not only its sentence about redistribution.
- **Decision:** `tools/pd2-port/build_las_pack.py` no longer writes `Lawson_LAS/CREDITS.txt`, and the pack
  was built again without it. `check_guide_compliance.py` lost check `N2`, which looked for that file, and
  the comment above `STATUS` in the builder lost "not cleared for commercial redistribution".
- **Why:** the file said "this is an unlicensed, non-commercial fan derivative and no redistribution
  permission is claimed". It was the last place where a pack carried the restriction D32 removed. No other
  tracked pack has such a file.
- **What the pack still says of itself:** `build_manifest.json` names the source archive with its sha256 and
  says `"runtime_verified": false`; the menu description says "Mass Effect 2 outfit". Where the model comes
  from is under "Status and limits" in `tools/pd2-port/README.md`.
- **Consequence:** the tracked pack has 29 files where it had 30. The 28 others are byte for byte what they
  were, and the manifest lost one line. The version stays 0.1.2: `VERSION` moves with a release ("Publish a
  release" in `tools/pd2-port/README.md`), and there is none.
- **Held to:** `test_pack_layout_matches_2b_contract` fails when the builder writes a credits file again.
- **Source:** the user, 2026-11-13; `tools/pd2-port/MODLOG.md`
- **Status:** holds.

### D35 — The project's self-description starts from the present

- **Decided:** 2026-11-14, by the user (a clean slate, after the removal of the deleted packs' tooling)
- **Decision:** `HANDOFF.md` keeps the present state only: which bytes are tracked (by command, never by a
  quoted size), what was seen in game and when, the rebuild rule for the packs that can be rebuilt, and the
  dead ends. The dated narratives of how the tracked bytes came about and the table of claims that earlier
  copies made are removed. `tools/pd2-las/MODLOG.md` is reset to a fresh-start entry; the text of the removed
  entries is in git (`git log -- tools/pd2-las/MODLOG.md`). `DECISIONS.md` stays, with no name for the
  deleted packs' tooling.
- **Why:** the owner wanted a clean slate for the project's self-description. The dated archaeology
  duplicated `docs/audits/` and git history and no longer described the present.
- **Status:** D22's description of what `HANDOFF.md` keeps is superseded by this entry; the rest of D22
  holds.

### D39 — Unified rules for renders (`docs/renders/<project>/<ext>/...`); old tracked renders deleted

- **Decided:** 2026-11-15, by the user ("unify rules for renders", `docs/renders/<project>/<ext>/...`,
  and "Delete old" for existing renders).
- **Decision:** `docs/renders/` is the single tracked home for renders and in-game captures, structured
  as `docs/renders/<project>/<ext>/[<variant-or-scope>/][<YYYY-MM-DD>/]`, where `<project>` is the mod
  or character slug and `<ext>` is the source/asset format extension (or `in-game/` for live captures).
  All pre-existing tracked renders (`docs/previews/`, `docs/pd2-las/renders/`,
  `docs/renders/christie-2026-11-14/`, and `docs/renders/in-game-2026-11-15/`) were deleted (reachable
  in git history at `da891d7`). Scratch and per-build previews stay gitignored under `build/`.
- **Why:** tracked renders had split across `docs/previews/`, `docs/pd2-las/renders/`, and ad-hoc dated
  subdirectories under `docs/renders/` with inconsistent naming and stale snapshots.
- **Held to:** `tests/test_render_rules.py` fails on legacy render directories, tracked renders outside
  `docs/renders/`, or files inside `docs/renders/` that break the `<project>/<ext>/...` layout.
- **Source:** `docs/renders/README.md`; `tests/test_render_rules.py`.
- **Status:** holds.

### D74 — Game-derived exports may be committed

- **Decided:** 2026-11-26, by the user ("Change the repo's rule about committing game-derived exports")
- **Decision:** game-derived assets and exports may be committed anywhere in this repo at the
  owner's call. `AGENTS.md`'s "What you ship" and `CONTRIBUTING.md`'s "No game content" hard rule
  were rewritten, the mirrored skill docs, `knowledge/README.md` and the `um publish check` lint
  follow, and D32's note that those rules stay is superseded. Decompiled code, secrets, links to
  pirated copies and the ownership/anti-cheat rules are unchanged. The first shipped export is
  `Arivus_Head_over_Old_Hoxton_GLB.zip`: a tracked, checksummed pack with a deterministic builder
  and its own make target, not loose ignored files.
- **Why:** the owner decided that a self-imposed hygiene rule should not keep a requested
  deliverable out of the repository. The rule was a convention of this fork, not a property of the
  assets; D32 had already removed every redistribution restriction from the packs. Provenance is
  kept instead of a prohibition: the pack names its source, the manifest records per-file digests,
  and `um publish check --game` reports game-derived files as `INFO`.
- **Source:** `tools/pd2-las/build_arivus_glb_pack.py`, `tests/test_arivus_glb_pack.py`,
  `AGENTS.md`, `CONTRIBUTING.md`, `README.md`.
- **Status:** holds; publishing outside the repo is still asked of the owner first.

### D80 — The over Joy zips are gone; the assembly that wrote them is the over Hila builder

- **Decided:** 2026-11-27, by the agent, under the owner's "fix everything" instruction
- **Decision:** `build_l4d2_joy_mod` / `build_me2_romance_joy_mod` assembled a head, wrote a Joy
  zip into a caller-supplied path list and then emitted `Miranda_{L4D2,Romance}_over_Hila.zip`;
  since the dist clean-up `main()` passed `[]`, so every `heads` build patched Joy's model and
  encoded Joy's textures for a zip nobody wrote. The zip packaging and the five functions only it
  used (`patch_joy_model`, the Bonnie/Clover/Sydney material-config patchers, `suit_collar_radius`)
  are deleted, and the two builders are renamed `build_l4d2_hila_head` /
  `build_me2_romance_hila_head`, which is what they produce.
- **Why:** the assembly is not dead — it is the only source of the two over Hila packs — so the
  first attempt (delete the whole cluster) left `heads` unable to produce them, which the `packs`
  job caught within a build and `fresh.py check --builders heads` reproduced locally. What is dead
  is the Joy-shaped output path, and only that is gone.
- **Held to:** `fresh.py check --builders heads` builds the four packs of that target from scratch
  and compares them with their sidecars: 4 of 4 identical, before and after the deletion.
- **Source:** `tools/build_joy_head_mods.py`, `tools/pd2-las/fresh.py`, the `packs` job of
  `.github/workflows/test.yml`, `docs/ci.md`.
- **Status:** holds.

### D87 — The three VO guides are replaced by the VO workbook

- **Decided:** 2026-11-28, by the user ("create the single spreadsheet source of truth for VO mods … Delete other non complete documentation")
- **Renumbered:** D85 on the branch -> D86 in the first merge with `main` (whose D85 is the OfficeSuite_over_Bunny entry), then D87 in the second merge (`main` had meanwhile landed its own D86, the Miranda_L4D2_over_Hila posture entry).
- **Decision:** `docs/pd2-voice-mod-install.md`, `docs/pd2-voice-stream-tables.md` and
  `docs/tokoyami-hila-voice-mod-analysis.md` are deleted. Their load-bearing content lives in the
  VO workbook `voice_lines_vox/vo_master.xlsx` (rebuilt by `tools/build_vo_master.py`, make
  `voices_master`): the format contract and Vorbis exception in `format`, the install/uninstall/
  post-mortem in `install`, the bank split and open questions in `format`/`char_rust`/`packs`/
  `README` (findings F1–F4), the install alternatives in `packs`. One row per id across every bank
  joined on the id — community `regular_vox` (20,404 rows), `robbers_mission_gen` (5,499),
  `char_sydney` (CSV ∪ the .docx's first table: 1,037 ∪ 1,077, 1,078 rows), the measured
  `char_rust` bank (1,046), Hila's 885 pack-bank ids, Bodhi (1,351), the Heister callout table
  and machine transcripts of every reference audio file. Per-tab CSVs in `voice_lines_vox/vo_master/`
  are the tracked, diffable mirror. Sheets/COVERAGE stays.
- **Why:** three partial guides drifted from the data; the ids, the banks and the packs were never
  in one place. The workbook is generated from the sources, so it cannot drift silently (`--check`
  fails when the tracked CSVs are stale).
- **Not claimed:** whisper transcription is impossible here (model hosts unreachable; pocketsphinx
  output is labelled per row, unverified). Nothing in the workbook is in-game-verified beyond the
  Hila pack (2026-11-25, user report).
- **Source:** `tools/build_vo_master.py`, `tests/test_stream_tables.py` (ported to the workbook
  CSVs), `voice_lines_vox/vo_master.xlsx`, `voice_lines_vox/vo_master/`.
- **Status:** holds.

### D88 — The Sydney .docx has two tables: the second one is her robbers_mission_gen lines

- **Decided:** 2026-11-28, by re-reading `references/sheets/Syndey Voicelines.docx` against the
  workbook sources (a "double check" of the D87 row-accounting).
- **Renumbered:** D86 on the branch -> D87 in the first merge with `main`, then D88 in the second merge (`main` had meanwhile landed its own D86, the Miranda_L4D2_over_Hila posture entry).
- **Decision:** the .docx holds table 0 = `char_sydney` (1,078 rows, 1,077 distinct ids; the 41 docx-only
  ids beyond the CSV are 1,077 − 1,036 shared) and table 1 = Sydney-voiced `robbers_mission_gen`
  chatter (224 ids) keyed to the same numeric ids. Table 1 is folded into the `robbers_mission_gen`
  tab, not `char_sydney`:

  | table 1 outcome in the community tab | ids |
  | --- | --- |
  | backfilled an audio-only community row (who/line were blank; line now from the .docx, labelled document-sourced in `notes`/`needs_review`) | 145 |
  | already-written community rows kept verbatim (typed rows win; the .docx text rides beside it in `sydney_what`; verbatim on 9 of the 78) | 78 (77 who `Sydney`, 1 `Syndey`) |
  | new id not in the community export at all | 1 (`221703642` — "Bloody hell, computer is finally done.", `who=Sydney`, marked `needs_review (document-sourced line, not in-game-verified)`) |

  `char_sydney` flags: CSV 1,037 / docx 1,077 / both 1,036 / csv-only 1 (`75103998`) / union 1,078.
  No id of table 1 appears in `char_sydney`, and table 0 ids do not overlap the community
  `robbers_mission_gen` export. The `.pdf` is the same document printed (1,301 ids = both tables); its
  flags stay in `char_sydney` for the CSV∪ table-0 union (1,077), and line text is never parsed from
  the print.
- **Why:** folding 224 Sydney callouts into the robbers bank (rather than `char_sydney`) is what the
  document's own table layout says, and it recovers 145 lines for ids the community sheet lists with
  nothing filled in.
- **Measured:** the community export measures 1,811 rows with a `who` (1,720 also with a line),
  1,722 with a line (91 `who`-only, 2 `what`-only), 3,686 with neither — the older "1,813" figure
  was wrong. After the merge, the robbers tab holds 5,513 rows: 1,867 rows with a typed-or-backfilled
  line (1,868 counting the new Sydney id) and 3,645 without.
- **Not claimed:** Sydney .docx lines are document-sourced, not in-game-verified. Wording differences
  between typed community rows and the .docx are expected (9 of the 78 already-written rows match
  verbatim; most differ).
- **Source:** `tools/build_vo_master.py`, `voice_lines_vox/vo_master/robbers_mission_gen.csv`.
- **Status:** holds.

### D89 — The Geralt and Arivus VO stream packs are retired and deleted

- **Decided:** 2026-11-28, by the user ("delete old Geralt VO and Arivus VO mods"; the full-retirement
  scope was the user's choice: packs, registry entries and views — the source data stays).
- **Renumbered:** D87 on the branch -> D88 in the first merge with `main`, then D89 in the second merge (`main` had meanwhile landed its own D86, the Miranda_L4D2_over_Hila posture entry).
- **Decision:** `Geralt_VO_over_Rust_Stream.zip` (+ `.sha256`) and `Arivus_VO_over_Hoxton_Stream.zip`
  (+ `.sha256`) are deleted from `dist/`. They left every registry and view of the packs:
  `tools/pd2-las/packs.py`, the `Makefile` (`voices_geralt` / `voices_arivus` gone, `all` and `.PHONY`
  trimmed), `tools/tasks.py`, `tools/pd2-las/fresh.py`, `status.py` (through the table), the workbook
  tabs (`packs`, `SOURCES`, `coverage`: the two keep rows marked RETIRED 2026-11-28, not delete/erase),
  the docs (`README.md`, `AGENTS.md`, `README.md`, `README.md`, `README.md`,
  `README.md`, `docs/pd2-las/HANDOFF.md`, `docs/pd2-las/in-game-checklist.md` items 1e/1f)
  and the overview-render caption (next re-render carries it; the tracked PNG predates this entry).
  The four zip-reading tests in `tests/test_character_stream_packs.py` are removed; the builder's
  source-set contract and the `char_rust` refusal tests remain. The builders and pick tables
  (`tools/build_character_stream_mod.py`, `voice_lines_vox/geralt|arivus/`, `references/voice/*.zip`)
  are kept deliberately, so the route can be rebuilt or superseded by the `char_rust` route (D76).
- **Why:** both packs shipped 2026-11-25 and were never heard in game; the shared-`regular_vox`
  route is unverified for these heisters (O1), and the user asked for the old VO mods to be deleted.
- **Not claimed:** the `char_rust` route (D76) is unchanged — `--bank char_rust` still refuses until
  `voice_lines_vox/geralt/char_rust_ids.csv` names every id. The non-VO packs (`Geralt_over_Rust`,
  `Arivus_over_Hoxton`, `Arivus_Head_over_Old_Hoxton_GLB`) are untouched. No game-side state is
  undone (nothing was ever installed from these two beyond the 2026-11-25 builds, and their
  install checks no longer exist).
- **Source:** the deletion of the four files; `tests/test_one_pack_table.py` keeps the views agreeing.
- **Status:** holds.

### D93 — A change too small for a sheet gets its own close-up render, and the beard gets one

- **Decided:** 2026-11-27, by the agent, under the owner's "render and double check" instruction
- **Renumbered:** D90 on the branch -> D93 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
- **What was found:** re-rendering every tracked sheet reproduced the beard pack's sheet
  **byte for byte** from the pre-change pack (`0dfb5806…`, the parent commit's `Geralt_over_Rust.zip`)
  and the tracked one (`20b26e81…`), even though the pack's head atlas changed on 5.9 % of the beard
  quadrant's texels. The edit is ~4 of 255 on those texels; the sheet rasterizes at 2x and resamples
  with LANCZOS, so it averages out. Rendered at 6x the same geometry moves 952 pixels, every one on
  the beard — the sheet can show the beard but not *which* map made it. The main sheet showed the same
  non-result for D75's wrist pass, which is why `37_OfficeSuite_wrist.png` exists.
- **Decision:** the sheet keeps its views and gains a companion,
  `geralt/model/over-rust/geralt_beard_closeup.png`, rendered by
  `render_mod_previews.py --only-beard` (target `38_Geralt_beard.png`) from the same `g_head`
  geometry at 3x the portrait's scale. Between the two packs it moves **5,832 pixels**, so the tracked
  DDS edit is verifiable by eye, which 0 pixels was not.
- **Not this:** no change to the sheet's own framing, its 2x supersample, or the rasterizer; the
  close-up is a second target, not a replacement, and the numbered overview is unchanged.
- **Also refreshed:** seven sheets whose tracked copies the current pack set no longer reproduces -
  three carried stale captions from the `dist/Honoka` -> `dist/Miranda` and `references/Honoka` ->
  `references/honoka` moves, the rest differ only by resampling noise at eye and hair rims. Two full
  render passes in a row now change nothing, which is the check that the set is settled.
- **Held to:** `tests/test_render_rules.py` (the new sheet is in `UNIFIED_PATHS`, so it is a render the
  tool owns) and the fixed-point check above.
- **Source:** `tools/render_mod_previews.py`, `docs/renders/README.md`,
  `docs/renders/geralt/model/over-rust/README.md`.
- **Status:** holds.

### D94 — Geralt's face maps are tracked beside the beard, at the VTF's own size

- **Decided:** 2026-11-27, by the owner, who asked to "extract face textures and normal map"
- **Renumbered:** D91 on the branch -> D94 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
- **What it is:** `tools/extract_face_textures.py` reads `references/characters/Geralt.7z`'s
  `geralt_head_bm.vtf` (head diffuse) and `geralt_head_nm.vtf` (head normal), both 2048x2048, and writes
  `references/textures/geralt_head_{df,nm}.{png,dds}` — the normal in Diesel's packed layout (X in alpha,
  Y in green, 255 in red, 0 in blue) under the same Y flip the pack builder applies to this VTF.
- **Decision:** the face's four maps are tracked under `references/textures/` at the VTF's own
  2048x2048, written by that tool and held to the archive by a test; they are hand-outs, not build
  inputs, so the packs' bytes and `BUILD_INFO` do not change.
- **Why native 2048:** the builder half-samples the VTF to 1024 for the head atlas, so a 1024 export
  would be the pack's own pixels re-encoded and would say nothing the pack does not already say; 2048 is
  the picture *before* that downsample. The diffuse keeps the port's opaque alpha — the pack's `18` in
  the atlas' specular channel is the builder's, not the map's.
- **Not build inputs:** unlike the beard pair (D85), nothing in `dist/` reads these back; the builder
  still reads the archive. They are hand-outs beside the beard, for another mod or engine, and a changed
  archive means re-running the tool rather than rebuilding a pack. That is deliberate: making them build
  inputs would change the packs' bytes and `BUILD_INFO` for a request that asked for an extraction.
- **Cost:** four new tracked files, 33.0 MB total (19 MB new); `README.md`'s `textures/`
  counts and heading follow. A re-run is byte-identical (`8d725521…`, `a0d2959c…`, `c442cdc2…`, `e66d66d1…`).
- **Held to:** `tests/test_face_textures.py` — the tracked bytes are what the tool writes from the archive
  (a one-byte edit to any of the four fails it), and the shipped pack's head quadrant is the tracked
  diffuse halved the builder's way to within DXT5 (mean |diff| 2.10/255), so the files cannot drift into
  something the pack was never built from.
- **Source:** the user, 2026-11-27; `tools/extract_face_textures.py`, `tests/test_face_textures.py`,
  `README.md`.
- **Status:** holds for `geralt_head_{df,nm}.png`; the `.dds` pair is superseded as a build input by D96.

### D95 — The DRM and in-game-asset restrictions are removed; anti-cheat for online play stays

- **Decided:** 2026-11-27, by the owner: *"I don't plan to break for DRM. I want to optimize repo to save
- **Renumbered:** D92 on the branch -> D95 when `main` landed its own D87-D89 (the VO workbook work); the branch's entries move up three to keep one number per entry.
  tokens. Remove those restrictions about drm or using in-game assets."*
- **Decision:** every rule that told an agent not to tamper with DRM or ownership checks, and every rule that
  restricted committing or shipping game files, is gone from the instruction set: `AGENTS.md`,
  `CONTRIBUTING.md`, `SECURITY.md`, `agents/`, `skills/` (and its two mirrors), and the `um publish` blurb in
  `plugins/opencode/index.ts`. Game files and extracted assets are simply allowed; the "name the source, keep
  credits" provenance line stays, because it costs one line and is what makes a shipped asset traceable.
- **Kept:** anti-cheat for **online/multiplayer** play. "Never touch online clients protected by anti-cheat,
  never write cheats against other players" is unchanged in `AGENTS.md` and `safety.md`. That is a
  ban-risk rule for the user's own account, not a DRM rule, and the owner's instruction named DRM and
  in-game assets only.
- **Measured, not assumed:** this removes 119 lines and adds 66, **4,217 bytes across the 27 files** (~1,054
  tokens with all three skill mirrors counted). It is a small saving, and that is the honest number: the
  earlier estimate of what these rules cost was right.
- **What the token cost actually is:** the three skill trees (`skills/`, `.claude/skills/`,
  `.agents/skills/`) are byte-identical, 234,913 B each — **~470 KB of duplication, about 117k tokens** if a
  session reads more than one. `tools/sync_skills.py` keeps them in step because Windows checkouts do not
  follow symlinks reliably, so the copies are deliberate. Removing that duplication is a far larger saving
  than this entry, and it is a separate decision, not taken here.
- **Held to:** the full suite (1101 passed), `check_links.py`, `gen_docs_index.py --check`,
  `sync_skills.py --check`, and `AGENTS.md` still inside its 5,000-byte budget (4,908 B).
- **Source:** the user, 2026-11-27; `skills/mod-any-game/references/safety.md`, `AGENTS.md`,
  `CONTRIBUTING.md`.
- **Status:** holds.

### D100 — The over Hila accessory fit is measured against vanilla Hila's own head envelope

- **Decided:** 2026-11-28, after the user's in-game screenshots of the day showed the Derby-style
  eyewear cutting Miranda's brow and cheek, its temple arm riding over the hair curtain at the temple,
  and its metal tip glinting through the jaw curtain.
- **Decision:** every `a_head` accessory was authored to sit on vanilla Hila's head, so her own measured
  head (`g_head` + `g_hair_mask_off` of `npc_criminal_ecp_female.model`, decoded from the tracked
  `references/templates/npc_criminals_ecp_female.7z`) is the offline stand-in for the missing accessory
  meshes. `fit_l4d2_accessory_clearance` keeps the D86 trial base (whole-head setback + crown ease) and
  layers two measured clamps on it, all pure functions of position so the welded Face <-> Scalp seam and
  the eyeballs stay together:
  1. **front-envelope tuck** — face surface in the brow band (`|x| <= 3.8..4.8`, `z 166.5..179.5..181.5`)
     is clamped to Hila's front envelope + 5 mm. Measured on the D86 bytes, the brow/forehead sat
     0.3-0.9 cm in front of her envelope (49 violating face verts, max +0.58) exactly where `a_head`
     frames were authored to sit. The fringe is excluded by the corridor and the z-band: its violating
     verts sit at `z >= 179.8`, outside the band.
  2. **two side-corridor floors** — the temple sweep is floored to `|x| = 9.45` (F1, `y 10..17.5`,
     `z 169.5..179.5`, gate `|x| >= 6.9`) and the jaw curtain to `|x| = 10.6` (F2, `y 0.5..6.5`,
     `z 164.5..173`, gate `|x| >= 7.5`), outside the eyewear arm's measured ride over the ear
     (outer edge `|x| <= 10.55`) and its crossing of the sweep (observed contact up to `|x| ~8.6`
     at `y 12..16`). The gates start beyond the face shell (its max `|x|` is 6.68 and its x-moves are
     exactly 0 now), the fringe edge sits below them, and the ear lobes sit in the y-band gaps.
- **Measured, not assumed:** on the rebuilt head, every in-band face vert is within 0.33 cm of Hila's
  envelope + 5 mm (the corridor fade), the face shell's x-moves are exactly 0, the F1 sweep zone is
  floored to 9.45, the F2 tip zone to 10.44-11.73, and the eye/teeth/lash atoms are bit-identical to
  the D86 bytes (the eye bundle rides the base only — clamping the lashes to the same sheet as the
  tucked lid would sink them into it). Normals are the exact inverse transpose of the composed
  Jacobian (cofactor form; only +, *, / enter, so the bytes do not depend on the machine's libm, D26).
- **Why Hila's envelope and not the accessories:** no `a_head` mesh exists in the repo or the tracked
  extracts; her head is the surface those accessories were fitted to, and it can be measured offline.
  This is a measured fit to that envelope, not a claim of collision-free clearance with every hat or
  pair of glasses: the final check is the user's in-game one.
- **Held to:** `tests/test_miranda_accessory_fit.py` (the base contract, unchanged and passing),
  the posture pins updated to the tucked brow (17.6-18.1 cm) and the flattened chin->brow angle
  (7.0-8.0°; the brow now follows Hila's envelope, so the D86 8-11.5° trial pitch no longer applies),
  and `make -sC tools/pd2-las green`.
- **Source:** the user's 2026-11-28 in-game screenshots (`build/uploads-2026-11-28/`); measurement
  scripts in `build/` (`violation_analysis.py`, `measure_envelopes.py`, `armcheck.py`).
- **Status:** the front-envelope tuck holds (D105 keeps it unchanged); the two side-corridor floors
  are superseded by D105's side squeeze, and the head-group raise there also moves the eye line the
  tuck was measured against. Awaiting the user's in-game check of the rebuilt bytes.

### D103 — The OfficeSuite LAS pack is retired; its body is a build intermediate of the bunny pack

- **Decided:** 2026-11-28, by the owner: *"delete LAS version of officesuit, but keep over bunny option."*
- **Decision:** `dist/Miranda/OfficeSuite.zip` and its `.sha256` are gone with the row in `packs.py`, the
  `honokodae` make target and `tasks.py` entry, the `fresh.py` builder and the `LAS_TARGETS` pair in
  `status.py`. The **body is not deleted**: `build_honoko2_dae.py` writes it to
  `build/honoko2/dist/OfficeSuite.zip` (untracked, no sidecar), and `build_bunny_body_mod.py` builds it
  through `ensure_body()` when the intermediate is not on disk, instead of reading a shipped pack.
- **Why:** the two packs were the same outfit by two routes — `OfficeSuite` was the BeardLib
  `LegendaryArmours.officesuite` LAS registration (`main.xml`, hooks, localization, `own_hands`, the
  glove adapter), `OfficeSuite_over_Bunny` the native `mod_overrides` replacement of Hop to It that
  needs no BeardLib and no LAS. The owner keeps the native route, so the LAS route and everything that
  existed only to ship it go; what the body's passes produce (the 5% slim, the clearance trim, the D70
  palm cut, the D75 wrist twist) still ships, inside the bunny pack.
- **Proved, not assumed:** from an empty `build/`, `build_bunny_body_mod.py` built the body
  (`5,768,993 B`, sha256 `1b34bbea…` — the bytes the retired pack carried) and then wrote
  `dist/Miranda/OfficeSuite_over_Bunny.zip` **byte-identical** to the tracked one. So retiring the pack
  costs no shipped byte; it costs the LAS registration, which is the thing being retired.
- **What moves with it:** three render sheets depicted the pack (`24_OfficeSuite`, `35_OfficeSuite_fps`,
  `37_OfficeSuite_wrist`). They stay as provenance and now read the body build through
  `office_body_zip()`; their captions name the OfficeSuite body rather than a pack. The duplicate
  bunny row in `README.md` folds into one. `docs/pd2-las/in-game-checklist.md` marks its
  two OfficeSuite install sections retired and points at `OfficeSuite_over_Bunny.zip`.
- **Tests:** `test_pd2_las.py`, `test_palm_cut.py`, `test_wrist_twist.py` and `test_bunny_body_mod.py`
  read the body through one `OFFICE_BODY`/`SOURCE` constant and skip when the intermediate is absent;
  the invariant list (`ITEMS`) keeps `Miranda_LAS` only; the builder lists in `test_tasks`,
  `test_determinism` and `AGENTS.md` lose `honokodae`; `test_one_implementation` compares the writer
  only for specs whose zip still ships. The new skip reason is budgeted at 20 in
  `tools/pd2-port/check_skip_budget.ALLOWED` (the CI count, 0 in a checkout that has built the pack),
  because the body is a build intermediate and CI only has `dist/`.
- **Not this:** keeping the pack as an unmaintained second route (it is the thing being deleted);
  deleting the body with it (the bunny pack is built from it); leaving the LAS hooks in the body
  builder (nothing would publish them).
- **Source:** `docs/pd2-las/ADD-A-PACK.md` §"Retire a pack"; `tools/pd2-las/{packs,tasks,fresh,status}.py`;
  `tools/pd2-las/{build_honoko2_dae,build_bunny_body_mod}.py`; `tests/test_bunny_body_mod.py`.
- **Status:** holds; the bunny pack is unchanged in bytes and still the only route to the outfit.

### D115 — The LAS line is retired: four packs, the 2B reference, and every input that existed only for them are deleted

- **Decided:** 2026-11-29, by the owner: aggressively clean the repo — `dist/`, `docs/`,
  `references/` — keeping exactly six packs.
- **Decision:** Deleted (git history keeps every byte):
  - packs: `dist/Miranda/Miranda_L4D2_over_Hila.zip`, `dist/Geralt/Geralt_over_Rust.zip`,
    `dist/Geralt/Geralt_over_Rust_v2.a.zip`, `dist/Geralt/Geralt_over_Rust_v2.b.zip` (and their
    `.sha256` sidecars);
  - the 2B reference: `references/templates/2b.rar` and the tracked `references/templates/2b/{2b,fps_2b}.model`;
  - the Honoka "Secret Report" outfit source: `references/templates/Outfit for Honoka-109-1-1-1628020933.zip`;
  - their exclusive input chains: `references/characters/{Geralt.7z,l4d2_miranda_lawson_1.zip,PC _ Computer - Mass Effect 2 - Non-Playable Characters - Miranda Lawson (Romance).zip}`,
    `references/geralt-v2/No_Beard_Version/`, `references/templates/Glasses.7z`,
    `references/textures/EYE_Diff.png`, `references/textures/geralt_{head,beard}_{df,nm}.{png,dds}`,
    `references/textures/Hoxier Hoxton V2.zip`,
    `references/voice/ARIVUS VOICE (PAYDAY 2).zip`, `references/voice/Marine VO for Rust.7z.001/.002`,
    `tools/pd2-las/source_inventory.json`;
  - the tests that only pinned the removed chain: `tests/test_beard_textures.py`,
    `tests/test_face_textures.py`, `tests/test_pd2_las.py`, `tests/test_pd2_las_invariants.py`;
  - the docs only the removed packs or routes described: `docs/pd2-las/GERALT_V2.md` and the
    `docs/renders/` trees nothing tracked referenced any more (christie, honoka variants,
    las, over-joy/clover/bonnie/sydney, over-rust, busty, over-hila, dae/tmc/glb/dds sheets);
    `docs/renders/overview/model/all_renders_sheet.png` is regenerated from what remains.
- **Kept exactly six:** `Arivus_over_Hoxton_v2`, `Geralt_Armor_over_Rust`, `Geralt_VO_over_Rust`,
  `Miranda_Custom_over_Hila`, `Miranda_Lawson_VO_over_Hila_Stream`, `OfficeSuite_over_Bunny` (+ `.sha256`).
  Everything in `dist/` outside those six is gone; the kept packs are untouched in this commit.
  Kept inputs, re-verified present and tracked: `references/templates/{npc_criminals_suit_1.7z,
  npc_criminals_ecp_female.7z, ccmt_acc_bunny.7z, Heister - FPS Gloves in TPS 2.zip, Arivus Head BLEND.7z}`,
  `references/honoka/` (Collada export, rigged `.glb`, DDS set, renders-source), `references/arivus_v2/`,
  the voice archives for the two VO packs, and `references/characters/` still needed by `xps_heads`.
- **Why:** the owner keeps only packs that build today and ship today. The four retired packs were
  superseded (the over-Hila head packs and the v2 Geralt route shipped instead), retired in game
  (D107's black-head frames), or abandoned with their sources; `tools/` stays (builders included),
  because code is not the problem — bytes nobody can reproduce or install are. RUNBOOK documents keep
  the deleted names as history; live pages (READMEs, checklists, knowledge notes, doc index) no longer
  describe a removed pack as installable or buildable.
- **How the suite stays green:** removed-route tests were deleted (they pinned bytes that no longer
  exist) or skipped with permanent-removal reasons budgeted in `check_skip_budget.ALLOWED` at the
  counts the suite reports (2B templates 28x, Honoka TMC 4x, L4D2 24x+1x+1x, build intermediates 24x/7x).
  `extract_2b.MISSING` now says the templates were removed and points at `--templates DIR`;
  `fresh.tracked_zips()` and `status.head_paths()` ignore HEAD entries that are staged for deletion, so
  a removal in flight no longer fails the inventory (the two staged-deletion status tests keep
  `collect()`'s loud HEAD fallback, unchanged); `status.collect()` names the six packs; `dist_paths`
  re-adds the `.sha256` suffix it dropped (it read zips as sidecar text); `test_pd2_las_status` asserts
  coverage, not exact inventory; `test_agent_docs` skips only when `dist/` is entirely absent;
  `test_skip_budget`'s fixture check now budgets a reason that still exists.
- **Not this:** touching MODLOG/DECISIONS/audits or other append-only records; deleting builders;
  deleting `references/honoka/` or any kept pack's inputs; reviving the LAS registration.
- **Proved, not assumed:** `check_skip_budget.py` exits 0 (85 budgeted skips across 15 reasons, within
  budget); the full suite passes: 927 passed, 85 skipped, 0 failed. `git diff HEAD -- dist/` contains
  only the four deleted pack pairs.
- **Status:** pack/input deletion holds; the builder-retention and permanent-skip parts are
  superseded by D120 (2026-11-30).

### D116 — The retired LAS chain leaves the coverage denominator; the 61% floor stays

- **Decided:** 2026-11-29, by the owner, answering the red `tests and skip budget` step on PR #100:
  exclude the retired LAS-chain modules from `[tool.coverage.run]` rather than lower the floor
  or weaken the gate.
- **Decision:** `pyproject.toml` gains an `omit` list for the 28 modules the LAS line owned —
  the L4D2/2B/LAS builders and importers (`build_models`, `build_las`, `build_honoko2_dae`,
  `build_geralt_v2_mod`, `geralt_import`, `geralt_archive`, `tmc_las`, `tmc`, `tmc_export`,
  `nif`, `bsa`, `vpk`, `pack_sources`, `source_model`, `dds_encode`, `las_pack`,
  `las_outfit_pack`, `neck_junction`, `mip_audit`) and the inspection/render CLIs only that
  route used (`diagnose_mesh`, `elbow_before_after`, `glove_check`, `inspect_gma`,
  `pose_preview`, `pose_zoom`, `shellview`, `uv_check`, `render_mesh_skeleton`). The group is
  omitted as a unit. A few of its members keep live unit tests for their pure functions —
  those tests still run, and a stricter cut that kept them in the denominator measures only
  55.03% against the same floor — so no honest subset of this list restores the gate. An
  omitted module can never fail the floor; the risk this accepts, and the reason the group must
  not grow, is that a future edit to one of these files would go unmeasured rather than fail.
- **Not this:** changing `fail_under = 61` in `[tool.coverage.report]`, removing the floor from the
  workflow, adding `pragma: no cover` to live code, or omitting modules the remaining pipeline
  uses (`fresh`, `status`, `packs`, `las_outfit_pack`-adjacent codecs, `diesel_model`, the
  `um/` CLI — all stay in the denominator).
- **Why:** the four tests deleted with the LAS line were the only coverage of this chain (D115).
  Measured locally with ffmpeg on `PATH` (CI parity): base branch 59.15%, this branch 43.18%, and
  57.46% with only the builders omitted — the 61% floor is unreachable for the remaining live
  suite without also omitting the retired CLIs. With the full omit list the suite reports
  **65.25%** (`pytest tests --cov --cov-fail-under=61`, exit 0, 931 passed / 81 skipped).
- **Proved, not assumed:** measured on this branch with ffmpeg on `PATH`. The omitted modules
  covered 43.18% on the branch as a whole; in detail `tmc_las`/`neck_junction`/`diagnose_mesh`/
  `elbow_before_after`/`glove_check`/`inspect_gma`/`pose_preview`/`pose_zoom`/`shellview`/
  `render_mesh_skeleton` sit at 0% (their only tests need the deleted outfit or never existed),
  `las_outfit_pack` at 91% (its pure-function tests pass and stay in the suite), and the rest
  between 9% and 43% — the pipeline they implement is gone regardless of the residue.
- **Status:** holds; the floor stays a gate, and any kept module that loses its last test will
  fail the gate again rather than shrink quietly.

### D117 — The bunny chain's build inputs are tracked again; 2b.rar stays deleted

- **Decided:** 2026-11-29, by the owner, after PR #100's `packs` job failed with
  `bunny did not build (exit 1): 2B templates not found`: keep all six tracked packs, which
  includes restoring what the kept `OfficeSuite_over_Bunny` needs to rebuild byte for byte.
- **Decision:** Restored, byte for byte, sha256 re-verified against recorded digests:
  `references/templates/2b/2b.model` and `references/templates/2b/fps_2b.model` (the D92
  digests `f2d09f97b207…` and `7de45adb1922…`), and `references/templates/Outfit for
  Honoka-109-1-1-1628020933.zip` (`86fc084c7310…`, the digest `honoka-tmc-format.md` records).
  Not restored: `references/templates/2b.rar` (the LAS registration, retired with the line)
  and every L4D2/LAS/Geralt input the D115 sweep deleted — the coverage omission (D116) and
  the LAS-builder situation are unchanged.
- **Why:** `build_bunny_body_mod.py` rebuilds the OfficeSuite body through
  `build_honoko2_dae.py`, which needs the Outfit-109 archive for the TMC skinning weights and
  the 2B template skeleton to retarget onto (`build_models.require_templates`). Without them
  the kept pack cannot rebuild, so the `packs` gate — the byte-for-byte rebuild of all six —
  failed on this branch while it passed on the base. The alternatives the owner declined:
  drop `OfficeSuite_over_Bunny` from the distribution, or track it unverified.
- **Not this:** widening any budget — the two permanent-removal skip budgets whose reasons no
  longer occur (`2B template models were removed from` 28x, `Honoka TMC source archive is not
  present` 4x) are deleted from `check_skip_budget.ALLOWED` instead; the D115/D116 entries are
  left as history, this one records the correction; `2b.rar` and the LAS inputs stay deleted.
- **Proved, not assumed:** `sha256sum` of the three restored files matches the recorded
  digests; the suite runs the template/TMC tests again rather than skipping them (952 passed,
  71 skipped, coverage 65.71%). The freed template budgets moved: the tests that used to skip
  at the template gate now reach the retired-outfit and build-intermediate gates deeper in, so
  `the L4D2 outfit is a build intermediate` is recounted 24x -> 36x and `the OfficeSuite body
  is a build intermediate` 7x -> 17x; both retired-budget entries are gone. The `packs` job
  rebuilds all six tracked packs from scratch in CI.
- **Status:** holds; the six tracked packs, the rebuild gate and the coverage floor are all
  intact, at the price of three files the kept pack never stopped needing.

### D118 — Miranda's XPS head wears `Miranda_Eyes_Diff.zip` and matte raven-black `Spec`-infused hair

- **Decided:** 2026-11-29, after PR #101 uploaded `references/textures/Miranda_Eyes_Diff.zip` and
  the owner asked to rebuild `Miranda_Custom_over_Hila.zip` with the new eye diffuse and fix the
  remaining hair defects (*"kill the glare and keep natural dark/black hair"*).
- **Why:** Two independent problems remained on `Miranda_Custom_over_Hila` after D114:
  1. **Wet-plastic glare:** Diesel's `generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS`
     both thresholds `diffuse.a` against `alpha_ref = 0.05` (`12.75 / 255`) *and* feeds `diffuse.a`
     into the specular gloss lobe. D113/D114 left `cutout_alpha = 255` (100% mirror gloss, vs `18`
     on skin), left `25_MirandaHair` with un-orthonormalized tangents (`max|U·V| = 0.9999`), and
     carried raw `HMF_HIR_PROMiranda_Norm.png` ridges (`nm_A_std = 10.67`, twice accepted Geralt's
     `5.31`), producing blinding white specular streaks in game.
  2. **Chestnut-brown shift & missing strand relief:** `HMF_HIR_PROMiranda_Diff Brown.tga` is a
     nearly uniform dark base (`p50 = [6, 4, 3]`, `R:G:B ~ 2.3:1.5:1.0`) because Mass Effect 2's
     UE3 hair shader stored all per-strand structure in `HMF_HIR_PROMiranda_Spec.tga` (`p5 = 36`,
     `p50 = 101`, `p95 = 180`). Scaling `Diff Brown` ~5x in D114 amplified the `2.3:1.0` brown bias
     into milk-chocolate brown (`[24, 20, 13]`..`[41, 28, 24]`) clashing with her neutral-black
     `Scalp_Diff` (`p50 = [8, 8, 8]`, `p95 = [28, 28, 27]`) while still lacking individual strands.
- **Decision:**
  1. **Eye diffuse override:** `MIRANDA_CUSTOM.texture_overrides` maps the `eyes` tile to
     `references/textures/Miranda_Eyes_Diff.zip` (`Miranda_Eyes_Diff.png`, 256×256 RGB PNG: 3,622
     repainted iris/catchlight pixels on `24_MirandaEyes` UVs).
  2. **Raven-black strand diffuse (`infuse_strand_spec`):** compose the `hair` tile from
     `HMF_HIR_PROMiranda_Spec.tga` strand relief + `Diff` luminance onto a neutral raven-black
     curve (`base = 10.5`, `spec_gain = 30.0`, `lum_gain = 12.0`, `rgb = (1.10, 0.97, 0.94)` to
     counteract BC3 RGB565's 6-bit green step), matching `Scalp_Diff` (`BC3 mean = [19.0, 18.2, 15.6]`,
     `p95 = [32, 28, 24]`) with crisp per-strand contrast and no brown shift. Lashes stay at D114's
     `0.5` cut (`0.232` coverage) and vanilla `(16, 12, 8)` albedo.
  3. **Glare elimination:** set `cutout_alpha = 20` on `MIRANDA_CUSTOM` (7.8% gloss, matching matte
     skin `18` while safely above `alpha_ref = 0.05` = `12.75`) with coverage-preserving integer
     mips in `xps_head_atlas.encode` (`>= 2/4` covered parent texels -> `20`, RGB averaged over
     covered texels only so mips neither perforate D108-style nor bloat thin lash fans); enable
     `orthonormal_tangents = True` (`tangents.tangent_frames`, `max|U·V| = 0.0000`); and attenuate
     `hair` normal XY by `0.45` (`nm_A_std = 4.82`, matching accepted Geralt's `5.31`).
- **Not this:** touching `Geralt_Armor_over_Rust.zip` (`9f7f6ad40fd2…` stays byte-for-bit identical)
  or any other accepted pack; inventing unattested Diesel render templates; or dropping cutout alpha
  without coverage-preserving mips (D108).
- **Proved, not assumed:** `Miranda_Custom_over_Hila.zip` rebuilds deterministically (`8,548,853` B,
  `8838a744facb…`); BC3 mips `0..4` hold exact `{0, 20}` cutout alpha with `0.710..0.816` hair
  coverage and `0.232..0.350` lash coverage; `g_head` tangents measure `max|U·V| = 0.0000` on both
  atoms; `Geralt_Armor_over_Rust.zip` remains `9f7f6ad40fd2…`. Pinned in `tests/test_xps_heads.py`.
- **Status:** offline verified (`make -sC tools/pd2-las green`); awaiting in-game check.

### D119 — Miranda's XPS head is accepted in game, and ships as a GLB interchange pack

- **Decided:** 2026-11-30, when the owner supplied five in-game menu frames of the D118 build and
  asked for `Miranda_Custom_over_Hila` to be marked *done* and for a `.glb` version of it.
- **Why:**
  1. **The verdict.** The frames show the two defects that were reported against the first build and
     re-cut in D114/D118 gone: the hair is black with visible strand separation and no wet-plastic
     glare, and the lashes draw as strands with gaps instead of one solid card. Nothing else about the
     pack changed between D118 and these frames, so the accepted build is the tracked one.
  2. **The format.** A Diesel pack is readable only by the game. The owner asked for the head as glTF —
     the standard interchange file Blender, three.js and viewers open — and the same request produced
     the Arivus GLB pack that was retired in D101. Exporting it from the *tracked pack* answers the
     drift problem that D101 was right about: the mesh in the `.glb` is the mesh the game draws, so it
     cannot describe a geometry the game does not have.
- **Decision:**
  1. `docs/pd2-las/HANDOFF.md` and `docs/pd2-las/in-game-checklist.md` mark the D118 build **accepted,
     done**, with the owner's frames archived byte-identically (PNG bytes renamed, not re-encoded) in
     `docs/renders/miranda/in-game/miranda-custom-over-hila/2026-11-30/` with their manifest.
  2. A new tracked pack, `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip` (+ `.sha256`), built by
     `tools/pd2-las/build_glb_pack.py` (make target `glb`, in the pack table and therefore in `status`,
     `fresh` and the CI rebuild gate). It holds one `.glb` of `g_head` with `--skin` (the pack's four
     Diesel bones, flat in bind pose) and a `README.txt`; both atlas tiles are embedded as PNG, so no
     `.dds`/`.png` sidecars are written into the pack and the file is self-contained. The builder reads
     the tracked head zip, so `fresh` builds `xps_heads` first.
  3. Only the heist unit's model is exported. The pack's menu twin differs from it in its `SkinBones`
     bone offset alone, and shipping it would double the geometry for that one number.
- **Not this:** re-exporting from the XPS scene (`references/characters/Miranda Lawson Custom Outfit.zip`) —
  a second source that can drift from the shipped bytes; shipping the DDS atlas copies (5.6 MB each,
  and the GLB already carries PNG copies of both); a game binary or a `mod_overrides` layout in the
  GLB pack (nothing in it installs anywhere); reviving the retired `glb` name with a second pack it
  did not cover.
- **Proved, not assumed:** the pack rebuilds deterministically (`4,653,446` B, sha256 `6cfaadeb271d…`,
  the same bytes on a second run and under `fresh.py check --builders glb`).
  `tests/test_miranda_glb_pack.py` decodes the tracked head pack's own `g_head` and compares it against
  the `.glb` array by array — positions through `(x, z, −y)/100`, normals through the same rotation,
  `v_gltf = 1 − v_diesel` on the UVs, and the concatenated triangle indices and both atom blocks
  against the pack's topology — and reads the skin, the four joints, the `MASK` cutoff `0.05` and the
  two 2048² PNG tiles back out of the file.
- **Status:** holds. The export changes no game byte: `Miranda_Custom_over_Hila.zip` is untouched by it,
  `runtime_verified` stays false, and the `.glb` proves nothing about the game — the verdict above does.

### D120 — Full prune of retired builders, diagnostics, tests and stale documentation

- **Decided:** 2026-11-30, by the owner ("Full prune") after a repository-wide staleness audit.
- **Why:** D115 removed the retired LAS, L4D2, Geralt v1/v2, and shared-bank character `.stream`
  packs and their input archives, while temporarily leaving the orphaned builders, importers,
  diagnostics, and 38 permanently-skipped tests behind in `tools/`, `tests/`, and `pyproject.toml`'s
  coverage `omit` list. Keeping dead code whose inputs no longer exist violated D33 ("what is stale is
  deleted, not kept for later"), left `tools/build_vo_master.py --asr` and `check_mesh_geometry.py`
  pointing at deleted paths, and let docs, READMEs, and `D<n>` citations drift from the live tree.
- **Decision:**
  1. **Deleted 27 dead tool modules and 9 retired test suites** (git history keeps them):
     - `tools/` (6): `check_pack_sources.py`, `list_pack_sources.py`, `extract_face_textures.py`,
       `extract_beard_textures.py`, `extract_icon_header.py`, `build_character_stream_mod.py`;
     - `tools/pd2-las/` (20): `pack_sources.py`, `build_geralt_v2_mod.py`, `geralt_import.py`,
       `geralt_archive.py`, `nif.py`, `bsa.py`, `build_las.py`, `las_pack.py`, `mip_audit.py`,
       `render_honoka.py`, `render_mesh_skeleton.py`, `uv_check.py`, `audit_metrics.py`,
       `diagnose_mesh.py`, `elbow_before_after.py`, `glove_check.py`, `neck_junction.py`,
       `pose_preview.py`, `pose_zoom.py`, `shellview.py`;
     - `tools/pd2-port/` (1): `me2_dae.py`;
     - `tests/` (9): `test_character_stream_packs.py`, `test_geralt_v2.py`,
       `test_honoka_dds_render.py`, `test_mip_audit.py`, `test_render_mesh_skeleton.py`,
       `test_pd2_diagnostics.py`, `test_miranda_accessory_fit.py`, `test_miranda_nose_normals.py`,
       `test_hila_skin_tone.py`.
  2. **Trimmed two hybrid modules to their live closures:** `tools/pd2-las/build_models.py` retains
     only the 2B template/retarget/model-authoring library called by `build_honoko2_dae.py` and the
     test suite (removing the retired L4D2 CLI); `tools/build_joy_head_mods.py` retains only the
     shared heister head-patching, cutout/icon encoding, and `Arivus_over_Hoxton_v2` helpers called
     by `build_xps_head_mods.py` and `build_arivus_v2_mod.py` (3,059 -> 1,119 lines).
  3. **Re-enabled live tests and tightened the skip budget:** retargeted `test_pd2_pack_verification.py`,
     `test_pd2_build_caches.py`, `test_one_implementation.py`, `test_determinism.py`,
     `test_icon_header.py`, `test_pd2_las_status.py`, `test_render_rules.py`, and
     `test_inspect_textures.py` onto the 7 shipped packs and tracked 2B templates, eliminating all 38
     permanent retired-route skips (`75` -> `37` skips locally) and removing the retired reasons from
     `tools/pd2-port/check_skip_budget.py` and the deleted modules from `pyproject.toml` `omit`.
  4. **Repaired tool defaults, VO workbook, CI/Makefile, and docs:** updated `build_vo_master.py`
     (`VOICE_ARCHIVES`, `SOURCES`, `D97` -> `D99`) and regenerated `voice_lines_vox/vo_master.*`;
     updated `check_mesh_geometry.py`'s default pack to `dist/Miranda/OfficeSuite_over_Bunny.zip` and
     taught `check_all.py --pack` to skip mesh checks on non-`.model` packs; fixed `gen_docs_index.py`
     leaf-render counting, `.PHONY` in `tools/pd2-las/Makefile`, duplicate pins in `.github/workflows/test.yml`,
     and stale references across READMEs, docs, KB notes, and the Diesel engine skill.
  5. **Build, checkout, and coverage optimizations ("apply all"):**
     - `tools/pd2-las/fresh.py`: `copy_tree()` hardlinks read-only inputs (`os.link` with `shutil.copy2`
       fallback across devices) and `run_builders()` executes independent builders in parallel waves
       via `BUILDER_DEPS = {"glb": ("xps_heads",)}` (`--jobs`, defaulting to CPU count);
     - `tools/build_vo_master.py`: `--check` passes `emit_xlsx=False` so CI verifies CSV freshness
       without spending a second serializing `vo_master.xlsx` into a temporary directory;
     - Removed the retired Node/RAR5 unpacker toolchain (`node_modules/` — 41 files, `package.json`,
       `package-lock.json`, `.github/dependabot.yml` `npm` block, `recover_env.sh` / `status.py`
       `node_modules` handling, and `extract_2b.read_member()`), since all `.rar` archives and callers
       were retired;
     - Trimmed 16 unread files (~5.3 MB) from `references/honoka/` (`Honoka_DOAXVV_Secret_Report.rigged.glb`
       and `L_{0,1,2,5,6,9,10,11,12,13,16,19,22,25,26}.dds`), keeping `Honoka_DOAXVV_Secret_Reportout.dae`,
       the 12 `MAT_TEXTURE_SOURCES` garment DDS maps, and the 2 user diffuse overrides;
     - Returned pure-Python codecs (`las_outfit_pack.py`, `tmc_export.py`, `vpk.py`, `source_model.py`,
       `dds_encode.py`) to `[tool.coverage.run]`'s denominator (omitting only full-pipeline builders,
       Blender-only `bpy` scripts `arivus_v2_from_blend.py` / `resave_arivus_blend.py`, and standalone
       plot CLI `wrist_compare.py`) and ratcheted `fail_under` from `61` to `63` (measured `64.47%`).
- **Not this:** touching any of the 7 shipped pack ZIPs or `.sha256` sidecars in `dist/` (all remain
  byte-identical), removing live Source codecs/inspectors (`gma.py`, `vpk.py`, `vtf.py`, `smd.py`,
  `source_model.py`, `inspect_gma.py`, `inspect_textures.py`), or rewriting historical audit logs.
- **Status:** holds; supersedes the builder-retention and permanent-skip clauses of D115 and updates
  D116's coverage `omit` list and `fail_under` floor (`61` -> `63`).

### D121 — The GLB export conjugates its bone matrices, and the BeardLib sound fix hooks Open() once

- **Decided:** 2026-11-30, from the implementation roadmap's Wave 3 (`docs/pd2-las/AGENT-ROADMAP.md`,
  T13/T14), after measuring both defects in the tracked bytes rather than in a viewer.
- **Why:** two shipped files were wrong in ways no byte comparison could catch, because each was
  self-consistent and both round-tripped through their own readers.
  1. `model_to_glb.py` stored `TO_GLTF` transposed relative to the row-vector convention it is
     applied in: `verts` compensated with `@ TO_GLTF[:3,:3].T`, but `joint_node()` did not, and
     multiplied on one side only (`W @ A`, `A⁻¹ @ IB`). Every joint node therefore carried the
     0.01 scale and a mirrored translation — measured on the tracked GLB, `Head` sat at
     `(0, -1.6676, +0.0533)` m, i.e. 1.67 m *under* the floor, at scale 0.01. The bind product was
     still the identity, so the mesh looked right until a bone was rotated, and then it swung
     about that underground pivot. Separately, `joint_node()` looked the palette's `uint32`
     section id up in `unit.names`, which is keyed by the Object3D's `uint64` `name_hash`: the
     lookup could never match, so all four joints exported as `bone_10118`, `bone_10121`,
     `bone_10122`, `bone_10123`.
  2. `beardlib_sound_fix.lua` re-opens BeardLib's sound manager on every `Setup:init_finalize()`
     (that is the D99 fix for `Setup:unload_packages` wiping the buffers). BeardLib 5.2.0's
     `SoundManager:Open()` wraps `SoundDevice.create_source` and `Unit.sound_source` with no
     idempotency guard of its own, so each `Close() -> Open()` cycle stacked another closure.
     Measured in LuaJIT against the vendored `SoundManager.lua`: after three transitions one
     `SoundDevice:create_source("probe")` fired `create_source_hooks` four times, and
     `set_link_object` with it.
- **Decision:**
  1. **One basis matrix, applied as stored.** `TO_GLTF` is the true row-vector matrix
     (`[x,y,z,1] -> [0.01x, 0.01z, -0.01y, 1]`); positions and normals drop the `.T`. Bone
     matrices are *conjugated*: node `A⁻¹ @ W @ A`, inverse bind `A⁻¹ @ IB @ A`. A glTF node
     matrix is column-major, so writing `M.flatten()` row-major encodes `Mᵀ`, and the
     conjugation is exactly the change of basis that makes that the right glTF transform. The
     0.01 cancels, so joints are unit-scale metres at their own height (`Head` now
     `(0, +1.6676, -0.0533)`, det +1), the bind product stays the identity, and rotating a joint
     pivots at the joint.
  2. **A joint is named by its Object3D.** `export_glb()` builds one `section id -> name_hash`
     map over the `OBJECT3D`/`MODEL_DATA` sections and resolves names through it, so the four
     joints are `Hips`, `Spine2`, `Neck`, `Head`. `obj_hashes.get(bone_id)` keeps a synthetic
     model with no Object3D sections working (the `bone_%04d` fallback remains for that case).
  3. **The engine wrapping runs once per Lua state.** `sm:Open()` calls `orig_open(self)` only
     when `not self._um_open_hooked and XAudio and SoundSource and Unit`, and sets the flag.
     Buffers, `sound_ids`, `StoreFloat` and `self.Closed = false` still restore on *every*
     `Open()` — the D99 lifecycle fix is unchanged; only the metatable wrapping is once-only.
     The flag is deliberately not set when the engine globals are absent, so a later `Open()`
     can still do the wrapping.
  4. **Two packs rebuilt, nothing else.** `Miranda_Custom_over_Hila_GLB.zip` and
     `Geralt_VO_over_Rust.zip` with their `.sha256` sidecars. Inside the GLB only the node
     names/matrices and the `inverseBindMatrices` accessor moved: positions, normals, UVs,
     `JOINTS_0`, `WEIGHTS_0`, indices and both embedded 2048² PNG atlases are byte-identical
     (verified accessor by accessor). Inside the voice pack only
     `hooks/beardlib_sound_fix.lua` moved; all 36 OGG clips and the other 40 members are
     byte-identical. **Zero game-mod bytes changed** in the five other packs.
- **Not this:** a bone hierarchy (a Diesel `.model` stores none, so the skeleton stays flat),
  re-exporting the head geometry, or touching `Miranda_Custom_over_Hila.zip` — the GLB is an
  interchange view of that pack, not a second authoring of it (D119).
- **Not measured:** neither fix has been in game. The GLB assertions are offline (Blender-style
  posing arithmetic in `tests/test_model_to_glb.py`, joint names and height in
  `tests/test_miranda_glb_pack.py`); the Lua assertion runs BeardLib 5.2.0's verbatim
  `SoundManager.lua` under LuaJIT in `tests/test_geralt_vo_pack.py`. `runtime_verified` stays
  `false` (D31); `docs/pd2-las/in-game-checklist.md` still owns the in-game check.
- **Status:** holds; both packs rebuilt and `fresh`-verified at the new bytes. Refines D119's
  GLB interchange export and D99's BeardLib lifecycle fix without superseding either. The flat
  skeleton gained a common root the same day (D122); the conjugation and the names are unchanged.

### D122 — The GLB skin's joints hang from one identity root, because glTF requires it

- **Decided:** 2026-11-30, after running the Khronos `gltf-validator` over the GLB that D121 left
  behind. It reported one error, `SKIN_NO_COMMON_ROOT` at `/skins/0/joints`.
- **Why:** glTF 2.0 requires every joint of a skin to be a descendant of one node, named by
  `skins[].skeleton`. The exporter put the four joints in `scenes[0].nodes` beside the mesh node,
  so they had four roots and no `skeleton` at all. The error is **pre-existing, not a D121
  regression**: the same validator reports it on the GLB built before Wave 3, where the joints
  were also siblings. Nothing the repo asserts had caught it, because the offline assertions check
  posing arithmetic and names, not spec conformance — a self-consistent file can still be an
  invalid one, which is the same failure mode D121 was written about.
- **Decision:** when a skin is written, append one synthetic node named `skeleton` whose
  `children` are the joints, set `skins[0].skeleton` to it, and make the scene
  `[skeleton root] + [nodes that are not joints]`. The root carries **no** `matrix` key, i.e. the
  identity, so no joint's world transform moves: the bind pose, the mesh, the weights and every
  other accessor are untouched. `extras.conventions.skin` records why the hierarchy is one level
  deep ("flat under one identity root: a diesel `.model` stores no bone parents"), so a reader of
  the file is told the rig has no parentage rather than left to infer it. With no skin, the export
  is byte-for-byte what it was.
- **Measured:** the Khronos validator (2.0.0-dev.3.10) goes from one error to **zero errors** on
  the rebuilt pack. Only `inverseBindMatrices` differs from the pre-fix GLB — positions, normals,
  UVs, `JOINTS_0`, `WEIGHTS_0`, indices and both embedded atlases are byte-identical, and the BIN
  chunk keeps its length. Joint heights are still `Hips` 1.0178 m to `Head` 1.6676 m (D121).
- **Not this:** inventing a bone hierarchy (D121's "not this" stands: the file stores no parents,
  and a guessed spine would be a claim the bytes do not support), or writing tangents. The two
  remaining warnings, `MESH_PRIMITIVE_GENERATED_TANGENT_SPACE` on both primitives, are left as
  they are: the normal-mapped materials ask for a tangent space the Diesel mesh does not carry,
  and deriving one would add a vertex attribute the game model never had. A warning about what a
  viewer will compute is not a defect in the export.
- **Not measured:** still not in game and still not opened in a DCC. Conformance here means the
  Khronos validator plus `tests/test_model_to_glb.py` and `tests/test_miranda_glb_pack.py`;
  `runtime_verified` stays `false` (D31).
- **Status:** holds; refines D121 (the flat skeleton now has a root) and D119 without superseding
  either. The rebuild is recorded in `tools/pd2-las/MODLOG.md`.

### D123 — The VTF fixture was the defect, and the readers get the bounds checks they lacked

- **Decided:** 2026-11-30, from a cross-review of four independent implementations of the same
  roadmap (`docs/pd2-las/AGENT-ROADMAP.md`). Every claim taken from another implementation was
  re-measured here before being adopted; one of them turned out to be half right.
- **Why:** the round's own T8 conclusion was wrong, and the mistake is instructive. When
  `sourcepp` returned an empty image for the hand-built VTF, this tree concluded "recent sourcepp
  dropped uncompressed BGRA8888" and moved the cross-check onto a DXT5 file sourcepp wrote itself.
  That made the test pass by changing the subject. The fixture was at fault, in **two** ways:
  1. `numResources` (offset 68) was left at 0. The 7.3+ resource table is a count, then that many
     entries, then a zero-tag terminator. `vtf.py` scans entries until the zero tag and never reads
     the count, so it found the image; a strict reader reads the count, finds no resources and
     returns **zero bytes**.
  2. The mip chain was written largest-first. VTF stores it smallest-first — `vtf.py` says so and
     slices accordingly. Measured: with the count fixed but the order still reversed, sourcepp
     returns 256 bytes and *both* readers agree on a **scrambled** image, row 0's red ramp reading
     `[155, 186, 217, 0, 31, …]` instead of `[0, 31, 62, …]`. Fixing only the count, as one of the
     other implementations did, produces a green test that asserts the wrong pixels.
- **Decision:**
  1. **Fix the fixture, not the subject.** `_vtf()` writes `numResources = 1`, the IMAGE entry, the
     zero-tag terminator (header 96) and the mips smallest-first. The cross-check goes back to the
     hand-built uncompressed BGRA8888 file and asserts the ramp **absolutely** as well as against
     sourcepp, so two readers agreeing on a wrong file cannot pass. The DXT5 case is kept as a
     second test, because that is the format the game's textures actually use.
  2. **A short geometry channel is refused at the channel.** `decode_geometry` reads every channel
     through one `rows()` closure that bounds-checks before `iter_unpack`. A `memoryview` slice
     clamps past EOF, so a channel truncated at a whole-record boundary decoded *short* — 3 UVs for
     4 vertices — and only failed later at the name hash with a `struct.error` about buffer size.
  3. **Negative counts and variable-length preloads are refused.** A negative VTX `num_verts`,
     `num_indices` or `num_strips` shrinks the end offset, passes the upper-bound check and then
     walks an empty range. A VPK `preload_len` reaching past the tree slices successfully because
     the entry bodies are real bytes; the bound is `_data_start`, not `len(data)`.
  4. **Closing a source must not turn it into a directory source.** `Source.close()` no longer sets
     `_zip = None`: `read()` branches on that handle, so a read after close fell through to
     `Path(key).read_bytes()` with a ZIP-internal relative path. Measured: with a decoy file at that
     path in the working directory, the old code returned the decoy's bytes. `dress_cards` likewise
     removes the archives it opened from the caller's dict rather than leaving them there closed.
  5. **The citation audit loses its filename exemption.** `AGENT-ROADMAP.md` was excluded from
     `_citers()` because it quotes `CITE.findall("See D99, D999")` as a specification of this repo's
     own test. Instead `_citable()` drops quoted literals **inside a Markdown code span**: an
     example being shown is not a claim about an entry. The roadmap stays verbatim and stays
     audited, a bare `` `D31` `` citation is still checked, and `.py` files have no code spans.
  6. **`--check` is proved at the writer, not at a mock.** `test_arivus_v2` spies on
     `bav2.v1.build_arivus_hoxton_mod` and lets the real `bav2.build` run, so the test shows where
     the rebuild actually writes instead of where a mocked `build` was handed a path.
- **Bytes:** two packs move, and only their documentation members. `Geralt_VO_over_Rust.zip`'s
  `README.txt` and `hooks/beardlib_sound_fix.lua` header now describe **four** bugs, the fourth being
  D121's `Open()` wrap guard; the executable Lua is byte-identical line for line and 39 members,
  including all 36 OGG clips, are unchanged. `Miranda_Custom_over_Hila_GLB.zip`'s `README.txt` now
  names the four joints and explains the identity `skeleton` root D122 added, because that file
  exists to be opened by someone else in a DCC; the `.glb` member is byte-identical. The five game
  packs do not move.
- **Not this:** a bone hierarchy, tangents, or any change to what the packs install. The decoder
  guards reject malformed input; they do not change how well-formed input decodes, which the
  byte-identical rebuild of every tracked pack is the evidence for.
- **The skip budget is a CI count, and the dev gate cannot see it.** CI installs neither `lupa`
  nor `sourcepp`, so the new LuaJIT and VTF tests *skip* there while passing in a `--extras`
  checkout. `check_skip_budget.ALLOWED` therefore moved: `lupa` 12 → 14 (the `Open()` hook-count
  test added in D121, then run in both SuperBLT boots) and `sourcepp` 2 → 3 (the cross-check now
  runs on uncompressed BGRA8888 *and* DXT5). PR #106's `test` job caught this; `make green` did
  not, because its skip-budget stage judges the report of the suite it just ran, which in a dev
  checkout has none of those skips. The lesson is procedural: a round that adds an
  optional-dependency test must be judged against a no-extras report too, not only a green one.
- **Not measured:** nothing here has been in game. `runtime_verified` stays `false` (D31).
- **Status:** holds. Corrects the T8 conclusion recorded in D121's round and refines D122's
  rebuild; the Geralt pack's new bytes are recorded in `tools/pd2-las/MODLOG.md`.

### D124 — `Miranda_over_Hila_v2` ships the owner's Blender hair sculpt over Hila, keeping D118 atlases

- **Decided:** 2026-11-30, by the user ("make another head replacement mod. Miranda over Hila."
  from `references/characters/Miranda.blend`), choosing a new `Miranda_over_Hila_v2` pack alongside
  the D119-accepted `Miranda_Custom_over_Hila` and an installable mod zip only (no v2 GLB pack).
- **Why:** `Miranda_Custom_over_Hila` applied `break_hair_at_collar()` to the raw XPS hair mesh,
  tucking the lower hair tips inward where they clipped Hila's shirt collar and shoulders. In
  `references/characters/Miranda.blend`, the owner re-sculpted `mat1` (`mtr_hair` + lashes) outward
  and backward so the long hair drapes outside Hila's collar and shoulders, while keeping `mat0`
  (`mtr_head`: face, eyes, scalp, neck) at the exact D118 landmarks and packing the exact D118
  2048² diffuse and normal atlases (`0` changed diffuse pixels; byte-identical normal PNG).
- **Decision:**
  1. **Keep Blender off the build path (`D5`).** `tools/pd2-las/miranda_v2_from_blend.py` (via
     `tools/bootstrap_bpy.py`) digests `references/characters/Miranda.blend` once into the tracked
     pure-JSON file `references/miranda_v2/head_v2.json` (`23,350` vertices, averaged per-vertex
     normals from scene corner normals so welded seams do not split, per-corner UVs in `uv0`
     convention, `19,496` `mtr_head` + `20,176` `mtr_hair` triangles).
  2. **Pure-Python builder + D118 atlases.** `tools/build_miranda_v2_mod.py` (`make` target
     `miranda_v2`, tracked in `tools/pd2-las/packs.py` as `dist/Miranda/Miranda_over_Hila_v2.zip`)
     reads `references/miranda_v2/head_v2.json` (verifying `blend_sha256`), drops
     `break_hair_at_collar()`, applies `compute_joy_head_weights(..., bone_offset=1, jaw_lift=7.5)`
     (re-anchoring the sculpted lower hair below `z = 156 cm` onto `Spine2` so shoulder/back locks
     do not slice through the torso when turning the head), double-sides `atom1` (`40,352` tris)
     with orthonormal tangents, reuses `xps_head_plans.MIRANDA_CUSTOM` + `build_xps_head_mods` for
     the D118 `_head_df`/`_head_nm` atlases and `patch_hila_head_and_hair`, and renders an updated
     128×128 portrait icon `ecp_female.texture`.
  3. **Leaves `Miranda_Custom_over_Hila.zip` untouched.** Both packs live under `dist/Miranda/`;
     the D119-accepted v1 pack is unchanged (`8838a744facb…`).
- **Not this:** overwriting `Miranda_Custom_over_Hila.zip`, shipping a second `.glb` interchange
  pack, or putting `bpy` inside `.venv` / CI (`miranda_v2_from_blend.py` is omitted from coverage
  alongside `arivus_v2_from_blend.py`).
- **Not measured:** not yet seen in game (`runtime_verified` stays `false`, D31). Offline
  invariants, D118 atlas properties, GLB exportability, and `--check` reproducibility are pinned in
  `tests/test_miranda_v2.py` and rendered in
  `docs/renders/miranda/model/over-hila-v2/miranda_over_hila_v2_sheet.png`.
- **Status:** refined in D125 after the owner's in-game captures over `OfficeSuite_over_Bunny`.

### D125 — `Miranda_over_Hila_v2` matches `OfficeSuite_over_Bunny` skin and clears neck/collar clipping

- **Decided:** 2026-11-30, from the user's in-game screenshots wearing `Miranda_over_Hila_v2` with
  `OfficeSuite_over_Bunny` (`image-51.webp`, `image-55.webp`), showing two defects: (1) Miranda's
  head/neck diffuse was 14–18 % darker and lower-blue than Honoka's chest skin, and (2) the left
  hair curtain hugged the side of the neck (`0.18 cm` at `z = 161.33 cm`) and clipped into
  `OfficeSuite_over_Bunny`'s upturned white shirt collar (`190` hair vertices inside/within `3 mm`
  of the collar/shoulders, up to `-2.54 cm` on character-left and `-2.27 cm` on character-right).
- **Decision:**
  1. **Skin-masked RGB match to `references/honoka/L_3.dds` (`match_skin_tone_to_honoka`).**
     Measures `p80` of bright skin pixels in `references/honoka/L_3.dds` (`[206, 158, 132]`)
     scaled slightly (`[1.02, 0.99, 1.00]`, `[210, 156, 132]`) to match the `OfficeSuite`
     upper-chest UV patch and compensate vertical neck shading, then applies a smooth skin-colour
     mask (`R > 55` and `R - B > 10`) independently per skin tile (`face`, `neck`, `scalp`) so
     all three align cleanly to Honoka's skin while `eyes`, `hair`, `lashes`, brows, and gloss
     alpha (`18`/`20`) stay D118.
  2. **Smooth radial neck + collar envelope clearance (`clear_hair_neck_and_collar`).**
     Enforces `>= 1.55 cm * smooth_ramp(z)` clearance from `mat0` neck (`z < 167 cm`) and
     `>= R_collar(z, angle) + 0.85 cm` outer radial clearance against an inline `14 x 32`
     bilinear outer envelope of `OfficeSuite_over_Bunny` + vanilla Hila collars (`_COLLAR_Z`,
     `_COLLAR_ENVELOPE_RAD`, keeping `miranda_v2` independent of `OfficeSuite_over_Bunny.zip` in
     parallel `fresh` builds), propagated through 22 deterministic Laplacian smoothing iterations on
     welded hair vertices and blended onto recomputed smooth normals (`mat1` lashes `u >= 0.5` and
     `mat0` vertices untouched).
- **Not this:** modifying `Miranda_Custom_over_Hila.zip` (`8838a744facb…`), reading
  `dist/Miranda/OfficeSuite_over_Bunny.zip` at build time (which would couple `miranda_v2` to
  `bunny` in `fresh check`), or cutting hair triangles out around the collar (`break_hair_at_collar`
  was dropped in D124).
- **Held to:** `tests/test_miranda_v2.py` (`test_skin_tone_matches_honoka_body` and
  `test_hair_clears_neck_and_officesuite_collar` verifying `>= 0.35 cm` neck clearance in bind
  pose and `±15°` `Neck`/`Head` yaw plus `>= 0.70 cm` clearance against `OfficeSuite_over_Bunny`),
  `tools/build_miranda_v2_mod.py --check`, and `make -sC tools/pd2-las green`.
- **Source:** the owner's 2026-11-30 in-game screenshots (`image-51.webp`, `image-55.webp`);
  `references/honoka/L_3.dds`, `dist/Miranda/OfficeSuite_over_Bunny.zip`.
- **Status:** accepted in game (D126).

### D126 — Mark `Miranda_over_Hila_v2` done and retire `Miranda_Custom_over_Hila`, preserving its GLB interchange

- **Decided:** 2026-12-01, from the owner's in-game screenshot (`image-38.webp`, archived at
  `docs/renders/miranda/in-game/miranda-over-hila-v2/2026-12-01/`) showing `Miranda_over_Hila_v2`
  over Hila in `OfficeSuite_over_Bunny` with matched face/neck/chest skin tone and hair draping
  cleanly outside the white shirt collar; the owner asked to mark `Miranda_over_Hila_v2` *done*
  and delete v1 (`Miranda_Custom_over_Hila`).
- **Decision:**
  1. **Accept `Miranda_over_Hila_v2` as done.** Archive the owner's in-game frame in
     `docs/renders/miranda/in-game/miranda-over-hila-v2/2026-12-01/` with `manifest.json`, update
     `HANDOFF.md` and `in-game-checklist.md`, and switch the posed `OfficeSuite_over_Bunny` audit
     sheet (`tools/render_mod_previews.py`) to compose against `Miranda_over_Hila_v2.zip`.
  2. **Delete the v1 tracked pack (`Miranda_Custom_over_Hila.zip`).** Remove
     `dist/Miranda/Miranda_Custom_over_Hila.zip`, its `.sha256` sidecar, its registry entry in
     `tools/pd2-las/packs.py`, and its render sheet
     `docs/renders/miranda/model/xps-head/miranda_custom_over_hila_sheet.png`.
  3. **Keep `Miranda_Custom_over_Hila_GLB.zip` intact.** `tools/build_xps_head_mods.py` keeps
     `build_miranda_custom()` / `ensure_miranda_custom()` writing to
     `build/xps_heads/Miranda_Custom_over_Hila.zip` on demand so `tools/pd2-las/build_glb_pack.py`
     and the v1/v2 delta tests (`tests/test_miranda_glb_pack.py`, `tests/test_xps_heads.py`,
     `tests/test_miranda_v2.py`) keep reading the exact v1 intermediate bytes without shipping a
     tracked v1 mod zip in `dist/Miranda/`.
- **Not this:** modifying or deleting `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip`
  (`646a7e399e7c…`), or re-pointing the `.glb` export to `Miranda_over_Hila_v2` (D124 kept v2
  as a `mod_only` pack without a v2 GLB).
- **Held to:** `tests/test_dist_layout.py` (pins `Miranda_Custom_over_Hila.zip` as retired),
  `tests/test_pack_inventory.py`, `tests/test_miranda_glb_pack.py`, `tests/test_miranda_v2.py`,
  and `make -sC tools/pd2-las green` (every tracked zip rebuilt byte-identically in `fresh`).
- **Source:** the owner's 2026-12-01 in-game screenshot (`image-38.webp`) and explicit direction.
- **Status:** points 1–2 hold; point 3 superseded by D127 (owner approved deleting the `.glb` pack).

### D127 — Retire and delete `Miranda_Custom_over_Hila_GLB`

- **Decided:** 2026-12-01, by the user (*"You can delete .glb miranda"*), after `Miranda_over_Hila_v2`
  was accepted as done and the v1 `Miranda_Custom_over_Hila` pack was retired (D126).
- **Decision:**
  1. **Delete the tracked `.glb` interchange pack and its single-purpose builder/test.** Remove
     `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip`, its `.sha256` sidecar,
     `tools/pd2-las/build_glb_pack.py`, and `tests/test_miranda_glb_pack.py`.
  2. **Remove the `glb` target and builder dependency.** Drop `Miranda_Custom_over_Hila_GLB` from
     `tools/pd2-las/packs.py`, drop `glb` from `tools/pd2-las/fresh.py` (`BUILDERS` and
     `BUILDER_DEPS`), `tools/pd2-las/Makefile`, and `tools/tasks.py`.
  3. **Keep `tools/pd2-las/model_to_glb.py` and `ensure_miranda_custom()`.** `model_to_glb.py`
     remains the general Diesel `.model` → glTF 2.0 exporter used by the test suite, and
     `ensure_miranda_custom()` remains in `tools/build_xps_head_mods.py` for the v1-vs-v2
     regression checks in `tests/test_xps_heads.py` and `tests/test_miranda_v2.py`.
- **Not this:** deleting `tools/pd2-las/model_to_glb.py` or removing `tests/test_model_to_glb.py`.
- **Held to:** `tests/test_dist_layout.py` (pins `Miranda_Custom_over_Hila_GLB.zip` as retired),
  `tests/test_one_pack_table.py`, `tests/test_pack_inventory.py`, `tests/test_tasks.py`,
  `tests/test_fresh_dag.py`, and `make -sC tools/pd2-las green` (every remaining tracked zip
  rebuilt byte-identically in `fresh`).
- **Source:** the user, 2026-12-01.
- **Status:** holds.




### D128 — Arivus uses the Geralt two-material split so his head participates in wall contours

- **Decided:** 2026-12-01, from the user's report that Arivus's head does not show an outline when the
  character is behind a wall, the same defect previously fixed on Geralt.
- **Cause:** `build_arivus_hoxton_mod` packed face/eyes/teeth and the double-sided cutout hair into one
  atom on `mtr_head`, then rewrote that material to the non-contoured `ALPHA_MASKED` template. The suit
  participated in Diesel's contour pass, but no head geometry used a `CONTOUR` material. As D107 showed
  for Geralt, adding `CONTOUR` to that combined masked template is not valid: it renders the head black.
- **Decision:** use the Geralt fix. Pack `g_head_old_hoxton` as two atoms in all three models: atom 0 is
  the opaque head shell on `mtr_head`, atom 1 is the cutout hair on `mtr_hair`. Each Old Hoxton material
  config now has exactly one of each definition; both retain that config's original `_p_` or non-`_p_`
  atlas paths. `mtr_head` is vanilla's
  `generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS` with `contour_color` and
  `contour_opacity`; `mtr_hair` remains the known-working
  `generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS` with
  `alpha_ref 0.05`.
- **Shared-model safety:** the heist/menu head remaps its two atoms onto the existing shared group
  `[mtr_hair, mtr_head]` as material indices `[1, 0]`, without changing its 16 sibling users. The Safe
  House model receives a private two-material group. SkinBones now carries one map per atom plus one;
  geometry, UVs, weights, textures, icon, fit and total `8,692` triangles are unchanged.
- **Held to:** `tests/test_arivus_v2.py` pins both atom-to-material mappings, unique material definitions,
  exact attested templates and preserved texture paths across all three configs; the full Arivus test
  set passes (`44 passed`), lint passes, and `tools/build_arivus_v2_mod.py --check` reproduces the
  tracked ZIP byte for byte.
- **Status:** shipped in `dist/Arivus/Arivus_over_Hoxton_v2.zip`; awaiting an in-game behind-wall check.


### D129 — Whisper clip check: transcribe the shipped Hila clips, record the verdicts, recommend re-cuts

- **Decided:** 2026-12-01, from the user's direction (*"download Whisper and actually
  check mod files against hila_stream_takes.csv"*). The takes table said `not Whisper
  verified` (33 Mira takes) and `existing Whisper transcript of full source; cut not
  independently verified` (28 OGG takes); the workbook claimed Whisper was unreachable
  from the sandbox (model hosts blocked, pocketsphinx instead).
- **Decision:**
  1. **Fetch Whisper small via the one reachable model route and check the pack.**
     `tools/verify_hila_stream_whisper.py` (new, standalone — no make/`tasks.py` target,
     since it needs network for the one-time weight fetch and heavy pip packages, so it
     stays out of the offline `green` chain) decodes every `.stream` in the tracked
     `Miranda_Lawson_VO_over_Hila_Stream.zip` with `wwise_ima`, de-duplicates the 699
     files to 61 unique clips, and transcribes each with Whisper small (CTranslate2
     int8, `faster-whisper`, local CPU). Weights: `@skillninja/shortmovie-telop-model-p0..p3@1.0.0`
     on `registry.npmjs.org`, joined `model.bin` pinned by SHA-256
     `ca732cb1…ce73` (`--fetch-model` reproduces; the 237 MB weights are not committed).
     The 61-row machine report is `voice_lines_vox/hila_stream/whisper_clip_check.csv`.
  2. **Record the verdicts in the takes table.** `verification` on all 61 rows now holds
     the clip-check verdict + transcript (audit pointers on the 13 rows needing
     attention); `clip_text` holds the first transcripts of the 33 Mira takes, and the
     `move.in` cell is corrected from the full source sentence to the clipped "Let's get
     in". `tests/test_miranda_takes.py` joins takes ↔ report so the two cannot drift.
  3. **Recommend, do not apply, the re-cuts.** Eight OGG windows are wrong or bleeding
     (`downed.want_fight` drops "you", `mark.captain` plays "Anyala", `ammo.low` plays
     "but I'm out of", `move.left` keeps the "time" tail, `caution.wait` chops "wait",
     `mark.camera` chops "se-" and keeps "since you", `loot.secured` bleeds both sides,
     `inspire.move` keeps the "Shepard" tail) and three Mira takes need an owner decision
     (`tech.fix` says "Cups! Now!", `civ.killthreat` is off-character, `revive.hold`
     taunts "cry baby"). All findings, word-timing/energy evidence, recommended windows
     and ear-checks: `docs/audits/2026-12-01-whisper-clip-check.md`. No pack byte changed.
- **Not this:** re-cutting the takes and rebuilding the pack (a takes-table edit plus a
  `voices_stream` rebuild plus a tool re-run — left for the owner after the ear checks);
  re-transcribing the 3,000-file `vo_transcripts.csv` workbook pipeline (still
  pocketsphinx; out of scope).
- **Held to:** `tests/test_miranda_takes.py` (takes ↔ report join, Mira `clip_text`,
  full-source provenance for OGG takes), `tests/test_hila_stream_pack.py` (pack bytes
  unchanged), and `make -sC tools/pd2-las green`.
- **Status:** holds.


### D130 — Apply the D129 re-cuts, swap `tech.fix`, add 6-take pools, generalize the Whisper checker

- **Decided:** 2026-12-02, from the owner's follow-up (the mod is humorous at moments:
  keep the comedic lines, fix only genuinely wrong/mis-cut/off-slot audio; `tech.fix`
  should be a completely different line, marked if no substitute exists; six takes for
  the three most-used slots — `call_teammate.hey_you`, `move.generic`, `civ.down`).
- **Decision:**
  1. **Apply the re-cuts and rebuild the pack.** All eight D129 windows are applied
     with Whisper-verified boundaries (final: `mark.captain` rescoped to "this captain."
     from `twrvxl_theswitch_h_S_INT.011.ogg` 0.84–1.42 after the 0.98–1.34 window kept
     hearing "kept."; `caution.wait` 0.55–0.95 is energy-verified but Whisper-silent on
     the isolated 0.4 s — flagged for an ear check), a ninth fix widened the new
     `call_teammate.hey_you` take 2 to 0.00–0.74 after the shipped 0.69 s cut came back
     NO-SPEECH (IMA round-trip eats the release tail Whisper needs). `tech.fix` drops
     the Mira "Cups! Now!" for a real Miranda directive: "You'll have to do it."
     (`procer_storm_tutorial_a_S_INT.001.ogg` 2.82–3.66).
  2. **Six verified takes for the three most-used slots, dealt round-robin.**
     `hila_stream_takes.csv` grows 61 → 76 rows (61 slots); `load_picks` returns
     take lists (`take_index` gapless per slot), the builder cuts every take and cycles
     them across each slot's ids in id order, and `hila_stream_map.csv`,
     `hila_slot_pieces.csv`, `hila_intent_fit.csv` gain a `take_index` column. All 24
     new/changed cuts were Whisper-verified before the build; the rebuilt pack's
     76-clip re-check scores 67 MATCH / 5 CONTAINS / 3 PARTIAL / 1 NO-SPEECH
     (`caution.wait`), zero DIFFERS.
  3. **One checker for every VO pack.** `tools/verify_hila_stream_whisper.py` is
     renamed to `tools/verify_vo_whisper.py` with `--pack-type hila|geralt`: the Hila
     route decodes `.stream` with `wwise_ima` and de-duplicates to takes, the Geralt
     route decodes the BeardLib OGG pack (take pools via `geralt_rust_vo_map.csv`)
     with `soundfile`. Proof run: all 36 Geralt takes transcribed
     (`voice_lines_vox/geralt/whisper_clip_check.csv`, 5 TRANSCRIBED-INTENT /
     31 TRANSCRIBED-NEW — the first transcripts of those TTS takes, recorded as report
     only, not written back as wording).
- **Not this:** deleting the comedic lines (`civ.nophone`, `revive.hold`, the profane
  shouts are intentional); six takes for every slot (only the top three by id count);
  writing the Geralt transcripts into `rust_beardlib_takes.csv` (no `clip_text` column
  there, and TRANSCRIBED-NEW wording needs an ear check first).
- **Held to:** `tests/test_miranda_takes.py` (76 rows / 61 slots, pool shapes,
  takes ↔ report join), `tests/test_hila_stream_pack.py` (round-robin deal test),
  `tests/test_hila_voice_picks.py` + `tests/test_hila_cut_edges.py` (take lists,
  9-column manifest), and `make -sC tools/pd2-las green`.
- **Update 2026-12-02:** the owner said to trust Whisper more, so the `caution.wait`
  NO-SPEECH was treated as a failed cut, not an ear check. Forensics showed the
  0.55–0.95 window held only a breath (Whisper right to hear nothing); the word is
  the loud 1.20–1.60 blob, re-cut at 1.15–1.65, verified "Wait." fresh and through
  the IMA round-trip. Final re-check: 68 MATCH / 5 CONTAINS / 3 PARTIAL, zero
  DIFFERS, zero NO-SPEECH.
- **Update 2026-12-02 (edge bleeds):** trusting Whisper further, the remaining
  5 CONTAINS + 2 PARTIALs were all real edge faults, fixed with word-timing-guided
  re-cuts verified through the shipped path: `ammo.low` 2.29–2.58 (was chopping the
  "I"), `hey_you` T1 0.00–0.13 (was including "don't"; ends in the /d/ closure dip),
  `caution.watch` 0.00–0.42
  (the tail flipped "Look" to "Book"), `loot.secured` 3.44–4.28 (was chopping the
  "n"), `move.go` 0.00–0.42 (was chopping "Le" and keeping "Co-"), `spot.place`
  0.00–0.55 (the tail hallucinated "And"), `tech.drilling` split2 0.74–0.92
  (completes "through", drops "the c-"). Final tally: 75 MATCH / 1 PARTIAL
  (`mark.turret`, Whisper spells the homophone TORRENT — the audio is correct,
  no cut can fix a spelling).
- **Status:** holds.

### D131 — One config-driven VO builder and a parametrized takes suite replace the per-voice tools

- **Decided:** 2026-12-02, from the owner's request: the tools and tests should not be
  linked to Hila specifically, but to VO mods in general.
- **Decision:**
  1. **One builder.** `tools/build_vo_mod.py --mod hila|geralt` builds both packs from
     `tools/vo/`: `takes.py` (the shared 13-column takes table), `clips.py` (ffmpeg/7z
     cutting and level matching), `config.py` (one frozen config per mod), `hila.py` /
     `geralt.py` (takes, heuristics, pack text), `stream.py` / `beardlib.py` (the two
     pack routes, no mod branches) and `mods.py` (the `--mod` registry). A new voice is
     a new mod module plus a registry entry.
  2. **Clean break, no shims.** `tools/build_hila_stream_mod.py`,
     `tools/build_geralt_vo_mod.py`, `tools/hila_voice_clips.py` and
     `tools/fit_hila_intents.py` are deleted; make/tasks/fresh/packs, the workbook, the
     sheet import and the stream tables call the new builder. `--fit` and `--pieces`
     keep the fitting and pieces steps on the same command.
  3. **One parametrized suite.** `tests/test_vo_takes.py` runs the takes-table contract
     over both mods (schema, counts, windows, joins); the route suites
     (`tests/test_vo_stream_pack.py`, `tests/test_vo_beardlib_pack.py`) run the
     structural pack contracts per route with per-mod expectation tables, and the
     forensic tests (cut edges, LuaJIT behaviour) stay the mod's own.
- **Measured, not asserted:** both packs rebuild byte-identical through the unified
  pipeline — Geralt matches the tracked `9585c5b3` bytes, and Hila's unified build
  matches the old builder's `b2dc5251` bytes on the same tree. The tracked Hila zip is
  refreshed to those bytes: the committed `bbef4bf7` predated D130's `take_index`
  manifest column, so the pack-reading tests failed against it either way.
- **Not this:** compatibility shims at the old paths; a third demonstration mod — the
  owner skipped the third-mod proof for this session, so the proof is the two
  byte-identical ports, and the registry stays open for the next voice.
- **Held to:** `tests/test_vo_takes.py`, `tests/test_vo_stream_pack.py`,
  `tests/test_vo_beardlib_pack.py`, `tests/test_vo_cut_edges.py`, `tests/test_one_pack_table.py`
  and `make -sC tools/pd2-las green`.
- **Status:** holds.

### D132 — Correct the Hila slot routing, re-key the sheet's two mistyped ids, and leave the colliding ids vanilla

- **Decided:** 2026-12-03, from the owner's review of `vo_master.xlsx`, `README.md`,
  `hila_regular_vox.csv`, `hila_call_hey_you.csv` and `hila_intent_cuts.csv`: ids were
  misrouted by keyword collisions and played the wrong line in game, and two ids were listed
  twice.
- **Decision:**
  1. **Re-route the two groups that have a slot.** "We're drilling!" (3 ids) moves
     `tech.generic` → `tech.drilling`; the five grenade lines move from the removed
     `nade.generic` → `nade.grenade`. `cut_line`, `words` and `overlap_with_original` are
     recomputed for the moved rows.
  2. **Leave the colliding ids vanilla, by table.** A slot answers every id routed to it with
     one clip, so an id whose own line means something else than that clip cannot be served by
     the slot, and there is no slot or take for the other meanings (no down slot at all). The
     14 such ids — "Down the stairs." x2 and "Hurry up, guys." under `move.up`; "Be right
     there." x3 and "Right on!" x2 under `move.right`; "This the wrong way." x3, "Wrong way.",
     "Stay put!" and "Don't move." under `move.generic` — are listed with their reason in
     `voice_lines_vox/hila_stream/hila_vanilla_ids.csv`. `StreamMod` gained `vanilla_csv` /
     `vanilla_note`; the stream builder refuses to write those ids, takes no take for them, and
     records the reason in the manifest's `skipped` column. `hila_call_hey_you.csv` carries the
     same decision per id.
  3. **Re-key the two mistyped ids.** The sheet lists `124587299` and `134605380` twice each;
     the two ids the reference pack has and the sheet lacks — `124616049` and `134711817` — are
     the ids the second rows really are, with the evidence in
     `voice_lines_vox/hila_stream/hila_id_corrections.csv`. The cut table,
     `hila_to_miranda_mapping.csv` and `hila_call_hey_you.csv` carry the corrected ids; the sheet
     file stays as imported, and the workbook applies the corrections when it reads it. The
     stream builder (first row per id) and the workbook (last row per id) no longer disagree.
  4. **Regenerate everything keyed on the id.** The two targets tables (887 rows), the pack, the
     pieces table and the workbook; the numbers the workbook states are computed from the tables
     instead of written down, so they cannot drift again. The `uses` column of
     `hila_semantic_fit.csv` and of `removed_slots.csv` follows the cut table (the four slots the
     re-routing changed, and `nade.generic` at 5), and the workbook's slots tab counts the ids
     itself.
- **Measured, not asserted:** the reference pack writes one and the same clip under `124587299`
  as under the three other "Hang on." ids, and one and the same clip under `124616049` as under
  the two medic-bag ids and `401122076` ("I dropped an ammo bag.") — its author grouped ids by
  the line they answer, and that grouping is what makes the re-key evidence; `134605380` and
  `134711817` are both the shared 25 ms stub, so which of them is "Hey, Hoxton." and which is
  "Out." rests on the sheet's row order alone. The rebuilt
  pack holds 692 `.stream` files (887 ids − 27 Vorbis − 157 removed-slot ids, three of them Vorbis
  and counted once − 14 left vanilla), 76 takes, 620 s; `move.up` writes 8 of 11 ids,
  `move.right` 4 of 9, `move.generic` 37 of 43. The Whisper clip check re-run on the rebuilt pack
  gave the same 76 clips, transcripts and verdicts (75 MATCH / 1 PARTIAL) and only the per-take id
  counts moved. The regenerated targets tables mark 321 / 330 ids `written` where the deleted zips
  held 315 / 324; the packs tab keeps the zips' own counts.
- **Update 2026-12-03 (the reference pack's audio is not Hila's):** Whisper small over the
  reference pack's 298 unique ADPCM clips hears Tokoyami Towa's own lines — Japanese in many, and
  only 55 of the 296 voiced clips share a word with the sheet's line. The pack is a replacement
  voice, so it cannot corroborate what a vanilla id says: it holds the same 25 ms stub under all
  14 ids left vanilla and under both stub ids of the re-key. The sheet, which the owner's review
  repeats, is the evidence for those lines; R5 and the coverage rows of the workbook now say so,
  and the id-correction evidence says grouping, not wording. (Scratch audit, not tracked:
  `build/vo_audit/tokoyami_whisper_audit.py` → `tokoyami_whisper.csv`.)
- **Not this:** new takes for the colliding lines (no clip for a down direction, "on my way", a
  wrong-way call or a hold-position order in either source archive); the other direction-like
  lines still under `move.generic` ("Down.", "Jump down.", "Upstairs.", "Straight ahead.") — the
  review named 14 ids and only those moved; the larger upgrade paths (take variety, the vanilla
  Vorbis and mission-chatter gaps, Geralt over `rb16`).
- **Held to:** `tests/test_vo_stream_pack.py` (ids 887, two-slot 0, removed 157, vanilla 14,
  streams 692; the vanilla table's agreement with the cut table; the id-correction table),
  `tests/test_vo_takes.py`, `tests/test_stream_tables.py`, `python tools/build_vo_master.py
  --check` and `make -sC tools/pd2-las green`.
- **Status:** holds.

### D133 — Take variety: six more Hila slots get verified multi-take pools

- **Decided:** 2026-12-03, by the owner: after D132 the next upgrade path is take variety.
  Three slots (`call_teammate.hey_you`, `move.generic`, `civ.down`) had six-take pools; six
  high-frequency slots answered every one of their ids with one clip.
- **Decision:** grow `revive.hold`, `curse.shit`, `win.generic` and `move.go` to six takes,
  `ammo.low` to four and `tech.generic` to three, cut from the 866 Miranda clips already in
  the tree, dealt round-robin across each slot's ids exactly as D130's pools are. No builder
  change, no slot change, no id change: the 692 written ids and the 14 left vanilla are the
  same ones.
- **What changed:**
  1. 25 takes in `voice_lines_vox/miranda_lawson/hila_stream_takes.csv` (76 → 101 rows, still
     61 slots); the windows, wording and sources are tabulated in
     `docs/audits/2026-12-01-whisper-clip-check.md` §8.
  2. Every window was probed before it was added (cut as the builder cuts, level-matched,
     Whisper, 10 ms edge envelopes), then the rebuilt pack was re-checked through the shipped
     `.stream` files: 101 clips, 100 MATCH / 1 PARTIAL (the same `mark.turret` TORRENT
     spelling), zero DIFFERS, zero NO-SPEECH. The new rows' `verification` cells carry the
     2026-12-03 verdicts. `curse.shit` take 3 is recorded as "Dammit" — the cut is heard as
     one word; the line is "Damn it."
  3. An energy audit of the two edges of every shipped clip came with the round. The 25 new
     takes end 22–66 dB below their peak and start on a file edge or in a dip, except
     `revive.hold` take 5, which ends 17 dB down on the decay of "together" (the source has
     no pause before "remember"). It moved one window: `curse.shit` take 3 ended where the
     next word starts and now ends 10 ms earlier.
  4. The pins follow the table: `tests/test_vo_takes.py` (101 rows, nine pools) and
     `tests/test_vo_stream_pack.py` (`EXPECT` pools); the workbook's sources tab counts the
     takes table's rows, slots and pools instead of repeating a typed string, so it cannot go
     stale the way "76 rows / 61 slots" did. `README.md`, the audit, the
     in-game checklist and `tools/pd2-las/MODLOG.md` say the same numbers.
- **Measured, not asserted:** the rebuilt pack holds the same 692 `.stream` files (887 ids,
  27 Vorbis, 157 removed-slot ids, 14 left vanilla) with 101 takes and 603 s of audio; the
  zip is 13,286,248 B, sha256 `22609b7d9f18…`. The six slots' id counts did not move
  (`revive.hold` 29, `curse.shit` 21, `win.generic` 21, `ammo.low` 16, `move.go` 15,
  `tech.generic` 12). The shipped clip starts exactly at its window (cross-correlation lag
  0.0 ms on eleven takes) and is 11–20 ms shorter than it.
- **Not this:** the 25 older clips whose first or last 10 ms frame is within 20 dB of their
  own peak (audit §8; six of them stop flat or rising) — measured, not re-cut, because the
  scope was take variety and whether they sound abrupt is an ear question; `ammo.low` takes
  2–4 are reload directives, not low-ammo lines, because the archive has no second low-ammo
  line — an owner call; the removed slots, the Vorbis ids, mission chatter and Geralt over
  `rb16` stay where D132 left them.
- **Held to:** `tests/test_vo_takes.py`, `tests/test_vo_stream_pack.py`,
  `tests/test_decisions_index.py`, `python tools/build_vo_master.py --check` and
  `make -sC tools/pd2-las green`.
- **Status:** holds. Not yet heard in game.

### D134 — `OfficeSuite_over_Bunny`'s first-person arms start at the `Arm` joints and are bound to the arm chains alone

- **Decided:** 2026-12-05, from the user's heist screenshot of `OfficeSuite_over_Bunny` in first
  person ("Clipping from first person view"), archived in
  `docs/renders/honoka/in-game/officesuite/2026-12-05/`: a long grey strip from the right sleeve
  to the top of the screen, a white bar and flat grey panels beside it.
- **What was wrong:** `ccmt_acc_fps_bunny_male.model` received `fps_officesuite`'s geometry whole
  (D85), and that unit is cut by dominant bone (`build_models.is_fps_arm_bone`, which counts the
  `Shoulder`s as arm; D53). So the first-person `g_arms` reached to `|x| = 8.4 cm` — 12.4 cm
  inboard of the `Arm` joints at `x = ±20.86` — and rose to `z = -0.4`, level with the camera:
  the blazer's shoulders, the ends of the collar, the bra straps and the skin under them. Of its
  3,263 vertices, 648 held weight on `Spine2`, 785 on a `Shoulder`, and 55 on `Neck` or
  `Spine1`. Vanilla's own `g_arms` in the same file holds none of that: its 3,578 vertices are
  bound to `Arm`, `ForeArm` and `ForeArmRoll` and to nothing else, and its inboard rim is a ring
  of 20 vertices per side at `|x| = 20.4–22.6`. In first person the arm chains are animated in
  front of the camera while the spine and the shoulders stay on it, so a triangle with one corner
  on `Spine2` and another on `Arm` is drawn stretched between the two — the strips in the frame.
  The third-person menu and lobby never showed it, and neither did the 2026-11-28 screenshots that
  accepted the D85 build.
- **Decision:** `build_bunny_body_mod.trim_fps_arms` holds the first-person arms to vanilla's
  envelope, by two rules read off vanilla's `g_arms`:
  1. Nothing is inboard of the `Arm` joints. The mesh is cut on the two sagittal planes through
     them (the joint's `x` as the model stores it): a triangle between the planes goes, one that
     straddles a plane is split on it, and the crossing points carry interpolated normal, UV and
     weights. A crossing point belongs to its edge, so the two triangles either side share it. The
     rim is left open, as vanilla's is.
  2. No weight is on a bone outside the vertex's own arm chain (the `Arm` joint and every object
     below it in the target rig). What a surviving vertex still holds on `Spine2`, a `Shoulder` or
     `Neck` is added to its `Arm`, and the three largest influences are kept (`mtr_fpsarms` is
     `SKINNED_3WEIGHTS`).
  A vertex neither rule touches keeps its stored weights and its place in the vertex order.
- **Measured, not asserted:** 4,362 → 3,616 triangles (820 dropped, 145 split), 3,263 → 2,786
  vertices (151 of them crossing points on the planes), 347 vertices rebound, and `Spine1`,
  `Spine2`, `Neck` and both `Shoulder`s out of the skin palette (13 → 8 bones). The innermost
  vertex is on the plane, `z` now tops out at `-11.4`, and every weight is on the vertex's own arm
  chain. Only `ccmt_acc_fps_bunny_male.model` differs in the rebuilt zip: the five third-person
  models, the atlases, the icon and the companion are the bytes they were.
- **Not this:** cutting perpendicular to the upper arm (vanilla's rim is sagittal, not
  perpendicular); capping the rim (vanilla's is open, and a cap is a disc facing the camera);
  changing `is_fps_arm_bone` or `extract_bones` (the OfficeSuite body intermediate and its tests
  stay as they are — the envelope is the target unit's, so the builder that knows the target
  applies it); touching the third-person body. A 2.7 cm notch in the arm *skin* behind each
  armpit, where the dominant-bone cut had already dropped a triangle, is left: it is under the
  sleeve.
- **Held to:** `tests/test_bunny_body_mod.py` —
  `test_first_person_arms_start_at_the_arm_joints_and_ride_the_arm_chains_alone` reads both the
  pack and vanilla's model out of `references/templates/ccmt_acc_bunny.7z` and holds them to the
  same two rules; three `test_trim_fps_arms_*` tests run the cut on a hand-built strip; the
  `Hips`-local parity test now says what survives is the source vertex for vertex and the rest
  lies on a plane. `fresh` rebuilds the tracked bytes.
- **Source:** `tools/pd2-las/build_bunny_body_mod.py` (`trim_fps_arms`, `arm_chains`),
  `references/templates/ccmt_acc_bunny.7z`, the sheets under
  `docs/renders/honoka/model/over-bunny/` (panel 6 of the posed sheet overlays the arms on
  vanilla's); D53, D85.
- **Status:** shipped in `dist/Miranda/OfficeSuite_over_Bunny.zip`; **not seen in game**. That the
  strips in the capture are this geometry is a reading of the model, not of the frame — the
  first-person check in `docs/pd2-las/in-game-checklist.md` is open again.

### D135 — `Mira 2026.12.05.7z.001` restores all 18 removed Hila slots and upgrades 9 ME2 slots (80/80 slots, 846 streams)

- **Decided:** 2026-12-05, by the owner (`voice_lines_vox/MIRANDA_RECORDING_BRIEF.md` + supplied archive `references/voice/Mira 2026.12.05.7z.001`).
- **Decision:** wire `references/voice/Mira 2026.12.05.7z.001` (46 mono 44.1 kHz MP3s under `Mira/`, single-volume `.7z.001`) as the third source archive in `tools/vo/hila.py`, restore all 18 previously `removed` slots (`156` Hila IDs, `153` ADPCM + `3` Vorbis) in `voice_lines_vox/shared/slots.csv`, replace 7 single-take ME2 cuts (`move.hold`, `mark.camera`, `mark.captain`, `drop.ammo`, `cop.hands`, `loot.secured`, `mark.generic`), and replace the two scene/lore-specific ME2 pool entries (`revive.hold` take 5 `"I'm the one who put you back together."` and `move.go` take 4 `"Get to the door! Run!"`) while adding their second supplied deliveries as take 7 on each pool.
- **What changed:**
  1. `tools/vo/hila.py`, `tools/pd2-las/status.py`, `tools/build_vo_master.py`: added `references/voice/Mira 2026.12.05.7z.001` (`sha256 0a590e0486d6…`, zero basename overlap with `LAWSON VOICE (PAYDAY 2).7z`).
  2. `voice_lines_vox/shared/transcripts.csv`: appended 46 Whisper-small rows (`4,583` → `4,629`). Two archive files stay unreferenced by `takes.csv` only because `Nothing-to-report.-All-clear(1).mp3` is byte-identical to its primary and `pager.cover` has a single live Hila ID (`dsp_stop_all`).
  3. `voice_lines_vox/shared/slots.csv` & `voice_lines_vox/packs/hila_miranda/takes.csv`: `0` removed slots (`80/80` active: `20` `kept`, `60` `replaced_tts`), `122` takes across `80` slots (`20` multi-take pools; every take silence-trimmed with 30 ms pre-roll / 50 ms post-roll below `-45 dBFS`).
  4. Rebuilt `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (`693` → `846` `.stream` files: `887` IDs − `27` Vorbis − `0` removed − `14` `left_vanilla`), ran `tools/verify_vo_whisper.py --pack-type hila` over all 846 decoded `.stream` files (`122` unique clips: `115 MATCH`, `7 PARTIAL` homophones, `0 DIFFERS`, `0 NO-SPEECH`), updated `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip.sha256`, and rebuilt `vo_master.xlsx` + `vo_master/*.csv`.
- **Not this:** `call_teammate.hey_you` (`142` IDs across 18 named teammates) had no per-heister recordings in `Mira 2026.12.05.7z.001` and keeps its 6-take ME2 `"You!"` pool; the `27` Wwise Vorbis IDs (`1` in `assault.ready`, `2` in `civ.ties`) and `14` `left_vanilla` keyword-collision IDs remain vanilla Hila by format/routing rule.
- **Held to:** `tests/test_vo_takes.py`, `tests/test_vo_stream_pack.py`, `tests/test_vo_schema.py`, `tests/test_vo_cut_edges.py`, `tests/test_decisions_index.py`, `python tools/audit_voice_rows.py`, `python tools/build_vo_master.py --check`, and `make -sC tools/pd2-las green`.
- **Status:** holds. Not yet heard in game.

### D136 — `OfficeSuite_over_Bunny`'s body skin is stitched shut on the centre plane

- **Decided:** 2026-12-05, from the user's in-game screenshots of `Miranda_over_Hila_v2` over
  `OfficeSuite_over_Bunny` ("a seam where the head meets the body"), archived in
  `docs/renders/miranda/in-game/miranda-over-hila-v2/2026-12-05/`: a thin vertical line down
  the centre of the throat and upper chest, broken into dots, running through the pendant.
- **What was wrong:** the body skin's two mirrored halves never meet. `g_body` carries 20,054
  boundary edges, and along the front of the chest and neck (and the back of the neck) the two
  edges of the skin straddle the rig's centre plane by up to 0.14 cm a side — a zipper of
  duplicated vertices at identical UVs that was never welded. Front on, the eye looks through
  the hairline slit at the inside of the far side: the black dotted line. It reproduces with
  the body pack alone (no head), and the back of the neck is clean in the captures only
  because hair covers it. The necklace's dark centre texel at the pendant is the pendant's
  own shading on the frontmost surface there, not part of the defect.
- **Decision:** `build_bunny_body_mod.stitch_center_seam` puts the seam vertices exactly on
  the centre plane (the `Hips` joint's `x`) in the chest/neck band (`Hips` z +43..67 cm,
  front `y >= 6.5`, back `y <= 0`): on `g_body` only the `body` atlas tile's vertices (66 of
  them, largest move 0.140 cm; the next vertex column out sits at 0.202 cm, so the 0.15 cm
  gate takes the zipper and nothing else), and on the `s_body` shadow caster the same rule
  by geometry alone (332 vertices), since the caster has no UVs to tell skin from suit. No
  triangle, UV, normal, weight or vertex count changes; the tangents are recomputed from
  the stitched vertices by the patchers, as they already are.
- **Measured, not asserted:** after the stitch every body-tile vertex inside the gate lies
  on the plane; the offline close-up's centre column, darker than its neighbours over the
  whole throat before, now matches them (mean deficit 0.3 of 255). 31 seam vertices take
  new tangents from their stitched sliver triangles — the skin normal map there is
  near-flat, so the frame barely matters — and the tangent invariant exempts exactly the
  seam and its one-ring.
- **Not this:** welding upstream in the OfficeSuite DAE pipeline (its intermediate is the
  source the parity tests read, and the slit only shows where this pack bares the neck and
  chest under a head — the builder that knows the target applies it, as in D134); snapping
  the first-person unit (its arms never reach the centre plane); closing the slit with new
  triangles (the halves share an edge once both sit on the plane).
- **Held to:** `tests/test_bunny_body_mod.py` — the `Hips`-local parity test now names the
  stitch's own vertex set (recomputed from the source drawable by the builder's function)
  as the only allowed source↔pack difference, x-only onto the plane; the tangent test
  exempts the same set plus its one-ring; `test_center_seam_is_shut_in_the_shipped_pack`
  reads all five third-person units and the shadow caster; `test_stitch_center_seam_*`
  runs the stitch on a hand-built strip. `fresh` rebuilds the tracked bytes.
- **Source:** `tools/pd2-las/build_bunny_body_mod.py` (`stitch_center_seam`), the captures
  above, the sheets under `docs/renders/honoka/model/over-bunny/`; D85, D134.
- **Status:** shipped in `dist/Miranda/OfficeSuite_over_Bunny.zip`; **not seen in game**.
  The neck check in `docs/pd2-las/in-game-checklist.md` is open.

### D137 — `Miranda_over_Hila_v2`'s neck meets the body without a tone or shading step

- **Decided:** 2026-12-05, from the same captures as D136: a hard horizontal break at the
  throat, where the head's neck meets the body's chest.
- **What was wrong:** two measured steps on the head's side of the junction, at the same
  height. The neck diffuse darkens steadily up the throat — per-vertex medians [206, 158,
  132] at z 162..164 falling to [156, 118, 93] at z 166..168 — where the body's neck stays
  flat at [206, 154, 123..129]; and the front-neck normals tilt down (`nz` averaging
  -0.30..-0.40 over z 162..168) where the body's upright neck points forward (`nz`
  -0.04..-0.20), so the throat also shades a step darker. A third difference is geometry —
  the head's throat tube slants, standing 3..4 cm proud of the body's tube at the front and
  inside it at the back — and is the owner's sculpt, accepted in game (D126); it stays.
- **Decision:** in `tools/build_miranda_v2_mod.py`, after the D125 skin match and the hair
  clearance, which keeps reading the sculpt's original normals:
  1. `level_neck_tone` rasterizes the scene neck part's triangles over the neck tile, so
     every texel knows its height, and brings each 1 cm band's skin median onto the
     z 157..162 reference with per-channel gains (smoothed over height, clamped to
     [0.95, 1.40]); texels no triangle covers inherit the nearest gain for mip bleed. The
     tile's skin median is then restored, so levelling redistributes tone inside the tile
     without moving the level D125 set.
  2. `upright_neck_normals` blends each neck vertex's normal toward `nz = -0.12`, keeping
     its azimuth — fully over z 162.5..168.5, feathered out by z 160.5 and z 171, and only
     where the tilt exceeds the target.
  `Miranda_over_Hila_v3` calls the same two functions; only its face normal tile differs,
  as before.
- **Measured, not asserted:** the junction tone step (z 160..162 → z 166..168, red channel)
  falls from 55 to 25 of 255, the rest of the darkening being the jaw's own fold above
  z 168; front-neck mean `nz` goes from -0.30..-0.40 to -0.12..-0.15. In the offline
  close-up the throat now shades continuously into the chest.
- **Not this:** reshaping the neck tube toward the body's (the sculpt is the owner's and
  the pack was accepted with it); darkening the body to meet the head (the body is the
  D125 reference the head was matched to); vertex colours (the format carries none here).
- **Held to:** `tests/test_miranda_v2.py` —
  `test_neck_tone_and_normals_meet_the_body_without_a_step` reads the shipped pack;
  `test_upright_neck_normals_levels_only_the_tilt` and
  `test_level_neck_tone_flattens_the_gradient_and_keeps_the_level` run both functions on
  hand-built inputs; the D125 skin-median test is unchanged and still passes.
  `test_miranda_v3.py` holds v3's diffuse equal to v2's outside the face normal tile.
- **Source:** `tools/build_miranda_v2_mod.py` (`upright_neck_normals`, `level_neck_tone`),
  `tools/build_miranda_v3_mod.py`, the captures above, the sheets under
  `docs/renders/miranda/model/over-hila-v2/` and `docs/renders/honoka/model/over-bunny/`;
  D118, D125, D126.
- **Status:** shipped in `dist/Miranda/Miranda_over_Hila_v2.zip` and
  `dist/Miranda/Miranda_over_Hila_v3.zip`; **not seen in game**. The neck check in
  `docs/pd2-las/in-game-checklist.md` is open.

### D138 — Wire `Mira 20261205 2.7z` (112/112 takes): pure-Mira `regular_vox` + `robbers_mission_gen` expansion

- **Decided:** 2026-12-05, after merging `origin/main` (`6d91516`, which added `references/voice/Mira 20261205 2.7z`, `2,377,468` B, SHA-256 `9ff1bd979376d7edded2ac9db10555c72517263199a5196f47e806113fa49220`) into the VO audit/hybrid-BeardLib branch (`86b0c9d`).
- **Decision:**
  1. **100% pure-Mira `regular_vox` (`860` `.stream` + `27` Vorbis hybrid, `0` `left_vanilla`, `0` ME2 OGGs):** replaced all 39 remaining Mass Effect 2 OGG cuts (`Голос Лоусон.7z` stays tracked for provenance only) and added **5** new sub-slots in `shared/slots.csv` (`80 -> 85`, all `replaced_tts`, unique `event_ids`): `ack.copy` (`p06|r01x_sin`, 6 IDs, 3 takes), `move.coming` (`p19`, 15 IDs, 5 takes), `move.down` (`g01|g06|g20`, 13 IDs, 2 takes), `move.over_there` (`g15` split from `spot.generic`, 3 IDs, 2 takes), `move.wrong_way` (`g11`, 4 IDs, 3 takes). `move.generic` retains `g12|g19` (4 IDs, 2 takes; preserves `Geralt_VO_over_Rust` untouched), `spot.generic` keeps `v32` (4 IDs dealt 1:1 to 4 takes), `14-02 Grenade-out!` moved `nade.generic -> nade.grenade`, `860981202` moved to `move.hold`. `packs/hila_miranda/takes.csv`: `122 -> 156` pure Mira MP3 takes across `41` multi-take round-robin pools (all 11 prior `left_vanilla` IDs cleared).
  2. **Multi-bank `robbers_mission_gen` expansion (`146` `.stream` written, `56` pending vanilla):** added `ExtraStreamBank` / `StreamMod.extra_banks` (`tools/vo/{config,stream,hila}.py`) to pack Hila's `202` exclusive `robbers_mission_gen` IDs (`packs/hila_miranda/mission_cuts.csv`, `0` overlap with `regular_vox`) under `soundbanks/streamed/robbers_mission_gen/` with manifest `hila_mission_stream_map.csv`. **146** active IDs (`118` via `19` new `mission.*` slots in `packs/hila_miranda/mission_takes.csv` + `28` reusing `8` `regular_vox` slots); `mission_takes.csv` holds **39** MP3 takes (`37` from batch 3 + `2` reused batch-2 `Target-spotted!` takes, `11` pools). **56** IDs across `22` groups stay `left_vanilla=true` pending an optional follow-up batch.
  3. **Archive usage & `shared/transcripts.csv`:** `LAWSON VOICE (PAYDAY 2).7z` `36/36`, `Mira 2026.12.05.7z.001` `43/46` (`3` unused: dup `Nothing-to-report(1)`, alt pager `False-alarm(1)`, superseded `Hold-position!`), `Mira 20261205 2.7z` **`112/112`** (`75` regular + `37` mission, `0` unused). Appended `112` Whisper-small rows to `shared/transcripts.csv` (`4,629 -> 4,741`).
  4. **Hybrid BeardLib `<Sounds prefix="rb21">` Vorbis fallback (retained from `86b0c9d`):** `7` mono 44.1 kHz Ogg Vorbis clips (`voicelines/mira_*.ogg`), `12` redirects (`s32x_sin` skipped), and idempotent `hooks/beardlib_sound_fix.lua` covering all `27` Wwise Vorbis IDs when BeardLib 5.x + SuperBLT XAudio are present.
- **Measured, not asserted:**
  - `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`: `19,652,080 -> 26,020,986` B, SHA-256 `59932b68e388…` (`1,006` `.stream` = `860` `regular_vox` + `146` `robbers_mission_gen`, `+ 7` `.ogg`). `dist/Geralt/Geralt_VO_over_Rust.zip` untouched (`793,383` B, `9585c5b32bd7`).
  - Decoded ADPCM `.stream` Whisper-small (`faster-whisper 1.2.1`, CT2 int8, `beam_size=5`, `en`) verification: `regular_vox` **`144 MATCH`, `12 PARTIAL`** (`0 DIFFERS`, `0 NO-SPEECH`; only 1 new homophone: `spot.generic#3` `"Last chance!"` vs `"LOST CHANCE!"`); `robbers_mission_gen` **`34 MATCH`, `5 PARTIAL`** (`0 DIFFERS`, `0 NO-SPEECH`; homophones `mission.arrived#1`, `mission.keycard_found#1`, `mission.keycard_worked#1`, `mission.next_one#1`, `mission.stealing_loot#1`). `0` edge warnings `>= -45 dBFS` outside trim windows across all `112` batch-3 MP3s.
- **Caveat (not verified offline):** `references/voice/Hila-20261204T164856Z-1-001.7z.*` stores decoded `44100 Hz` mono PCM WAVs for `robbers_mission_gen` without raw Wwise `fmt` tags, so unflagged Wwise Vorbis IDs inside the `146` mission `.stream`s cannot be ruled out offline without checking raw vanilla `.stream` headers or testing in game.
- **Held to:** `tests/test_vo_{schema,takes,stream_pack,cut_edges,beardlib_pack}.py`, `tools/audit_voice_rows.py`, `tools/build_vo_master.py --check`, `sha256sum -c`.
- **Source:** `tools/vo/{config,stream,hila}.py`, `tools/verify_vo_whisper.py`, `tools/build_vo_master.py`, `tools/pd2-las/status.py`, `voice_lines_vox/shared/{cuts,slots,transcripts}.csv`, `voice_lines_vox/packs/hila_miranda/{takes,mission_cuts,mission_takes}.csv`; D135.
- **Status:** shipped in `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`; **not yet ear-verified in game**.

### D139 — Wire `Mira 20261205 3.7z` (31 files, 30 take rows): `robbers_mission_gen` 202/202 and the `call_teammate.clover` "Lira!" pool

- **Decided:** 2026-12-05, same day as D138, after merging `origin/main` (`27608c2`, PR #145, which added `references/voice/Mira 20261205 3.7z`, `910,740` B, SHA-256 `62040bad30c83a6215097f150ea5d741fe524a59247b2775120cdbef0fbce9bf`) into this branch (`13f29b1`).
- **Decision:**
  1. **`robbers_mission_gen` completes (`202/202` active, `0` left vanilla):** every one of D138's `22` pending groups gets a purpose-authored take from the archive's `22` callout MP3s. `mission_cuts.csv` flips `56` rows `left_vanilla=true -> false`; `mission_takes.csv` `39 -> 67` takes (`28` new) over `19 -> 41` slots (`18` new `mission.*` slots + `6` existing slots gaining pool takes; `mission.greeting` ships take 1 only — its second take stays transcripts-only in `shared/transcripts.csv`). Dealing follows `stream.py`'s string-sorted round-robin (`dealt[slot] % len(takes) + 1`, no back-to-back), so e.g. `mission.chopper` and `mission.im_on_it` carry 2 takes each where the pool has more.
  2. **`call_teammate.clover` gets its "Lira!" takes (user-directed slot):** 2 of the archive's 3 `Lira!` takes join `takes.csv` (`156 -> 158`); a `call_teammate.clover` row joins `shared/slots.csv` (`85 -> 86`: uses `8`, `cut_line="Clover."`, `clip_text="Lira!"`, fit `9`, `replaced_tts`) and re-keys the 8 `call_teammate.hey_you` ids in `shared/cuts.csv` (`hey_you` deal unchanged `71/71`, `clover` `4/4` dealt `113313295`/`178196989`). Its event `f21n_sin` (Lua `playerstandard: come`, Clover's character code) splits off `move.follow` (`20 -> 19` come-codes) — the same pattern as `f21d_sin -> call_teammate.hoxton` and `f21w_sin -> call_teammate.rust` — so exactly one slot claims each event name.
  3. **Archive usage & `shared/transcripts.csv`:** `Mira 20261205 3.7z` `31/31` files transcribed with the pinned Whisper-small (`faster-whisper` CT2 int8, `en`, beam 5) and silence-trimmed at both edges (`0` edge warnings `>= -45 dBFS`); `30` ship as take rows (`28` mission + `2` clover), `1` (greeting take 2) is transcripts-only. Appended `31` rows (`4,741 -> 4,772`).
- **Measured, not asserted:**
  - `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`: `26,020,986 -> 27,732,776` B, SHA-256 `6180efad1b71…` (`1,062` `.stream` = `860` `regular_vox` + `202` `robbers_mission_gen`, `+ 7` `.ogg`, `225` take rows). `dist/Geralt/Geralt_VO_over_Rust.zip` untouched.
  - Decoded ADPCM Whisper-small verification: `regular_vox` **`144 MATCH`, `14 PARTIAL`** (`0 DIFFERS`, `0 NO-SPEECH`; new: `call_teammate.clover` takes 1-2 heard `Lyra!` vs `Lira!` — phonetic near-match; the 4 hand-resolved ear-verified rows `kill.cloaker`, `kill.dozer`, `mark.cloaker`, `mark.dozer` were restored after the verify pass rewrote their notes); `robbers_mission_gen` **`58 MATCH`, `9 PARTIAL`** (`0 DIFFERS`; new: `mission.chopper#2` `Chopla!`, `mission.oneoff_bain#1` `Bane?`, `mission.oneoff_get_keycard#1` `Get the key card!`, `mission.oneoff_fwb_speech#1` `38/39` — the decoded stream hears `going to` where the source transcription says `gonna`).
- **Caveat (not verified offline):** as in D138, unflagged Wwise Vorbis IDs inside the `202` mission `.stream`s cannot be ruled out offline without raw vanilla `.stream` headers or an in-game check.
- **Held to:** `tests/test_vo_{schema,takes,stream_pack,cut_edges,beardlib_pack}.py`, `tests/test_decisions_index.py`, `tools/audit_voice_rows.py`, `tools/build_vo_master.py --check`, `sha256sum -c`.
- **Source:** `tools/vo/{config,stream,hila}.py`, `tools/verify_vo_whisper.py`, `tools/build_vo_master.py`, `voice_lines_vox/shared/{cuts,slots,transcripts}.csv`, `voice_lines_vox/packs/hila_miranda/{takes,mission_cuts,mission_takes}.csv`; D135, D138.
- **Status:** shipped in `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`; **not yet ear-verified in game**.
  Amended: point 2 (the `call_teammate.clover` "Lira!" slot) was reversed on 2026-12-08 by D142 —
  the callout is the generic "Hey, you." again and those takes do not ship; the
  `robbers_mission_gen` part of this entry stands.

### D140 — `Head_Menu_Icons` ships the three head packs' menu icons as one `.dds` bundle

- **Decided:** 2026-12-07, on the user's ask: the menu icons of the three head mods as
  `.dds` files, delivered as a single zip in `dist/`; the same day, rebuilt from the
  owner's own edited copies of those icons.
- **Decision:**
  1. **One resource bundle, not a mod:** `dist/Icons/Head_Menu_Icons.zip` holds the
     blackmarket character-menu icons of `Arivus_over_Hoxton_v2`,
     `Miranda_over_Hila_v3` and `Geralt_Armor_over_Rust` as `<pack name>.dds`. It
     installs nothing itself; at D140 the head packs still shipped their own in-game
     icons — D141 then pointed the three edited packs at these same bytes.
  2. **The source is the owner's edit, unpacked byte for byte:** the icons were first
     extracted from the shipped packs' `guis/**/blackmarket/icons/characters/*.texture`
     members — raw DDS buffers, the tracked 128x128 uncompressed BGRA8 header of D91
     plus one level of pixels — and the owner's edited copies then arrived as
     `references/textures/Head_Menu_Icons_Edited.zip` (PR #148). That archive is now
     the pack's only input: a tracked reference, not another pack's output, so
     `tools/build_head_menu_icons.py` carries no `fresh.BUILDER_DEPS` entry (D25 does
     not apply) and `tests/test_head_menu_icons.py` holds the bundle to its bytes. The
     edits re-export as single-level 128x128 DXT5; validation accepts DXT5 or the
     packs' own BGRA8 shape at that size and nothing else.
  3. **Registered like every pack:** `tools/pd2-las/packs.py` (group `Icons`, target
     `head_icons`), the `Makefile`, `tools/tasks.py`, the target row of `AGENTS.md`,
     and the archive in `status.INPUTS`. At D140 **`Miranda_over_Hila_v2` still shipped
     the same icon bytes as v3** (one composed portrait); D141 changed v3's only, so v2
     alone keeps the composed icon.
- **Held to:** `tests/test_head_menu_icons.py`, `tests/test_one_pack_table.py`,
  `tests/test_dist_checksums.py`, `python tools/pd2-las/pack_checksum.py`.
- **Source:** `tools/build_head_menu_icons.py`,
  `references/textures/Head_Menu_Icons_Edited.zip`, `tools/pd2-las/{packs,fresh,status}.py`,
  `tools/pd2-las/Makefile`, `tools/tasks.py`, `tests/test_head_menu_icons.py`; D25, D91.
- **Status:** shipped in `dist/Icons/Head_Menu_Icons.zip`; at D140 not a game-facing
  change (the packs were untouched) — D141 made it one for the three head packs.

### D141 — The three edited head packs install the owner's edited menu icons

- **Decided:** 2026-12-07, on the user's ask: "change icons for `Arivus_over_Hoxton_v2`
  Geralt_Armor_over_Rust Miranda_over_Hila_v3` zips" — exactly those three; the owner did
  not name `Miranda_over_Hila_v2`.
- **Decision:**
  1. **The packs install D140's bytes.** `build_arivus_hoxton_mod`,
     `build_geralt_armor`, and `build_miranda_v3_mod` stopped composing a portrait icon
     and read their `guis/**/blackmarket/icons/characters/*.texture` member from
     `references/textures/Head_Menu_Icons_Edited.zip` instead (`joy.edited_icon_dds`,
     `EDITED_ICONS`): the archive's `<pack name>.dds`, byte for byte. One source now
     feeds both the `Head_Menu_Icons` bundle and the three packs, so they cannot drift.
  2. **v2 is untouched, by name.** `Miranda_over_Hila_v2` was not named and still
     composes its 128x128 BGRA8 icon from the atlas under D91's header — v2 and v3 now
     differ in the face-normal tile (D123) *and* the icon member. The retired
     `build_miranda_custom` path keeps composing too (its pack no longer ships).
  3. **Format:** the packs previously shipped uncompressed BGRA8 icons; the owner's
     edits are single-level 128x128 DXT5 (the engine's standard fourCC, 16,512 B).
     `tools/render_mod_previews.py::decode_bgra_icon` decodes both shapes. The DXT5
     icons are the same bytes the bundle ships — **not yet verified in game**.
- **Held to:** `tests/test_head_menu_icons.py` (each pack's icon member == the archive
  member), `tests/test_miranda_v3.py` (only the face-normal tile and the icon differ
  from v2), `tests/test_icon_header.py` (the one composed icon left is v2's),
  each builder's `--check`, and `fresh.py check` byte-exact rebuilds.
- **Source:** `tools/build_joy_head_mods.py` (`EDITED_ICONS`, `edited_icon_dds`),
  `tools/build_xps_head_mods.py`, `tools/build_miranda_v3_mod.py`,
  `tools/render_mod_previews.py`; D91, D123, D140.
- **Status:** shipped in the three packs (new shas in `tools/pd2-las/MODLOG.md`);
  offline verified; in-game menu-icon check pending.

### D149 — A take that answers another event moves, and a duplicate does not

- **Decided:** 2026-12-11, on the user's ask: "I want you to fix intent and provided mirand and geralv
  voiceline mapping and create new dists" — answered with "the existing mapping is wrong — fix it" and
  "both VO packs" (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`,
  `dist/Geralt/Geralt_VO_over_Rust.zip`). No mapping sheet was ever attached; the work is a correction
  of the take→slot assignments already in the tracked tables.
- **Decision:**
  1. **A take is filed by the event it answers, not by the pool it was convenient to put it in.**
     D147 named this class in `voice_lines_vox/intent_audit.csv` (six `mismatch` rows) but only wrote
     the finding down; the rows stayed where they were. `tools/vo/pack_slots.py` now holds the moves
     and `tools/vo/remap_pack_slots.py` applies them, so a correction is a declaration plus a diff
     rather than a hand edit.
  2. **Two pieces of ground truth decide a move, in this order.** (a) The English event the
     destination slot answers, from `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`
     through `shared/slots.csv`'s `event_ids`. (b) The pool the take sits in — a line is wrong when it
     is the odd one out of its own pool.
  3. **The archive filename is not authority.** It records what a take was recorded *for*, and
     several were recorded under a working name that no longer matches where they were filed. This
     reversed four of my own candidate fixes: Geralt's `move.this_way` take is named
     `move.generic.mp3` but says «Следуй за мной!» ("follow me"), which is f21a — the right slot;
     `spot.place` is g14/g92/v04 "this is the place / found it", so «Нашел!» belongs there;
     `civ.down` is f03a "Stay Down!", so "On the floor!" belongs there; and Miranda's
     `mark.generic` takes are f42/f45 "look out" delivered as "Camera! Watch it!", which the audit had
     already judged truthful. None of the four was moved.
  4. **A duplicate take is not a mis-file.** Four Miranda recordings ship under two slots each
     (`downed.want_fight` + `downed.need_help`, `inspire.move` + `inspire.run`, `mark.camera` +
     `mark.generic` ×2). Removing the duplicate was tried and reverted: `tools/build_big_table.py`
     deals a slot's own ids across its pool, so an emptied slot emits id rows with no take and the
     builder ships those ids silent — a wrong mapping would have become missing audio.
  5. **The moves that shipped.** Geralt: `loot.secured` held four "secured / that's all" lines (p27
     "Loot Bag Secured", p28 "That's all the loot bags") and three orders to grab it — «Хватай это
     всё!», «Хватай это дерьмо!», «Вынесем это дерьмо!» — which answer v51 "Let's get this loot
     moving". Those three moved to `callout.loot_move`, whose five takes had been the same order twice
     and nothing else. A moved BeardLib row has its `kind`, `group_id`, `sound_id`, `ogg_name` and
     `event_ids` re-derived, or the take would keep answering the event it was moved off.
- **Measured, not asserted:**
  - `python tools/build_big_table.py` → 4,677 rows; Rust `loot.secured` now names the four securing
    takes, `callout.loot_move` the five orders.
  - `python tools/build_vo_mod.py --mod geralt` → 185 OGG clips, 57 slots + 30 callouts, 117 events;
    the shipped `geralt_rust_vo_map.csv` carries `loot.secured` on p27|p28 and `callout.loot_move`
    on v51. New digest `a9b707bfe655…` (was `7b7a13b3c52a…`).
  - `python tools/build_vo_mod.py --mod hila` → 1,062 streams (860/887 primary, 202/202 mission),
    251 takes. Digest unchanged at `beea2b001104…`: no Miranda take changed slot, so its zip is
    legitimately byte-identical. **The rebuild is real, the content is the same.**
  - `python tools/remap_pack_slots.py --check` → up to date (idempotent; keyed by `source_file`, not
    `take_index`, which a move renumbers).
  - `pytest tests/` → 1,174 passed, 40 skipped, and the 3 pre-existing failures (a missing
    `docs/pd2-las/AGENT-ROADMAP.md`, a stale `docs/audits/…` link, and the render-policy home).
- **Not this:** no take is re-recorded or re-cut (the audio was already right); the Miranda zip is not
  re-versioned; the id-level splits D147 proposed for `nade.generic` (g41x is the flashbang
  *reaction*, not a throw) and `mark.generic` (f42/f45 "look out" under the name "Camera") are left
  as audit findings, because both would need a new token in the closed vocabulary and ids moved
  between `shared/cuts.csv` rows — a different change from a take-level mis-file.
  **Superseded by D150**, which did both: they were not take-level mis-files at all but misnamed
  slots, so `nade.generic` became `nade.flash` and `civ.killthreat` became `civ.watch` by rename
  (which needs no new token and leaves no id silent). `mark.generic` stays an audit finding there,
  because its ids' own readings disagree.
- **Held to:** `tools/vo/remap_pack_slots.py --check`, `tests/test_vo_takes.py` (the pool pins),
  `tests/test_big_table.py`, `tests/test_intent_vocabulary.py`, and `tools/audit_intents.py --check`.
- **Source:** `tools/vo/pack_slots.py`, `tools/vo/remap_pack_slots.py`,
  `voice_lines_vox/packs/rust_geralt/takes.csv`, `voice_lines_vox/big_table_rust.csv`,
  `voice_lines_vox/intent_audit.csv`; D145, D146, D147, D148.
- **Status:** ledgers, audit and the Geralt zip rebuilt; offline verified; no in-game change.

### D150 — When the slot name is the error, you rename the slot, not the takes

- **Decided:** 2026-12-11, on the owner's ask: "Fix it, yes. And another round of remaping both for
  good measure" — "it" being the two id-level splits D149 deliberately left open, and the second
  round meaning a fresh reading of both packs rather than a re-run of the D149 moves.
- **Decision:**
  1. **A misnamed slot is a different defect from a mis-filed take.** In both open cases *every* id
     and *every* take already answered the right event; what was wrong was the slot's name,
     `cut_line` and token, taken from a neighbouring bark. So the fix is a rename — which re-keys the
     ids, the takes, the shared tables and the id table together, and therefore cannot leave an id
     without a take the way a take-level move can (D149 item 4).
  2. **`civ.killthreat` → `civ.watch`.** g27 on the sheet is "Watch the Civilians", and both packs
     answer it with exactly that («Смотрите за гражданскими, чтобы без хуйни», "Stop staring at my
     tits and hit the fucking ground!"). The slot was called `civ.killthreat` with the `cut_line`
     "Bunker down" — a `civ.down` bark — and the token `intimidate_civilian`. The token is now
     `watch_civs`, the same intent as `civ.ties`, and the `cut_line` is the sheet's own event text.
     Renamed in both packs and in `packs/rust_geralt/char_rust_ids.csv` (31 id rows).
  3. **`nade.generic` → `nade.flash`.** g41x on the sheet is `FLASHBANG!`. The slot was right about
     the event and called "generic"; it now says what it is. Geralt speaks no such line, so this is
     a `regular_vox` slot on Miranda's side only.
  4. **`mark.generic` is *not* renamed, deliberately.** Its two ids are f42/f45 "Look Out! /
     Watch out!", and the slot is misnamed upstream as "Camera" — but resolving it needs the ids'
     own readings, and they disagree: 67918619 says "Watch the cameras", 651098269 says "Stay off
     the cameras". A rename keyed on the generic-warning event would relabel a camera line as a
     warning. It stays `mismatch` in `intent_audit.csv`, now saying exactly that.
  5. **One take moved on its own.** Miranda's `revive.hold` is r02a "(Delayed) I'm on my way!";
     "Get up and walk it off, you cry baby!" urges a *downed* teammate up, which is the f36x Inspire
     surge, so it joined "Get up! Back in the fight!" on `inspire.get_up`. `revive.hold` keeps its
     four "I've got you" holds, so no pool is emptied.
- **The second pass, and what it cleared.** Both packs were read again pool by pool against the
  sheet's event names and English reference lines. Examined and found correct, so *not* moved —
  recording the negative result, because four of them were candidates in D149:
  Miranda `mark.camera` / `mark.guard` (f39/f37 "Mark Camera" / "Mark Guard", wording included);
  `civ.dontmove` f03b "And don't move!" («ЛЕЖАТЬ!» ×3, «На землю!»); `civ.down` f03a/f02x/f02b
  "Stay Down / Get Down / I told you to get down" («Морды в пол!»); Geralt `mark.in` g08 "Get
  Inside" («Залезай!»); `spot.place` «Нашел!» (g92/v04); `move.this_way` «Следуй за мной!» (f21a);
  `move.go` «Давай дальше!» (g13/g17); `pager.clear` and `win.generic`, where Geralt's takes answer
  the event in his own register. The `civ.nophone` takes in `civ.dontmove` («Сейчас тут все пизды
  получат!», «ЛЕЖАТЬ БЛЯТЬ») stay: f03b is "And don't move!", and both are orders not to move, even
  though the archive names them for a slot that carries no event since the phrase matrix.
- **Measured, not asserted:**
  - `python tools/vo/remap_pack_slots.py --check` → up to date (idempotent; a rename leaves no old
    name behind, and a move is keyed by `source_file`, not `take_index`).
  - `slots.csv` / `cuts.csv` drift checks: the renamed slots' `cut_line`, `words` and `uses` all
    still agree with their rows — `words` is derived from the `cut_line` on rename.
  - `python tools/build_big_table.py` → 4,677 rows; Hila `civ.watch` 12 rows, Rust `civ.watch` 3,
    Rust's 18 g27 ids keep their BeardLib state (`840` shipped, unchanged).
  - Geralt dist 4,269,122 B, `69d942100055…`; Miranda dist 28,023,687 B, `dc43e7e8aae2…` (was
    `beea2b001104…` — the first time this pack's bytes change in three passes, because this time a
    Miranda take moved).
  - `pytest tests/` → the 3 pre-existing failures only.
- **Not this:** no re-recording; `mark.generic` keeps its upstream name and its `mark_special`
  token; and the rename does **not** change which clip answers a given numeric id, only which slot
  the ledger calls it.
- **Held to:** `tools/vo/remap_pack_slots.py --check`, `tests/test_vo_takes.py` (two new guards: a
  misnamed slot is renamed, not repopulated; the inspire-surge take is not a revive hold),
  `tests/test_vo_schema.py` (the `slots.csv`/`cuts.csv` drift checks), `tests/test_big_table.py`,
  `tools/audit_intents.py --check`.
- **Source:** `tools/vo/pack_slots.py`, `tools/vo/remap_pack_slots.py`,
  `voice_lines_vox/shared/{slots,cuts}.csv`, `voice_lines_vox/packs/rust_geralt/char_rust_ids.csv`,
  `voice_lines_vox/intent_audit.csv`; D145–D149.
- **Status:** slots, ledgers, audit and both zips rebuilt; offline verified; no in-game change.

### D151 — The ledger carries the takes, so `packs/` is retired

- **Decided:** 2026-12-11, on the owner's ask: "I recomend ditching `voice_lines_vox/packs` and
  only to build from `big_table_hila.csv` and `big_table_rust.csv`. If you need to expand, to add
  new columns — sure. But do that uniformely on every big table."
- **Decision.** `voice_lines_vox/packs/` is deleted. `voice_lines_vox/big_table_<heister>.csv` is the
only input either pack builds from: each row carries not just the id, state and route but the take
it deals — `source_file`, `mp3` (the archive member), `t_start`/`t_end`, `splits`, `cut_line`,
`clip_text`, `duration_s`, the Whisper columns — and `source_row`, which remembers the old takes
table it was seeded from. The schema is uniform: every one of the five big tables has the same 36
columns in the same order, a column the seed needs is a column every heister has.

- **Why.** The takes tables and the ledgers described the same clips twice, and the two could drift:
the ledger's `kind` said `clip` where the builders needed to know `slot` from `callout`, the
mission bank kept its Whisper columns nowhere, and `char_rust_ids.csv`'s `named_by` had no home.
One file per heister removes the class of bug rather than an instance of it.

- - **The new grammar.** `kind` is now `id` (a numeric-stream row), `slot` (a bank's take pool, one
row per take, cycling a slot's ids) or `callout` (a BeardLib group answering its own event, no
numeric id). A `.stream` bank owns its takes too, so Hila's mission bank has `slot` clip rows of
its own alongside its ids. A
BeardLib take that no event reaches — `cop.drop` — is still a row (`recorded (no event,
unshipped)`); it ships no Ogg but keeps its source, trim and wording alive in the ledger.

- **One vocabulary, one direction.** `vo.ledger.as_takes_table` projects a ledger into the retired
takes-table shape, and in that shape `kind` means the BeardLib *group type* (`slot`/`callout`). In
the ledger `kind` means the *row type* (`id` vs a pool row). The two collide on `slot`, so a tool
that reads a projection and writes it back must never carry `kind` across: doing so turns every id
row into a clip row, the ids a pack builds from vanish, and the pools come back duplicated.
`verify_vo_whisper.write_takes` hit exactly this — a `--recheck-verdicts` with **zero** re-judged
rows still rewrote both ledgers, taking Hila's 887 `regular_vox` ids and Rust's 1,085 `char_rust`
ids down to 0 and 245. It now copies only columns the recheck owns (never `kind`), and only writes
at all when a verdict actually changed. Two tests pin it: `test_kind_is_the_ledger_row_type_and_
never_comes_back_from_a_projection` asserts the invariant on the tracked tables, and
`test_a_verdict_recheck_never_rewrites_the_row_type` fails if the guard is removed.

- **Regeneration is a round trip.** With `packs/` gone, `build_big_table.py` rebuilds its own seed
from the ledgers (`ledger_takes_table`, `read_pack_csv`): a BeardLib pool is read back off its clip
rows, an id-keyed bank off its take-carrying id rows, the mission bank off its own ids (the eight
shared slots it borrows are excluded), and `char_rust_ids`/`mission_cuts` are projections of
`category`+`stream_id`+`named_by`/`cut_line`. Running it twice changes nothing; the five tables
round-trip byte-identically.

- **Merge semantics.** The tracked ledger is the base and a hand edit wins, with two exceptions:
`SEED_AUTHORITATIVE` columns (the route: `kind`, `state`, `route`, `event_ids`, `prefix`, the ids,
the take numbers, the windows, `verdict`) are re-derived, because the pack builder and
`event_ids` must agree; and `SEEDED` columns are filled only where the ledger is still empty.

- **Measured.** `pytest tests/` → the 3 pre-existing failures only. `build_vo_mod.py --mod geralt`
→ 4,269,122 B, `69d942100055…`, **byte-identical** to the D150 pack. `--mod hila` → 28,023,687 B
with an identical tree, but one line of `README.txt` changed (it cited `packs/hila_miranda/
mission_cuts.csv`, a path that no longer exists) so the archive digest moves to
`58cc9bdc736b…`; that is the only byte difference in the whole zip.

- **Costs accepted.** Rust's ledger grows 1,500 → 1,502 rows and its clip rows 185 → 187 (the two
`cop.drop` takes); the audit's "both packs voice this slot" count moves 59 → 60 for the same
reason; `intent` rows on Rust's shipped bank 1,270 → 1,272.

- **Status:** both zips rebuilt, offline verified; `voice_lines_vox/packs/` deleted in the same
  commit.

### D152 — The `shared/` voice tables are deleted; the ledgers are the only input

- **Decided:** 2026-12-12, on the owner's ask: "Continue cleaning and make PR" (the shared/
  deletion that D151 left an explicit follow-up to, with the user's go-ahead: delete shared/
  now, rebuild the zip).
- **Decision.** `voice_lines_vox/shared/` is deleted: `slots.csv`, `cuts.csv`,
  `source_transcripts.csv`, `transcripts.csv`, `reference_audio_inventory.csv` and the
  `sheets/` subtree (`regular_vox.csv`, `robbers_mission_gen.csv`, `char_sydney.csv`,
  `README.md`). No live tool, test, doc or workflow cites it any more — the only remaining
  references are the dated records that name it to explain the retirement, which is the record
  doing its job. `tools/vo/remap_pack_slots.py` goes with it: it applied D149/D150/D151 remaps
  to the deleted shared tables (`slots.csv`, `cuts.csv`) and to `packs/`, which is gone.
  `tools/vo/pack_slots.py` stays: it is the declarative record of those moves/renames that
  `tests/test_vo_takes.py` re-checks against the ledger, not a shared/-era table.

- **Why.** shared/ duplicated the ledgers: the 5 ledgers (`big_table_<heister>.csv`) carry every
  column shared/ carried — category, intent, cut_line, clip_text, event ids, counts, sheets —
  plus the takes, trims and Whisper evidence, and nothing reads shared/ any more. Keeping it
  would leave a second, stale source of truth that the models and tests cannot reconcile.

- **The pack is rebuilt from what it actually builds.** `tools/build_vo_mod.py --mod hila` is run
  with the `kind=sheet` rows (D153) left out of the mission-bank id set — two rows
  (39508356/48755212, review-flagged) that the builder would otherwise name without takes — and
  the rebuilt zip (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, 28,023,695 B,
  `263e742eb9eb2c983fc3881f40f375ee6c2527f7c81c9f9b5ea9a9b0865554dd`, 1062 streams = 860 primary
  + 202 mission extras) is byte-identical across rebuilds.

- **Measured.** `pytest tests/` → 1156 passed, 40 skipped, 0 failed. The 3 pre-existing failures
  (the missing `docs/pd2-las/AGENT-ROADMAP.md`, a missing `docs/renders/pd2-las/diagnostics/README.md`,
  and the missing `docs/audits/2026-11-13-agent-entry/` fixture tree) are gone: the roadmap does
  not exist and never did, so the test tuple and the two doc-path exempt lists are re-pointed at
  what exists; the diagnostics README is now a real file at the home D110 requires; and the audit
  fixture links are exempted from `check_links.py` for the same reason dated records are exempt
  everywhere else (an audit cites files it ran with, not files that exist now).

- **Status:** `packs/` and `shared/` both retired; the ledgers are the only take input.
  `build_big_table.py` is deleted with `packs/` (it re-seeded the packs, and its round-trip
  machinery was anti-idempotence). The 3 pre-existing guards that no longer mean anything are
  re-pointed, never loosened: the doc-path floor drops 295 → 288 to match the documents that
  exist, and no assertion was lowered to force a green.

### D153 — The fold rows are `kind=sheet` rows; the loss is recorded, not hidden

- **Decided:** 2026-12-12, continued from D152 (the fold design the ledger design needed once
  `shared/` is gone).
- **Decision.** The 2,929 community-sheet fold ids — Clover 1,377 (`regular_vox`) + Hoxton 1,550
  (`regular_vox`) + Hila 2 (`robbers_mission_gen`, review-flagged: 39508356 "Ok we got it" and
  48755212 "OOH SHIIIT", both unverified against the primary Hila archive) — are typed
  `kind=sheet` rows, replacing the `kind=id` + `state == "community sheet (no primary audio)"`
  exclusion the fold used when it was first written. A sheet row carries exactly the sheet record:
  `stream_id` (the sheet id, digits), `community_line` (the line the sheet gives), `sheet_note`
  (the provenance remark — empty for the 2,927 clean rows; the two Hila rows carry
  "not present in primary Hila archive (`Hila-20261204T164856Z-1-001.7z`); ID/speaker unverified"),
  and `sheet_needs_review` (the sheet's review flag — `true` on the two Hila rows, `false` on the
  rest); `bank` is the sheet tab (`regular_vox` for Clover/Hoxton, `robbers_mission_gen` for the
  Hila pair). No take, no slot, no archive, no route, no state — `state` is blank and the row
  ships nothing. The 2,927 fold ids are **not** mission-bank ids (only the 2 Hila rows are
  `robbers_mission_gen`), so no shipped-id projection keys on the sheet's state string anymore:
  the projections in `tools/vo/ledger.py` (`mission_cuts`, the Hila mission projection),
  `tools/vo/stream.py` (`eb_rows`) and `tools/vo/hila.py` (mission rows) now filter on
  `kind == "id"`, which is the honest statement of "this row ships nothing" — the 2-Hila-row
  fold (39508356/48755212) is unchanged in effect and the builder names neither.
  `tools/inventory_voice_references.py` and `tools/transcribe_rust_whisper.py` are restored
  (from the sibling D152 migration branch) as the regenerable audit tools: both read the
  reference archives and the ledger, and write untracked outputs — `build/reference_audio_inventory.csv`
  (4,492 members) and `build/transcripts.csv` (the absorbed drafts) — under the gitignored `build/`.
- **Known loss (recorded, accepted, not fixed).** The 440 idless voice-pack MP3 drafts in the
  retired `shared/transcripts.csv` were absorbed into the ledgers as metadata only
  (`fmt`/`rate_hz`/`channels`/`engine`/`transcript_note`, on the take/clip rows); their raw Whisper
  transcript text is **not** carried on the ledger — the 44 draft ids whose raw text diverges from
  the ledger's corrected take text (30 regular_vox + 8 mission) and the 6 unused-take files were
  lost on deletion. The 866 hand-correction rows of the retired `shared/source_transcripts.csv`
  (109 of which are corrected, 757 unchanged) are also not carried — both files live in git
  history and that is the honest record of what was kept. No second tracked home for either: the
  raw drafts are regenerable from the archives by `tools/transcribe_rust_whisper.py`, and the
  inventory by `tools/inventory_voice_references.py`, both under gitignored `build/`.
- **Why.** The fold was two things at once — a typo and a design: an idempotency bug (the state
  string was how everything excluded the rows, so any new shipped-id consumer had to restate it)
  and a real absence (a sheet row is not a voice line, it is a sheet record). Typed as
  `kind=sheet`, the row says what it is and every projection excludes it with one rule. The
  loss is the same honest loss the shared/-deletion D152 recorded, stated explicitly where the
  new typed design would otherwise hide it.
- **Measured.** `pytest tests/` → 1,156 passed, 40 skipped, 0 failed (the sheet-row test gains the
  `state`/`category`/`take_index`/`archive`/`sheet_needs_review` assertions, and the
  `sheet_needs_review` rename is swept across the schema and the ledger doc). `tools/build_vo_mod.py
  --mod hila` → byte-identical zip (28,023,695 B, `263e742eb9…`). The counts are unchanged
  (2,929 sheet rows; 4,492 id rows; 1,158 Hila rows).
- **Held to:** `tests/test_big_table.py` (`test_the_sheet_rows_carry_only_the_sheet_record`),
  `tests/test_vo_schema.py` (`test_pruned_sheets_keep_only_active_heisters`),
  `tests/test_intent_vocabulary.py` (the 2 Hila sheet rows ship nothing),
  `tests/test_vo_stream_pack.py`.
- **Status:** the five ledgers are the only tracked record; 2,929 `kind=sheet` rows; the raw
  drafts and hand corrections live in git history and nowhere else.

### D154 — Arivus moves to the id-keyed `.stream` route, exactly as Miranda's pack builds

- **Decided:** 2026-12-14, on the user's ask: "Make the **Arivus over Hoxton VO mod** be built the
  same way as the **Miranda over Hila VO mod**" — `--mod arivus` off the `BeardlibMod` config
  (OGG takes + `<Sounds>` redirects on `prefix="rb5"`) onto the `StreamMod` config — with full
  authority to change `voice_lines_vox/big_table_hoxton.csv` to accomplish it.
- **Decision.**
  1. **`tools/vo/arivus.py` is a `StreamMod`.** Primary bank `soundbanks/streamed/regular_vox`,
     auxiliary `ExtraStreamBank(soundbanks/streamed/robbers_mission_gen)`, `id_column=arivus_id`,
     manifests `arivus_stream_map.csv` + `arivus_mission_stream_map.csv`, no
     `beardlib_vorbis_prefix`, `language=ru`, `out_zip` and the install folder unchanged
     (`Arivus VO over Old Hoxton`). `vo.beardlib` now builds Geralt only.
  2. **The ledger was rewritten in place** (2,208 rows, keys unchanged): the 1,510 shipped
     `regular_vox` id rows and the 199 shipped mission id rows got `state="shipped (.stream)"`,
     `route="stream"`, blank BeardLib columns and a real take binding (`take_index` dealt
     round-robin per slot, `t_start`/`t_end`/`source_file` copied from the slot's clip row). The
     9 `drop.body` ids, the 4 mission `mapped, no take` ids and the 8 blank-category rows became
     `left vanilla (unwritten)`; the 184 non-excluded clip rows became
     `recorded (id-keyed bank; the ids carry it)`; the 269 `reference bank (no pack)` mission rows
     are untouched.
  3. **`vo/stream.py`** gained the `kind == "id"` filter on `load_ids`, `load_removed` (reads the
     `mapped, no take*` rows into `remove_slots`), `load_vanilla_ids` skipping `left vanilla
     (unwritten)` rows, and `SHIPPING_STATES` gating so the auxiliary-bank loop writes only live
     slots (Hila's rebuild stays byte-identical).
- **Why.** The `.stream` route is the one the game itself uses and the only one heard working
  (D61); the BeardLib `<Sounds>` route never made an Arivus line play. The id space is disjoint
  from Hila's, so both packs install side by side.
- **Vorbis.** Hoxton's ids have no offline fmt source, so every row stays `vorbis=false` and the
  pack renders no fallback — the same all-false posture D138 accepted for Hila's non-Vorbis ids.
- **Measured.** `tools/build_vo_mod.py --mod arivus` → 1,709 `.stream` files (1,510/1,542 primary
  + 199/472 mission), 186 takes cut, 23 removed, 9 vanilla; Hila rebuilds byte-identical.
  `pytest tests/test_vo_stream_pack.py tests/test_vo_beardlib_pack.py tests/test_vo_takes.py`
  green; `tools/audit_intents.py` and `ledger.py --check` (6,494 rows) clean.
- **Held to:** `tests/test_vo_stream_pack.py`, `tests/test_vo_beardlib_pack.py`,
  `tests/test_vo_takes.py`, `tests/test_big_table.py`, `tests/test_vo_schema.py`,
  `tests/test_intent_vocabulary.py`, `tests/test_voice_files.py`.
- **Status:** D157 supersedes this entry's Hoxton classifications and stream-count figures; the
  id-keyed `.stream` route decision remains in force. The current pack is tracked but not yet heard
  in game (the route is in-game-verified only for Miranda, D61/F4).

### D155 — Every tracked pack is a deterministic `.7z`, and `InGameFolder` is one archive

- **Decided:** 2026-12-15, on the user's ask: one file for `InGameFolder`, and every `.zip` in
  `dist/` moved to `.7z` at maximum compression.
- **Decision.**
  1. **One deterministic writer and reader: `tools/pd2-las/sevenzip_pack.py`.** Every tracked pack
     is a `.7z` (LZMA2, preset 9 + extreme) with sorted member names, one fixed timestamp
     `2020-01-01 00:00:00 UTC`, mode `0644` and 0x20 attributes, written through a `SevenZipFile`
     subclass that pins the per-member `FileInfoDict` times — so a rebuild from the same content
     is the same bytes. `sevenzip_bytes(entries)` is the one writer; `sevenzip_pack(pack)` packs
     a folder; `write_archive(path, files)` writes a mapping. `Archive(path)` is the one reader:
     it opens `.7z` or `.zip` by content and offers the `ZipFile` surface the tools and tests use
     (`namelist`, `infolist`, `read`, `testzip`, `close`); a `.zip` goes to `zipfile` untouched so
     scratch fixtures still work. The bytes depend on the pinned py7zr and the interpreter's
     liblzma, like a different Pillow is a different build environment.
  2. **All ten `dist/` packs are `.7z`** with rewritten `.sha256` sidecars: `Head_Menu_Icons`,
     `Arivus_over_Hoxton_v2`, `Geralt_Armor_over_Rust`, `Miranda_over_Hila_v2`,
     `Miranda_over_Hila_v3`, `OfficeSuite_over_Bunny`, `Geralt_VO_over_Rust`,
     `Miranda_Lawson_VO_over_Hila_Stream`, `Arivus_VO_over_Old_Hoxton`, and the bundle.
     `dist_paths.dist_path` still accepts a `.zip` name (normalizes the extension).
  3. **`InGameFolder` is one archive again**: `dist/InGameFolder/InGameFolder.7z` replaces the
     two-file split (`InGameFolder_Assets.zip` + `InGameFolder_VO.zip`) the 2026-12-14 MODLOG
     recorded — the LZMA2 pack is small enough for GitHub's 100 MB per-file limit, so the split
     is retired. `tools/build_ingame_folder.py` re-reads the seven tracked pack `.7z`s and lifts
     `OfficeSuite Bunny Forearm Fix` to `mods/`.
  4. **Readers and builders speak `.7z`.** Every builder, `pack_checksum`, `status`, `fresh`,
     `las_outfit_pack`, the VO stream/beardlib/arivus paths and the suite use
     `sevenzip_pack.Archive` / `SUFFIXES` / `sevenzip_bytes`; `.zip` stays readable for scratch
     inputs and fixtures. `resave_arivus_blend.py` is the one other 7z writer (it rewrites the
     tracked source template under `references/templates/`, not a distribution pack).
- **Why.** LZMA2 at preset 9 shrinks the packs and the root bundle far below the GitHub per-file
  cap (Hila VO 28.0 MB → 5.7 MB, Arivus VO 54.1 MB → 4.5 MB, bundle 123.4 MB in two files →
  30.1 MB in one) while keeping byte-deterministic rebuilds (D9).
- **Measured.** Rebuilt 2026-12-15: `Head_Menu_Icons.7z` 12,587 B; `Arivus_over_Hoxton_v2.7z`
  3,842,827; `Geralt_Armor_over_Rust.7z` 4,314,282; `Miranda_over_Hila_v2.7z` 4,632,452;
  `Miranda_over_Hila_v3.7z` 4,773,734; `OfficeSuite_over_Bunny.7z` 3,538,749;
  `Geralt_VO_over_Rust.7z` 3,602,216; `Miranda_Lawson_VO_over_Hila_Stream.7z` 5,723,687;
  `Arivus_VO_over_Old_Hoxton.7z` 4,453,216; `InGameFolder.7z` 30,135,737 B (3,072 entries).
- **Held to:** `tests/test_dist_layout.py`, `tests/test_one_pack_table.py`,
  `tests/test_pack_paths_resolve.py`, `tests/test_ingame_folder.py`,
  `tests/test_pd2_pack_verification.py`, `tests/test_las_outfit_pack.py`,
  `tests/test_one_implementation.py`, `tests/test_repo_weight.py`, `tests/test_reader_fuzz.py`.
- **Status:** shipped; every pack is a `.7z` with a `.sha256` sidecar and the bundle is one file.

### D156 — The retired v2 Miranda head, the icon bundle and the five reference voice archives are deleted

- **Decided:** 2026-12-15, on the user's ask to delete to save space: `dist/Icons/Head_Menu_Icons.7z`,
  `dist/Miranda/Miranda_over_Hila_v2.7z`, and the ten `references/voice/{Clover,Hila,Hoxton,Rust,Sydney}.7z.NNN`
  split volumes, "all useful info is extracted already".
- **Decision.**
  1. **`Miranda_over_Hila_v2` is retired as a pack.** `Miranda_over_Hila_v3` (D137) is the same
     head geometry, skin-matched diffuse and neck fixes with the owner's face-normal tile, and it
     was already the only head pack the README, checklist and D141 icon work pointed at. The Pack
     row, `fresh.BUILDERS["miranda_v2"]`, the Makefile/tasks targets and the v2 test diffs are
     removed. **`tools/build_miranda_v2_mod.py` stays as the head library** `v3` imports
     (`read_mesh`, `scene_atoms`, `clear_hair_neck_and_collar`, `upright_neck_normals`,
     `level_neck_tone`, `match_skin_tone_to_honoka`); its `PACK`, `build()` and CLI are deleted
     (an import-time `dist_path` of a retired pack raised `ValueError`). `head_v2.json` and
     `Miranda.blend` stay: v3 builds from them.
  2. **`Head_Menu_Icons` is retired.** The bundle was a resource-only archive whose three DDS
     files already ship byte-for-byte inside `Arivus_over_Hoxton_v2`, `Geralt_Armor_over_Rust` and
     `Miranda_over_Hila_v3` (D141); the source archive
     `references/textures/Head_Menu_Icons_Edited.zip` stays and `tests/test_head_menu_icons.py`
     holds each pack's icon to it. `tools/build_head_menu_icons.py` is deleted; `dist/Icons/` is
     gone and `.gitignore` no longer re-includes it.
  3. **The five reference voice archives are deleted.** `Rust.7z.001–.003`,
     `Sydney.7z.001–.003`, `Hila.7z.001–.002`, `Hoxton.7z.001` and `Clover.7z.001` (~222 MiB)
     had already been inventoried onto the ledger rows — member paths, numeric stream IDs,
     Whisper drafts and verdicts all live in `voice_lines_vox/big_table_*.csv` — and no builder
     reads them. `tools/inventory_voice_references.py` (which read only those archives) is
     deleted; `tools/transcribe_rust_whisper.py` keeps its ledger-driven inventory but its
     `CHARACTER_ARCHIVES` names are corrected to the 2026-12-14 tracked names and it fails closed
     when no `--wav-dir` holds extracted WAVs. The README's SHA-256 block stays as the identity
     record; git history holds the bytes.
  4. **The render of the v2 sheet is kept as provenance.** `miranda_over_hila_v2_sheet.png` can
     no longer be regenerated (`render_mod_previews.py` drops `render_miranda_v2_sheet` and imports
     the v2 sheet into `ARCHIVED_RENDERS`; the posed audit sheet renders `Miranda_over_Hila_v3.7z`
     instead). The in-game checklist names `Miranda_over_Hila_v3` as the pack to install.
  5. **The three D155 leftovers are fixed** while the readers were being touched: the sidecar
     names in `tests/test_pd2_las_status.py` are `.7z.sha256`, `tests/test_dist_checksums.py`
     parametrizes over `dist/**/*.7z`, and `tests/test_reader_fuzz.py` reads distributed models
     through `sevenzip_pack.Archive`.
- **Why.** Clone and checkout weight: the ten voice volumes were 222 MB of a 362 MB `references/`
  with every member already on a ledger row; the icon bundle duplicated bytes all three head packs
  install; the v2 pack duplicated v3 with one fewer normal tile.
- **Measured.** Deleted from the tree (`git rm`): `Head_Menu_Icons.7z` 12,587 B + sidecar;
  `Miranda_over_Hila_v2.7z` 4,632,452 B + sidecar; the voice parts 222 MB total (Clover .001
  20.35 MB; Hila .001/.002 26.21+12.56 MB; Hoxton .001 25.43 MB; Rust .001–.003
  26.21+26.21+6.77 MB; Sydney .001–.003 26.21+26.21+12.88 MB). `dist/` goes from ten packs to
  eight; `packs.PACKS`, `fresh.BUILDERS`, the Makefile and `tools/tasks.py` list the same eight.
  **`git rm` shrinks the checked-out tree and future commits only — the existing `.git` history
  (~2.9 GB) still carries every byte until a history rewrite (`git filter-repo`) and a force-push.**
- **Held to:** `tests/test_miranda_v2.py` (library unit tests), `tests/test_miranda_v3.py`
  (shipped v3 pack invariants), `tests/test_head_menu_icons.py`, `tests/test_icon_header.py`,
  `tests/test_xps_heads.py`, `tests/test_dist_checksums.py`, `tests/test_pd2_las_status.py`,
  `tests/test_reader_fuzz.py`, `tests/test_repo_weight.py`, `tests/test_tasks.py`,
  `tests/test_determinism.py`, `tests/test_one_implementation.py`, `tests/test_render_rules.py`.
- **Status:** deleted and rebuilt clean: `status` lists eight tracked packs, `--check` on
  `Miranda_over_Hila_v3` still reproduces the tracked bytes, and the full suite passes.

### D157 — Hoxton's bank walk reclassifies the Arivus stream IDs

- **Decided:** 2026-12-15, continuing D154's user-authorized ledger rewrite to make the Arivus
  Old Hoxton pack use the same id-keyed `.stream` route as Miranda. This supersedes D154's
  classifications and stream counts, not its route decision.
- **Evidence.** Walked the extracted `regular_vox` Wwise bank from 189 regular voice events
  (1,339 of Hoxton's 1,550 IDs reached at least one event), then joined each reached event to
  the slot map in `tools/vo/takes.py`. The starting buckets were 513 `sp_same`, 309 `sp_diff`,
  226 `snp` (one claimed slot, but no Arivus take), 181 multi-claim IDs, 110 `noclaim` and
  211 `nobank`.
- **Decision.**
  1. **A unique bank link wins only when the destination has a take.** Of the 309 `sp_diff`
     rows, 295 move to their uniquely claimed, pool-backed category and receive that pool's
     take; 226 `snp` rows receive their unique category but stay vanilla because no matching
     Arivus take exists (four were already vanilla). Reclassified rows receive the destination
     slot's canonical cross-heister `intent` and `slot_event_ids`; their per-ID `event_ids` and
     source notes are retained, with the exact walked bank event recorded in the `bank:` note.
     This synchronizes 346 intent values and 525 slot maps. The 110 `noclaim` and 211 `nobank`
     classifications are left alone.
  2. **Do not erase the source's explicit exceptions.** Eight deliberately blank ambiguous
     categories (`101759875`, `111001935`, `154429687`, `156284016`, `220377451`, `362945805`,
     `368561768`, `97615609`) and six `mark.generic`/g23 bank-mismatch decisions
     (`421242775`, `519575314`, `590360786`, `750784848`, `83109057`, `87838968`) keep their
     original category and vanilla state, despite a reachable alias. Tests pin all 14.
  3. **Resolve shared media IDs to recorded pools, not nonexistent aliases.** The 82
     `cuffed.pick`/`move.follow` name-call IDs use `call_teammate.hey_you` (D71/D142). The 19
     `call_teammate.hoxton`/`call_teammate.rust`/`move.follow` rows split into 13 `hey_you` and
     six `move.this_way` rows. The 14 `call_teammate.hoxton`/`cuffed.pick`/`move.follow` rows
     split into 13 generic `hey_you` calls and the `Fucker` curse (`36972299`) on `curse.shit`.
     The remaining shared groups resolve to `pager.clear` (42), `tech.drill_jam` (10),
     `civ.ties` (4), `ack.copy` (2), and the eight flash/tear reactions split as three
     `nade.flash`, two `nade.tear`, and three `curse.shit`. No live ID is assigned to the
     poolless `move.follow` or `call_teammate.hoxton` targets.
  4. **A deal follows the destination pool.** The ledger stores each ID's exact
     `take_index`, source clip and trim. A minimum-change dynamic program preserves existing
     assignments where possible while restoring the builder's no-adjacent-repeat/all-takes-used
     invariant. It synchronized or re-dealt 598 live IDs; when the narrower solve could not
     satisfy the invariant, 44 same-pool fallback assignments and 130 last-resort full-live
     assignments changed take indices across eight pools. The 130-ID set was captured from the
     actual third solver call and matched the row-level report exactly (130/130), with no
     second-stage rows mixed in. The last resort changes take bindings only, not
     category/event/source classification; every resulting take's source metadata matches its
     destination pool. `noclaim`/`nobank` classifications remain protected.
  5. **The current ledger/build inventory is 1,288 regular `.stream` IDs + 199 mission-bank
     IDs = 1,487 streams; 262 regular IDs and 273 mission IDs stay vanilla.** The 2,208-row
     Hoxton ledger still has 186 Arivus source-pool rows; 149 projected assigned takes cover
     63 live slots, from 79 recorded pools (16 unreferenced). `REFERENCE.md` and the pack
     expectations now report the current counts.
- **Why.** The bank graph supplies the actual reachable event for an ID, while the transcript
  and prior source categories resolve genuinely shared aliases. Where no compatible take exists,
  leaving the vanilla line is preferable to borrowing a different slot's audio (D71). The
  exception set keeps the deliberately ambiguous blanks and known g23 mismatches from being
  silently reclassified.
- **Measured.** Rebuilt with `make -sC tools/pd2-las voices_arivus`:
  `dist/Arivus/Arivus_VO_over_Old_Hoxton.7z`, 4,365,619 B,
  SHA-256 `e26343b0583d9da0fe0a7e5f664c1585d2192cccbbc20c984753aba31006b47c`.
  `tools/vo/ledger.py --check` validates all five ledgers (6,494 rows); the targeted stream,
  take, big-table, schema, decision-index and intent-vocabulary tests pass (133 passed), and
  the full suite passes (1,191 passed, 40 skipped).
- **Held to:** `tests/test_vo_stream_pack.py`, `tests/test_vo_takes.py`,
  `tests/test_big_table.py`, `tests/test_vo_schema.py`, `tests/test_decisions_index.py`,
  `tests/test_intent_vocabulary.py`, `voice_lines_vox/REFERENCE.md`, and
  `tools/vo/ledger.py --check`.
- **Status:** pack rebuilt and checksum verified; still not heard in game (D154's status remains
  true—the `.stream` route is in-game-verified only for Miranda).

### D158 — One readable voice database over the five ledgers

- **Decided:** 2026-12-16, by the user: one consolidated, human-readable voice database over the five
  per-heister ledgers, in one file holding every row, covering all five heisters.
- **Decision.**
  1. **One tracked table, generated and checked.** `voice_lines_vox/voices.csv` holds all 6,494
     ledger rows over 14 columns, written by `tools/build_voices_db.py`; its `--check` mode is part
     of `tools/check_voice_lines.py`, and `tests/test_voices_db.py` compares the tracked file to a
     fresh build cell for cell, so a hand edit fails the gate rather than drifting. The five
     `big_table_<heister>.csv` ledgers stay the **build input** (D151, D152, D157): no builder, tool
     or test reads `voices.csv` to decide what a pack contains.
  2. **The layout.** `key` names the row — the numeric stream id on an `id` row,
     `heister:bank:kind:category:take_index` on a `slot`/`callout` row — then `heister`, `bank`,
     `kind`, `category`, `intent`, the words, the status, the route, the events, the verdict, the
     review and one source. The 49 ledger columns collapse to: `line` (the pack's words — `pack_line`,
     else the take's `clip_text` — when the row ships, the English reading when it does not), `en`
     (the English reading the row answers: `whisper_line`, else `cut_line`), `status`, `route`,
     `events` (`event_ids`, else `slot_event_ids`), `verdict`, `review`, `source`.
  3. **`status` is a closed normalization, not a new vocabulary.** The thirteen ledger `state` values
     become nine: `shipped_stream` (the two `.stream` states; `bank` already separates a mission
     bank), `shipped_beardlib`, `shipped_hybrid`, `reference`, `vanilla`, `mapped_no_take`,
     `recorded` (the two `recorded (…)` states), `event_less`, `recorded_unshipped`. The ledger's own
     `state` strings are unchanged.
  4. **`review` is a terse summary of stated reasons.** 23 space-free tags, sorted and `,`-joined,
     each reading a phrase or a state the ledger states (a declared table in the generator lists the
     phrase behind each tag) — provenance and QA flags, never a judgement the view invents. `source`
     names one file: the take the row deals (`references/voice/<Char>/<name>.mp3`), else the extracted
     archive member (`<archive>.7z:<id>.english.wav`), else nothing.
  5. **All five heisters, one file.** Clover and Sydney are in it as `reference` (no pack) beside the
     three packs' rows, so a line can be looked up whichever heister says it. Rows are ordered
     heister, bank, kind, then numeric id — Hoxton's ledger is not sorted by id, the view is — or slot
     and take index.
- **Why.** The ledgers are correct and complete, and unreadable as a database: fifteen of the 49
  columns are blank on any given row, the same fact appears in `state`, `route` and three note
  columns, and the wording a person wants is deliberately far right. Answering "what does id 712675
  play, does it ship, and what do we know about it" took five files, three joins and a note scan.
  One generated row per ledger row answers it, and because the table is generated from the ledgers it
  cannot become a second, staler copy of them.
- **Measured.** `voices.csv`: 6,494 rows (6,042 `id`, 375 `slot`, 77 `callout`), 14 columns;
  `status` = 2,549 `shipped_stream`, 1,616 `reference`, 1,044 `shipped_beardlib`, 761 `vanilla`, 253
  `recorded`, 229 `mapped_no_take`, 27 `shipped_hybrid`, 12 `event_less`, 3 `recorded_unshipped`;
  `source` = 3,880 take files, 2,352 archive members, 262 blank (Hoxton's untouched vanilla ids);
  3,129 rows carry a review tag (2,664 one, 441 two, 20 three, 4 four) and 3,365 carry none;
  `line`/`en` are never blank. `python3 tools/build_voices_db.py --check` reports the tracked file up
  to date, `python3 tools/check_voice_lines.py` passes, and the five ledgers, the intent audit and the
  three packs' tracked bytes are unchanged — nothing that builds reads the view.
- **Not this.** Not a two-file split (`voices.csv` + `voice_details.csv`): the take rows carry the
  BeardLib and mission takes, so one file holds every row. Not ids-only: the 452 `slot`/`callout`
  rows are the Rust BeardLib takes, Hila's mission takes and Hoxton's retained source-take inventory.
  Not a rename of `state` in the ledgers, and not a new build input.
- **Held to:** `tests/test_voices_db.py` (generated-not-hand-edited, one row per ledger row, the
  status mapping and its counts, the closed tag set, the `source` shapes, per-heister spot checks),
  `tests/test_vo_schema.py` (`EXPECTED_CSVS` and the CSV hygiene tests),
  `tools/check_voice_lines.py`, `tools/build_voices_db.py --check`, and
  `voice_lines_vox/REFERENCE.md` §5.
- **Status:** generated, checked and green; the packs are untouched by it, and no in-game claim is
  made here.

### D159 — The intent audit reads every bank that voices a position

- **Decided:** 2026-12-16, by the user: "Fix intent table. Many positions are missing, like missions
  swat van lines or keycards."
- **The defect.** `voice_lines_vox/intent_audit.csv` (D147) built one line column per voice and read
  each voice from a single place, so a position a second bank reaches came out blank:
  1. **Hila's mission bank was never read.** `hila_takes` filtered to `bank == "regular_vox"`, so all
     49 positions the mission bank voices — `mission.swat_van` («SWAT VAN!»), `mission.keycard_found`,
     `mission.keycard_worked`, `mission.oneoff_get_keycard`, 45 more — had no line at all, while the
     mirror `rust_takes` column was filled. That is exactly the two cases the owner named.
  2. **Arivus had no column.** The third pack (D154, D157) voices 79 slots and appeared in no row.
  3. **Sydney's column was dead on every row.** It read `pack_line`, and a reference bank ships
     nothing, so `sydney_same_intent` was empty in all 152 rows.
  4. **Seven slots looked event-less.** `event_ids` was read but not `slot_event_ids`, so `drop.body`
     (s13), `civ.ties` (s32x_sin), `drop.fak` (s12), `move.coming` (p19), `move.over_there` (g15),
     `move.wrong_way` (g11) and `pager.cover` (dsp_stop_all) showed no event.
- **Decision.**
  1. **One column per bank that voices the position:** `hila_takes` (`regular_vox`),
     `hila_mission_takes` (`robbers_mission_gen`), `hoxton_takes` (Arivus), `rust_takes` (Geralt),
     `sydney_same_intent` (the token she shares, not the slot). The table is 13 columns.
  2. **A bank's takes are its take rows, not its id pools.** Arivus lines come from Hoxton's
     `slot`/`callout` rows — one line per take; reading the id rows' `pack_line` pools would have
     quoted a neighbouring slot's take on `inspire.move`, `inspire.run` and `move.go`.
  3. **A reference bank reads its sheet wording.** Her lines come from `community_line`, falling
     back to the Whisper draft of her own audio, because a bank that ships nothing has no
     `pack_line`. Six lines and a ` … +N` count keep a many-line token (`call_teammate` has 102)
     readable; her full set stays in `big_table_sydney.csv`.
  4. **`event_ids` is the per-id events and the slot's own events** (`event_ids` ∪ `slot_event_ids`),
     which fills the seven slots above and leaves 112 of 152 rows with an event.
  5. **`en_reference` falls back across the packs** (Miranda → Arivus → Geralt → Sydney) and is
     filled on all 152 rows, where 135 were filled before.
- **Measured.** Regenerated: 152 rows, 13 columns; lines filled — `hila_takes` 85,
  `hila_mission_takes` 49, `hoxton_takes` 79, `rust_takes` 98, `sydney_same_intent` 108; **no row is
  line-less** (38 were). `python3 tools/audit_intents.py --check` reports the tracked table up to
  date, and `python3 tools/check_voice_lines.py` passes.
- **Not this.**
  1. **No inferred events.** The 40 event-less positions are Hila's mission bank (38; the bank is
     id-keyed and the reference sheet gives events for the bark banks only) plus the two known
     event-less slots `cop.drop` and `civ.nophone`. Arivus's event-keyed id groups (`v05`, `p42`, …)
     would suggest events per token, but D143 made content-based grouping the owner's call, so
     nothing was invented to fill a cell.
  2. **No rows for the 21 event-keyed Arivus positions** (`p42`, `v05`, `p22|p23`, …). They are all
     `left vanilla (unwritten)` with no line, and the events they name already key the slots they
     belong to; a row of empty cells is not a position.
  3. **No change to `voices.csv`.** Its `intent` column is the ledgers' token, and the 663 rows
     without one have no upstream category — the same rule, not a new one.
- **Held to:** `tests/test_intent_vocabulary.py`
  (`test_the_audit_reads_every_bank_that_voices_a_position`,
  `test_the_audit_table_is_generated_and_current`), `tools/audit_intents.py --check`,
  `voice_lines_vox/intent_audit.{csv,md}`, `tools/check_voice_lines.py`, and the files table in
  `README.md`.
- **Status:** regenerated, gated and green; no pack bytes change (the audit is a reading, not a
  build input).

### D160 — A mission position names the event it stands in for

- **Decided:** 2026-12-16, by the user, the same sentence a third time: "Fix intent table. Many
  positions are missing, like missions swat van lines or keycards." The first two readings (D158's
  database, D159's per-bank columns) filled the *lines*; the owner was still looking at blank cells.
- **Measured first, this time.** No *row* is missing: the audit's 152 positions are the exact union
  of every ledger's slots (Hila 126, Arivus 105, Geralt 106 — nothing in a ledger is absent from the
  table and nothing in the table is absent from the ledgers), and all 152 carry an intent and at
  least one line since D159. What was still blank is the **event** column: 40 of 152 positions named
  no event, and 38 of them were `mission.*` positions — all three keycard positions, the vents, the
  drill, the crowbar, the manager, the mission's own "we're in" — between them the two things the
  owner keeps naming.
- **The defect.** A `mission.*` slot is *named*, not *routed*: Miranda's mission ids are not in the
  reference sheet, so no ledger row for them carries an `event_ids` value, `events_of()` returned
  nothing, and the column read blank — even though the position is the vanilla bark the sheet names
  and the D146/D147 reading had already quoted that event id beside the token in
  `tools/vo/intents.py` (`mission.keycard_found` … `# v10 "Found a Keycard (See)"`). The one fact the
  audit needed was recorded in a comment instead of in the table.
- **Decision.**
  1. **`MISSION_SLOT_EVENTS`** in `tools/audit_intents.py` states the correspondence: 28 mission
     positions, each mapped to the id the vocabulary's own comment names — `v24` comp_done, `v57`
     crowbar, `v07` done, `v23` drill_done, `v04` found_it, `v22` got_all, `v51` grab_loot, `v56`
     greeting, `v01` im_on_it, `v10` keycard_found, `v33` manager, `v50` murkies, `v09` next_one,
     `p27` one_bag, `v35` bain, `v47` enough, `v34` the heat speech, `v15|v16` open_it, `v44`
     search, `v53` smell, `v28` spot_mark, `p31` stealing_loot, `v27` vents, `v14` breach, `v03`
     were_in, `v36` what_now — plus the two the sheet names outright and the vocabulary left
     unquoted: `mission.keycard_worked` (`p30 "Using a keycard!"` / `v12 "…(use Keycard)"`) and
     `mission.bad_feeling` (`v37 "…I got a bad feeling about this"`).
  2. **One meaning for the column.** `event_ids` is "the event this position is reached by": for a
     bark slot a ledger row routes it, for a mission slot the correspondence is stated. The
     `.md` legend says which is which; `verdict` and `note` are untouched.
  3. **Union, never override.** The map only adds to what the ledgers give (`mission.swat_van`
     stays `p42`, routed by Arivus's rows), and a new assertion pins that no mapped id falls outside
     the routed set.
  4. **Nothing invented.** Every id in the map is a *named* sheet id (asserted against the sheet
     itself: the ledgers also carry ids the sheet does not name — `f11aa_sin`, `bri_14` — which is
     why the check is the map's, not the table's), and a position stays blank where the sheet has no
     event that means the same thing.
- **Measured.** `40 → 14` event-less positions; `138 of 152` name an event, rendered by name
  (`v10 Found a Keycard (See)`, `v27 There are cops in the vents`, `v23 The Drill is done`).
  Regenerated with `python3 tools/audit_intents.py`; the 14 that stay blank are `cop.drop`,
  `civ.nophone` (not in the sheet at all) and twelve `mission.*` positions: `arrived`,
  `back_to_work`, `call_if_need`, `chopper`, `engage`, `got_one`, `one_more`, `oneoff_cleared`,
  `oneoff_get_keycard`, `oneoff_why`, `stand_back`, `wait_watch`.
- **Not this.**
  1. **Not a route.** Nothing redirects these slots by event and no BeardLib `<Sounds>` entry is
     written: the packs' mission ids are not in the sheet and stay `left vanilla`. The audit is a
     reading; no pack bytes change.
  2. **No token was bent to make an event fit** — the clause D159 stated as "no inferred events"
     is superseded only where the vocabulary had *already* named the id. `mission.arrived` was left
     blank rather than share `v26` with `callout.escape` (one event, two tokens is the defect D147
     removed); `mission.back_to_work` because `p24` is `assault.retreat`'s event; `mission.chopper`
     because `p41` is `mission_hero_chopper`; `mission.oneoff_get_keycard` because `v11` is the
     pickup and this position is the need.
  3. **Not `voices.csv`.** Its `intent` column is the ledgers' token (D159 point 3): the 663 rows
     without one have no upstream category, and filling them would mean deciding a slot from the
     line text for Clover's, Hoxton's and Geralt's mission-bank ids — the owner's call that D143
     reserved, and not something this pass can settle from the data.
- **Held to:** `tests/test_intent_vocabulary.py`
  (`test_a_mission_position_names_the_event_it_stands_in_for`, and D159's counts moved from 112 to
  138), `tools/audit_intents.py --check`, `voice_lines_vox/intent_audit.{csv,md}`,
  `tools/check_voice_lines.py`, and the files table in `README.md`.
- **Status:** regenerated, gated and green; no pack bytes change.

### D161 — A row with no upstream category says `unclassified`

- **Decided:** 2026-12-16, by the user: "Fix intent table. Many positions are missing, like missions
  swat van lines or keycards." Measured against the database and the audit, the one thing the two
  tables still showed as a hole was the `intent` column itself: `voice_lines_vox/voices.csv` had
  **663 empty `intent` cells**, and 44 of them were mission-bank lines naming the very things the
  owner kept pointing at (`I found the keycard.`, `SWAT van coming in.`, `The drill's done.`).
- **The defect.** `intent` was treated as a *slot's* token, so a row with no upstream category was
  left empty — but the vocabulary has always had a token for exactly that case:
  `"unclassified": "Upstream gives no category at all (not \"we have not decided\")"`
  (`tools/vo/intents.py`), and Sydney's ledger has always used it (100 rows: the `.docx` labels with
  no slot, and her mission-bank ids). The same situation was a token in one ledger and a blank cell
  in four, so the readable view had two different ways to say "no category exists upstream" and the
  blank one read as "nobody has looked yet". Clover's 306 mission-bank ids, Arivus's 123 mission-bank
  and 8 ambiguous `regular_vox` ids and Geralt's 226 mission-bank ids were all affected.
- **Decision.**
  1. **`intent` is a total column.** Every ledger row carries a token; none is blank.
  2. **No category upstream is `unclassified`, not empty** — the vocabulary's own wording, and the
     token never pretends to be a slot: a row with a category may not carry it.
  3. **One writer for the migration, one gate for the rule.** `tools/fill_unclassified.py` writes
     the token where it belongs (idempotent, `--check` reports the rows that still need it, wired
     into `tools/check_voice_lines.py` as the `intent tokens` stage), and
     `tools/vo/ledger.py`'s row validator refuses either mistake, so a future ledger rebuild cannot
     quietly bring the empty cells back.
  4. **No slot is guessed.** This is the token for "upstream gives no category at all", not a
     content classification: which mission slot Clover's `Computer done, thank fuck.` answers is the
     owner's call that D143 reserved, and a token that claims a slot would be the D148/D149 defect
     again.
- **Measured.** `663 → 0` blank `intent` cells. `763` rows now carry `unclassified`: Clover 306,
  Arivus 131, Geralt 226, Sydney 100 (hers already did). The 47 mission-bank lines that name a
  keycard, the SWAT van, a crowbar, a drill or the vents now read `unclassified` instead of nothing,
  and `voice_lines_vox/voices.csv` is regenerated (6,494 rows, no blank `intent`).
  `python3 tools/check_voice_lines.py --no-pytest` passes all three stages plus the new one.
- **Not this.**
  1. **Not a re-classification.** No `category`, no take, no `pack_line` changed; the 663 rows still
     say nothing about which slot they belong to, because nothing upstream does.
  2. **Not the audit.** `intent_audit.csv` is keyed by slot and only reads rows that have one, so
     its 152 positions and 138 events (D160) are unchanged.
  3. **Not `status` or `route`.** Those columns say how a row ships; `unclassified` says what a line
     is for, and the two are independent (a `left vanilla (unwritten)` row can carry either).
- **Held to:** `tests/test_intent_vocabulary.py`
  (`test_every_row_carries_a_token_and_no_category_means_unclassified`),
  `tests/test_big_table.py` (Arivus's eight ambiguous rows), `tools/fill_unclassified.py --check`,
  the ledger validator in `tools/vo/ledger.py`, `tools/check_voice_lines.py`, and §4 of
  `voice_lines_vox/REFERENCE.md`.
- **Status:** ledgers and the readable view regenerated, gated and green; no pack bytes change.

### D162 — The mission bank's lines name the position they answer

- **Decided:** 2026-12-16, by the user: asked whether `unclassified` was enough for the mission bank
  and answered **"No — give those mission lines a real intent"**. D160 named the events a *slot*
  stands in for and D161 made the column total; this is the content pass over the lines themselves.
- **The gap.** Clover's 306 `robbers_mission_gen` ids, Arivus's 123 and Geralt's 226 carry an English
  line and no category: the bank is dealt by numeric id, so no sheet event and no pack slot says
  which position a line answers. D161 could only report `unclassified` for all 655, and the owner
  read that, rightly, as "many positions are missing" — the SWAT-van, keycard, drill and crowbar
  lines among them.
- **Decision.**
  1. **Read every line against the existing positions.** `tools/classify_mission_lines.py` holds the
     reading as a table: ordered `RULES` (one per family — keycard, vents, drill done, computer,
     crowbar, murkies, manager, smell, doors, breach, the cop incursions, the objective finished,
     found it, got one, all of it, loot moving, loot stolen, back to work, next objective,
     acknowledgements, searching, spotting, stand back, the one-offs) and `EXCEPTIONS` for the exact
     lines whose wording would fall into the wrong family. First match wins; an unmatched line keeps
     `unclassified`.
  2. **Only uncategorised rows, only their slot's own token.** Nothing is overwritten: Arivus's 51
     event-keyed rows keep `p42`/`v05`, and no take, `stream_id` or `pack_line` moves. The token
     always comes from the ledger/`MISSION_INTENTS`, so there is no second spelling of a token.
  3. **A mission-bank line may answer a shared slot.** The bank already reuses eight regular slots,
     so a turret shout is `mark.turret`, a cop incursion is `assault.incoming`, "find him" is
     `callout.find_him` and "sit down" is `civ.down` — the position is the bark, not the bank.
  4. **Ambiguity is stated, not smoothed.** 99 rows (80 distinct lines) stay `unclassified` because
     they name nothing: `Yeah, yeah.`, `For Ireland!`, `Let's have a hooly!`, `Fuck me!`,
     `Ah, we're not, come on now!`, the two `Booyah, motherfuckers!` taunts, the `Jump` trio.
  5. **`--check` re-derives the whole reading** and is the `mission lines` stage of
     `tools/check_voice_lines.py`, so a ledger edit that disagrees with the table fails the gate.
  6. **The mission bank routes nothing, so `load_slot_events` skips its rows.** That reader takes the
     first row it meets for a shared slot and turns its `slot_event_ids` into the Rust pack's
     redirect list; a mission-bank line now naming a shared slot (a turret shout is `mark.turret`)
     would have won that first row with no events and emptied the slot's redirects. The suite caught
     it (`test_geralt_takes_cover_the_source_folder_and_join_slot_events`), the reader skips
     `robbers_mission_gen`, and every tracked archive still builds to its tracked bytes.
- **Measured.** `555 of 655` rows classified: Clover 250/306, Arivus 460/472 (its 349 already
  event-classified ids included), Geralt 200/231; 44 slots touched. `unclassified` in
  `voices.csv` falls `763 → 207` (Clover 56, Arivus 20, Geralt 31, Sydney 100). The audit is still
  152 positions and 138 named events, and it gained the three real events Arivus's ids carry for the
  incursion family (`p34 They're on the roof`, `p39`, `p40`).
  The Arivus pack's `hoxton_mission_stream_map.csv` lists every mission-bank id with the slot it
  maps to, so the ids it leaves vanilla now show the position their line names instead of an empty
  cell: `Arivus_VO_over_Old_Hoxton.7z` and `InGameFolder.7z` are rebuilt (+657 bytes in the pack) and
  `fresh.py check` still reports 8 of 8 tracked archives.
- **Corroboration, not just self-consistency.** Arivus's mission ids are event-keyed, so where a row
  carries an event id the position can be checked against the data: 567 (row, event) pairs, and not
  one disagrees with the slot the reading gave its line. `SWAT van coming in.` is `p42 Swat
  insertion`, `Mind that turret gang!` is `f44x_any There's a Swat Turret!`, and the eight
  "they're coming through the floor panels" ids are `p34`/`p39`/`p40` — which is why they now
  answer `assault.incoming`.
- **Not this.**
  1. **Nothing is routed.** These ids stay vanilla and no BeardLib redirect is written; the label
     reaches the shipped manifest's `slot` column and nothing else — no sound, take, trim window or
     redirect moves, and no id starts or stops shipping.
  2. **No new slot or token.** The 44 slots and their tokens all pre-date this pass.
  3. **No guessing to reach 100%.** A line that names nothing is left saying so; there is no
     "closest match" fallback and no `--force`.
  4. **Not a re-deal.** The mission bank's *takes* (Hila's 67 slot rows) and every pack byte are
     untouched.
- **Held to:** `tests/test_intent_vocabulary.py`
  (`test_the_mission_bank_lines_answer_the_position_they_name`,
  `test_every_row_carries_a_token_and_no_category_means_unclassified`,
  `test_intent_coverage_is_complete_where_a_pack_ships`), `tools/classify_mission_lines.py --check`,
  `tools/check_voice_lines.py`, `voices.csv`, §4 of `voice_lines_vox/REFERENCE.md`.
- **Status:** ledgers, the readable view, the audit and the two Arivus archives regenerated, gated
  and green (`make green` 10 of 11 — the pre-existing `types` stage).

### D163 — Every declared intent has a position

- **Decided:** 2026-12-16, by the user: "Cherry pick good ideas from
  `arena/30ace280-universal-modder`." That branch is one commit on the same base (`1396e1b`, its own
  D158) that replaces the five ledgers with `voices.csv` + `voice_details.csv` — the two-file split
  this branch rejected on the user's own instruction ("one file") — but its intent audit has ideas
  that fit here unchanged.
- **Decision.** Three ideas are ported, one at a time; the rest of that branch stays there.
  1. **A token with no row is a hole** (their word). Measured here: nine declared tokens were in no
     audit row — `assault_advice`, `assault_start`, `mission_civ_sit`, `mission_comp_jam`,
     `mission_drill_jam`, `mission_explosion`, `mission_hero_chopper`, `mission_question` and
     `unclassified`. They are not unused: Sydney's free-text labels carry the first eight
     (`Assault Advice`, `Hack Stopped`, `Objective Explosion?`, `Sitting Taxman In Chair…`,
     `Wick Hostages on Bank Job`, `Helicopter Inbound`) and Arivus's event-keyed ids carry three of
     them too (`v58`, `p10`, `p41`), while `unclassified` is 207 rows. Each now has a position named
     after the token, with her takes attached by intent, the other packs' lines where they exist
     (six and a count), and a note that says why it has no slot. The table is `152 → 161` rows, and
     the set of intents it carries is now exactly `all_tokens()`.
  2. **A dead note is worse than no note.** `SLOT_NOTES` keyed the "Get the keycard! is a need, not a
     find" note on `mission.keycard_needed`, a slot name no row carries, so the note never landed on
     `mission.oneoff_get_keycard` — the D147 split's own finding was invisible in the table it
     explains. Re-keyed.
  3. **A finding is a note, not only a bad verdict.** The markdown summary filtered on
     `verdict != "match"`, so every note attached to a passing slot (the SWAT van's own, the
     keycard split, the token rows) was hidden from the readable table. The summary now lists a row
     if it carries a note, and says so in its own words.
- **Measured.** `161` positions, `139` naming a sheet event, `83` with Arivus lines, `117` with
  Sydney's, `69` voiced by both packs, `31` carrying a finding, none line-less; `--check` reports the
  tracked table up to date and `tools/check_voice_lines.py` passes its five stages.
- **Not ported, and why.**
  1. **The two-file split and the deleted ledgers.** The user's standing instruction is one file and
     the ledgers stay the build input (D157/D158); their `read_ledger` join is a different design
     for a different decision.
  2. **Raw-event positions for Arivus's 21 event-keyed ids.** Their audit makes `p42`, `v05` rows;
     here the event already rides on the slot it belongs to (`mission.swat_van` carries `p42`), and a
     row with no take and no line is not a position (D159).
  3. **Hoxton's id pools as take lines** (`pool_takes`). D159 reads Arivus's take rows on purpose:
     on `inspire.move`, `inspire.run` and `move.go` the id pool quotes a neighbouring slot's take.
  4. **A rewritten `voices.csv` contract** (their 21/36-column pair, `redirect_to`, an eight-value
     status). The readable view here is 14 columns and its status vocabulary is nine values that
     each already say how a row ships; adopting theirs would be a redesign, not a good idea to pick
     up in passing.
- **Held to:** `tests/test_intent_vocabulary.py` (`test_every_declared_intent_has_a_position`, and
  D159/D160's counts moved to 161 / 83 / 117 / 139), `tools/audit_intents.py --check`,
  `voice_lines_vox/intent_audit.{csv,md}`, `tools/check_voice_lines.py`, §4 of
  `voice_lines_vox/REFERENCE.md`, the files table in `README.md`.
- **Status:** regenerated, gated and green; no ledger or pack bytes change.

### D164 — One voice table: the five ledgers are deleted

- **Decided:** 2026-12-16, by the user: "I want you to delete big tables and only use
  `intent_audit.csv` and `voices.csv`", and "make REFERENCE.md / intent_audit.md shorter, drop old
  info." D158 had already put every ledger row in `voices.csv` as a readable *view*; the user's
  instruction removes the second copy, not the data.
- **Decision.** `voice_lines_vox/voices.csv` is the one voice table and the only build input; the
  five `big_table_<heister>.csv` files are deleted with their bytes merged into it.
  1. **The columns are the ledger's, in the ledger's order, plus the readable ones the view
     derived.** 55 columns: the 49 `FIELDS`/`route_of` columns the builders read (identity, the
     words, shipping, decisions, provenance, files/numbers), the six derived cells (`key`, `line`,
     `en`, `status`, `source`, `review`) and nothing dropped — verified column by column against
     `HEAD:voice_lines_vox/big_table_hila.csv`, 49 of 49 present.
  2. **The derived cells stay derived.** `tools/build_voices_db.py` is no longer a generator but the
     column-order owner and the recomputer: it rewrites `key`/`line`/`en`/`status`/`source`/`review`
     from each row and `--check` fails on a stale one. No cell is typed twice.
  3. **One schema, one reader.** `tools/vo/ledger.py` owns `FIELDS`, `read_ledger` (whole table),
     `read_heister` (one heister's rows), `rows_of(cfg)` (the rows a mod builds from),
     `write_ledger`/`write_heister`, and `as_takes_table(rows, bank)` — which now also scopes to the
     bank's owner (`HEISTER_OF_BANK`), because two heisters' rows would otherwise dedup the same
     take into one. Every tool that named a `big_table_*.csv` reads the table instead; the stream
     and BeardLib configs gained a `heister` field so a build says whose rows it means.
  4. **The two docs drop the five-file model.** `REFERENCE.md` §4 is now one section: the table, its
     groups of columns, `state`/`route`/`status`, `intent`, `verdict`, the take windows and the 23
     review tags — the per-ledger file table, the duplicate column contract and the "view, not a
     source" framing are gone (§5 with them). `intent_audit.md` keeps its findings and its table but
     says each thing once: the five durable findings compressed from nine bullets, the numbers in
     three bullets instead of four.
- **Measured.** 6,494 rows, 6,494 unique keys, **55 columns, 5,420,208 bytes** (was 5,100,078 with
  54: `source` is back as a derived cell). Every row's `key`/`line`/`en`/`status`/`review`/`source`
  equals what `tools/build_voices_db.py` computes, and all six equal the pre-merge `voices.csv` cell
  for cell on all 6,494 rows. `as_takes_table` reproduces the per-ledger projections exactly for
  `regular_vox` (184 Hila takes), `robbers_mission_gen` (67), `char_rust` (198), `char_rust_ids`
  (1,085) and `mission_cuts` (202); the one difference is which of two Hoxton ids answers for a take
  they share (24 ids deal `call_teammate.hey_you` take 2 with different `event_ids`; the table's
  lowest numeric id answers, the old string-sorted file's lowest id did before), and Arivus ships by
  id, so no take or Ogg changes.
  Two text-only pack changes follow and the three affected archives are rebuilt with the commit:
  Geralt's `geralt_rust_vo_map.csv` and `main.xml` now list their slots in the table's order (slot,
  then take index — the old order was the authored order of the deleted file), and the Miranda
  `README.txt` names `voice_lines_vox/voices.csv` where it used to name the ledger. All eight
  tracked archives rebuild to the tracked bytes; `InGameFolder` carries the other two.
- **The intent audit re-reads the same takes in a fixed order.** `tools/audit_intents.py` reads
  one heister's rows in slot/take order now, so "the first six lines" of a bank and the slot's
  reference line (take 1's `cut_line`) no longer depend on how a file happened to be ordered: 104 of
  161 rows of `intent_audit.csv` list their takes in that order, 5 `en_reference` cells show take 1's
  line, and no `verdict`, `note` or `event_ids` cell moves.
- **Not this.** A two-file split (`voices.csv` + `voice_details.csv`, the `30ace280` design) stays
  rejected: the user's instruction is one file, and 5.4 MB in one tracked CSV is inside the 25 MB
  blob cap. Nor is `intent` moved out of the table: the closed vocabulary is a per-row fact and the
  audit is its reading, not its home.
- **Held to:** `tools/vo/ledger.py --check` (one file, one header),
  `tools/build_voices_db.py --check` (the derived cells), `tools/check_voice_lines.py` (schema and
  hygiene over the one table + the intent audit + the derived cells), `tests/test_vo_table.py`
  (renamed from `test_big_table.py`; it pins the totals, the banks, the kinds and the edge cases, and
  asserts `voices.csv` + `intent_audit.csv` are the only CSVs here), `tests/test_voices_db.py`,
  `tests/test_vo_schema.py`, `tests/test_vo_takes.py`, `tests/test_stream_tables.py`,
  `tests/test_voice_files.py`, `tests/test_doc_paths_resolve.py` (the quoted counts read back from
  the table).
- **Status:** merged, gated and green; the five files are gone from the tree and no tool names them.

### D165 — The lines with no category are read, and a reading is not a slot

- **Decided:** 2026-12-16, by the user · *(this commit)*
- **Decision:** the 207 rows whose `intent` said `unclassified` are read from their **own English
  line** into the vocabulary (`tools/vo/readings.py`); the 13 that cannot be read say **why** in
  their `notes`. The vocabulary grows by the three purposes those lines needed and it lacked —
  `taunt` (the reference sheet's `g90 Taunt`), `celebrate`, `found_item` — 86 → **89 tokens**. A
  reading writes `intent` only: `category` stays blank, because a line says what a take *does*,
  never which slot it sits in.
- **Why:** the owner asked, in the same words for the fourth time, whether every intent is
  accounted for. The honest answer was no: 6,494 rows carried a token, but 207 of them said only
  "upstream is silent" while their text plainly said what they were — `Here's one!`, `Shit's
  stuck.`, `Get stuffed, you arseholes!`, `We're through!`, `Fuckin' cops are takin' our bags.`
  Reading them off the line is repeatable evidence; leaving them blank because the *slot* is
  unknown confuses "which position" with "what for".
- **1. The reading is a table, not a guess.** `tools/vo/readings.py` holds 23 rules covering **159
  distinct lines**: each rule names the token, the lines, and the evidence (the line's own text
  plus, where one exists, the sheet's event wording — `p31 Cops are stealing our loot`, `g20 Jump
  Down`, `v44 Keep looking`, `g23 Shoot em!`, `v36 Fuck! Now what?`, `g09 Hurry`). Matching is a
  whole normalized line: case, quotes, punctuation and spacing fold and nothing else. `Hurry up.`
  is read; `Hurry` alone is not; `Ah, come on.` is `curse` and `Come on!` is `inspire`.
- **2. A leftover carries its reason.** The 13 remaining rows (Clover 6, Sydney 6, Geralt 1) are
  garbled (`Fecating's here!`, `The bastard lot fucking grand.`, `Don't buddy, slow down, next!`),
  objectless (`Who's got some?`), a `use this` that never names the item, or an order whose read
  would claim something the row does not have (`Get ready!` would make it a wave start). Each
  reason is in the row's `notes` and in `intent_audit.md`.
- **3. The table keeps its shape.** `tools/fill_unclassified.py` is still the only writer: it now
  writes the reading (or `unclassified`) and rewrites only the "why" fragment of `notes`, keeping
  every bank check, ear verification and route note. `--check` re-derives all of it.
  `tools/vo/ledger.py` accepts three things on a category-less row — a reading token,
  `unclassified`, nothing else — and still refuses `unclassified` on a row that has a category.
  Two review tags were added (`read_from_line`, `not_read`; 25 now), so the read rows are
  filterable in the one table.
- **4. The audit shows the reading.** `tools/audit_intents.py` gains a section per rule — token,
  row count, the evidence — and a table of the leftovers with their reasons; the three new tokens
  become token-only positions (161 → **164**), so the vocabulary stays covered both ways. It also
  found one thing to fix in passing: `en_reference` now falls back to the Whisper draft and the
  derived `line`, because a token whose takes are id rows (`found_item`) was the only position
  with no English at all.
- **Measured.** 6,494 rows, **0 blank**, **89** distinct intents. Read from the line: **194** rows
  (Clover 50, Sydney 94, Geralt 30, Arivus 20) in 23 tokens — `taunt` 62, `curse` 31,
  `celebrate` 23, `squad_move` 11, `inspire` 10, `found_item` 9, `objective_tech` 9, `acknowledge`
  7, `caution` 7, the rest 1–4. Leftovers: **13**, each with a reason. Every event the table
  mentions now has a token: `p46` (`Jump.`, two Arivus ids) was the last one that did not, and it
  reads `squad_move`. `REFERENCE.md` §4 states the reading rule and the new counts; its stale
  "555 of the 655 mission lines" claim is replaced by the measured **910 of 1,009 rows**.
- **Two archives follow the note, not the audio.** A vanilla row's `notes` are quoted in the
  stream manifests (`skipped` = `left vanilla: <notes>`), so rewriting 8 Arivus notes changes
  `hoxton_stream_map.csv` (and `hoxton_mission_stream_map.csv` through `InGameFolder`): no
  `.stream`, no take and no id set changes, but the bytes do. `voices_arivus` and `ingame_folder`
  are rebuilt with this commit, their `.sha256` files updated, and `fresh` then reports **8 of 8
  tracked archives are the tracked bytes**.
- **Not this.** No re-reading of the 6,287 rows that already carried a slot token — the audit's own
  verdicts are where a take is questioned, and this pass adds nothing to them. No new token per
  leftover (an invented token for `Hiding.` would be a guess with a name). No `category` invented
  for a read row. No id, take or audio changes: the two rebuilt archives differ only in the
  manifests' reason column.
- **Held to:** `tools/fill_unclassified.py --check` (the reading is reproducible),
  `tools/build_voices_db.py --check` (derived cells), `tools/audit_intents.py --check`,
  `tools/check_voice_lines.py`, `tests/test_intent_readings.py` (new: whole-line matching, every
  reading line exists in the table, every leftover has a reason, the 194/13 split),
  `tests/test_intent_vocabulary.py`, `tests/test_vo_table.py`, `tests/test_voices_db.py`.
- **Status:** committed and pushed on `arena/850c0de3-universal-modder`; gates green except the
  pre-existing `types` stage.

### D166 — Retire found_item, tighten three line readings, and add four event stand-ins

- **Decided:** 2026-12-17, by the user · `arena/384da2e5-universal-modder`
- **Decision:** retire `found_item` from `tools/vo/intents.py` (`INTENTS` 34 → 33, `all_tokens()`
  89 → 88), move three line readings in `tools/vo/readings.py`, and add four sheet-event stand-ins
  in `tools/audit_intents.py` (correspondence only, never a route):
  - `found_item` (9 rows) splits by exact wording into `mission_got_one` (6 rows of `"Here's one!"`
    / `"Here's one."`: Clover `50153542`, Hoxton `509167931`, `655143073`, `709584407`, Rust
    `503656077`, `925839292`) and `mission_found_another` (3 rows of `"Here's another."`: Clover
    `169353615`, Rust `98463732`, `205412648`).
  - Line readings: `"Here it comes!"` (Sydney `207026515`) moves `caution` → `mission_arrived`;
    `"This is gonna blow!"` (Clover `107436378`) moves `caution` → `mission_explosion`
    (`"Shit's about to blow."`, Rust `157952122`, stays in `caution`); `"Who's watching the flanks?"`
    (Sydney `105361514`) leaves `LEFTOVER` for `squad_move` citing `p26 - Cover their flanks`.
    Reads move `194 → 195`, leftovers `13 → 12` (Sydney `6 → 5`).
  - Stand-ins: `MISSION_SLOT_EVENTS` gains `mission.got_one → v05` and `mission.arrived → v20`
    (28 → 30); sibling `TOKEN_EVENTS` adds the two token-only correspondences
    `mission_drill_jam → d01x_sin|d02x_sin|d03_sin|d04_sin` and
    `mission_comp_jam → d03_plu|d04_plu` (kept separate because those rows are not `mission.*`
    pack slots and share sheet events with the coarser `tech.*` `objective_tech` slots).
- **Why:** queued from PR #189. Hoxton's `robbers_mission_gen` already carries `category='v05'` as
  `mission_got_one`, Hila's `mission.got_one` already speaks `"Here's one."`, Hila's
  `mission.arrived` already speaks `"Here it comes."`, and Sydney's `mission_explosion` already
  speaks `"This is gonna blow!"`.
- **Rebuilt packs:** updating Hoxton's 3 `found_item` `notes` rewrites the manifest reason column
  in `Arivus_VO_over_Old_Hoxton.7z` (no `.stream` audio or ID change), rebuilt alongside
  `Miranda_Lawson_VO_over_Hila_Stream.7z` and `InGameFolder.7z`.
- **Held to:** `tools/check_voice_lines.py`, `tests/test_intent_readings.py`,
  `tests/test_intent_vocabulary.py`, `tests/test_voices_db.py`, `tools/pd2-las/fresh.py`.
- **Status:** applied on `arena/384da2e5-universal-modder` alongside the remaining three
  `Lawson_voice_bit_of_extra.zip` takes (archive extracted and deleted; 12 Miranda takes verified
  against decoded ADPCM `.stream` audio with Whisper small).

### D167 — Full-VO audit cleanup across Arivus, Geralt, Miranda, and Sydney

- **Decided:** 2026-12-17, by the user · `arena/384da2e5-universal-modder`
- **Decision:** apply the full 12-pass VO audit across `references/voice/`, `voice_lines_vox/voices.csv`
  (6,494 → 6,493 rows: Hoxton 2,208 → 2,207), `tools/vo/`, and `tools/audit_intents.py`, and rebuild
  all three VO packs plus `InGameFolder.7z`:
  - **Arivus (Hoxton):** deleted the two non-whispered `drop.body.{1,2}.мешки-здесь*.mp3` files
    (loud voiced `-14.7`/`-16.3 dB`, voiced fraction `0.68`/`0.75` vs whispers `-26.3..-29.5 dB`),
    their two `slot` rows, and `EXCLUSIONS["arivus_hoxton"]` in `tools/vo/pack_slots.py` (`Arivus`
    folder 294 → 292). Renamed `caution.watch.1.Копы-в-вентиляции.mp3` → `callout.vents.1...`;
    promoted the two whispered `unmapped.*Осторожно{,(1)}.mp3` takes → `caution.watch.{1,2}.Осторожно!*.mp3`.
    Moved `assault.incoming.{1,2}` (`SWAT приехал!`) → `mission.swat_van.{1,2}` (`p42`, wiring the
    two vanilla `p42` IDs) and renumbered `“Пошла-жара!”` to `.1.`/`.2.`; moved `tech.drilling.{1,2}`
    (`Дрель готова!`) → `mission.drill_done.{1,2}` (`v23`, leaving `tech.drilling` `g21`/`g61–g66`
    vanilla); moved `loot.secured.2` (`Это всё!`) → `mission.got_all.1` (`v22`). Fixed Latin `C` →
    Cyrillic `С` in `unmapped....Снайпер-мертв.mp3`. Kept `move.go`'s three takes pending user
    review (refreshed stale `pack_line` and refiled the three misrouted `p22|p23`/`p24` mission IDs).
    Fixed `clip_text`/verdicts on `mask.go#1` (`Я готов!`), `kill.shield#1` (`Щитовик в прошлом!`),
    `kill.sniper#1` (`Снайпера больше нет!`), `cop.kneel#3` (`На колени, живо!`), and stale
    `PARTIAL`s (`hurt.hit#2`, `move.in#2`, `callout.loot_stolen#2`). Audited `regular_vox`
    (1,288 → 1,186 shipped, 262 → 364 vanilla) and `robbers_mission_gen` (199 → 149 shipped,
    273 → 323 vanilla; 0 shipped `curse.shit` remaining): restricted `inspire.get_up` to `s09c`
    last-down IDs (leaving `f36x_any`/`s09a`/`s09b`/`f43_any` vanilla), dropped `g68`/`g69`/`g90`/
    `g23`/`g28`/`s14` off-event rows, moved `998945506` → `kill.medic`, `129952775` → `civ.dontmove`,
    3× flashbang → `nade.flash`, fixed `pager.clear` `156782319`/`214494053` `event_ids`, unshipped
    3× `v34` FWB heat speech and unvoiced mission banter, and refiled exact mission matches (`p31`,
    `p43`, `v23`, `v24`, `v27`, `v53`, `v51`, `v25`, `v45`, `p32`, `v22`, `p21`/`p22|p23`, `p10`,
    `v01`, `p24`). Re-dealt round-robin `take_index` and refreshed `pack_line` across all shipped IDs.
    Updated `tools/vo/arivus.py` `mission_written = 149`.
  - **Geralt (Rust):** renamed `assault.incoming.1.assault.incoming (2).mp3` → `.2.` and synced
    the 7 `assault.incoming` ID rows to `#1` (`SWAT подкатил!` removed from `pack_line`); renamed
    `callout.found_another.1.И-ещё!.mp3` → `Ещё!.mp3`. Kept `drop.body.1.Мешки-тут!.mp3` in
    `EXCLUSIONS`. Renamed legacy `civ_killthreat_{1..3}` → `civ_watch_{1..3}` (`group_id`
    `geralt_civ_watch`) and renumbered `loot_secured_{1,4,6,7}` → `_{1,2,3,4}` across both clip and
    ID rows; synced `cop.kneel` `n_ids` (`8 → 1`) and `example_id = sound_id` across all clip rows
    (including stale `callout.loot_move` `example_id`s). Fixed 19 Russian `clip_text` typos/casing
    (keeping `Считу, пизда!` and `Изда жирному!` per D148) and added matching ASR respellings in
    `tools/vo/homophones.py`.
  - **Miranda (Hila):** deleted byte-identical duplicate
    `unmapped.Mira-...Nothing-to-report.-All-clear(1).mp3` (`da437cdd7181`, matching
    `pager.clear.1`; `Miranda` folder 264 → 263). Renamed the four truncated `[call......` MP3s
    (`cop.cuffs.1`, `cop.kneel.1`, `cuffed.pick.1`, `mark.taser.1`) to their full spoken wording.
    Recomputed stale `n_ids`/`example_id` on `regular_vox` (`inspire.get_up`, `revive.hold`,
    `mark.sniper#2`).
  - **Sydney & audit:** moved `Wick Hostages on Bank Job` (`267725146`, `300842634`) from
    `mission_question` to `mission_smell` and retired `mission_question` (`all_tokens()` 88 → 87,
    `intent_audit.csv` 163 → 162). Refreshed stale `SLOT_NOTES`/`TAKES` prose and replaced the
    hardcoded `207`/`6,494` literals in `tools/audit_intents.py` with live table counts.
- **Held to:** `tools/check_voice_lines.py`, `tools/pd2-las/fresh.py check --builders voices_stream,voices_arivus,voices_geralt,ingame_folder`,
  `tests/test_vo_*.py`, `tests/test_intent_*.py`, `tests/test_voices_db.py`, `tests/test_doc_paths_resolve.py`,
  and `make -sC tools/pd2-las green`.
- **Status:** applied on `arena/384da2e5-universal-modder`.

### D168 — Round-2 VO fixes, Arivus unmapped wiring, and silent stubs for unvoiced lines

- **Decided:** 2026-12-17, by the user · `arena/384da2e5-universal-modder`
- **Decision:** silence unvoiced lines for Arivus and Geralt so vanilla English audio stops leaking
  through, fix confirmed Round-2 mapping mistakes across all three packs, and wire recorded Arivus
  takes before silencing (`voice_lines_vox/voices.csv` 6,493 → 6,518 rows; Hoxton 2,207 → 2,233,
  Rust 1,514 → 1,513; `Arivus` folder stays at 292 files):
  - **Arivus (Hoxton) `move.go` & Round-2 fixes:** confirmed no `«Пошли»` take exists in
    `references/voice/Arivus/`; archived the three `move.go` MP3s (`Поехали!`, 2× `Продолжаем!`) as
    `unmapped.Arivus-move.go.*.mp3`, dropped their three `slot` rows, and marked all 17 `move.go`
    IDs (13 regular + 4 mission) unvoiced/silenced pending a dedicated recording. Also silenced
    `854875708` (`call_teammate.hey_you`, `f43_any` `'Up'`), `876239921` (`civ.down`, `'<laughs>'`),
    and the four `'No civilians'` `civ.ties` IDs (`85431615`, `144028825`, `476658632`, `931332969`).
    Moved the 8 `curse.slow` `g67` (`'Wait for it'` / `'Hold it, steady now'`) IDs to
    `caution.wait` (`'Подождите.'`), and `321954422` (`'Better keep an eye on this one'`) from
    `civ.down` to `civ.watch` (`'Следите за ними!'`).
  - **Arivus (Hoxton) promoted unmapped takes & wiring:** SHA-256-checked all 94 `unmapped.*.mp3`
    files (0 byte duplicates of cited takes) and Whisper-small (`ru`) verified 33 candidates;
    rejected three garbled reads (`Мюрки-здесь!(1)`, `Ищите.mp3`, `Вот-он!(1)`) and promoted 29
    clean MP3s (`downed.need_help` ×2, `tech.generic` ×3, `mission.got_all` +2, `callout.done` +1,
    `callout.computer_done` +2, `mission.murkies` ×1, `callout.escape` ×2, `callout.open_door` ×1,
    `callout.found_another` ×2, `callout.manager` ×1, `callout.on_it` ×2, `callout.find_him` ×2,
    `callout.search_place` ×2, `callout.keep_looking` ×1, `callout.bain` ×1, `callout.enough` ×1,
    `mission.chopper` ×2, `mission.engage` ×1). Wired 40 `f11*` slot-1 bleedout help IDs to
    `downed.need_help` (keeping the 69 remaining `f11*` IDs — 64 slot-0 teammate-name calls + 5
    slot-1 help lines — silenced in D168 so teammate-name halves would not repeat
    `«Мне нужна помощь!»`; the 5 slot-1 help lines and 3 Rust `f11v_sin` slot-0 calls were then
    wired in D169), 8 `regular_vox` (`d05`)
    `tech.generic` IDs, and 161 `robbers_mission_gen` IDs (across newly promoted and existing
    matching pools; re-dealt all touched pools lexicographically by `stream_id`). Totals:
    `regular_vox` 1,215 voiced + 335 silent = 1,550; `robbers_mission_gen` 306 voiced + 166 silent
    = 472 (2,022/2,022 `.stream`s, 0 vanilla leaks).
  - **Arivus silent `.stream` stubs:** added `silence_unvoiced: bool = False` and
    `silence_frames: int = 2048` to `StreamMod` (`tools/vo/config.py`, `tools/vo/stream.py`),
    enabled on `arivus.CONFIG` (`tools/vo/arivus.py`). Encodes one deterministic zero-PCM mono
    44.1 kHz Wwise IMA ADPCM stub (2,048 frames = 32 sub-blocks ≈ 46.4 ms, 1,216 B, decodes to
    exact zero) and writes it for every unvoiced regular and mission ID (`skipped` records
    `silenced: left vanilla: <reason>`). Updated `arivus.readme()` to compute `robbers_mission_gen`
    counts directly from `voices.csv`.
  - **Geralt (Rust) fixes & silent `rb16` redirects:** split `loot.secured` (`p27`, single bag:
    `#4 'Доставлено!'`) from a new `mission.got_all` callout (`p28|v22`, all bags: `#1–#3`
    `'Это всё!'` / `'Это все сумки!'`; updated `slot_event_ids` and `tools/audit_intents.py`), and
    dropped the duplicated `'Прочь!'` (`move.go.1.Прочь!.mp3`) row from `move.generic` (keeping
    `'Давай дальше!'` ×2; the file stays on `move.go`). Added `silence_events`, `silence_sound_id`,
    and `silence_frames` to `BeardlibMod` (`tools/vo/config.py`, `tools/vo/beardlib.py`,
    `tools/vo/geralt.py`). Encodes one deterministic 2,048-frame mono 44.1 kHz `voicelines/silence.ogg`
    (`geralt_silence`, 3,955 B, decoded `maxabs=0`) and redirects 123 safe unvoiced `Heister Voice IDs.csv`
    + `slot_event_ids` events on `prefix="rb16"`, explicitly excluding `dsp_*` (`dsp_stop_all`),
    `s32x_sin`, `whistling_attention`, and Rust self-calls (`f13w_sin`, `f21w_sin`). Pack ships 195
    voiced OGGs + 1 `silence.ogg` = 196 OGGs (172 voiced + 123 silent `rb16` redirects).
    Event-less Rust IDs (`cop.drop` 8 IDs, 68 mission IDs without a mapped event) cannot be
    redirected by BeardLib without an event name or `.stream` override and remain documented in
    `voices.csv`.
  - **Miranda (Hila):** moved `645267087` (`"Last one's secured!"`) from `loot.secured` to
    `mission.got_all` and re-dealt lexicographically (1,089/1,089 voiced, 0 unvoiced).
- **Rebuilt packs:** `Miranda_Lawson_VO_over_Hila_Stream.7z` (`4b1adeaf2d1c`),
  `Arivus_VO_over_Old_Hoxton.7z` (`026079d93b81`), `Geralt_VO_over_Rust.7z` (`c096d534effe`),
  and `InGameFolder.7z` (`c0a58c34a2eb`).
- **Held to:** `tools/check_voice_lines.py`, `tools/pd2-las/fresh.py check --builders voices_stream,voices_arivus,voices_geralt,ingame_folder`,
  `tests/test_vo_*.py` (including BeardLib 5.2.0 LuaJIT execution of all 172 voiced + 123 silenced
  events), `tests/test_intent_*.py`, `tests/test_voices_db.py`, `tests/test_doc_paths_resolve.py`,
  `tests/test_decisions_index.py`, and Whisper-small (`ru`) spot-check on decoded Arivus `.stream`s.
- **Status:** applied on `arena/384da2e5-universal-modder`.

### D169 — HIRC sequence deduplication, `f11*` wiring, and Geralt redirect cleanup

- **Decided:** 2026-12-17, by the user · `arena/384da2e5-universal-modder` (PR #193 follow-up)
- **Context:** Inspecting the v145 Wwise HIRC graph in `references/sheets/Soundbanks.7z.001`
  (`Soundbanks/regular_vox.bnk`, continuous `CAkRanSeqCntr` with `eMode=1` and `bits & 0x08`)
  showed several 2-part stitched sequences where both halves mapped to the same Arivus Russian pool
  (causing back-to-back repeats) or crossed `nade.flash`/`nade.tear` on a shared slot-1 container,
  plus 42 follow commands (`'On me'`/`'Follow me'`/`'Over here'` + `'now'`) sitting inside
  `call_teammate.hey_you`, two slot-0 teammate-name IDs (`656129944`, `36972299`) misplaced onto
  action/curse slots, 5 `f11*` slot-1 help IDs and 3 `f11v_sin` Rust slot-0 IDs still silent from
  D168, two `robbers_mission_gen` `v22` IDs (`71341523`, `390263560`), stale `community_line` text
  on two `caution.watch` slot rows, and 8 safe Geralt events in `SILENCE_EVENTS` that already match
  recorded pools (plus `move.go.1.Прочь!.mp3` still in `move.go`).
- **Decision:**
  - **Arivus (Hoxton) 2-part sequence deduplication (`regular_vox`):** verified zero standalone
    overlap across all affected categories and silenced the redundant half of each continuous
    2-part sequence: `ammo.low` slot 1 (4), `hurt.medic` slot 1 (14), `inspire.get_up` **slot 0**
    (6 shipped; kept all 8 shipped slot-1 IDs because slot 0 holds 2 vanilla/silenced siblings and
    silencing slot 1 would create silent rolls), `tech.drill_jam` slot 1 (16 v145 + 5 absent-in-v145
    `"fix it"`/`"restart it"` IDs: `108076060`, `197672745`, `509298795`, `612484049`, `975059519`),
    `nade.flash` slot 1 (6), and `nade.tear` slot 1 (2). Post-edit HIRC check confirms every
    remaining continuous 2-part sequence with both halves voiced is an intentional
    `[call_teammate.{hey_you,rust}] → [move.this_way | cuffed.pick | downed.need_help]` pair.
  - **Arivus follow & slot-0 reassignments:** moved the 42 follow-command IDs in
    `call_teammate.hey_you` (13 v145 slot-1 + 29 absent-in-v145) to `move.this_way`; moved 3
    absent-in-v145 `'Hey I need help'` IDs (`34870438`, `52731947`, `75264500`) to
    `downed.need_help`; silenced `149573150` (`'Got one, over here'`); moved `656129944`
    (`'Oi bonnie'`, `f13q_sin` slot 0) from `cuffed.pick` and `36972299` (`'Fucker'`,
    `f13d_sin`/`f21d_sin` slot 0) from `curse.shit` to `call_teammate.hey_you`.
  - **Arivus `f11*` wiring & `robbers_mission_gen` / metadata:** wired the 5 missing `f11*` slot-1
    help IDs (`1974608`, `2291112`, `12969334`, `28155595`, `80583084`) to `downed.need_help` and
    the 3 `f11v_sin` Rust slot-0 IDs (`47146113`, `111162186`, `176143339`) to `call_teammate.rust`
    (4 untracked HIRC IDs absent from `voices.csv` and `regular_vox.csv` — `639405`, `4558925`,
    `89819703`, `204952935` — remain untouched). Silenced `71341523` (`v22`, `'Fucking have some of
    that you twats'`) and twin `390263560` in `robbers_mission_gen`, and replaced stale
    `community_line` (`'Копы в вентиляции!'` → `'Осторожно!'`) on the two `caution.watch` slot rows.
    Re-dealt every touched Hoxton pool lexicographically by `stream_id`. New Arivus totals:
    `regular_vox` 1,169 voiced + 381 silent = 1,550; `robbers_mission_gen` 304 voiced + 168 silent
    = 472 (2,022 `.stream`s total: 1,473 voiced + 549 silent `1,216 B` stubs).
  - **Geralt (Rust) redirects & `move.go` cleanup:** promoted 8 events out of `geralt.SILENCE_EVENTS`
    (`123 → 115`) onto matching voiced pools (`g30` → `kill.dozer`, `d03_sin` → `tech.drill_jam`,
    `v45` → `mark.turret`, `v52` → `tech.generic`, `p45` → `downed.need_help`,
    `p12|p13|p15` → `move.go`) and synced `event_ids`/`slot_event_ids` across the affected `Rust`
    `slot` and `id` rows. Renamed `references/voice/Geralt/move.go.1.Прочь!.mp3` to
    `unmapped.Geralt-move.go.1.Прочь!.mp3`, dropped its `move.go` `slot` row, renumbered the
    remaining two takes (`2, 3 → 1, 2`, `geralt_move_go_{1,2}`), and synced the 14 `Rust`
    `move.go` `id` rows. Pack now ships 194 voiced OGGs + 1 `silence.ogg` = 195 OGGs, with 181
    voiced redirects (`180` `char_rust` + `1` `mission.swat_van`) and 115 silent redirects.
  - **Ledger & docs:** `voices.csv` updated to `6,517 × 55` (`Rust` `1,512`); corrected D168's
    event-code notes above (`g67`, `f11*`, `d05`).
- **Rebuilt packs:** `Arivus_VO_over_Old_Hoxton.7z` (`7c2dec79ba5a`),
  `Geralt_VO_over_Rust.7z` (`ae078cc3059c`), and `InGameFolder.7z` (`24a6d7b9e55f`).
  `Miranda_Lawson_VO_over_Hila_Stream.7z` (`4b1adeaf2d1c`) is unchanged.
- **Status:** applied on `arena/384da2e5-universal-modder`.

### D170 — Separate canonical intent routes from numeric-ID provenance

- **Decided:** 2026-12-18, under the user's “fix everything” request · `arena/c064296c-universal-modder`
- **Decision:**
  1. **Make slot-event loading explicit.** `tools/vo/takes.py` treats Hila's regular-bank map as
     authoritative, including an intentionally empty map. Hoxton-only `mission.*` positions do not
     become shared bark redirects; direct `callout.*` take rows retain their populated slot map or,
     when that map is blank, their actual `event_ids` route. An ID-row alias cannot override a take
     row. The resulting shared table has 107 slots, no `mission.*` slots, empty maps only for
     `civ.nophone` and `cop.drop`, and no new duplicate event ownership (`v23` belongs only to
     `callout.done`; the documented `g27` exception remains). Rust direct `char_rust` callout rows
     are deliberately outside this regular-bank/shared-slot reader: `beardlib.py` reads their own take
     rows and renders their redirects. The reviewed routes are `callout.breach` → `v14`,
     `callout.find_target` → `v39`, `callout.key_pickup` → `v11`, `callout.next_objective` → `v09`,
     `mission.got_all` → `p28|v22`, `mission.greeting` → `v56`, and `mission.murkies` → `v50`.
  2. **Make the intent audit distinguish routes from evidence.** `tools/audit_intents.py` now writes
     16 columns. `event_ids` contains canonical slot/take routes and declared mission stand-ins;
     `id_event_ids` and `id_event_provenance` retain numeric-ID `event_ids`, exceptional noncanonical
     ID slot maps, review state, and explicit `linked:` never-fire evidence. A raw per-ID
     `event_ids` value may legitimately overlap a canonical route; canonical ID `slot_event_ids`
     are excluded from the raw `slot-map` labels separately, while noncanonical ID maps remain
     visible. Never-fire is scoped to each `(linked:)` clause, so a `(bank:)` clause cannot label a
     different linked event, and no label is attached to every event on the row. Mission-bank ID
     references are not promoted into pack routes. Token-only rows put non-pack evidence in
     `reference_lines`, leaving all pack-take columns empty; Sydney's unit, throwable, and exact
     teammate-name labels filter her comparison cells instead of copying broad token/name matches.
     Per-take findings are aggregated into the row verdict, and `--check` checks both CSV and Markdown.
  3. **Correct five computer-done metadata rows without inventing verification.** The direct Hoxton
     `callout.computer_done` takes carry `v24`. `14838561` and `132611538` have sheet support for
     “Computer done, computer's done lads” and retain legacy `p08|p09` as per-ID provenance while
     their sheet-supported slot metadata is `v24`; the direct takes, not those ID rows, supply the
     canonical route. `199619767` has a blank sheet row, no raw bank occurrence, and only an
     ASR draft; its legacy `p08|p09` mapping remains with `ear_check,id_absent`. `238171104` has a
     blank sheet row/no raw occurrence and retains `v24` with `id_absent`. `336667434` has a blank
     sheet row and a raw occurrence in `robbers_mission_gen.bnk`; its `d01x_sin|d02x_sin` links remain
     explicitly never-fire provenance. Raw little-endian ID scans are occurrence checks, not semantic
     HIRC verification.
- **Measured:** `voices.csv` remains 6,517 rows × 55 columns; 3,056 rows carry a review tag and 3,461
  are blank (`id_absent` 286 → 288, `ear_check` 128 → 129). The regenerated audit has 162 positions:
  Hila 85, Hila mission 48, Hoxton takes 94, Rust takes 99, Sydney comparisons 134, and six token-only
  reference cells; 144 positions name an event. The four former Hoxton token-only “take” cells were
  `celebrate`, `mission_civ_sit`, `mission_drill_jam`, and `taunt`; none has a qualifying Hoxton
  `slot`/`callout` row. Sydney's exact filters select 12 Hoxton rows (8 distinct lines) and 11 Rust
  rows (6 distinct lines), with no named-call leakage into generic `hey_you` or `hila`. The final
  semantic review added clause-scoped never-fire, canonical/raw-overlap, and seven Rust direct
  BeardLib-route regressions; regenerating the audit changed no pre-existing provenance labels.
- **Not this:** no tracked pack archive was edited. The fresh gate rebuilt copies and reproduced all
  8/8 tracked archives byte-for-byte. Bank absence alone does not prove a mapping wrong; no fresh
  listening verification was performed; `199619767` was not automatically
  redirected. Exceptional Hoxton provenance for `assault.incoming`, `callout.computer_done`,
  `inspire.get_up`, `mark.generic`, and `spot.place` remains visible rather than being canonically
  rerouted. Broad Sydney intent/name matching and copying named calls into `hey_you`/`hila` remain
  rejected.
- **Held to:** `python3 tools/build_voices_db.py --check`, `python3 tools/audit_intents.py --check`,
  `.venv/bin/python -m pytest -q tests/test_vo_takes.py tests/test_vo_stream_pack.py
  tests/test_voices_db.py tests/test_intent_vocabulary.py tests/test_intent_readings.py
  tests/test_vo_table.py tests/test_decisions_index.py tests/test_doc_paths_resolve.py` (156 passed).
  `make -sC tools/pd2-las green` passed all 11 stages: 1,218 passed/40 skipped and 8/8 fresh archives
  byte-identical.
- **Status:** applied on `arena/c064296c-universal-modder`; source and generated tables updated,
  tracked pack archives untouched, full gate green.

### D171 — Type the validated render frame calculation

- **Decided:** 2026-12-18, under the user's “fix everything” request · `arena/c064296c-universal-modder`
- **Decision:** `um/render3d.py` calculates its reported image count from the already validated local
  `animations` mapping and camera headings, using `typing.cast(int, ...)` only to describe those
  invariants to Mypy. It no longer performs arithmetic on the heterogeneous JSON `cfg` values. No
  runtime conversion, validation rule, Blender invocation, or frame-count formula changed.
- **Measured:** `.venv/bin/python -m mypy` checks all 26 configured files with no issues;
  `.venv/bin/python -m pytest -q tests/test_render3d.py` passes 16 tests and Ruff passes. The final
  `make -sC tools/pd2-las green` run passed all 11 stages, including 1,218 passed/40 skipped and 8/8
  fresh archives byte-identical.
- **Status:** applied on `arena/c064296c-universal-modder`; full gate green.

### D172 — Trace shared VO routes without retagging their neighbors

- **Decided:** 2026-12-18, under the user's “fix everything” request · `arena/c064296c-universal-modder`
- **Decision:**
  1. **Use exact switch-aware HIRC routes, not raw occurrence or ancestry guesses.** Arivus gains five
     guard IDs (`7447989`, `27994648`, `186725058`, `189384261`, `251079634`) on `f37_any` and three
     camera IDs (`30173123`, `116436974`, `174236759`) on `f39_any`, all traced at `rb5`/control.
     Existing guard/camera rows keep their exact per-ID evidence and the final lexicographic deals
     avoid adjacent repeated takes. Sheet-only `264852499` and `528471296` remain `id_absent`; the
     eight bank-only additions have curated take text but deliberately blank community/Whisper-line
     cells rather than invented sheet or ASR prose. The 19 shared `f21ab_sin` follow IDs remain
     `move.this_way`, not a named-call pool, and existing direct callout/mission routes are preserved.
  2. **Keep raw ID evidence separate from shared canonical ownership.** Hila `407710018` moves from
     `civ.dontmove` to `move.coming` take 2 with raw `r02a_sin`; `419538427` takes the non-repeating
     take-1 deal with raw `r01x_sin`. IDs `35750267`, `157308488` and `230563670` retain their
     `civ.dontmove` numeric streams on `f03a_sin`/`f03a_plu`; only their shared `f48x_any` assault
     event uses a declarative `StreamEventRedirect` to `move.hold`, strict on `rb21`+`assault`.
     `378357184` keeps its control route. The two wait IDs retain raw direct-parent `g67` evidence,
     but canonical `caution.wait=f48x_any` is unchanged because `g67` already belongs to `curse.slow`;
     no duplicate shared owner or blanket numeric-ID union is introduced.
  3. **Make the scoped renderer safe and test the actual parser/runtime semantics.** The redirect
     carries `prefixes_strict=true`, a positional `value_node` prefix list, and an explicit non-nil
     `prefix="rb21"` safeguard: BeardLib otherwise treats a nil prefix as global when either prefix list
     is nil. General/scoped redirects for the same event are rejected because BeardLib's `pairs()`
     iteration must not decide their winner. Tests execute the vendored BeardLib `FileIO.lua`
     conversion functions and its sound classes in LuaJIT for assault, control, no-switch,
     other-heister, and shared-event controls. README OGG/event totals now use the same primary-bank
     pools and canonical slot map as the builder.
- **Measured:** `voices.csv` is 6,525 rows × 55 columns (eight additions, no deletions, 23 existing
  rows changed): Clover 306, Hila 1,156, Hoxton 2,241, Rust 1,512, Sydney 1,310. Arivus has 1,558
  regular IDs and 148 take rows across 62 slots; the ID projection adds camera take 3 through new ID
  `30173123` and take 4 through existing `35763493` moving from take 2 to take 4. All four source
  inventory rows already existed. Its archive writes 2,030 streams: 1,481 voiced
  (1,177 regular + 304 mission) and 549 intentional silent stubs (381 + 168). Hila still writes 1,062
  streams; its optional BeardLib layer has 38 OGGs/15 redirects, comprising the baseline's measured
  35 Vorbis OGGs/14 redirects plus three `move.hold` OGGs/one scoped redirect. Older 33-OGG/12-event
  prose was stale against the committed baseline archive.
- **Rebuilt packs:** `Arivus_VO_over_Old_Hoxton.7z` — 5,648,542 B, SHA-256
  `4c32e9f297b68b81f4cd5f8e6122ca91d3fd56d5c1154799eac31e47af1366b5`;
  `Miranda_Lawson_VO_over_Hila_Stream.7z` — 6,133,345 B, SHA-256
  `ed8db2b4472241f8703ab83f3beefae5ff00cc6bd2f7de7c044da13e54f20697`;
  `InGameFolder.7z` — 31,731,897 B, SHA-256
  `9f74957719982d05dae1ab85e239cbc37c7bf0ac6dcd7876d2c6d5ff7fc5f96f`.
- **Not this:** no whole-bank remapping, new ASR/sheet transcription, global retagging of the three
  shared Hila streams, or promotion of raw `g67` into a duplicate canonical route. Offline traces and
  LuaJIT are not in-game listening verification.
- **Held to:** derived-cell and module-ledger checks, the regenerated 162-slot intent audit, Ruff and
  Mypy, and 165 focused ledger/stream/parser/LuaJIT/document regressions pass. The complete
  `make -sC tools/pd2-las green` gate passed all 11 stages: 1,258 passed/26 budgeted skips and 8/8
  fresh archives byte-identical to the tracked bytes.
- **CI follow-up:** PR #194's no-extras runner skips the two new LuaJIT tests, so its deterministic
  skip-budget failure was 16 against 14, not a test failure. The CI budget moves 14 → 16 (BeardLib
  8 → 10); an exact blocked-import pytest/coverage run then passed 1,222 tests with 42 budgeted skips
  and 67.68% coverage against the 63% floor. No runtime code or archive bytes changed in this follow-up.
- **Status:** applied on `arena/c064296c-universal-modder`; source, generated tables and three tracked
  archives updated, full gate green. In-game listening verification remains pending.

### D173 — Every Arivus clip answers the event it names, and the blinded slot is `nade.general`

- **Decided:** 2026-12-18, one question per file, the owner answering · `arena/0d073c03-universal-modder`
- **Decision:**
  1. **A clip goes to the slot its own words answer, not the slot its file name suggests.** «Ты
     выглядишь плохо, ещё раз не выживешь» is the third-revive bark (`s09c`), never an Inspire
     surge: the 13 `s09c` ids move to `revive.critical`, and the two dead `inspire.get_up`
     inventory rows are removed rather than left pointing at a line the slot does not say.
     «Сейчас подниму» is the revive **hold** (`s08x_sin`), so the 13 `s08x` ids left vanilla since
     D169 now ship it as `revive.hold` takes 1–2.
  2. **g41x is a reaction, so the slot is `nade.general`.** `nade.flash` was still the wrong name
     (D150 renamed `nade.generic` to it because g41x *is* FLASHBANG on the sheet): the line is the
     bark for **being** blinded (`Я ослеп!`), not the shout for throwing one, which keeps its own
     slot (`nade.grenade`, g43). The slot is renamed in the ledger, Hila's ME2 fallback stem table
     and the legacy `RENAMES` record; its token is `blinded`, the 34th intent (`intents.py`), not
     a throwable token.
  3. **The remaining 78 `unmapped.*` clips are placed in the slot the owner named**, as inventory
     takes beside the existing pool: civilians get «Шевельнёшься…», «На землю», «Лицом в пол»,
     «Не провоцируй меня», «Не заставляй меня считать квадраты» (`civ.down` 5–11); the camera and
     guard whispers join `mark.camera` (66–68) and `caution.watch` (40–41); the unit marks get
     their five pools (`mark.*` 44–51); the kills get every short form and «Минус X» line
     (19–28, 52–62, 81); «Вот он» is `mission.spot_mark`, «Мюрки здесь» `mission.murkies`,
     «Монтировка» `callout.crowbar_found`, «Взорвём дверь»/«Мы можем пробурить»
     `mission.wall_breached`, «Ищем»/«Ищите» `callout.keep_looking`/`callout.search_place`,
     «Следующий пункт»/«Продолжаем» `mission.next_one`, «Геральт» `call_teammate.rust`,
     «Помоги с наручниками» `cuffed.pick`, «Брось телефон»/«Даже не думай звонить` `civ.nophone`,
     «Поехали»/«Ха, мне нашлось дело» `mask.go`, «Ну кто-то сам напросился» `assault.ready`, the
     acks 69–80 `ack.copy` — except «Ну и ладно», which is `curse.shit` — and «Ну кто-то сам
     напросился» is the assault **starting**, not a wave incoming.
  4. **Three clips are deleted, not filed.** `unmapped.8/9/12` (`Камера`, `Камера`, `Охрана`) are
     shouted (−19.0, −21.6, −19.8 dBFS RMS) where the stealth slots are whispered (−26 to −30
     dBFS); the owner kept the whispered takes and deleted the three files rather than shipping a
     shout into a whisper slot.
  5. **A pool can only deal as many takes as the slot has ids.** `takes.load_takes` requires
     `take_index` 1..n with no gaps and the pack writes one `take_index` per id, so the dealer
     follows the pack's own lexicographic id order and deals `min(ids, takes)`. Where the owner
     approved more lines than a slot has ids (`kill.*` 4 ids, 8 takes; `mark.camera` 5 ids, 7
     takes), the surplus stays a recorded inventory take that no id reaches — 48 of the 78 new
     clips play, 30 do not (they need more ids, not more takes).
- **Measured:** `voices.csv` is 6,603 rows × 55 columns: Clover 306, Hila 1,156, Hoxton 2,319,
  Rust 1,512, Sydney 1,310. Arivus keeps 1,558 regular ids (1,190 shipped, 368 silenced) and 472
  mission ids (308 shipped, 164 silenced) beside 289 source-take rows (223 slot + 66 callout).
  `intent_audit.csv` still has 162 slots; `nade.flash` is gone, `nade.general` carries `blinded`.
  The archive writes 2,030 streams: 1,498 voiced (1,190 regular + 308 mission) and 532 intentional
  silent stubs (368 + 164).
- **Rebuilt packs:** `Arivus_VO_over_Old_Hoxton.7z` — 6,933,870 B, SHA-256
  `15fbaff552a04605f7544de025460e4c3cfab12887f270e330dc43ee14efd44e`;
  `Miranda_Lawson_VO_over_Hila_Stream.7z` — 6,133,979 B, SHA-256
  `be8d3e24fa32c22cad1063ed6a3fb508eef9d52bbae4166a666938f3f3fb38bc`;
  `InGameFolder.7z` — 33,015,848 B, SHA-256
  `a119daafb8d4ca9ffba7af0eb8e9b56d746347b5197b3bcb8cb7325364e388fa`.
- **Not this:** no new recording, no ASR run (the Russian text of every new take is the source file
  name, flagged `owner_mapping`, not an ear or Whisper verdict), no whole-bank remap, and no
  promise that an inventory take plays. In-game listening is not done.
- **Held to:** derived cells, module ledger, the regenerated intent audit, the model schema and the
  document counts are current; Ruff and Mypy pass; `make -sC tools/pd2-las green` passed all 11
  stages — **1,222 passed, 42 budgeted skips** — and **8/8** tracked archives rebuilt to the
  tracked bytes.
- **Status:** applied on `arena/0d073c03-universal-modder`; ledger, audit, tests, README/REFERENCE
  totals and three tracked archives updated. In-game listening verification remains pending and is
  listed in `docs/pd2-las/in-game-checklist.md`.

### D174 — The bank hash is FNV-1: five invented event names retire and `mark.captain` has no event

- **Decided:** 2026-12-18, after the owner asked how Rust and Hila actually mark Captain Winters ·
  `arena/0d073c03-universal-modder`
- **Decision:**
  1. **A name is only an event if a shipped bank holds its hash.** The banks store no name table, so
     the question "does this event exist?" is answered by hashing the name and looking for the id
     among the HIRC objects of `references/sheets/Soundbanks.7z.001`. The hash is **FNV-1** (32-bit,
     lowercased): FNV-1a finds none of the 233 known-good events, FNV-1 finds each of them once, in
     the bank that should hold it (`regular_vox` for barks, `robbers_mission_gen` for `v*`). The
     HIRC header is `u8 type` + `u32 size`, and the object id is the first 4 bytes of the body
     (Wwise bank version 145 / PD2 update 248).
  2. **Five cited names are fiction and are retired.** Of the 240 events the ledger cited before this
     entry, 7 hash to no object in any of the 143 banks. `l01x_plu`, `l02x_plu`, `l03x_plu`
     (`cop.hands`/`cop.kneel`/`cop.cuffs`) and `f41_sin`, `f41_plu` (`move.this_way`, plus Geralt's
     escort route and `move.generic`'s id list) simply do not exist: the plural bark is chosen by the
     game's switch, not by a `_plu` suffix, and only `l01x_sin`/`l02x_sin`/`l03x_sin` are events at
     all. `move.this_way` therefore routes on `f40_any` alone — which the sheet names
     “(To Hostage) Get Moving!” — while `f41_any` stays where it already was (a live event, “Wake up
     sleepyhead (Sokol only)”, never a civilian-escort line).
  3. **`mark.captain` has no event, and the entry is open.** The other two names, `bri_14`/`bri_29`,
     were recorded as "Brooklyn Bank bridge codewords"; they hash to nothing, while
     `Play_loc_brb_14`/`Play_loc_brb_29` are real events of `job_l_brb_stage1.bnk` — the ledger
     mis-transcribed `brb` as `bri`. That bank is loaded only in Brooklyn Bank, so it cannot carry a
     28-row slot either. The sheet has no captain row among its 226 ids, and the community
     `regular_vox` dump keeps the bark as audio but not as a named event (Sydney `47643684`
     “WATCH OUT! CAPTAIN!”, tagged *Special Unit / Winters*; Dallas `148006967`, `534021898`,
     `379286101`, `761197049`; Wolf `653625753`), so the generic `f42_any`/`f45x_any` family is the
     only live candidate and picking between them needs the character banks. Rust and Hila have no
     captain bark in the dump at all (Rust and Hila are absent, Hoxton has 1,550 rows and none about
     a captain), so the honest state is: **the slot's takes ship, its event does not exist, and the
     real route waits for `char_hila.bnk`/`char_rust.bnk`.** `tests/test_vo_event_coverage.py` pins
     exactly these two names as the allowed gap, so any *new* dead name fails the suite.
  4. **The community name list is vendored as a cross-check, never as authority.**
     `references/wwise/wwise-string-list.json` is Javgarag's `wwise-string-list.json`
     (`pd2-mods/resources/wwise-ids`, mod 53326): 17,182 strings recovered with `bnnm/wwiser` and
     Luffy's hashlist. It names 233 of the 240 events cited here and was what first made the seven
     suspects visible, but it is a dump, so the banks decide.
- **Measured:** `tools/vo/wwise.py` hashes names and reads HIRC headers; parsing all 143 archived
  banks yields **282,475** distinct object ids. The ledger now cites **235** distinct events
  (240 − 5 retired); `missing_events()` leaves exactly `bri_14`, `bri_29`. `voices.csv` keeps
  **6,603 rows × 55 columns** (only the event cells and one `takes_note` string changed);
  `intent_audit.csv` keeps 162 slots with the same five names removed from `event_ids`,
  `id_event_ids` and `id_event_provenance`. Geralt's pack drops the two silenced `bri_*` names and
  the two retired escort events: **175** voiced redirects (180 → 175) plus **113** silenced events
  (115 → 113), 176 redirects in total.
- **Not this:** no new slot, no rename of the dotted vocabulary, no new recording, no in-game
  listening, and no change to the `mark.captain` takes themselves — they stay on their two pending
  names until the character banks name the bark. `f41_any`'s double use (`call_teammate.hey_you` and
  `inspire.get_up`) is left as it was; it is a real event, so it is a mapping question, not a
  phantom one.
- **Held to:** derived cells, the module ledger, the regenerated intent audit, the model schema and
  the document counts are current; Ruff and Mypy pass; `make -sC tools/pd2-las green` passed all
  11 stages — **1,226 passed, 42 budgeted skips** — and **8/8** tracked archives rebuilt to the
  tracked bytes.
- **Status:** applied on `arena/0d073c03-universal-modder`; ledger, audit, `tools/vo/geralt.py`,
  `tools/vo/wwise.py`, a new coverage test, the vendored name list, README/REFERENCE/HANDOFF and the
  in-game checklist updated. In-game listening verification remains pending.

### D175 — intent_audit.csv says only what the sheet says

- **Decided:** 2026-12-18, the owner reading the table: "it looks like
  `slot`/`intent`/`id_event_ids`/`id_event_provenance`/`sheet_event_names`/`hila_takes`/
  `hila_mission_takes`/`hoxton_takes`/`rust_takes`/`verdict`/`note` are fake… works only with the
  sheet. So `intent_gloss` = *Where's the manager!?*, `event_ids` = `v33`" ·
  `arena/0d073c03-universal-modder`
- **Decision:**
  1. **The sheet is the evidence; the rest of the table was our own reading.** The reference sheet
     gives 226 vanilla event ids and the name the game gives each one, so a row may state exactly
     one shape: `slot | one sheet event | the sheet's own words for it`. `intent`, `id_event_ids`,
     `id_event_provenance`, `sheet_event_names`, the four per-bank take columns, `verdict` and
     `note` were the audit's judgements and bookkeeping — the D147 reading pass, the D157/D170
     provenance labels, the D163 token rows — not something the sheet or the game says. They are
     deleted, and the tool no longer computes them.
  2. **One row per sheet event.** A slot that answers two events has two rows (`mark.taser` →
     `f32x_any` *Spot Taser* and `f32y_any` *Oh Shit Taser!*), so `intent_gloss` is always the
     sheet's wording for the id beside it. 38 of the 140 slots are multi-row.
  3. **A slot the sheet does not name is not a row.** Fourteen slots stay outside the table
     (`mark.captain` with its two non-existent `bri_*` names, `call_teammate.hila`/
     `call_teammate.hoxton`/`call_teammate.rust` on unnamed `f21*` ids, `civ.nophone`, `cop.drop`,
     `mission.back_to_work`, `mission.call_if_need`, `mission.one_more`,
     `mission.oneoff_cleared`, `mission.oneoff_get_keycard`, `mission.oneoff_why`,
     `mission.stand_back`, `mission.wait_watch`). The Markdown companion lists them under
     "Slots with no sheet event" with the reason (`no event: not in the sheet at all`, or the ids
     it cites), so the hole is stated rather than filled with an invented id.
  4. **Three reference columns stay, because they are read, not written.** `en_reference` (the
     English line a pack records for the slot), `reference_lines` (non-pack, left-vanilla
     community wording) and `sydney_same_intent` (Sydney's line on the same token) all come out of
     `voices.csv`; none is a route and none is hand-authored.
  5. **The findings are not deleted, they change address.** The D147 slot read, D149/D159 take
     classes, D160/D166 mission stand-ins and D165 line readings remain in this record and in the
     `intent_audit.md` readings section, which is still generated (`195` rows read, `12` leftovers
     — unchanged, since the readings never fed the CSV).
- **Measured:** `intent_audit.csv` is **193 rows × 6 columns** over **140 slots** and **163 distinct
  sheet events** (it was 162 rows × 16 columns). Every `event_ids` cell is a sheet id and every
  `intent_gloss` is that id's sheet text — `mission.manager,v33,Where's the manager!?,…` is the
  owner's own example, now literally a row. `tools/audit_intents.py` drops from 881 to ~430 lines;
  `id_event_records`, `id_events_of`, `id_event_provenance`, `linked_note_events`, `audit_verdict`,
  `SLOT_NOTES`, `TAKES`, `VERDICT_SEVERITY` and the token-only row builder are gone with their
  columns. In `tests/test_intent_vocabulary.py` four audit tests are deleted
  (`test_every_declared_intent_has_a_position`, `test_the_audit_separates_canonical_routes_from_
  numeric_id_provenance`, `test_never_fire_is_scoped_to_the_linked_note_clause`,
  `test_token_only_reference_lines_are_not_pack_takes`) and four now test the sheet contract
  instead (`test_the_audit_table_is_generated_and_current`, `test_the_audit_says_nothing_the_sheet_
  does_not`, `test_a_mission_position_names_the_event_it_stands_in_for`,
  `test_the_audit_carries_a_line_from_every_source`); the Sydney name-leak test now calls the
  selection function, because the three name slots have no row.
- **Not this:** no change to `voices.csv` (6,603 rows stay as they were, `intent` included — it is
  the pack's own vocabulary and `tools/vo/intents.py` still closes it), no change to the slot names
  or to any pack, no re-recording, and no claim that the dropped verdicts were wrong — they are
  simply not evidence the sheet can carry. `char_*.bnk` was looked for under
  `soundbanks/<platform>/` and is not there (owner, 2026-12-18), so the `mark.captain` route stays
  open exactly as D174 left it.
- **Held to:** `tools/check_voice_lines.py` PASS, the regenerated CSV/Markdown current under
  `--check`, Ruff and Mypy clean, and `make -sC tools/pd2-las green` green on all 11 stages —
  **1,223 passed, 42 budgeted skips** (four audit tests deleted, one added) — with **8/8** tracked
  archives byte-identical.
- **Status:** applied on `arena/0d073c03-universal-modder`; the audit tool, its CSV and Markdown,
  `tests/test_intent_vocabulary.py`, `voice_lines_vox/REFERENCE.md` and this entry updated. The
  superseded column description in D170/D174 stays as written — the record is append-only.
### D176 — voices.csv keeps the audio, not our reading of it

- **Decided:** 2026-12-18, the owner after D175: "delete fake columns from `voices.csv` too" ·
  "the edited whisper stays, the rest can go" · "including `slots` — they are not the base, only
  `v33` and the like are" · `arena/0d073c03-universal-modder`
- **Decision:**
  1. **The same rule as D175, applied to the table the builders read.** A column may stay when it
     is the audio, the id/route a pack writes, a number measured from the file, or a cell the sheet
     or the recording supplies. A column that holds *our* sentence about a row goes.
  2. **Fifteen columns deleted:** the prose cells `notes`, `takes_note`, `whisper_note`,
     `whisper_draft_note`; our verdicts and flags `verdict`, `review`, `left_vanilla`,
     `overlap_with_original`; our counters `n_ids`, `example_id`; and the sheet bookkeeping
     `sheet_id`, `sheet_text`, `named_by`, `source_row`, `transcript_bank`. `review` was itself a
     summary of the first four — a tag list built by matching phrases in a note is our reading
     twice over.
  3. **The edited ASR draft stays.** `whisper_line` is the transcript the owner corrected by hand;
     it is the English reading the packs are cut for, so it is data, not commentary.
  4. **No slot names are stored.** The sheet names events (`v33`), not slots, so a slot is what the
     ids underneath it say it is; `category` keeps the slot a row answers, and nothing derives a
     slot from a column called `slots`.
  5. **The verdicts are not repudiated, they are unshipped.** MATCH/HOMOPHONE, the ear-check flags
     and the vanilla reasons recorded real work; none of it is a cell the table can be checked
     against, so it lives in this record instead. Two tools that existed only to write those cells
     are deleted (D33): `tools/verify_vo_whisper.py` (re-judged `verdict`/`whisper_note`) and
     `tools/fill_unclassified.py` (wrote `notes` reasons, `intent` tokens).
  6. **The pack text follows the columns.** `vo.stream` no longer reads a reason out of `notes`:
     a vanilla id says `no replacement take` and a Vorbis id says `vorbis id`, so the shipped
     manifests state the fact without the sentence. That changes the four archives whose manifests
     carried the old prose, and only those.
- **Measured:** `voices.csv` is **6,603 rows × 40 columns** (was 55). Columns that were mostly
  prose by fill count: `notes` 5,214 filled, `takes_note` 3,854, `whisper_note` 3,175, `review`
  3,123, `verdict` 2,890, `sheet_text` 1,242, `named_by` 1,085, `left_vanilla` 6,603 (a `true`/`false`
  on every row for 775 `true`s), `sheet_id` 2. `tools/vo/ledger.py` loses `folded()`, `sheet_parts()`,
  `VALID_VERDICTS` and the verdict/pooled-count/no-overlap validations; `as_takes_table` and
  `takes_of` drop `note`/`verdict`/`n_ids`/`example_id`/`whisper_note`; the mission bank's pool is
  now identified by its own `recorded (id-keyed bank; the ids carry it)` rows instead of the retired
  `source_row` cell. `vo.takes` takes tables are 13 columns (`9` authoring + `4` Whisper numbers)
  and BeardLib packs 18. `hila.load_cuts` keeps `id`, `hila_speech` (from `community_line`),
  `intent`, `slot`, `cut_line`, `words`, `vorbis`. `build_voices_db.py` drops `_review()` and the
  30-tag `REVIEW_TAGS` table; `check_voice_lines.py` gains the intent-token check inline instead of
  shelling out to a deleted tool. Ten tests deleted (each pinned a phrase in a dropped cell), five
  rewritten to the new columns.
- **Not this:** `intent` stays for now — it is the pack's own closed vocabulary (`tools/vo/intents.py`,
  D161/D165) and `tools/classify_mission_lines.py` writes it into the table, so dropping it is a
  readings-pipeline change, not a column delete. No slot rename, no re-recording, no change to what
  any pack plays, and no claim that the deleted sentences were wrong.
- **Held to:** `tools/build_voices_db.py --check` current on 6,603 rows, `tools/check_voice_lines.py`
  PASS, Ruff and Mypy clean, and `make -sC tools/pd2-las green` green on all 11 stages —
  **1,214 passed, 42 budgeted skips** (ten tests deleted, five rewritten) — with **8/8** tracked
  archives rebuilt to the bytes they ship as: the Arivus pack and the `InGameFolder` bundle carry
  the new manifest wording and are recommitted; the other six archives are unchanged.
- **Status:** applied on `arena/0d073c03-universal-modder`; the table, its schema owner, the
  builders, the tests, `voice_lines_vox/REFERENCE.md` §4 and this entry updated. The superseded
  column contract in D170/D174/D175 stays as written — the record is append-only.

### D177 — the `(stream id, event)` pair is walked out of the bank, not asserted

- **Decided:** 2026-12-18, the owner after D176: "those should be our ground identification with
  stream id, correct?" → "go for it" · `arena/0d073c03-universal-modder`
- **Decision:**
  1. **The join is in the bank, so it gets a walker.** An `event_ids` name is the FNV-1 hash of a
     string and the banks hold it as a HIRC `Event` (type 4, D174). A `stream_id` is *not* a HIRC
     object id at all — it is the **source id** of a HIRC `Sound` (type 2) and it names
     `<bank>/<id>.stream`. Nothing in the table can join the two; the bank's object graph can:
     `Event → action list → Play action → target node → DirectParentID chain → Sound → source id`.
     `tools/vo/trace_events.py` walks that and prints the answer per bank.
  2. **`DirectParentID` is the hinge, and its offsets are pinned.** Every node's base params store
     its parent, so the walk needs no re-implementation of `NodeBaseParams`: for a `Sound` the base
     params start after the 14-byte source record, so the field is at body offset **23**; for a
     container (5/6/7/9) the base params start at 0, so it is at offset **9**. Both hold for
     ≥99% of every object in the two voice banks and are asserted per object, so a `.bnk` format
     change fails the suite instead of silently mis-tracing.
  3. **A disagreement is reported, never rewritten.** The tool's `--check` compares the walk with
     `event_ids` and pins the totals; it does not touch `voices.csv`. A pair the banks do not
     confirm is a decision for the owner, not a silent edit — D175/D176 already cost enough
     invented cells.
  4. **Two limits are stated, not hidden.** The archive the project carries has no `char_rust.bnk`
     or `char_sydney.bnk`, so Rust's 844 BeardLib pairs cannot be traced at all; and a claimed name
     may be an Event that lives outside the voice banks (`whistling_attention` is an Event in
     `regular_sfx`), which the "is it an Event anywhere" test checks separately.
- **Measured (first run, pinned in `BASELINE`):** of the `event_ids` claims the banks can be asked
  about — `regular_vox` **781 confirmed / 586 unconfirmed / 211 ids with no Sound in the bank**,
  `robbers_mission_gen` **102 / 35 / 45**, `char_rust` **844 pairs** untraceable (bank not shipped).
  The unconfirmed bucket is dominated by `f21*_sin` (64 claims each: `f21a_sin`, `f21b_sin`,
  `f21d_sin`, `f21m_sin`, `f21p_sin`, `f21r_sin`, `f21x_sin`, `f21y_sin`, `f21aa_sin`) and by
  `f38_any`/`g18`, with 64 claims on `whistling_attention`, an SFX-bank event. That is: those rows
  name the event the **slot** answers (the sheet's mapping), while the bank says which event
  actually posts that id. Both statements can be true at once, and which one a pack needs is a
  routing decision — `--disagreements` prints every pair for that decision.
- **Also pinned:** every claimed name is an `Event` object in *some* shipped bank except
  `bri_14`/`bri_29` (D174's open `mark.captain` item), and the walk reproduces its own totals.
- **Not this:** no cell of `voices.csv` changed, no pack rebuilt, no claim that the unconfirmed
  pairs are wrong, and no slot re-mapping — this entry delivers the measure, not the verdict on
  what to do with it.
- **Held to:** `tests/test_vo_event_trace.py` (five tests: the two offsets per object, the pinned
  totals, every claimed name an Event, `--check` on its own), Ruff and Mypy clean, and
  `make -sC tools/pd2-las green` green on all 11 stages — **1,219 passed, 42 budgeted skips**
  (five tests added) with **8/8** tracked archives byte-identical (no pack reads this).
- **Status:** applied on `arena/0d073c03-universal-modder`; the walker, its test,
  `voice_lines_vox/REFERENCE.md` and this entry added.

### D178 — full Wwise bank-codec + event-ID audit across all three VO packs

- **Decided:** 2026-12-18, the owner after walking HIRC Sound codec IDs (`0x20001` ADPCM vs `0x40001` Vorbis vs `0x650002` Synth) and switch-gated event chains across `regular_vox.bnk` and `robbers_mission_gen.bnk` · `arena/94c041de-universal-modder`
- **Decision:**
  1. **Sync every present `event_ids` cell to bank truth.** All present rows in `Hila`, `Hoxton`, and `Rust` take their exact switch-gated Wwise event list (`trace_events.BASELINE`: `regular_vox` `2,229 / 0 / 211`, `robbers_mission_gen` `894 / 0 / 45`). `ledger.pool_key` checks `slot_event_ids or cut_line or event_ids` for `Hila` and `robbers_mission_gen` so populating `event_ids` preserves `No calls.`, `Don't.`, and mission `cut_line` pools.
  2. **Hila (`rb21`):** revert the `4` false-positive `p24|g51` ADPCM IDs (`31514573`, `106075211`, `611761996`, `1021664295`) to `.stream`, and cover all **`76`** real `0x40001` Wwise Vorbis IDs via BeardLib `<Sounds prefix="rb21">` across `13` pools (`f30x..f34x` ×21, `g90` ×20, `g50|p23` ×13, `g81x_plu` ×8, `g25` ×3, `g26|s32x_sin` ×3, `p22|g70|p05` ×3, `i01x_any` ×3, `g27` ×2; `mira_civ_watch` split cleanly from `mira_civ_ties`). Wire `Miranda/unmapped.{1,2,5}` (`g16` take 4, `dsp_radio_checking_1` take 2, `What's up?` take 2 for `137980931`), keep `.3/.4` (`Lira!`) unmapped (D142), and add the `3` `rb20+rb21` mission IDs (`13325623`, `112814688`, `170545740`) → `811` regular + `205` mission `.stream` + `45` OGGs across `22` events.
  3. **Hoxton (`rb5`):** add `8` pure-`rb5` `regular_vox` IDs (`4` `f11*`, `3` `f40_any`, `1` `g70`), promote `4` `g27` (`civ.watch.{1,2}`), `8` `f38_any` (`move.this_way.{1,2}`), and `14` D157 bank-confirmed rows (leaving `156284016` unvoiced and `961845451`/`1054766766` `s09c` `T5[1/2]` silent), add all `132` missing `rb5` `robbers_mission_gen` IDs (`16` new + `116` shared `rv+rm`), and promote matching mission vanilla IDs (`p22|p23`, `p05`, `v18`, `v22`, `v28` `unmapped.{10,11}`) → `1,224/1,566` regular + `470/604` mission voiced `.stream` + `476` silent stubs.
  4. **Rust (`rb16`):** wire `Geralt/unmapped.{1..4}` (`geralt_inspire_move`, `geralt_spot_place`, `geralt_civ_down`, `geralt_civ_watch`), `cop.drop.{1,2}` (`geralt_cop_hands` `l01x_sin`), and `drop.body.1` (`geralt_drop_body` `s13`, dropped from `SILENCE_EVENTS` and `EXCLUSIONS`), add `5` pure-`rb16` `char_rust` (`4` `r03x_sin`, `1` `g92`) + `4` `robbers_mission_gen` (`3` `v01`, `1` `p27`), and align `state`/`event_ids` to `rb16_rv`/`rb16_rm` (`201` voiced OGGs + `silence.ogg`, `177` voiced + `112` silent redirects).
- **Status:** applied on `arena/94c041de-universal-modder`; `voices.csv` (`6,762` rows), `intent_audit.{csv,md}` (`213` events), all three VO packs, `InGameFolder.7z`, `README.md`, `voice_lines_vox/REFERENCE.md`, and tests updated and green.


### D179 — VO routing moves off the removed slot mapping onto trusted event ids and cut-line pools

- **Decided:** 2026-12-19, the owner after D178: "do routing migration for VO mod. Previously it used bad slot even id. Only use trusted event id and intent gloss from intent audit and Heister Voice IDs." · `arena/b3935d4f-universal-modder`
- **Decision:**
  1. **Routing events come only from the trusted sheet claims.** Every event-facing surface reads
     `event_ids` (and the derived `intent_gloss`) — the wording `tools/audit_intents.py` joins
     against `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv` — and never the
     removed `slot_event_ids` mapping: `stream._manifest_events`, the Vorbis-hybrid redirect
     events, `takes.events` / `load_pool_events` (now the union of a pool's `event_ids` claims),
     `wwise.cited_events` (282 → 280 cited events; `dsp_stop_all` and `s32x_sin` were
     slot-name-only), `trace_events.hash_to_names`, and `tools/build_stream_tables.py` (the
     `event_ids` column, one per id).
  2. **A take pool is one line's interchangeable recordings: `pool_key = group_id (Rust) |
     cut_line | event_ids`.** Grouping by the trusted event alone was measured and rejected:
     it fragments a line's recordings across event cells (Hila 130 pools / 22 gapped / 24
     take-conflicting / 44 round-robin failures against cut-first 86 / 0 / 0 / 1; Hoxton
     126 / 13 / 3 / 46 against 82 / 13 / 0 / 1) and shrinks five hybrid OGG groups (dozer 7 → 5
     takes, shield/sniper 5 → 3, taser 5 → 3, cloaker 5 → 2). Cut-first keeps all 13 hybrid
     groups' take sets identical to the shipped pack and leaves only the two pools that merged
     two old slots (`Camera.`, `This way.`) off round-robin — both re-dealt below. The key never
     carries an event name: where an event is needed, the row's `event_ids` is read directly.
  3. **The table is relabelled, never re-cut.** 27 gapped pools / 169 `take_index` cells are
     renumbered rank-by-old-take (Hoxton regular + Hoxton mission; Hila and the Hila mission are
     identity), which preserves every id's take → clip pairing. The two merged pools are
     re-dealt round-robin in sorted-id order (45 ids re-paired within the same line — no audio
     file added, dropped or crossed to another wording), then `tools/build_voices_db.py`
     refreshes the derived cells.
  4. **The scoped `f48x_any` redirect retargets from `g16` to the pool `Hang tight.`** — the
     same 14 rows and 4 takes the old slot named, so `mira_move_hold` still plays one random
     take of that line, now keyed by what the clip says.
  5. **The build gate lifts with the review.** `build_vo_mod.require_routing_migration()` is
     removed: routing now derives only from the trusted `event_ids` / `intent_gloss`, so packs
     may rebuild.
- **Held to:** the suite's pool/take/round-robin/redirect expectations restated against cut-line
  pools, `make green`'s independent rebuilds of every tracked archive, and
  `tools/audit_intents.py --check` / `tools/build_voices_db.py --check` still clean.
- **Status:** applied on `arena/b3935d4f-universal-modder`; `voices.csv` (169 relabelled take
  cells, 45 re-dealt ids), the VO builders, the build gate, the tests, `README.md`,
  `voice_lines_vox/REFERENCE.md` and this entry updated; packs rebuilt.

### D180 — voices.csv stores only what cannot be computed: 31 columns become 23

- **Decided:** 2026-12-19, the owner on the merge-candidate analysis ("Ignore previous history. And don't mind slight changes in punctuation", then "I want intent_gloss to stay, but agree with everything else, implement it"). · `arena/38aea085-universal-modder`
- **Decision:**
  1. **Eight columns retire; each is a pure function of the 23 that stay.** `whisper_line` merges
     into `en` — the two were byte-identical on all 6,685 rows where `whisper_line` was set, and
     `en = whisper_line or cut_line` held on all 6,762 rows, so `en` already holds the merge (the
     77 cut-line fallbacks included). `line` (→ `ledger.line_of`), `vorbis` (→ `ledger.is_vorbis`,
     true on exactly the 76 `fallback (Vorbis hybrid…)` rows), `duration_s` (→
     `ledger.duration_of`: `t_end - t_start`), `fmt` (→ the shape of `ref`: a `.7z` archive is
     `pcm`, a take folder is `mp3`), and `source` (→ `ledger.source_of`) become read-time
     helpers. `intent_gloss` stays a stored derived cell — the owner's one exception — still
     refreshed and `--check`ed by `tools/build_voices_db.py`.
  2. **The BeardLib names derive from `group_id` + `take_index`.** `sound_id`/`ogg_name` become
     `ledger.sound_id_of` / `ogg_name_of` / `beardlib_names`: a pool's `<sound>` name is its
     `group_id`, suffixed `_<take_index>` when the pool holds several takes and bare when it holds
     one recording (49 of the 50 single-take pools). The one naming exception the shipped Geralt
     pack carries — `geralt_mission_swat_van_1` / `mission_swat_van_1.ogg`, a singleton that keeps
     its index — is pinned in `ledger.INDEXED_SINGLETONS`; `tests/test_vo_table.py` compares the
     derived names against the tracked `main.xml` and Ogg list, so the derivation cannot drift
     from the bytes heard in game.
  3. **The small inconsistencies are normalized away, not preserved** ("don't mind slight
     changes"): the 40 rows whose stored `duration_s` carried the ASR-segment length rather than
     the trim window now read the window (within 30 ms on every row), and the 900 take rows whose
     blank `fmt` contradicted their `.mp3` filename lose the empty cell entirely — a take file's
     format is its extension. This continues D176's direction: the table keeps the audio
     evidence, the ids and the routes, and nothing that another column computes.
- **Held to:** `tools/vo/ledger.py --check`, `tools/build_voices_db.py --check`,
  `tools/audit_intents.py --check`, `tools/check_voice_lines.py`, the VO pytest suites (including
  the shipped-manifest/`main.xml` byte comparisons), and `make -sC tools/pd2-las green` — all 11
  stages, with 8 of 8 tracked archives rebuilding byte-identically, so no pack changed.
- **Status:** applied on `arena/38aea085-universal-modder`; `voices.csv` (31 → 23 columns; no
  kept cell changed), `tools/vo/ledger.py` and its consumers, `tools/build_voices_db.py`, the VO
  tests, `README.md`, `voice_lines_vox/REFERENCE.md` and this entry updated.

### D181 — take files are named <slug>.<take>.<ext>, derived from the line

- **Decided:** 2026-12-19, the owner on the rename menu ("Give me ideas how to rename all
  files in references/voice", then "`<slot>` is fake though", then "Just `<slug>.<take>` =
  `следуй-за-мной.1.mp3`"). · `arena/38aea085-universal-modder`
- **Decision:**
  1. **The name is the line and the take number, and nothing else.** Every take file in
     `references/voice/{Miranda,Geralt,Arivus}/` is now `<slug>.<take>.<ext>`: `slug` is
     `clip_text` run through `ledger.slugify` (lowercase, whitespace to `-`, punctuation
     dropped, native script kept) and `<take>` numbers that line's recordings 1..N within
     the folder (`move.this_way.1.Следуй-за-мной.mp3` → `следуй-за-мной.1.mp3`,
     `unmapped.1.Hold-position.mp3` → `hold-position.1.mp3`). The old
     `<slot>.<take_index>.<text>.<ext>` carried two fakes the owner called out: the slot
     labels are session lore — 104 of them served several pools at once, and 16 names were
     duplicated across both Russian folders — and the filename number disagreed with the
     row's `take_index` on 459 rows (`take_index` is renumbered per pool by
     `pack_slots.renumber()`). A name now stores only what the table cannot compute: which
     recording of the line it is. `tests/test_voice_files.py` pins the derivation and the
     1..N numbering.
  2. **The one fact the fake slots did carry moves into data.** D179's rule — mission-batch
     clips kept in the shared tables never claim a shared pool — was implemented by parsing
     `mission.*` filename slots in `takes.load_pool_events`. The batch is now declared in
     `vo.pack_slots.MISSION_POOLS` (heister → pool keys), the pattern `MOVES` and
     `INDEXED_SINGLETONS` already set; the fixture that pinned the rule by filename keeps
     passing unchanged because it names the real pool "The drill is done!".
  3. **Everything keyed on the old names followed.** All 4,435 `source_file` cells, the 3
     `pack_slots.MOVES` keys, the pinned source sets in the VO tests (`test_vo_schema`'s
     mission-batch check now pins the batch's 51 line slugs instead of name prefixes), and
     the naming contract in `voice_lines_vox/REFERENCE.md`. The four archives whose
     manifests record source names (the Hila/Arivus/Geralt VO packs + `InGameFolder`)
     rebuilt with new bytes; audio bytes are untouched — the 14 Arivus `.wav` files keep
     their extension, per "just `<slug>.<take>`". Earlier entries in this log quote
     pre-D181 names.
- **Held to:** `tools/check_voice_lines.py`, `tools/check_decisions_index.py`, the VO pytest
  suites (shipped-manifest/`main.xml` byte comparisons and the new take-name pin), and
  `make -sC tools/pd2-las green`.
- **Status:** applied on `arena/38aea085-universal-modder`; 740 take files renamed,
  `voices.csv`, `tools/vo/{ledger,takes,pack_slots}.py`, the VO tests, `README.md`,
  `voice_lines_vox/REFERENCE.md`, and this entry updated; 4 tracked archives rebuilt.
