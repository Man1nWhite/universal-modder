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
  multi-event) take the claim shape their same-text twins agree on — and
  §10, the bank-graph fills: 483 empty mission claim cells whose own bank's
  event graph names their event (single-event; MISTAKEN_MAPPINGS.md §10).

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

#: §10 — same-bank graph fills: empty claim cells the row's own bank's event
#: graph reaches (`robbers_mission_gen` plays each id; single-event each —
#: MISTAKEN_MAPPINGS.md §10). The 1,039 cross-bank `char_sydney` candidates
#: are NOT here: their own bank is unarchived and the claim would be
#: unverifiable.
_GRAPH_FILL_FIX: dict[str, str] = {
    "660867": "v24",
    "984077": "v24",
    "1953027": "p32",
    "2542655": "v31",
    "2618065": "p40",
    "4018141": "v30",
    "7435370": "p24",
    "7557898": "v12",
    "7814114": "v07",
    "8643428": "v09",
    "9486485": "v44",
    "10647265": "p31",
    "10748783": "v32",
    "10854415": "v11",
    "11986447": "v04",
    "12858760": "v45",
    "13130952": "v06",
    "13484245": "v27",
    "15488488": "v01",
    "17226061": "v55",
    "18418199": "v33",
    "18596831": "v57",
    "19043865": "v46",
    "19264059": "v06",
    "19479919": "v03",
    "21349270": "v15",
    "21576727": "v47",
    "22267504": "p24",
    "22788702": "v41",
    "23455717": "v41",
    "23566089": "v07",
    "23664044": "v01",
    "23768400": "v22",
    "24467269": "v10",
    "26770668": "p32",
    "27257467": "v21",
    "28168823": "v43",
    "29283599": "p21",
    "30895440": "v12",
    "31025691": "v09",
    "32587244": "v36",
    "33959751": "v58",
    "34777366": "v44",
    "36096794": "p21",
    "39533804": "v21",
    "40900970": "v15",
    "41003304": "v46",
    "41667154": "p24",
    "41826661": "v20",
    "41988566": "v55",
    "43552547": "p32",
    "43942360": "p36",
    "45248921": "p21",
    "45973528": "v19",
    "46750186": "v25",
    "49431503": "p27",
    "50153542": "v06",
    "50631027": "v12",
    "50717804": "v32",
    "51411112": "v09",
    "51478909": "v28",
    "51784426": "v24",
    "53358089": "p41",
    "53957272": "p42",
    "54390839": "p21",
    "55392443": "v11",
    "55751618": "v33",
    "55826860": "v28",
    "56468595": "p31",
    "58002812": "p27",
    "58657596": "v19",
    "61493965": "v58",
    "61773173": "v50",
    "62060943": "p24",
    "63784460": "v04",
    "64092405": "p42",
    "65135982": "v12",
    "66886243": "v16",
    "67615634": "v01",
    "68078233": "v05",
    "69070856": "v55",
    "69136068": "v54",
    "70840208": "p21",
    "71667675": "v05",
    "72175999": "v48",
    "72455094": "p47",
    "73207574": "v05",
    "73698305": "v22",
    "73790858": "v51",
    "73843825": "v15",
    "75542569": "v09",
    "75799291": "p47",
    "76423818": "p32",
    "76742872": "v03",
    "81537449": "v45",
    "81870945": "v46",
    "83662900": "v20",
    "84598757": "p28",
    "84902763": "v52",
    "85847096": "v16",
    "86795703": "p37",
    "87311280": "v34",
    "88156799": "v28",
    "88362990": "v11",
    "88489460": "v35",
    "88535966": "v40",
    "89031264": "p28",
    "89497667": "v09",
    "89706456": "p24",
    "91254172": "p32",
    "92335975": "p47",
    "92604587": "p38",
    "92967321": "v01",
    "94391077": "p33",
    "94654404": "v05",
    "94997189": "v43",
    "95724184": "p40",
    "96180625": "v11",
    "98259585": "v04",
    "98375774": "v51",
    "99357137": "v58",
    "100805500": "v33",
    "101512343": "v09",
    "104768461": "p31",
    "105737798": "v45",
    "106417892": "v18",
    "107016523": "p24",
    "107436378": "v13",
    "107675725": "v10",
    "107936322": "v12",
    "108276469": "v21",
    "108648825": "v10",
    "108724544": "v01",
    "110046264": "p24",
    "110539869": "v04",
    "110575243": "v11",
    "110749395": "p32",
    "110859130": "v01",
    "111249069": "v05",
    "112837405": "p27",
    "118703791": "p31",
    "119312929": "p31",
    "120780016": "v16",
    "121689154": "v14",
    "121719874": "p38",
    "122248416": "p24",
    "126170640": "v30",
    "128054717": "p21",
    "129744754": "v04",
    "130073722": "v05",
    "131166859": "p28",
    "131297136": "p28",
    "132622703": "p31",
    "134813528": "v42",
    "139138180": "p21",
    "144326457": "v38",
    "144627998": "p21",
    "144808071": "p35",
    "145545968": "v01",
    "145925722": "v57",
    "146465649": "p24",
    "146635287": "p31",
    "148638408": "v48",
    "148878540": "p31",
    "151270691": "v18",
    "151727062": "v01",
    "153169670": "v07",
    "155196695": "v03",
    "156672563": "v11",
    "156702996": "v38",
    "156802350": "v38",
    "157961752": "v18",
    "159304800": "p37",
    "161605096": "v03",
    "161755246": "v36",
    "162624301": "p35",
    "162794301": "v46",
    "168601739": "v14",
    "169353615": "v06",
    "170713875": "v37",
    "172792584": "v04",
    "173283267": "v55",
    "173390905": "v50",
    "173728794": "v49",
    "174062179": "v01",
    "175460328": "v04",
    "177804249": "v20",
    "179721608": "v57",
    "180037354": "v45",
    "181526091": "v29",
    "183991559": "v35",
    "184574456": "p24",
    "187007655": "v31",
    "187379951": "p31",
    "188135428": "v09",
    "191968936": "v50",
    "195271793": "v06",
    "197239303": "v56",
    "199115130": "p41",
    "199390429": "v06",
    "200985270": "v40",
    "202397844": "p21",
    "202597063": "v46",
    "202854749": "v03",
    "203181224": "v17",
    "204093405": "v12",
    "204612321": "v10",
    "205531674": "p47",
    "205826858": "v18",
    "206206451": "v43",
    "207026515": "v19",
    "210028784": "v29",
    "211946421": "v56",
    "214045319": "v39",
    "214736687": "v50",
    "215301967": "p47",
    "217387678": "v55",
    "217821459": "p24",
    "218177576": "v26",
    "219159989": "v01",
    "219992069": "v01",
    "221703642": "v24",
    "222954621": "v03",
    "223503450": "v04",
    "223654799": "v09",
    "224006008": "p21",
    "224634132": "v45",
    "225715862": "p34",
    "231873419": "v53",
    "232269557": "v05",
    "233648734": "v09",
    "234135640": "p31",
    "235188731": "v54",
    "235925274": "p24",
    "237414087": "p32",
    "238231034": "p21",
    "238679178": "p31",
    "241560039": "v54",
    "242149895": "v18",
    "246895975": "v13",
    "248402534": "p05",
    "248647078": "p31",
    "248894614": "v36",
    "248954136": "p24",
    "252087656": "v23",
    "254369340": "p04",
    "256246912": "v04",
    "257160944": "v01",
    "257504945": "v12",
    "257791022": "p24",
    "259210516": "v15",
    "260762900": "p41",
    "260920072": "p21",
    "261083412": "v16",
    "262716030": "v03",
    "263252960": "v09",
    "263514516": "v01",
    "264035371": "v04",
    "267725146": "v53",
    "267774570": "p24",
    "268367310": "v01",
    "269368700": "v39",
    "270522745": "v27",
    "274578548": "p05",
    "274927553": "p27",
    "275384213": "v42",
    "275460767": "p41",
    "276097198": "v34",
    "276830807": "p32",
    "276928109": "v08",
    "280361059": "v13",
    "285703904": "v20",
    "286033435": "v31",
    "288267128": "p24",
    "288343118": "p27",
    "291388602": "p04",
    "291877690": "v47",
    "294297553": "v04",
    "294900691": "v07",
    "300842634": "v53",
    "303466181": "v20",
    "304647962": "v25",
    "304868545": "p27",
    "304914884": "p24",
    "308615139": "v26",
    "308981511": "v58",
    "309656225": "v23",
    "309758786": "p33",
    "309809327": "v09",
    "313809521": "v04",
    "315497661": "p27",
    "315821860": "v13",
    "317294930": "v12",
    "318233758": "v56",
    "318433592": "p28",
    "318722994": "p05",
    "321283580": "v50",
    "322444782": "p24",
    "323130701": "v08",
    "325362077": "v49",
    "326287921": "v06",
    "326693873": "v18",
    "327278773": "p42",
    "327313898": "v06",
    "329498376": "v01",
    "330686137": "v51",
    "331478300": "v09",
    "336435307": "v10",
    "339213697": "p05",
    "340155973": "v09",
    "341444529": "p24",
    "342456520": "p42",
    "343648231": "v30",
    "343759118": "v17",
    "344186881": "v09",
    "344877329": "v09",
    "347971179": "v45",
    "348260809": "v04",
    "349265705": "v28",
    "350417171": "p41",
    "352009110": "p32",
    "355706162": "v42",
    "361576457": "p32",
    "363749263": "v12",
    "364691831": "v01",
    "365706190": "v08",
    "366060585": "p46",
    "368436819": "v53",
    "369119860": "p39",
    "371276595": "p31",
    "374501696": "p27",
    "376533852": "v22",
    "377531520": "v40",
    "378938337": "p05",
    "383182744": "p24",
    "386292232": "v22",
    "386928550": "v35",
    "387665441": "p47",
    "387792174": "v09",
    "387902556": "v07",
    "389125667": "v29",
    "390110236": "v55",
    "392437428": "p31",
    "392644670": "v23",
    "393309057": "p05",
    "394900412": "p39",
    "397357827": "v46",
    "397624356": "v06",
    "399808734": "v15",
    "401483442": "p42",
    "402891999": "p21",
    "402955944": "v16",
    "403289080": "p24",
    "403809065": "v52",
    "404391400": "p28",
    "406333997": "v03",
    "410639428": "v12",
    "412105573": "v05",
    "414663066": "p32",
    "414676319": "p34",
    "415998431": "v27",
    "416072163": "v05",
    "418456371": "v39",
    "420468924": "v25",
    "423610058": "p27",
    "425117882": "v03",
    "433004083": "p04",
    "437533517": "v32",
    "438282054": "p31",
    "438313021": "v22",
    "439877806": "v09",
    "444195778": "v05",
    "445525143": "v27",
    "445628966": "v08",
    "447649775": "v01",
    "454854247": "v13",
    "456911536": "v23",
    "463479531": "v27",
    "464497624": "v50",
    "465506212": "p28",
    "465533503": "v03",
    "473170294": "v52",
    "476554976": "v10",
    "477912774": "v25",
    "478946514": "v26",
    "479544500": "v07",
    "483480988": "v03",
    "484100309": "v08",
    "485232720": "v51",
    "485372726": "p32",
    "486689681": "v01",
    "498890165": "v14",
    "499711217": "p24",
    "502101568": "v44",
    "503715184": "v41",
    "505921956": "v09",
    "516579947": "p24",
    "519336198": "v06",
    "519361092": "p42",
    "524289465": "v05",
    "525122037": "p24",
    "526571077": "p24",
    "530927651": "p24",
    "536767897": "v01",
    "541455677": "p24",
    "543299349": "v27",
    "546303548": "p32",
    "546620503": "p36",
    "554999969": "v18",
    "562143903": "v03",
    "565586898": "v52",
    "566119621": "v20",
    "570850072": "v13",
    "571948200": "v06",
    "574705422": "v15",
    "579280065": "v54",
    "580507468": "v37",
    "581849155": "v21",
    "588893819": "v10",
    "589152118": "v07",
    "589801600": "v06",
    "591401651": "v04",
    "591583148": "v05",
    "593202690": "v12",
    "594865523": "p41",
    "596702828": "v01",
    "598041468": "p21",
    "603803621": "v12",
    "611691729": "v03",
    "612558409": "v09",
    "615668533": "p32",
    "619543602": "p46",
    "627999346": "v09",
    "632919654": "p33",
    "634598482": "v06",
    "639214030": "v08",
    "642056076": "v10",
    "646266841": "v05",
    "655901962": "p27",
    "657505002": "p32",
    "657591487": "v14",
    "658377782": "v09",
    "665456319": "v01",
    "674018339": "p47",
    "674831935": "v26",
    "684639969": "v09",
    "684709038": "v18",
    "689360313": "v01",
    "693734562": "v56",
    "697451864": "p32",
    "706057917": "v09",
    "711698670": "v36",
    "726255546": "v01",
    "731485122": "v27",
    "733847495": "v14",
    "738920793": "v08",
    "739454717": "v13",
    "754588355": "v03",
    "759075224": "p32",
    "768444072": "p32",
    "769440597": "p32",
    "774908892": "v14",
    "777854998": "v07",
    "783065564": "v16",
    "802759044": "p32",
    "807662804": "v06",
    "810403242": "p27",
    "819014126": "v57",
    "825619540": "v01",
    "830007036": "p31",
    "836718046": "p05",
    "840368235": "v08",
    "840770116": "v13",
    "850523955": "v19",
    "857644717": "p04",
    "873392666": "v09",
    "897530670": "v04",
    "933531306": "v03",
    "933679249": "v01",
    "938433541": "v11",
    "944113688": "p27",
    "950212904": "v03",
    "984921731": "v50",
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
    hits = {"§1": 0, "§2": 0, "§3A": 0, "§3B": 0, "§7": 0, "§8": 0, "§9": 0, "§10": 0}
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
        # §10 — empty claim cells the row's own bank's graph reaches.
        if row.get("kind") == "id" and sid8 in _GRAPH_FILL_FIX \
                and not (row.get("event_ids") or "").strip():
            row["event_ids"] = _GRAPH_FILL_FIX[sid8]
            hits["§10"] += 1
    want = {"§1": 1, "§2": 1, "§3A": 106, "§3B": 7, "§7": 94, "§8": 18, "§9": 105,
            "§10": 483}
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
