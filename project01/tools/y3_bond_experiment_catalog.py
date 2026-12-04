"""Prepare a standalone Y3 table draft from the approved workbook sheet."""

import argparse
import json
from pathlib import Path
import uuid

from openpyxl import load_workbook


SHEET = '新增效果'
TABLE_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, 'project01/y3/bond-experiment-v1/catalog'))
OUTPUT = Path(__file__).resolve().parents[1] / 'docs/design/data/y3-bond-experiment-catalog.json'
GROUPS = {
    '属性': (*range(1, 14), 28, 35, 36, 37, 38),
    '波次与发奖': (14, 15, 16, 18, 22),
    '报价价格': (17, 25, 26),
    '即时货币': (19, 20, 21),
    '英雄招募': (23, 24, 27, 30, 31, 32, 33, 34),
    '羁绊补选': (29,),
    '战斗事件': tuple(range(40, 47)),
}
GROUP = {key: group for group, ids in GROUPS.items() for key in ids}
EXPECTED_IDS = set(range(1, 47)) - {39}


def build_catalog(source_rows):
    rows = [['key', '效果', '持续时间', '接入类别', '工作表行'],
            ['int', 'string', 'string', 'string', 'int']]
    seen = set()
    for source_index, (key, effect, duration) in enumerate(source_rows, 2):
        if key is None and effect is None and duration is None:
            continue
        if type(key) is not int or key not in GROUP or key in seen:
            raise ValueError(f'{SHEET} row {source_index}: unexpected or duplicate card ID {key!r}')
        if not isinstance(effect, str) or not effect.strip():
            raise ValueError(f'{SHEET} row {source_index}: missing effect')
        if duration not in (None, '永久'):
            raise ValueError(f'{SHEET} row {source_index}: unknown duration {duration!r}')
        seen.add(key)
        rows.append([str(key), effect, duration if duration is not None else '', GROUP[key], str(source_index)])
    if seen != EXPECTED_IDS:
        raise ValueError(f'Incomplete catalog: missing IDs {sorted(EXPECTED_IDS - seen)}')
    return {'column_width': {}, 'table_type': 0, 'tid': TABLE_ID,
            'table_data': {'column_desc': {}, 'data': rows, 'key': [0]}}


def workbook_catalog(path):
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        sheet = book[SHEET]
        if next(sheet.iter_rows(max_row=1, max_col=3, values_only=True)) != ('id', '效果', '持续时间'):
            raise ValueError(f'{SHEET}: workbook columns differ from the designed source')
        return build_catalog(sheet.iter_rows(min_row=2, max_col=3, values_only=True))
    finally:
        book.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('workbook', type=Path)
    cli.add_argument('--write-draft', action='store_true', help='write the workspace draft only')
    args = cli.parse_args()
    catalog = workbook_catalog(args.workbook)
    if args.write_draft:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Wrote {len(EXPECTED_IDS)} source rows to {OUTPUT}; did not install any Y3 assets.')
    elif json.loads(OUTPUT.read_bytes()) != catalog:
        raise SystemExit('Draft does not match the workbook.')
    else:
        print(f'{len(EXPECTED_IDS)} rows match workbook values, including blank durations.')


if __name__ == '__main__':
    main()
