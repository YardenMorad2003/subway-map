"""Fronts of campuses and public buildings (job 149): Columbia, City College, the large hospitals, Fordham, Lehman, Brooklyn College and schools.

The buildings were drawn before (uptown*.py, midtown_east.py, estates.py and others): their shapes and mostly their colours stay. Here the walls that wore one even row of windows get the
order their fronts really have: a foot of granite or limestone, the tall windows of the main floors with their stone trim, an attic above a cornice, piers from foot to roof.
build.py calls fronted() right after fronts_bronx.fronted(), whose recipes are used here.

Where each front comes from: LIST is the materials in the Landmarks Preservation Commission's list of designated buildings; MEM is memory alone, with no photograph at hand that day.
These buildings are well known and much photographed, but nothing here was checked against a picture: take every entry as a careful guess. Widths, heights of floors and exact shades are by eye.
"""
from fronts_east import masonry, curtain, MINE
from fronts_bronx import banded, grid, tinted, PALE, LIME

LIST = "the Landmarks Commission's list of designated buildings"
MEM = 'memory'
STONE, GRANITE, TRIM, SCHIST, WHITE = 'b0a996', '9d948b', 'aaa391', '5f5c57', 'c4c1b5'


def mckim(brick='875c51', bay=3.6, attic=True):
    """Columbia's halls: red brick over a foot of pale granite, tall windows with limestone round them, an attic storey above a limestone cornice."""
    return masonry(brick, bay, None, x=(.29, .71), y=(.14, .84), sill=TRIM, deep=.35, base=(4.6, GRANITE, dict(bay=bay, floor=4.6, x=(.3, .7), y=(.3, .8), deep=.4)), top=(3.8, brick, dict(y=(.22, .72))) if attic else None, cap=(STONE, 1.))


def gothic(wall=SCHIST, trim=WHITE, bay=3.4):
    """Collegiate Gothic: dark rough stone, every window framed in pale stone or terra cotta, a pale coping."""
    return masonry(wall, bay, None, x=(.3, .7), y=(.14, .86), sill=trim, deep=.45, vary=.35, cap=(trim, .8))


def piers(wall, bay=2.3, sill=None, **k):
    """Narrow windows between piers that run from foot to roof."""
    return masonry(wall, bay, None, x=(.3, .7), y=(.06, .94), sill=sill or wall, deep=.5, vary=.3, **k)


C = (MEM, '', "McKim, Mead & White's pattern for the campus: red brick, a foot of pale granite, limestone round the windows, an attic above the cornice: from memory")
COLUMBIA = {n + ', Columbia': (*C, mckim()) for n in ('Hamilton Hall', 'Kent Hall', 'Philosophy Hall', 'Avery Hall', 'Fayerweather Hall', 'Dodge Hall', 'Lewisohn Hall', 'Mathematics Hall', 'Schermerhorn Hall', 'Havemeyer Hall', 'Pulitzer Hall (Journalism)', 'Chandler Hall', 'Pupin Hall')}
COLUMBIA.update({n + ', Columbia': (MEM, '', 'the dormitories follow the halls in red brick and limestone, with smaller windows: from memory', mckim('81625b', 3., attic=False)) for n in ('Furnald Hall', 'Hartley Hall', 'Wallach Hall', 'John Jay Hall', 'Schermerhorn Extension')})
COLUMBIA.update({
    'Milbank Hall, Barnard College': (MEM, '', 'red brick with limestone trim: from memory', mckim('8a6d62', 3.4, attic=False)),
    'Barnard Hall, Barnard College': (MEM, '', 'red brick with limestone trim: from memory', mckim('8a6d62', 3.4, attic=False)),
    'Union Theological Seminary': (LIST + ' (Manhattan schist, limestone)', '', 'windows framed in limestone, widths', gothic('66625c', TRIM)),
    'Union Theological Seminary, north range': (LIST + ' (Manhattan schist, limestone)', '', 'windows framed in limestone, widths', gothic('66625c', TRIM)),
})

