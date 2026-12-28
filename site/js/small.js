// Phones and tablets get a lighter map. Kept apart because some shaders are written while their files are read, before the map itself starts.
export const touch = !!globalThis.matchMedia?.('(pointer: coarse)').matches, small = touch || Math.min(globalThis.screen?.width ?? 1e4, globalThis.screen?.height ?? 1e4) < 700;
