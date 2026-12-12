#!/usr/bin/env python3
"""Build the Arivus (White) Russian VO pack over Old Hoxton (rb5).

Sources (references/voice/):
  - ARIVUS VOICE (PAYDAY 2).zip
  - Arivus 2026.12.12.7z

Output:
  dist/Arivus/Arivus_VO_over_Old_Hoxton.zip
"""
from __future__ import annotations

import csv, io, os, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'tools/pd2-las')]

from vo import beardlib, ledger
from vo.config import BeardlibMod

# Source archives (from origin/main references/voice)
ZIP_ARCHIVE = ROOT / 'references/voice/ARIVUS VOICE (PAYDAY 2).zip'
SEVENZ_ARCHIVE = ROOT / 'references/voice/Arivus 2026.12.12.7z'

# The 7z is not in our working tree (it's on origin/main). Use the temp copies.
# For a reproducible build script, prefer references/voice if present.
if not ZIP_ARCHIVE.is_file():
    ZIP_ARCHIVE = Path('/tmp/arivus_archives/ARIVUS VOICE (PAYDAY 2).zip')
if not SEVENZ_ARCHIVE.is_file():
    SEVENZ_ARCHIVE = Path('/tmp/arivus_archives/Arivus 2026.12.12.7z')

# We'll build from a merged source: extract both archives into one temp zip
# containing all source MP3s/WAVs, and reference them by basename.
# But beardlib builder reads from a single source_zip. Easier to build a merged source zip.

import py7zr

def collect_sources():
    """Return {basename: bytes} from both archives."""
    sources = {}
    # ZIP
    with zipfile.ZipFile(ZIP_ARCHIVE) as z:
        for name in z.namelist():
            if name.endswith('/'): continue
            base = Path(name).name
            sources[base] = z.read(name)
    # 7z
    with py7zr.SevenZipFile(SEVENZ_ARCHIVE, 'r') as z7:
        names = [e.filename for e in z7.list() if not e.is_directory]
        tmpdir = Path(tempfile.mkdtemp())
        z7.extract(targets=names, path=str(tmpdir))
        for name in names:
            base = Path(name).name
            p = tmpdir / name
            if p.is_file():
                sources[base] = p.read_bytes()
    return sources

sources = collect_sources()
print(f'sources: {len(sources)} files')

# Clip mapping: (slot, kind, take_index, source_file, t_start, t_end, cut_line, clip_text, sound_id, group_id, ogg_name, event_ids)
# event_ids come from the canonical slot map (rb5 = Old Hoxton, same events as other heisters)
PREFIX = 'rb5'