G = (LIST + ' (stone and terra cotta, 1897 to 1907)', '', 'dark Manhattan schist with white terra cotta round every opening, as the college is known: the widths')
CCNY = {n + ', City College': (*G, gothic()) for n in ('Compton-Goethals Hall', 'Wingate Hall', 'Baskerville Hall', 'Townsend Harris Hall')}
# Shepard Hall is a Gothic hall, not a house of flats: tall pointed windows in pairs between piers of dark schist, white terra cotta round them and as a line under the roof. The heights and widths are by eye (job of the eleventh helping).
CCNY['Shepard Hall, City College'] = (LIST + ' (stone and terra cotta, 1897 to 1907)', '', 'tall windows in pairs between dark piers, as the hall is known from memory: their number, widths and heights', masonry('4f4c48', 4.8, 7.2, n=2, gap=.3, x=(.27, .73), y=(.12, .8), sill=WHITE, glass='2b3035', deep=.6, gloss=.15, shine=.1, base=(3.6, '56534e', dict(bay=4.4, floor=3.6, x=(.32, .68), y=(.3, .78), deep=.5, glass='2b3035')), cap=(WHITE, .7)))

HOSPITALS = {
    'NewYork-Presbyterian Weill Cornell': (MEM, '', 'the New York Hospital of 1932: pale grey brick, narrow windows between piers that run from foot to roof and end in pointed arches: from memory', piers('b1aea5', sill='9c9990')),
    'New York Hospital / Weill Cornell, York Avenue wings (1300 York)': (MEM, '', 'pale grey brick, narrow windows between upright piers: from memory', piers('b1aea5', sill='9c9990')),
    'New York Hospital, 540 East 68th Street wing': (MEM, '', 'pale grey brick, narrow windows between upright piers: from memory', piers('b1aea5', sill='9c9990')),
    'Bellevue Hospital, the old wards (462 First Avenue)': (MEM, '', "McKim, Mead & White's wards: red brick over a granite foot, limestone trim: from memory", mckim('6e4d42', 3.2, attic=False)),
    'Bellevue Psychiatric Hospital (400 East 30th Street)': (MEM, '', 'red brick over a stone foot, limestone trim and bands: from memory', mckim('6e4d42', 3.2, attic=False)),
    'Bellevue Hospital': (MEM, '', 'the block of 1973: a pale grid with a deep square window in each field: from memory', grid('a39c90', 2.6, y=(.25, .78))),
    'Presbyterian Building (Columbia-Presbyterian)': (MEM, '', 'the medical center of 1928: tan brick in tall plain shafts, single windows, a stone foot: from memory', masonry('9d8f76', 2.7, None, x=(.3, .7), y=(.24, .8), sill='8c7f69', base=(5., PALE), cap=('aca28e', 1.))),
    'Columbia-Presbyterian, Broadway wing': (MEM, '', 'tan brick in tall plain shafts, single windows: from memory', masonry('9d8f76', 2.7, None, x=(.3, .7), y=(.24, .8), sill='8c7f69', base=(5., PALE), cap=('aca28e', 1.))),
    'Columbia-Presbyterian, 168th Street corner': (MEM, '', 'tan brick in tall plain shafts, single windows: from memory', masonry('9d8f76', 2.7, None, x=(.3, .7), y=(.24, .8), sill='8c7f69', base=(5., PALE), cap=('aca28e', 1.))),
}

F = (MEM, '', 'Collegiate Gothic of the 1920s and 30s in grey fieldstone with limestone round the windows: from memory')
FORDHAM = {n + ', Fordham University': (*F, gothic('7a7a75', TRIM)) for n in ('Keating Hall', 'Duane Library', 'Dealy Hall', 'Hughes Hall', 'Larkin Hall', 'Freeman Hall', 'Loyola Hall')}
FORDHAM.update({n + ', Lehman College': (MEM, '', 'Tudor Gothic of the 1930s in grey fieldstone with limestone trim: from memory', gothic('7a7a75', TRIM)) for n in ('Old Gym', 'Music Building')})

SCHOOLS = {
    'Brooklyn College library': (MEM, '', 'Georgian: red brick, white stone trim, a white tower with a gilded cupola: from memory', mckim('8f665a', 3.4, attic=False)),
    'Wadleigh School': (LIST + ' (red brick, limestone, terra cotta)', '', 'the tint, widths', masonry('84594c', None, None, sill=TRIM, base=(4.8, STONE), cap=(STONE, 1.))),
}

