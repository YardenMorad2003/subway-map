"""Job 202: the houses one sees most above 59th Street that still wore a front by type (Fifth and Park Avenue, Central Park South and West, Washington Heights, the Bronx) get a front of their own.

The rows are in fronts_avenue_rows.py, written exactly as those of fronts_north_rows.py, and fronts_north.py draws them: floors, the stone floors at the foot, bands, a cornice, the wall's material, on the sides that look onto a street.
Each was looked at on the city's tax photograph of the 1980s (a small video still; looked at, never kept): from it come the tone of the wall, how many floors the stone foot has, courses and the cornice.
The number of floors is the city's record. Made up: the number of windows side by side (as many as fit), their widths, the exact shades. front(all_) in build.py runs right after that of fronts_north.
"""
import fronts_north
import fronts_north_rows
from fronts_avenue_rows import ROWS
from fronts_avenue_more import ROWS as MORE   # job 261: the Bronx, Upper Manhattan, Staten Island


def front(all_):
    keep = fronts_north_rows.ROWS; fronts_north_rows.ROWS = ROWS + MORE
    try: fronts_north.front(all_)
    finally: fronts_north_rows.ROWS = keep


def buildings(): return []


if __name__ == '__main__': print('\n'.join(f'- **{r[0]}**. Seen: {r[5]}. Guessed: {r[6]}.' for r in ROWS + MORE))
