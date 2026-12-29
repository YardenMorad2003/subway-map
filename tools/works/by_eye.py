"""Places read by eye from the free aerial photos (New Jersey 2020, New York City 2016), in metres of the map (x = (longitude + 73.95) * 84478, y = (latitude - 40.73) * 111049)."""
import math


def _quay(x0, y0, edge, way, at, colour, seaward=0):
    """Cranes along a quay. The photo's corner, two points of the quay's edge in its pixels of .906 m, the direction on the map in which the water lies to the right, and where along the edge the cranes stood."""
    (a, b), (c, d) = edge; out = []
    for p, q in at: x, y = x0 + p * .906, y0 - q * .906; h = math.atan2(way[1], way[0]); out.append((x - math.sin(h) * -seaward, y + math.cos(h) * -seaward, h, colour))
    return out


# cranes for ships: x, y, heading along the quay with the water on the right, colour
CRANES = (_quay(-17300, -6950, ((0, 675), (555, 970)), (555, -295), [(128, 745), (160, 762), (318, 845), (455, 918)], '#b4c8d6')
          + _quay(-17300, -6950, ((985, 130), (642, 780)), (.528, 1), [(985 - .528 * (q - 130), q) for q in (195, 310, 385, 470, 520, 620, 700, 745, 780, 805)], '#b4c8d6')
          + _quay(-17600, -4450, ((0, 143), (100, 225)), (1, -.82), [(p, 143 + .82 * p) for p in (240, 335, 470, 545, 575, 600, 725, 795, 910, 950, 1060, 1095, 1200)], '#b5542a')
          + _quay(-17600, -4450, ((110, 580), (660, 1000)), (-1, .764), [(p, 580 + .764 * (p - 110)) for p in (195, 275, 390, 690)], '#d3d1c6')
          + _quay(-17000, -5600, ((330, 20), (1150, 690)), (-1, .817), [(p, 20 + .817 * (p - 330)) for p in (480, 515, 545, 575, 800, 893, 930, 1015)], '#d3d1c6')
          + _quay(-17000, -5600, ((1150, 695), (980, 1000)), (170, 305), [(1150 - 170 / 305 * (q - 695), q) for q in (770, 800, 1040, 1085)], '#d3d1c6')
          + _quay(-11600, -5900, ((195, 415), (930, 822)), (1, -.554), [(p, 415 + .554 * (p - 195)) for p in (240, 292, 345, 665, 700, 760, 825, 930)], '#cdd4d6')
          + [(x - 9, y + 9, math.atan2(-25, -23), '#2f5a86') for x, y in ((-20047, -9712), (-20070, -9737), (-20096, -9765), (-20237, -9911), (-20264, -9938), (-20471, -10155), (-20568, -10257))]
          + [(x - 8, y + 10, math.atan2(-84, -105), '#2c5a88') for x, y in ((-5210, -5093), (-5105, -5009), (-5025, -4951), (-4931, -4889))])
# heaps: x, y, radius, height, colour
SALT, SAND, GRAVEL, SCRAP, RUST = '#dfe0dc', '#b7a789', '#97958d', '#5f5a53', '#6b5140'
HEAPS = [(-16743, -3875, 34, 15, SALT), (-16672, -3935, 44, 18, SALT), (-16625, -3950, 46, 20, SALT), (-16580, -3965, 46, 20, SALT), (-16545, -3930, 42, 19, SALT), (-16545, -3880, 36, 16, SALT), (-16445, -3915, 32, 11, SAND), (-16405, -3930, 22, 8, SAND), (-16465, -3985, 34, 10, GRAVEL), (-16425, -4000, 36, 11, GRAVEL), (-16400, -4040, 30, 9, GRAVEL), (-16470, -4025, 24, 8, GRAVEL),
         (-16322, -4993, 24, 13, SALT), (-16300, -5035, 40, 19, SALT), (-16325, -5085, 42, 19, SALT), (-16280, -5085, 44, 20, SALT), (-16300, -5130, 38, 17, SALT), (-16245, -5055, 34, 15, SALT), (-16285, -4820, 26, 11, SCRAP), (-16310, -4850, 26, 12, SCRAP), (-16335, -4890, 28, 13, SCRAP), (-16355, -4935, 28, 13, SCRAP), (-16345, -5030, 24, 10, RUST), (-16375, -5050, 22, 9, RUST), (-16225, -4940, 26, 11, SCRAP), (-16195, -4960, 28, 12, SCRAP), (-16240, -4965, 24, 10, SCRAP), (-16135, -5030, 22, 9, RUST), (-16150, -5060, 22, 9, RUST), (-16075, -4955, 22, 8, GRAVEL), (-16210, -5140, 24, 9, RUST),
         (-3905, -5870, 20, 7, GRAVEL), (-3880, -5890, 17, 6, GRAVEL), (-3790, -5915, 15, 6, SAND), (-3760, -5920, 12, 5, SAND), (-3480, -6090, 12, 5, SCRAP), (960, 170, 15, 6, SCRAP), (980, 150, 13, 5, SCRAP), (935, 185, 12, 5, SCRAP)]
# the ropes of the aerial tramway at its stations and towers, metres above the ground: by eye
TRAM = [[-1193, 3461.9], [-1038.2, 3384], [-754.8, 3233.1], [-429.4, 3076.1], [-358.1, 3039.6]], [14, 62, 76, 57, 13]