# (slot, kind, take_index, source_file, t_start, t_end, cut_line, clip_text, event_ids)
TAKES = [
    # --- ZIP: slot-named takes ---
    ('ammo.low', 'slot', 1, 'Arivus-ammo.low.mp3', 0.05, 99.0, 'Need ammo.', 'Нужны патроны!', 'g81x_plu'),
    ('civ.down', 'slot', 1, 'Arivus-civ.down.mp3', 0.05, 99.0, 'Get down!', 'На землю!', 'f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin'),
    ('civ.down', 'slot', 2, 'Arivus-civ.down (2).mp3', 0.05, 99.0, 'Get down!', 'Лежать!', 'f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin'),
    ('civ.watch', 'slot', 1, 'Arivus-White-2026-12-12-12-24-[calling-out-concentrated]-следите-за-ними.mp3', 0.05, 99.0, 'Watch the civilians.', 'Следите за ними!', 'g27'),
    ('civ.watch', 'slot', 2, 'Arivus-White-2026-12-12-12-24-[calling-out-concentrated]-следите-за-ними(1).mp3', 0.05, 99.0, 'Watch the civilians.', 'Следите за ними!', 'g27'),
    ('drop.ammo', 'slot', 1, 'Arivus-drop.ammo.mp3', 0.05, 99.0, 'Ammo here.', 'Патроны здесь!', 's01x_plu'),
    ('drop.ammo', 'slot', 2, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]патроны-здесь.mp3', 0.05, 99.0, 'Ammo here.', 'Патроны здесь!', 's01x_plu'),
    ('drop.ammo', 'slot', 3, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]патроны-здесь(1).mp3', 0.05, 99.0, 'Ammo here.', 'Патроны здесь!', 's01x_plu'),
    ('kill.cloaker', 'slot', 1, 'Arivus-kill.cloaker.mp3', 0.05, 99.0, 'Cloaker down.', 'Клокер убран!', 'g33x_any'),
    ('kill.cloaker', 'slot', 2, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Клокера!.mp3', 0.05, 99.0, 'Cloaker down.', 'Убрал клокера!', 'g33x_any'),
    ('kill.cloaker', 'slot', 3, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Клокера!(1).mp3', 0.05, 99.0, 'Cloaker down.', 'Убрал клокера!', 'g33x_any'),
    ('kill.dozer', 'slot', 1, 'Arivus-kill.dozer.mp3', 0.05, 99.0, 'Dozer down.', 'Бульдозер убран!', 'g30x_any'),
    ('kill.dozer', 'slot', 2, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Бульдозера!.mp3', 0.05, 99.0, 'Dozer down.', 'Убрал бульдозера!', 'g30x_any'),
    ('kill.dozer', 'slot', 3, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Бульдозера!(1).mp3', 0.05, 99.0, 'Dozer down.', 'Убрал бульдозера!', 'g30x_any'),
    ('kill.medic', 'slot', 1, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Медика!.mp3', 0.05, 99.0, 'Medic down.', 'Убрал медика!', 'g36x_any'),
    ('kill.medic', 'slot', 2, 'Arivus-White-2026-12-12-12-31-[calling-out-concentrated]Убрал-Медика!(1).mp3', 0.05, 99.0, 'Medic down.', 'Убрал медика!', 'g36x_any'),
    ('kill.shield', 'slot', 1, 'Arivus-kill.shield.mp3', 0.05, 99.0, 'Shield down.', 'Щитовик убран!', 'g31x_any'),
    ('kill.shield', 'slot', 2, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Щитовика!.mp3', 0.05, 99.0, 'Shield down.', 'Убрал щитовика!', 'g31x_any'),
    ('kill.shield', 'slot', 3, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Щитовика!(1).mp3', 0.05, 99.0, 'Shield down.', 'Убрал щитовика!', 'g31x_any'),
    ('kill.sniper', 'slot', 1, 'Arivus-kill.sniper.mp3', 0.05, 99.0, 'Sniper down.', 'Снайпер убран!', 'g35x_any'),
    ('kill.sniper', 'slot', 2, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Снайпера!.mp3', 0.05, 99.0, 'Sniper down.', 'Убрал снайпера!', 'g35x_any'),
    ('kill.sniper', 'slot', 3, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Снайпера!(1).mp3', 0.05, 99.0, 'Sniper down.', 'Убрал снайпера!', 'g35x_any'),
    ('kill.taser', 'slot', 1, 'Arivus-kill.taser.mp3', 0.05, 99.0, 'Taser down.', 'Тейзер убран!', 'g32x_any'),
    ('kill.taser', 'slot', 2, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Тейзера!.mp3', 0.05, 99.0, 'Taser down.', 'Убрал тейзера!', 'g32x_any'),
    ('kill.taser', 'slot', 3, 'Arivus-White-2026-12-12-12-32-[calling-out-concentrated]Убрал-Тейзера!(1).mp3', 0.05, 99.0, 'Taser down.', 'Убрал тейзера!', 'g32x_any'),
    ('mark.cloaker', 'slot', 1, 'Arivus-mark.cloaker.mp3', 0.05, 99.0, 'Cloaker!', 'Клокер!', 'f33x_any|f33y_any'),
    ('mark.cloaker', 'slot', 2, 'Arivus-White-2026-12-12-12-34-[calling-out-concentrated]Клокер!.mp3', 0.05, 99.0, 'Cloaker!', 'Клокер!', 'f33x_any|f33y_any'),
    ('mark.cloaker', 'slot', 3, 'Arivus-White-2026-12-12-12-34-[calling-out-concentrated]Клокер!(1).mp3', 0.05, 99.0, 'Cloaker!', 'Клокер!', 'f33x_any|f33y_any'),
    ('mark.dozer', 'slot', 1, 'Arivus-mark.dozer.mp3', 0.05, 99.0, 'Dozer!', 'Бульдозер!', 'f30x_any|f30y_any'),
    ('mark.dozer', 'slot', 2, 'Arivus-White-2026-12-12-12-34-[calling-out-concentrated]Бульдозер!.mp3', 0.05, 99.0, 'Dozer!', 'Бульдозер!', 'f30x_any|f30y_any'),
    ('mark.dozer', 'slot', 3, 'Arivus-White-2026-12-12-12-34-[calling-out-concentrated]Бульдозер!(1).mp3', 0.05, 99.0, 'Dozer!', 'Бульдозер!', 'f30x_any|f30y_any'),
    ('mark.guard', 'slot', 1, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]охрана.mp3', 0.05, 99.0, 'Guard.', 'Охрана.', 'f37_any'),
    ('mark.medic', 'slot', 1, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Медик!.mp3', 0.05, 99.0, 'Medic!', 'Медик!', 'f47x_any'),
    ('mark.medic', 'slot', 2, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Медик!(1).mp3', 0.05, 99.0, 'Medic!', 'Медик!', 'f47x_any'),
    ('mark.shield', 'slot', 1, 'Arivus-mark.shield.mp3', 0.05, 99.0, 'Shield!', 'Щит!', 'f31x_any|f31y_any'),
    ('mark.sniper', 'slot', 1, 'Arivus-mark.sniper.mp3', 0.05, 99.0, 'Sniper!', 'Снайпер!', 'f34x_any|f34y_any'),
    ('mark.taser', 'slot', 1, 'Arivus-mark.taser.mp3', 0.05, 99.0, 'Taser!', 'Тейзер!', 'f32x_any|f32y_any'),
    ('mark.taser', 'slot', 2, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Тейзер!.mp3', 0.05, 99.0, 'Taser!', 'Тейзер!', 'f32x_any|f32y_any'),
    ('mark.taser', 'slot', 3, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Тейзер!(1).mp3', 0.05, 99.0, 'Taser!', 'Тейзер!', 'f32x_any|f32y_any'),
    ('mark.turret', 'slot', 1, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Вражеская-турель!.mp3', 0.05, 99.0, 'Turret!', 'Вражеская турель!', 'f44x_any'),
    ('mark.turret', 'slot', 2, 'Arivus-White-2026-12-12-12-35-[calling-out-concentrated]Вражеская-турель!(1).mp3', 0.05, 99.0, 'Turret!', 'Вражеская турель!', 'f44x_any'),
    ('mark.turret', 'slot', 3, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]турель-здесь.mp3', 0.05, 99.0, 'Turret!', 'Турель здесь!', 'f44x_any'),
    ('mark.turret', 'slot', 4, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]турель-здесь(1).mp3', 0.05, 99.0, 'Turret!', 'Турель здесь!', 'f44x_any'),
    ('nade.grenade', 'slot', 1, 'Arivus-nade.grenade.mp3', 0.05, 99.0, 'Grenade!', 'Граната!', 'g43'),
    ('nade.smoke', 'slot', 1, 'Arivus-nade.smoke.mp3', 0.05, 99.0, 'Smoke!', 'Дым!', 'g40x_any'),
    ('nade.tear', 'slot', 1, 'Arivus-nade.tear.mp3', 0.05, 99.0, 'Tear gas!', 'Газ!', 'g42x_any'),

    # --- 7z: descriptive takes ---
    ('assault.incoming', 'slot', 1, 'Arivus-White-2026-12-12-17-11-[concentrated]SWAT-приехал!.mp3', 0.05, 99.0, 'Cops incoming.', 'SWAT приехал!', 'p22|g70|p05'),
    ('assault.incoming', 'slot', 2, 'Arivus-White-2026-12-12-17-11-[concentrated]SWAT-приехал!(1).mp3', 0.05, 99.0, 'Cops incoming.', 'SWAT приехал!', 'p22|g70|p05'),
    ('assault.incoming', 'slot', 3, 'Arivus-White-2026-12-12-12-18-[calling-out-concentrated]“Пошла-жара!”.mp3', 0.05, 99.0, 'Cops incoming.', 'Пошла жара!', 'p22|g70|p05'),
    ('assault.incoming', 'slot', 4, 'Arivus-White-2026-12-12-12-18-[calling-out-concentrated]“Пошла-жара!”(1).mp3', 0.05, 99.0, 'Cops incoming.', 'Пошла жара!', 'p22|g70|p05'),
    ('assault.retreat', 'slot', 1, 'Arivus-White-2026-12-12-17-07-[concentrated]-Они-отступают!.mp3', 0.05, 99.0, 'They are pulling back.', 'Они отступают!', 'p24'),
    ('assault.retreat', 'slot', 2, 'Arivus-White-2026-12-12-17-08-[concentrated]-Они-отступают!.mp3', 0.05, 99.0, 'They are pulling back.', 'Они отступают!', 'p24'),
    ('call_teammate.hey_you', 'slot', 1, 'Arivus-White-2026-12-12-12-19-[calling-out-concentrated]Эй.mp3', 0.05, 99.0, 'Hey!', 'Эй!', 'whistling_attention|f41_any|f38_any|f21a_sin|f21c_sin|f21b_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin|f21ac_sin|f21aa_sin'),
    ('call_teammate.hey_you', 'slot', 2, 'Arivus-White-2026-12-12-12-19-[calling-out-concentrated]Эй(1).mp3', 0.05, 99.0, 'Hey!', 'Эй!', 'whistling_attention|f41_any|f38_any|f21a_sin|f21c_sin|f21b_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin|f21ac_sin|f21aa_sin'),
    ('call_teammate.hila', 'slot', 1, 'Arivus-White-2026-12-12-12-18-[calling-out-concentrated]“Миранда!”.mp3', 0.05, 99.0, 'Hila!', 'Миранда!', 'f21ab_sin'),
    ('caution.watch', 'slot', 1, 'Arivus-White-2026-12-12-12-23-[calling-out-concentrated]-Копы-в-вентиляции.mp3', 0.05, 99.0, 'Watch out.', 'Копы в вентиляции!', 'g10'),
    ('civ.dontmove', 'slot', 1, 'Arivus-White-2026-12-12-17-08-[concentrated]-Не-двигайся!.mp3', 0.05, 99.0, "Don't move.", 'Не двигайся!', 'f03b_any'),
    ('civ.dontmove', 'slot', 2, 'Arivus-White-2026-12-12-17-08-[concentrated]-Не-двигайся!(1).mp3', 0.05, 99.0, "Don't move.", 'Не двигайся!', 'f03b_any'),
    ('civ.dontmove', 'slot', 3, 'Arivus-White-2026-12-12-12-23-[calling-out-concentrated]-И-не-двигайся!.mp3', 0.05, 99.0, "Don't move.", 'И не двигайся!', 'f03b_any'),
    ('civ.dontmove', 'slot', 4, 'Arivus-White-2026-12-12-12-23-[calling-out-concentrated]-И-не-двигайся!(1).mp3', 0.05, 99.0, "Don't move.", 'И не двигайся!', 'f03b_any'),
    ('civ.down', 'slot', 3, 'Arivus-White-2026-12-12-12-27-[calling-out-concentrated]На-землю!.mp3', 0.05, 99.0, 'Get down!', 'На землю!', 'f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin'),
    ('civ.down', 'slot', 4, 'Arivus-White-2026-12-12-12-27-[calling-out-concentrated]На-землю!(1).mp3', 0.05, 99.0, 'Get down!', 'На землю!', 'f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin'),
    ('civ.ties', 'slot', 1, 'Arivus-White-2026-12-12-12-24-[calling-out-concentrated]-надо-связать-их.mp3', 0.05, 99.0, 'Tie them.', 'Надо связать их.', 'g26'),
    ('civ.ties', 'slot', 2, 'Arivus-White-2026-12-12-12-24-[calling-out-concentrated]-надо-связать-их(1).mp3', 0.05, 99.0, 'Tie them.', 'Надо связать их.', 'g26'),
    ('cop.cuffs', 'slot', 1, 'Arivus-White-2026-12-12-12-24-[calling-out-concentrated]-в-наручники!.mp3', 0.05, 99.0, 'Cuffs. Now.', 'В наручники!', 'l03x_sin|l03x_plu'),
    ('cop.hands', 'slot', 1, 'Arivus-White-2026-12-12-12-25-[calling-out-concentrated]бросай-оружие!.mp3', 0.05, 99.0, 'Hands up!', 'Бросай оружие!', 'l01x_sin|l01x_plu'),
    ('cop.hands', 'slot', 2, 'Arivus-White-2026-12-12-12-25-[calling-out-concentrated]бросай-оружие!(1).mp3', 0.05, 99.0, 'Hands up!', 'Бросай оружие!', 'l01x_sin|l01x_plu'),
    ('cop.hands', 'slot', 3, 'Arivus-White-2026-12-12-12-26-[calling-out-concentrated]-Бросай-оружие!.mp3', 0.05, 99.0, 'Hands up!', 'Бросай оружие!', 'l01x_sin|l01x_plu'),
    ('cop.hands', 'slot', 4, 'Arivus-White-2026-12-12-12-26-[calling-out-concentrated]-Бросай-оружие!(1).mp3', 0.05, 99.0, 'Hands up!', 'Бросай оружие!', 'l01x_sin|l01x_plu'),
    ('curse.shit', 'slot', 1, 'Arivus-White-2026-12-12-12-28-[calling-out-concentrated]вот-блин!.mp3', 0.05, 99.0, 'Damn it.', 'Вот блин!', 'g29|g60'),
    ('downed.want_fight', 'slot', 1, 'Arivus-White-2026-12-12-12-28-[calling-out-concentrated]помоги-мне.mp3', 0.05, 99.0, 'Help me!', 'Помоги мне!', 's05a_sin'),
    ('drop.body', 'slot', 1, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]мешки-здесь.mp3', 0.05, 99.0, 'Body bags here.', 'Мешки здесь!', 's13'),
    ('drop.body', 'slot', 2, 'Arivus-White-2026-12-12-12-29-[calling-out-concentrated]мешки-здесь(1).mp3', 0.05, 99.0, 'Body bags here.', 'Мешки здесь!', 's13'),
    ('drop.medic', 'slot', 1, 'Arivus-White-2026-12-12-12-28-[calling-out-concentrated]мед-сумка-здесь.mp3', 0.05, 99.0, 'Medic bag here.', 'Мед-сумка здесь!', 's02x_plu'),
    ('drop.medic', 'slot', 2, 'Arivus-White-2026-12-12-12-28-[calling-out-concentrated]мед-сумка-здесь(1).mp3', 0.05, 99.0, 'Medic bag here.', 'Мед-сумка здесь!', 's02x_plu'),
    ('hurt.medic', 'slot', 1, 'Arivus-White-2026-12-12-12-30-[calling-out-concentrated]меня-ранили.mp3', 0.05, 99.0, 'Need a medic bag.', 'Меня ранили!', 'g80x_plu'),
    ('inspire.faster', 'slot', 1, 'Arivus-White-2026-12-12-12-30-[calling-out-concentrated]быстро-быстро!.mp3', 0.05, 99.0, 'Faster!', 'Быстро, быстро!', 'g18'),
    ('inspire.faster', 'slot', 2, 'Arivus-White-2026-12-12-12-30-[calling-out-concentrated]быстро-быстро!(1).mp3', 0.05, 99.0, 'Faster!', 'Быстро, быстро!', 'g18'),
    ('inspire.get_up', 'slot', 1, 'Arivus-White-2026-12-12-12-40-[concentrated]-ты-выглядишь-плохо,-ещё-раз-не-вы.mp3', 0.05, 99.0, 'Get up!', 'Ты выглядишь плохо, ещё раз не выживешь!', 'f36x_any'),
    ('inspire.get_up', 'slot', 2, 'Arivus-White-2026-12-12-12-40-[concentrated]-ты-выглядишь-плохо,-ещё-раз-не-вы(1).mp3', 0.05, 99.0, 'Get up!', 'Ты выглядишь плохо, ещё раз не выживешь!', 'f36x_any'),
    ('inspire.run', 'slot', 1, 'Arivus-White-2026-12-12-12-30-[calling-out-concentrated]пошел-пошел!.mp3', 0.05, 99.0, 'Run!', 'Пошёл, пошёл!', 'g09'),
    ('loot.secured', 'slot', 1, 'Arivus-White-2026-12-12-12-33-[calling-out-concentrated]Скинул-лут.mp3', 0.05, 99.0, 'Loot secured.', 'Скинул лут.', 'p27|p28'),
    ('loot.secured', 'slot', 2, 'Arivus-White-2026-12-12-12-37-[calling-out-concentrated]Это-всё!.mp3', 0.05, 99.0, "That's all the loot.", 'Это всё!', 'p27|p28'),
    ('mark.camera', 'slot', 1, 'Arivus-White-2026-12-12-12-33-[calling-out-concentrated]камера.mp3', 0.05, 99.0, 'Camera.', 'Камера.', 'f39_any'),
    ('mark.camera', 'slot', 2, 'Arivus-White-2026-12-12-12-33-[calling-out-concentrated]камера(1).mp3', 0.05, 99.0, 'Camera.', 'Камера.', 'f39_any'),
    ('mask.go', 'slot', 1, 'ARIVUSh.wav', 0.05, 99.0, "Let's begin.", 'Я готов!', 'a01x_any|p01'),
    ('move.go', 'slot', 1, 'Arivus-White-2026-12-12-12-36-[calling-out-concentrated]Поехали!.mp3', 0.05, 99.0, "Let's go.", 'Поехали!', 'g13|g17'),
    ('move.hold', 'slot', 1, 'Arivus-White-2026-12-12-17-10-[concentrated]Я-пока-здесь-буду.mp3', 0.05, 99.0, 'Hold this position.', 'Я пока здесь буду.', 'g16'),
    ('move.hold', 'slot', 2, 'Arivus-White-2026-12-12-17-10-[concentrated]Я-пока-здесь-буду(1).mp3', 0.05, 99.0, 'Hold this position.', 'Я пока здесь буду.', 'g16'),
    ('move.this_way', 'slot', 1, 'Arivus-White-2026-12-12-12-38-[calling-out-concentrated]следуй-за-мной!.mp3', 0.05, 99.0, 'This way.', 'Следуй за мной!', 'f41_sin|f41_plu|f40_any'),
    ('move.this_way', 'slot', 2, 'Arivus-White-2026-12-12-12-38-[calling-out-concentrated]следуй-за-мной!(1).mp3', 0.05, 99.0, 'This way.', 'Следуй за мной!', 'f41_sin|f41_plu|f40_any'),
    ('pager.clear', 'slot', 1, 'Arivus-White-2026-12-12-12-39-[calm]-Всё-хорошо,-тут-спокойно.mp3', 0.05, 99.0, 'All clear.', 'Всё хорошо, тут спокойно.', 'dsp_radio_checking_1'),
    ('pager.clear', 'slot', 2, 'Arivus-White-2026-12-12-12-39-[calm]-Всё-хорошо,-тут-спокойно(1).mp3', 0.05, 99.0, 'All clear.', 'Всё хорошо, тут спокойно.', 'dsp_radio_checking_1'),
    ('pager.clear', 'slot', 3, 'Arivus-White-2026-12-12-12-39-[calm]-Всё-хорошо,-тут-спокойно(2).mp3', 0.05, 99.0, 'All clear.', 'Всё хорошо, тут спокойно.', 'dsp_radio_checking_1'),
    ('pager.clear', 'slot', 4, 'Arivus-White-2026-12-12-12-39-[calm]-Всё-хорошо,-тут-спокойно(3).mp3', 0.05, 99.0, 'All clear.', 'Всё хорошо, тут спокойно.', 'dsp_radio_checking_1'),
    ('revive.critical', 'slot', 1, 'Arivus-White-2026-12-12-12-40-[concentrated]-сейчас-подниму.mp3', 0.05, 99.0, 'Stay with me.', 'Сейчас подниму.', 's08x_sin'),
    ('revive.critical', 'slot', 2, 'Arivus-White-2026-12-12-12-40-[concentrated]-сейчас-подниму(1).mp3', 0.05, 99.0, 'Stay with me.', 'Сейчас подниму.', 's08x_sin'),
    ('revived.thanks', 'slot', 1, 'Arivus-White-2026-12-12-12-41-[concentrated]-Спасибо!.mp3', 0.05, 99.0, 'Thank you.', 'Спасибо!', 's05x_sin|s05b_sin'),
    ('revived.thanks', 'slot', 2, 'Arivus-White-2026-12-12-12-41-[concentrated]-Благодарю!.mp3', 0.05, 99.0, 'Thank you.', 'Благодарю!', 's05x_sin|s05b_sin'),
    ('revived.thanks', 'slot', 3, 'Arivus-White-2026-12-12-12-41-[concentrated]-Благодарю!(1).mp3', 0.05, 99.0, 'Thank you.', 'Благодарю!', 's05x_sin|s05b_sin'),
    ('spot.place', 'slot', 1, 'Arivus-White-2026-12-12-12-22-[calling-out-concentrated]-Нашли.mp3', 0.05, 99.0, 'Found it.', 'Нашли!', 'g14|g92|v04'),
    ('spot.place', 'slot', 2, 'Arivus-White-2026-12-12-12-22-[calling-out-concentrated]-Нашли(1).mp3', 0.05, 99.0, 'Found it.', 'Нашли!', 'g14|g92|v04'),
    ('spot.place', 'slot', 3, 'Arivus-White-2026-12-12-12-37-[calling-out-concentrated]Нашел!.mp3', 0.05, 99.0, 'Found it.', 'Нашёл!', 'g14|g92|v04'),
    ('tech.drill_jam', 'slot', 1, 'Arivus-White-2026-12-12-17-09-[concentrated]-дрель-остановилась!.mp3', 0.05, 99.0, 'Drill jammed.', 'Дрель остановилась!', 'd01x_sin|d02x_sin'),
    ('tech.drill_jam', 'slot', 2, 'Arivus-White-2026-12-12-17-10-[concentrated]-дрель-остановилась!.mp3', 0.05, 99.0, 'Drill jammed.', 'Дрель остановилась!', 'd01x_sin|d02x_sin'),
    ('win.generic', 'slot', 1, 'Arivus-White-2026-12-12-15-25-[concentrated]-Вот-так-это-делается!.mp3', 0.05, 99.0, 'Nicely done!', 'Вот так это делается!', 'g24|v08'),
    ('win.generic', 'slot', 2, 'Arivus-White-2026-12-12-15-25-[concentrated]-Вот-так-это-делается!(1).mp3', 0.05, 99.0, 'Nicely done!', 'Вот так это делается!', 'g24|v08'),
    ('win.generic', 'slot', 3, 'Arivus-White-2026-12-12-15-31-[concentrated]-Мы-богаты!.mp3', 0.05, 99.0, 'Nicely done!', 'Мы богаты!', 'g24|v08'),

    # callouts (direct event redirects, no numeric id)
    ('callout.backup', 'callout', 1, 'Arivus-White-2026-12-12-17-10-[concentrated]Я-пока-здесь-буду.mp3', 0.05, 99.0, "I'll wait here as backup.", 'Я пока здесь буду.', 'p32'),
    ('callout.backup', 'callout', 2, 'Arivus-White-2026-12-12-17-10-[concentrated]Я-пока-здесь-буду(1).mp3', 0.05, 99.0, "I'll wait here as backup.", 'Я пока здесь буду.', 'p32'),
    ('callout.computer_done', 'callout', 1, 'Arivus-White-2026-12-12-12-19-[calling-out-concentrated]Компьютер-закончил.mp3', 0.05, 99.0, 'Computer is done.', 'Компьютер закончил.', 'v24'),
    ('callout.crowbar_found', 'callout', 1, 'Arivus-White-2026-12-12-12-20-[calling-out-concentrated]Монтировку-нашел.mp3', 0.05, 99.0, 'Found a crowbar.', 'Монтировку нашёл.', 'v57'),
    ('callout.crowbar_found', 'callout', 2, 'Arivus-White-2026-12-12-12-20-[calling-out-concentrated]Монтировку-нашел(1).mp3', 0.05, 99.0, 'Found a crowbar.', 'Монтировку нашёл.', 'v57'),
    ('callout.done', 'callout', 1, 'Arivus-White-2026-12-12-12-20-[calling-out-concentrated]-Готово.mp3', 0.05, 99.0, "It's done.", 'Готово.', 'g22|v07|v23'),
    ('callout.done', 'callout', 2, 'Arivus-White-2026-12-12-12-20-[calling-out-concentrated]-Готово(1).mp3', 0.05, 99.0, "It's done.", 'Готово.', 'g22|v07|v23'),
    ('callout.door_opened', 'callout', 1, 'Arivus-White-2026-12-12-17-10-[concentrated]-Зашли!.mp3', 0.05, 99.0, "We're in.", 'Зашли!', 'v03'),
    ('callout.door_opened', 'callout', 2, 'Arivus-White-2026-12-12-17-10-[concentrated]-Зашли!(1).mp3', 0.05, 99.0, "We're in.", 'Зашли!', 'v03'),
    ('callout.key_found', 'callout', 1, 'Arivus-White-2026-12-12-12-22-[calling-out-concentrated]-Нашли-карту.mp3', 0.05, 99.0, 'Found a keycard.', 'Нашли карту.', 'v10'),
    ('callout.loot_move', 'callout', 1, 'Arivus-White-2026-12-12-12-22-[calling-out-concentrated]-Тащи-лут.mp3', 0.05, 99.0, "Let's get this loot moving.", 'Тащи лут!', 'v51'),
    ('callout.loot_move', 'callout', 2, 'Arivus-White-2026-12-12-12-22-[calling-out-concentrated]-Тащи-лут(1).mp3', 0.05, 99.0, "Let's get this loot moving.", 'Тащи лут!', 'v51'),
    ('callout.loot_stolen', 'callout', 1, 'Arivus-White-2026-12-12-17-11-[concentrated]Они-забирают-лут!.mp3', 0.05, 99.0, 'Cops are stealing our loot.', 'Они забирают лут!', 'p31'),
    ('callout.loot_stolen', 'callout', 2, 'Arivus-White-2026-12-12-17-11-[concentrated]Они-забирают-лут!(1).mp3', 0.05, 99.0, 'Cops are stealing our loot.', 'Они забирают лут!', 'p31'),
    ('callout.smell', 'callout', 1, 'Arivus-White-2026-12-12-15-25-[concentrated]-ну-и-вонь!.mp3', 0.05, 99.0, 'This place smells bad.', 'Ну и вонь!', 'v53'),
    ('callout.smell', 'callout', 2, 'Arivus-White-2026-12-12-15-25-[concentrated]-ну-и-вонь!(1).mp3', 0.05, 99.0, 'This place smells bad.', 'Ну и вонь!', 'v53'),
    ('callout.smell', 'callout', 3, 'Arivus-White-2026-12-12-17-12-[concentrated]Ну-и-вонь!.mp3', 0.05, 99.0, 'This place smells bad.', 'Ну и вонь!', 'v53'),
    ('callout.vents', 'callout', 1, 'Arivus-White-2026-12-12-12-23-[calling-out-concentrated]-Копы-в-вентиляции.mp3', 0.05, 99.0, 'There are cops in the vents.', 'Копы в вентиляции!', 'v27'),
]

# skip any source not present
missing = []
filtered = []
seen_keys = set()
for t in TAKES:
    slot, kind, take_index, source_file, t_start, t_end, cut_line, clip_text, event_ids = t
    if source_file not in sources:
        missing.append(source_file)
        continue
    key = (slot, take_index, kind)
    if key in seen_keys:
        print('DUP', key)
        continue
    seen_keys.add(key)
    filtered.append(t)
TAKES = filtered
print(f'takes: {len(TAKES)}, missing: {len(missing)}')
for m in missing:
    print('  MISSING:', m)

# Build a merged source zip (beardlib builder takes a single source zip)
merged_zip = Path('/tmp/arivus_merged_sources.zip')
with zipfile.ZipFile(merged_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    needed = {t[3] for t in TAKES}
    for name in sorted(needed):
        # normalize: builder reads by name (member name in zip). We store as basename.
        z.writestr(name, sources[name])
print('merged source:', merged_zip, merged_zip.stat().st_size)

# Now build the ledger rows
all_rows = []
# we need to include all FIELDS
fields = ledger.FIELDS

# assign ogg names and sound ids
group_sizes = {}
for t in TAKES:
    group_sizes[t[0]] = group_sizes.get(t[0], 0) + 1
for slot, kind, take_index, source_file, t_start, t_end, cut_line, clip_text, event_ids in TAKES:
    slot_slug = slot.replace('.', '_')
    group_id = f'arivus_{slot_slug}'
    if group_sizes[slot] == 1:
        sound_id = group_id
        ogg_name = f'{slot_slug}.ogg'
    else:
        sound_id = f'arivus_{slot_slug}_{take_index}'
        ogg_name = f'{slot_slug}_{take_index}.ogg'
    row = {f: '' for f in fields}
    row.update({
        'heister': 'Hoxton',
        'kind': kind,
        'category': slot,
        'cut_line': cut_line,
        'pack_line': clip_text,
        'bank': 'hoxton',  # logical; not used by beardlib builder for routing
        'state': 'shipped (BeardLib)',
        'route': 'beardlib',
        'event_ids': event_ids,
        'prefix': PREFIX,
        'take_index': str(take_index),
        'source_file': source_file,
        'sound_id': sound_id,
        'group_id': group_id,
        'ogg_name': ogg_name,
        'mp3': source_file,
        't_start': str(t_start),
        't_end': str(t_end),
        'clip_text': clip_text,
        'takes_note': 'Arivus Russian VO take (purpose-authored) for Old Hoxton (rb5)',
        'duration_s': '',
        'n_ids': '1',
        'example_id': sound_id,
        'engine': '',
        'archive': 'ARIVUS VOICE (PAYDAY 2).zip + Arivus 2026.12.12.7z',
    })
    all_rows.append(row)

# write temp ledger
ledger_csv = Path('/tmp/big_table_arivus_build.csv')
ledger.write_ledger(ledger_csv, all_rows)
print('ledger rows:', len(all_rows))

# validate
errs = ledger.validate_rows(all_rows, name='arivus')
print('validation errors:', len(errs))
for e in errs[:20]:
    print(' ', e)
if errs:
    sys.exit(1)

# --- build ---
OUT = ROOT / 'dist/Arivus/Arivus_VO_over_Old_Hoxton.zip'
MOD_FOLDER = 'Arivus VO over Old Hoxton'
MOD_NAME = 'Arivus VO over Old Hoxton'
ZIP_EPOCH = (2020, 1, 1, 0, 0, 0)


def render_sound_fix_lua() -> str:
    return r'''-- Arivus VO over Old Hoxton: BeardLib 5.2.0 <Sounds> lifecycle fix.
-- Same four-bug lifecycle fix used by the other BeardLib VO packs.

local function ensure_xaudio()
	if blt and blt.xaudio and blt.xaudio.setup then
		if not blt.xaudio.issetup or not blt.xaudio.issetup() then
			blt.xaudio.setup()
		end
	end
	return XAudio ~= nil
end

local function ensure_mixed_sound_source()
	if not XAudio then
		return false
	end
	if not MixedSoundSource and BeardLib and BeardLib.ModPath then
		local base = BeardLib.ModPath
		local mss_path = (Path and Path.Combine and Path:Combine(base, "Classes/MixedSoundSource.lua"))
			or (base .. "Classes/MixedSoundSource.lua")
		local exists = (FileIO and FileIO.Exists and FileIO:Exists(mss_path))
			or (SystemFS and SystemFS.exists and SystemFS:exists(mss_path))
		if exists then
			dofile(mss_path)
		end
	end
	if MixedSoundSource and not MixedSoundSource._um_stop_patched then
		MixedSoundSource._um_stop_patched = true
		local orig_init = MixedSoundSource.init
		function MixedSoundSource:init(sound_id, queue, engine_source, clbk, cookie)
			orig_init(self, sound_id, queue, engine_source, clbk, cookie)
			if engine_source then
				if engine_source.is_relative and engine_source:is_relative() then
					self:set_relative(true)
				elseif engine_source.get_position then
					local pos = engine_source:get_position()
					if pos then
						self:set_position(pos)
					end
				end
			end
		end
		function MixedSoundSource:stop()
			self._queue = {}
			if not self:is_closed() then
				MixedSoundSource.super.stop(self)
				self:close()
			end
		end
	end
	return MixedSoundSource ~= nil
end

local function spec_key(data)
	return table.concat({
		tostring(data.id or ""),
		tostring(data.prefix or ""),
		tostring(data.prefixes_strict and "1" or "0"),
		tostring(data.full_path or ""),
	}, "\0")
end

local function apply_beardlib_sound_fix()
	if not BeardLib or not BeardLib.Managers or not BeardLib.Managers.Sound then
		return
	end
	local sm = BeardLib.Managers.Sound
	local has_xaudio = ensure_xaudio()
	ensure_mixed_sound_source()
	if has_xaudio then
		sm.Closed = false
	end
	if sm._um_sound_fix_v1 then
		return
	end
	sm._um_sound_fix_v1 = true
	sm._um_persistent_map = sm._um_persistent_map or {}
	sm._um_persistent_list = sm._um_persistent_list or {}
	local orig_add_buffer = sm.AddBuffer
	function sm:AddBuffer(data, force)
		if ensure_xaudio() then
			ensure_mixed_sound_source()
			self.Closed = false
		end
		if type(data) == "table" and data.full_path and not data.unload then
			local k = spec_key(data)
			if data.close_previous then
				for i = #self._um_persistent_list, 1, -1 do
					local prev = self._um_persistent_list[i]
					if prev.id == data.id and self:ComparePrefixes(prev, data.id, data.prefixes) then
						self._um_persistent_map[spec_key(prev)] = nil
						table.remove(self._um_persistent_list, i)
					end
				end
			end
			if not self._um_persistent_map[k] then
				self._um_persistent_map[k] = data
				table.insert(self._um_persistent_list, data)
			else
				self._um_persistent_map[k] = data
			end
		end
		return orig_add_buffer(self, data, force)
	end
	local orig_open = sm.Open
	function sm:Open()
		if ensure_xaudio() then
			ensure_mixed_sound_source()
			self.Closed = false
			for _, spec in ipairs(self._um_persistent_list) do
				if not self:GetLoadedBuffer(spec.id, spec.prefixes, true) then
					if not spec.load_on_play then
						local buffer = XAudio.Buffer:new(spec.full_path)
						buffer.data = spec
						table.insert(self.buffers, buffer)
					else
						table.insert(self.buffers, spec)
					end
					if not self:GetSound(spec.id, spec.prefixes) then
						self:AddSoundID(spec)
					end
				end
			end
			if SoundDevice then
				for _, redirect in ipairs(self.redirects) do
					if redirect.id then
						self:StoreFloat(redirect.id)
					end
				end
			end
		end
		if not self._um_open_hooked and XAudio and SoundSource and Unit then
			self._um_open_hooked = true
			return orig_open(self)
		end
	end
end

apply_beardlib_sound_fix()
'''


def render_mod_txt(num_clips, num_intents, num_events):
    return (
        "{\n"
        f'  "name": "{MOD_NAME}",\n'
        f'  "description": "Arivus (White) Russian voice pack over Old Hoxton (rb5): '
        f'{num_clips} Ogg Vorbis takes across {num_intents} intents ({num_events} bark events), '
        'with BeardLib 5.2.0 XAudio lifecycle fix. Uncovered lines stay vanilla.",\n'
        '  "author": "universal-modder",\n'
        '  "version": "1.0.0",\n'
        '  "blt_version": 2\n'
        "}\n"
    )


def render_readme(num_clips, num_slots, num_events):
    return f"""{MOD_NAME} - PAYDAY 2 Voice Pack
====================================

Replaces Old Hoxton's (`rb5`) combat barks and callouts with Arivus (White) Russian
voice lines while leaving uncovered Hoxton lines as vanilla.

Prerequisites
-------------
  - SuperBLT (provides the `blt.xaudio` OpenAL API)
  - BeardLib 5.x (provides `<Sounds>` event redirection on `prefix="rb5"`)

Install (pick ONE folder - do not install in both at once)
----------------------------------------------------------
  1. Extract `{MOD_FOLDER}` into `PAYDAY 2/assets/mod_overrides/` so that
     `PAYDAY 2/assets/mod_overrides/{MOD_FOLDER}/main.xml` exists.
     (Alternative: `PAYDAY 2/mods/{MOD_FOLDER}/main.xml`.)
  2. Start PAYDAY 2 and play a heist as Old Hoxton (or with Old Hoxton as an AI / co-op teammate).

Coverage ({num_clips} Russian Ogg Vorbis takes across {num_slots} shared bark slots + direct callouts; {num_events} event redirects)
-----------------------------------------------------------------------------------------------------------------------------------
  - Purpose-authored Arivus Russian takes from `ARIVUS VOICE (PAYDAY 2).zip` and
    `Arivus 2026.12.12.7z`.
  - `<random>` selects one member of each multi-take pool per trigger.
  - Uncovered Hoxton lines remain vanilla Hoxton audio.
  - Other heisters are untouched even when posting an event also redirected for Old Hoxton.

Uninstall
---------
Delete `{MOD_FOLDER}` from `assets/mod_overrides/` (or `mods/`).

Build
-----
`python tools/build_arivus_vo_mod.py` (requires the two Arivus source archives in
`references/voice/`).
"""


def render_main_xml(takes):
    groups = {}
    for row in takes:
        groups.setdefault(row["group_id"], []).append(row)
    lines = [
        f'<mod name="{MOD_NAME}" min_lib_ver="3.38" core_class="hooks/beardlib_sound_fix.lua">',
        '\t<Hooks directory="hooks">',
        '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
        "\t</Hooks>",
        '\t<Sounds directory="voicelines">',
    ]
    seen = set()
    for group_id, group_rows in groups.items():
        for row in group_rows:
            lines.append(f'\t\t<sound id="{row["sound_id"]}" path="{row["ogg_name"]}"/>')
        if len(group_rows) > 1:
            lines.append(f'\t\t<random id="{group_id}">')
            for row in group_rows:
                lines.append(f'\t\t\t<sound id="{row["sound_id"]}"/>')
            lines.append('\t\t</random>')
        prefix = group_rows[0]['prefix']
        events = [e for e in group_rows[0]['event_ids'].split('|') if e]
        for ev in events:
            key = (ev, prefix)
            if key in seen:
                raise ValueError(f'duplicate redirect {key}')
            seen.add(key)
            lines.append(f'\t\t<redirect id="{ev}" to="{group_id}" prefix="{prefix}"/>')
    lines.append('\t</Sounds>')
    lines.append('</mod>')
    return '\n'.join(lines) + '\n'


cfg = BeardlibMod(
    name='arivus',
    ledger_csv=ledger_csv,
    takes_csv=ledger_csv,
    out_zip=OUT,
    source_zip=merged_zip,
    zip_encoding='utf-8',
    mod_folder=MOD_FOLDER,
    mod_name=MOD_NAME,
    prefix=PREFIX,
    manifest_name='arivus_hoxton_vo_map.csv',
    zip_epoch=ZIP_EPOCH,
    target_peak_dbfs=-1.0,
    render_main_xml=render_main_xml,
    render_mod_txt=render_mod_txt,
    render_readme=render_readme,
    render_lua=render_sound_fix_lua,
    language='ru',
)

stats = beardlib.build(cfg, out=OUT)
print(stats)