# second step (job 149): more halls and public buildings that wore the stock pattern
BUFF = '9c8c74'
K = (MEM, '', 'the hospital of the 1930s: red brick with bands and trim of limestone: from memory')
B = (LIST + ' (the library beside them is of yellow Roman brick and limestone)', '', "that this hall is one of McKim, Mead & White's of yellow brick with limestone trim; which hall is which was not checked")
MORE = {
    **{f'Kings County Hospital ({i})': (*K, mckim('7d5448', 3.2, attic=False)) for i in (1, 2, 3)},
    **{n + ', Fordham University': (*F, gothic('7a7a75', TRIM)) for n in ('Thebaud Hall', 'Collins Hall', 'Finlay Hall', 'Rose Hill Gymnasium')},
    **{n + ', Bronx Community College': (*B, mckim(BUFF, 3.4, attic=False)) for n in ('Gould Hall', 'Hall beside Gould Hall', 'Guggenheim Hall', 'Sage Hall')},
    **{n + ', Bronx Community College': (MEM, '', "Marcel Breuer's halls of the 1960s: pale concrete, a deep window in each field: from memory", grid('a39f96', 2.4)) for n in ('Colston Hall', 'Carl Polowczyk Hall')},
    'Erasmus Hall High School (911 Flatbush Avenue)': (LIST + ' (Collegiate Gothic, buff brick, limestone, terra cotta)', '', 'the tint, widths', gothic(BUFF, TRIM, 3.6)),
    'Morris High School (1110 Boston Road)': (LIST + ' (Collegiate Gothic, buff brick, limestone, terra cotta)', '', 'the tint, widths', gothic(BUFF, TRIM, 3.6)),
    'DeWitt Clinton High School': (MEM, '', 'the school of 1929: red brick with limestone trim: from memory', mckim('7d564b', 3.5, attic=False)),
    'George Washington High School (549 Audubon Avenue)': (MEM, '', 'Georgian: red brick, a white portico and trim, a white cupola: from memory', mckim('865d51', 3.6, attic=False)),
    'Bronx County Courthouse': (LIST + ' (limestone, 1931 to 1933)', '', 'windows in upright strips between limestone piers, a foot of darker granite: from memory', piers('aea798', 2.6, sill='6f7472', base=(5., '8f8a86'), cap=('aea798', 1.2))),
}

# The last job of the night: best-known buildings of Newark, Staten Island and the Bronx that still had a front by type. No photo was looked at: all from memory, numbers, widths and shades by eye.
M2 = (MEM, '')
LATE = {
    'Newark Penn Station': (*M2, 'pale limestone, tall windows of the waiting room between piers: from memory', piers('b5ad9c', 4.2, sill='6a6f70', base=(4.5, 'a39c8d'), cap=('b5ad9c', 1.))),
    'Hahne & Co.': (*M2, 'the old department store: red-brown brick, wide windows, show windows at the foot, limestone lines: from memory', masonry('6c493f', 5., None, n=2, gap=.25, x=(.14, .86), y=(.2, .84), sill=TRIM, deep=.4, base=(5., TRIM, dict(bay=5., floor=5., x=(.08, .92), y=(.08, .86), deep=.6)), cap=(TRIM, 1.))),
    'Military Park Building': (*M2, 'an office tower of the 1920s: buff brick over a limestone foot, single windows: from memory', masonry('a08c72', 2.6, None, x=(.3, .7), y=(.22, .8), sill=TRIM, deep=.35, base=(8., TRIM, dict(bay=5.2, floor=4., x=(.2, .8), y=(.12, .86))), cap=(TRIM, 1.2))),
    'Federal courthouse and post office, Newark': (*M2, 'limestone, tall windows between piers above a plain foot: from memory', piers('b3ac9d', 3.6, sill='6c7070', base=(4.5, 'a8a192'), cap=('b3ac9d', 1.2))),
    'Rodino Federal Building': (*M2, 'a slab of the 1960s: a pale concrete grid with a deep window in every field: from memory', grid('b4afa4', 1.9)),
    '80 Park Plaza': (*M2, 'pale precast bands and dark ribbons of glass: from memory', banded('b9b4a8', glass='2c3338', y=(.38, .9), bay=1.5)),
    'One Gateway Center': (*M2, 'dark bronze glass in a dark frame, upright lines: from memory', curtain('3a3632', '2e2b28', 1.5, None, y=(.3, .96), spandrel='33302c', shine=.3, gloss=.85)),
    'Two Gateway Center': (*M2, 'dark glass in a dark frame, like its neighbour: from memory', curtain('3a3836', '2e2c2a', 1.5, None, y=(.3, .96), spandrel='33312e', shine=.3, gloss=.85)),
}

