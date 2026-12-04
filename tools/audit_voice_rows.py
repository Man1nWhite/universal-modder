#!/usr/bin/env python3
"""Check CSV row shapes and workbook/CSV equality, not semantic or audio correctness."""
import csv
import sys
from pathlib import Path

import openpyxl

VOX = Path(__file__).resolve().parents[1] / 'voice_lines_vox'


def main():
    failed = False
    for path in sorted(VOX.rglob('*.csv')):
        with path.open(encoding='utf-8', newline='') as f:
            reader = csv.reader(f, strict=True)
            header = next(reader)
            count = bad = 0
            for row in reader:
                count += 1
                bad += len(row) != len(header)
        print(f'{path.relative_to(VOX)}: {count} rows, {bad} wrong-width rows')
        failed |= bool(bad)

    wb = openpyxl.load_workbook(VOX / 'vo_master.xlsx', read_only=True, data_only=True)
    try:
        for sheet in wb:
            if sheet.title == 'transcripts':
                path = VOX / 'shared/transcripts.csv'
            elif sheet.title == 'miranda_transcripts':
                path = VOX / 'packs/hila_miranda/source_transcripts.csv'
            else:
                path = VOX / 'vo_master' / (sheet.title.lower() + '.csv')
            with path.open(encoding='utf-8', newline='') as f:
                rows = list(csv.reader(f, strict=True))
            excel = [['' if x is None else str(x) for x in row]
                     for row in sheet.iter_rows(values_only=True)]
            different = sum(a != b for a, b in zip(rows, excel)) + abs(len(rows) - len(excel))
            print(f'workbook {sheet.title}: {different} differing rows (including header)')
            failed |= bool(different)
    finally:
        wb.close()
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
