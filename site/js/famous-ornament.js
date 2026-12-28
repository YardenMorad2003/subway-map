// Written by tools/famous/ornament.py. Places of the carved ornament in one plane (1024 x 1024) of data/ornament.webp, in pixels, y from the top.
// The picture holds three planes on top of each other: 128 + 127 nx, 128 + 127 ny (y up), openness to the sky (255 = open, 0 = a hole in tracery, balusters and grille).
// name: [x, y, width, height, repeats side by side in that width]. 0 repeats = a single panel. The strips 1024 wide tile over the whole width, the narrower ones with repeats tile over their own width.
export const ORNAMENT = {
  egg_dart: [0, 2, 1024, 52, 16],
  anthemion: [0, 58, 1024, 60, 8],
  greek_key: [0, 122, 1024, 36, 32],
  rinceau: [0, 162, 1024, 60, 6],
  guilloche: [0, 226, 1024, 36, 24],
  loops: [0, 266, 1024, 60, 32],
  swags: [0, 330, 1024, 68, 8],
  gothic_arcade: [0, 402, 1024, 60, 24],
  leaf_dart: [0, 466, 1024, 28, 32],
  bead_reel: [0, 498, 1024, 20, 32],
  deco_fans: [0, 522, 1024, 52, 16],
  deco_leaves: [0, 578, 1024, 36, 16],
  rope: [0, 618, 1024, 12, 64],
  cartouche: [2, 674, 124, 252, 0],
  tracery: [130, 674, 124, 252, 0],
  trophy: [258, 674, 124, 188, 0],
  door: [386, 674, 124, 188, 0],
  rosette: [514, 674, 124, 124, 0],
  lion: [642, 674, 124, 124, 0],
  acanthus: [770, 674, 252, 124, 8],
  mask: [514, 802, 124, 124, 0],
  quatrefoil: [642, 802, 124, 124, 0],
  foliage: [770, 802, 252, 124, 0],
  coffer: [2, 930, 92, 92, 0],
  drop: [98, 930, 28, 92, 0],
  eagle: [130, 930, 124, 92, 0],
  wreath: [258, 866, 124, 124, 0],
  deco_panel: [386, 866, 124, 124, 0],
  flutes: [258, 994, 252, 28, 16],
  balusters: [514, 930, 252, 92, 8],
  grille: [770, 930, 252, 92, 4],
};

// The row of V-cut capitals: letter: [x, width]. The widths hold the space between two letters, so words are set by adding them up. The capitals reach from 1.6 to 28.6 pixels down the row; below that are only the tail of the Q and the comma.
export const LETTERS_AT = [634, 36];
export const LETTERS = {
  'A': [0, 30], 'B': [30, 28], 'C': [59, 28], 'D': [87, 30], 'E': [117, 26], 'F': [143, 24], 'G': [167, 30], 'H': [197, 30], 'I': [228, 14], 'J': [242, 17], 'K': [259, 30], 'L': [289, 26], 'M': [315, 37], 'N': [353, 30], 'O': [383, 30], 'P': [414, 24], 'Q': [437, 30], 'R': [468, 28], 'S': [496, 24], 'T': [520, 26], 'U': [545, 30], 'V': [576, 30], 'W': [606, 40], 'X': [646, 30], 'Y': [676, 30], 'Z': [707, 26], '0': [733, 21], '1': [754, 21], '2': [776, 21], '3': [797, 21], '4': [818, 21], '5': [840, 21], '6': [861, 21], '7': [882, 21], '8': [904, 21], '9': [925, 21], '&': [947, 33], '.': [979, 11], ',': [990, 11], "'": [1001, 8], '-': [1010, 14]
};

export const NAMES = [null, ...Object.keys(ORNAMENT), 'letters'], RECT = { ...ORNAMENT, letters: [0, LETTERS_AT[0], 1024, LETTERS_AT[1], 0] };   // ornament by number; 0 is none
