"""Packs the list of big employers for the page.   pack.py <data/employers> site/data

One row each, largest first: name, type, jobs in words, what that number counts, main site, town, date, how good the source is,
whether the number is rough, whether all the jobs are at the pin, source, note, x, y. The rows count different things, so there is no total.
Walmart, UPS and ADP have no main site: they stay in the list without a position.
"""
import json
import re
import sys
from pathlib import Path

ONE_SITE = re.compile(r'^On site$|building only$|campus only$|plant$|^Weehawken offices$')
DATES = {'Approximate': 'No exact date'}
NOT_FOR_READERS = {'Site will be placed at Terminal C.'}


def pack(row):
    place = [None, None] if row['list_only'] else [round((row['lon'] + 73.95) * 84478), round((row['lat'] - 40.73) * 111049)]
    town = ', '.join(row['address'].split(', ')[-2:]) or None
    note = None if row['note'] in NOT_FOR_READERS else row['note'] or None
    return [row['name'], row['type'], row['jobs_label'], row['counts'], row['site'], town, DATES.get(row['date'], row['date']),
            row['confidence'], row['rough'], bool(ONE_SITE.search(row['counts'])), row['source'], note, *place]


def main(source, out):
    rows = json.loads((source / 'big-employers.json').read_text())
    packed = [pack(row) for row in sorted(rows, key=lambda row: -row['jobs'])]
    (out / 'employers.json').write_text(json.dumps(packed, ensure_ascii=False, separators=(',', ':')))
    print(len(packed), 'employers; all jobs at the pin:', ', '.join(row[0] for row in packed if row[9]))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