LATE.update({
    'One Newark Center': (*M2, 'red granite with level bands of dark glass: from memory', banded('8a5f55', glass='2d3338', y=(.34, .9), bay=1.5)),
    'Newark Legal Center': (*M2, 'pale stone and bands of grey glass: from memory', banded('b0aa9e', glass='39444a', y=(.3, .9), bay=1.5)),
    'Prudential Center': (*M2, 'the arena: red brick, tall glass between piers: from memory', piers('7d5143', 4., sill='7d5143', glass='3a474e')),
    'New Jersey Performing Arts Center': (*M2, 'red brick with wide fields of glass: from memory', masonry('84584a', 4.5, None, x=(.12, .88), y=(.12, .88), sill='84584a', glass='3b484f', deep=.4)),
    'Staten Island Borough Hall': (*M2, 'red brick with limestone round the windows and a limestone foot: from memory', masonry('7f5549', 3.4, None, x=(.3, .7), y=(.16, .84), sill=TRIM, deep=.4, base=(4.5, TRIM, dict(bay=3.4, floor=4.5, x=(.3, .7), y=(.2, .8))), cap=(TRIM, 1.))),
    'Staten Island Courthouse': (*M2, 'limestone, tall windows between piers: from memory', piers('b4ad9e', 3.4, sill='6c7070', cap=('b4ad9e', 1.2))),
    'St. George Ferry Terminal': (*M2, 'walls of glass in a pale frame, as rebuilt in 2005: from memory', curtain('52626a', 'b5b6b2', 2.4, None, y=(.14, .96), spandrel='9fa3a2', shine=.3, gloss=.85)),
})

LATE.update({
    'Bronx County Hall of Justice': (*M2, 'the courthouse of 2007: a long wall of pale, slightly green glass in a light frame: from memory', curtain('6b7f84', 'b9bcb8', 1.6, None, y=(.08, .97), spandrel='8e9c9d', shine=.35, gloss=.9)),
    'Bronx High School of Science': (*M2, 'a school of the 1950s: buff brick and long level windows: from memory', banded('a8926f', y=(.36, .84), bay=1.8)),
    'BronxCare Hospital Center (1650 Grand Concourse)': (*M2, 'buff brick, plain single windows: from memory', masonry('a48e70', 3., None, x=(.3, .7), y=(.26, .78), sill=TRIM, deep=.3)),
    '1775 Grand Concourse (telephone building)': (*M2, 'a telephone building: buff brick with upright strips of windows between piers, a limestone foot: from memory', piers('9c8566', 2.8, sill='6e6a60', base=(5., TRIM))),
    '52nd Police Precinct Station House': (LIST + ' (red brick, 1904 to 1906)', '', 'red brick with wide eaves, single windows: widths', masonry('7c4f42', 3.2, None, x=(.3, .7), y=(.2, .8), sill='8e7a68', deep=.4)),
    '41st Police Precinct Station House ("Fort Apache")': (*M2, 'a station house like a small Renaissance palace: pale stone foot, buff brick above, a strong cornice: from memory', masonry('a3906f', 3.2, None, x=(.3, .7), y=(.18, .82), sill=TRIM, deep=.4, base=(4.5, TRIM, dict(bay=3.2, floor=4.5, x=(.3, .7), y=(.2, .8))), cap=(TRIM, 1.))),
})

TABLE = {**COLUMBIA, **CCNY, **HOSPITALS, **FORDHAM, **SCHOOLS, **MORE, **LATE}


def fronted(all_):
    """Called by build.py after fronts_bronx.fronted(). A name that is not there is told, not passed over."""
    by = {b.name: b for b in all_}; n = 0
    for name, (_, _, _, make) in TABLE.items():
        if name not in by: print('fronts_campus: not found:', name); continue
        make(by[name]); by[name].thrifty = False; n += 1
    print(n, 'fronts on campuses and public buildings,', len(MINE), 'styles with those of fronts_east and fronts_bronx')


def notes(): return '\n'.join(f'- **{name}**. From: {a}.' + (f' Seen: {seen}.' if seen else '') + f' Guessed: {guess}.' for name, (a, seen, guess, _) in TABLE.items())


def buildings(): return []


if __name__ == '__main__': print(notes())
