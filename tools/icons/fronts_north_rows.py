"""The rows for fronts_north.py: what each front is made of. `facts` says what is on record and where (LP = the Landmarks Preservation Commission's designation report of that number), `guessed` what is not.
Nothing here is measured from a photograph. Colours are the named materials in the tones of WALLS; widths of windows are the same for all."""
P = 'LP 2547, text and photograph: '
BAYS = 'number of bays'
ROWS = [
    # Central Park West
    ('The Century', {'e': 'w*', 'sn': 'w*'}, 19, 'tan', '2 cream | band brown | 19 . | 99 .',
     'LP 1517: 30 floors, a base of 19 and two towers; tan brick with bands of light brown brick between the windows, a stone base of one and two floors in ochre, wide casement windows', 'number of bays', dict(trim='brown')),
    ('The Majestic', {'e': 'w*', 'sn': 'w*'}, 19, 'yellow', '3 sooty | band sooty | 19 . | 99 .',
     'LP 1518: 31 floors, a base of 19; yellow brick from the fourth floor up, stone below; windows of three panes, single ones under and in the towers', 'number of bays'),
    ('The San Remo', {'e': '3 6 1 6 1 6 3', 's': 19, 'n': 16}, 17, 'tan', '3 lime | band lime | 17 . | cornice terra | 99 .',
     'LP 1519: 26 bays on Central Park West as 1-1-1-6-1-6-1-6-1-1-1, 19 on 74th Street, 16 on 75th; 17 floors and towers of ten more, five bays wide; three floors of rusticated limestone, light brick above, terra cotta trim', 'the cornice band'),
    ('The Beresford', {'e': '3 3 5 3 3 5 3 4', 's': '1*', 'n': '1*'}, 22, 'buff', '3 lime | band lime | 9 . | band terra | 13 . | band terra | 22 . | 99 terra',
     'LP 1520: 29 bays on Central Park West in groups of 3-3-5-3-3-5-3-4; buff brick on three floors of limestone; terra cotta courses above the 9th, 12th and 13th floor; setbacks from the 14th', 'bays on 81st and 82nd Street'),
    ('The Eldorado', {'e': '1*', 'sn': '1*'}, 17, 'tan', '3 yellow | band yellow | 17 . | 99 .',
     'LP 1521: a base of 17 floors and towers of 12 more, six bays wide; tan brick trimmed with light brown brick, three floors of yellow cast stone at the foot', 'number of bays', dict(trim='brown')),
    # Broadway and West End Avenue
    ('The Ansonia', {'esnw': '1*'}, 17, 'cream', '3 lime | band lime | 14 . | cornice lime | 99 keep',
     'LP 0285: three floors of rusticated limestone, courses of limestone above them and at the top, a convex mansard roof of three floors, corner towers', 'number of bays, the pale colour of the upper walls'),
    ('The Apthorp', {'esnw': '1*'}, 12, 'lime', '3 lime | band sooty | 10 . | band sooty | 12 . | cornice sooty',
     'LP 0288: twelve floors of limestone: a rusticated base of three floors, a smooth middle, two floors with pilasters and arched windows under a bold cornice', 'number of bays', dict(tall=(.18, .84))),
    ('The Belnord', {'esnw': '1*'}, 13, 'cream', '3 lime | band lime | 12 . | band lime | 13 terra | cornice lime',
     'LP 0289: twelve floors of brick and limestone round a court, decorated panels between the attic windows, a heavy cornice', 'number of bays, the shade of the brick, how high the limestone goes'),
    ('The Normandy (140 Riverside Drive)', {'w': 'w*', 'sn': 'w*'}, 18, 'buff', '2 sooty | band lime | 18 . | 99 .',
     'LP 1568: 18 floors, a penthouse and two towers; two floors of grey-beige limestone with level grooves, a broad stone course below the third floor, beige brick, casement windows in bays between flat brick pilasters', 'number of bays'),
    # Harlem
    ('Hotel Theresa', {'e': '1*', 'sn': '1*'}, 13, 'white', '1 shop white | band white | 3 marble | 9 . | 13 marble | cornice white',
     'LP 1843: 13 floors of white brick and white terra cotta: shops on the ground floor, two floors of ornament above, brick from the second to the ninth floor, the four top floors mostly terra cotta', 'number of bays; its bay windows are not drawn'),
    ('Graham Court', {'wsn': '1*'}, 8, 'buff', '2 lime | band lime | 7 . | band terra | 8 terra | cornice lime',
     'LP 1254: eight floors round a court: two floors of rusticated limestone, brick above, a terra cotta course over the seventh floor, a top floor of arched windows and terra cotta panels, a projecting cornice', 'number of bays, the shade of the brick'),
    ('409 Edgecombe Avenue', {'e': '1*', 'sn': '1*'}, 13, 'brown', '3 lime | band lime | 12 . | band terra | 13 terra',
     'LP 1861: 13 floors of red-brown brick with stone and terra cotta; ornament up to the fourth floor and arched window heads on the thirteenth', 'number of bays, the height of the stone base'),
    ('555 Edgecombe Avenue', {'e': '1*', 'sn': '1*'}, 14, 'yellow', '2 granite | 12 . | band terra | 14 cream',
     'LP 1862: seen from Edgecombe Avenue 14 floors; a granite base of one and a half floors, a terra cotta course over the tenth floor of the count on record and a crown of two floors in light and dark patterned brick; beige and pale yellow brick', 'number of bays'),
    # Park Avenue, 79th to 91st Street. P: the Park Avenue Historic District report (LP 2547), the building's entry and the report's photograph of it
    ('1100 Park Avenue', {'e': '1*', 's': '1*'}, 18, 'dark', '3 cream | band cream | 99 .', P + '18 floors, dark brick, three floors of sandstone at the foot, a scalloped cornice above them', BAYS),
    ('1111 Park Avenue', {'w': 'q 1* q', 'n': 'q 1* q'}, 14, 'red', '2 lime | band lime | 3 . | band lime | 11 . | band lime | 14 . | cornice lime', P + '14 floors in three parts (3, 8, 3), red brick, the two lowest floors limestone, quoins at the corners, a cornice', BAYS),
    ('1125 Park Avenue', {'w': 'q 1* q', 's': 'q 1* q'}, 14, 'dark', '1 lime | band lime | 3 . | band lime | 12 . | band lime | 14 . | cornice lime', P + '14 floors in three parts (3, 9, 2), dark red brick, limestone course above the ground floor, quoins, a cornice', BAYS),
    ('1070 Park Avenue', {'e': 'q 1* q', 'n': 'q 1* q'}, 15, 'dark', '2 lime | band lime | 99 .', P + '15 floors, dark red brick with stone quoins, a stone base', BAYS + ', the base taken as two floors from the photograph'),
    ('1095 Park Avenue', {'w': '1*', 'n': '1*'}, 18, 'dark', '2 lime | 4 . | band lime | 14 . | 99 .', P + '18 floors in three parts (4, 10, 4), dark red brick, limestone on the two lowest floors, a limestone course below the fifth', BAYS),
    ('983 Park Avenue', {'w': '1*', 's': '1*'}, 14, 'red', '2 lime | 3 . | band lime | 12 . | band lime | 14 . | cornice lime', P + '14 floors, red tapestry brick, a limestone base of two floors, a moulded course above the third', BAYS),
    ('1120 Park Avenue', {'e': '1 d 1*', 's': '1*'}, 20, 'red', '3 . | band terra | 14 . | band terra | 99 .', P + '20 floors in three parts (3, 11, 6) with setbacks, red brick, a terra cotta cornice above the third floor, windows single and in groups of two or three', 'where the groups stand'),
    ('1000 Park Avenue', {'e': '1*', 's': '1*'}, 13, 'brown', '2 . | band terra | 11 . | band terra | 13 . | cornice terra', P + '13 floors of brown brick with Gothic terra cotta; courses at the second, third and eleventh floor', BAYS),
    ('941 Park Avenue', {'w': 'q 1* q', 's': 'q 1* q'}, 14, 'brown', '2 lime | band lime | 12 . | band lime | 14 . | cornice lime', P + '14 floors, brown tapestry brick above two floors of limestone, quoins and twisted pilasters at the corners', BAYS),
    ('911 Park Avenue', {'w': 'q 1* q', 'n': 'q 1* q'}, 14, 'red', '2 lime | band lime | 12 . | band lime | 14 . | cornice lime', P + '14 floors, red tapestry brick on a rusticated limestone base, quoins, a heavy cornice', BAYS + ', the base taken as two floors from the photograph'),
    ('1088 Park Avenue', {'e': '1*', 'sn': '1*'}, 15, '7d7568', '3 lime | band lime | 14 . | band lime | 15 . | cornice bronze', P + '15 floors in three parts (3, 11, 1): three floors of limestone, grey-brown brick, a dark cornice', BAYS),
    ('975 Park Avenue', {'w': 'q 1* q', 'n': 'q 1* q'}, 15, 'red', '2 lime | band terra | 13 . | band terra | 15 . | cornice terra', P + '15 floors, red tapestry brick, two floors of limestone under a terra cotta cornice, terra cotta quoins, arched windows on the 15th floor', BAYS, dict(quoin='terra')),
    ('1040 Park Avenue', {'e': 9, 's': '1*'}, 14, '7d7568', '3 lime | band lime | 13 . | band lime | 14 . | cornice lime', P + '14 floors, grey-brown brick on three floors of rusticated stone with a frieze above them; nine windows side by side on Park Avenue in the photograph; a balcony and arched windows at the 14th floor', 'bays on 86th Street'),
    ('1021 Park Avenue', {'w': 'q 1* q', 's': 'q 1* q'}, 14, 'red', '2 lime | 99 .', P + '14 floors of red brick with stone quoins, a stone base of one to three floors', BAYS),
    ('1050 Park Avenue', {'e': '1*', 'n': '1*'}, 14, 'red', '1 lime | 3 . | band terra | 12 . | band terra | 14 . | cornice lime', P + '14 floors of red brick, a stone course at the second floor, a terra cotta frieze between the third and fourth, arched windows at the top', BAYS),
]
