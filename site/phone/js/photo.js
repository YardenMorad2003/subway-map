// A picture of a home from above, loaded from the state's public aerial photos when someone taps it.
import { KX, KY, LAT0, LON0 } from './network.js';

const JERSEY = /^(Bergen|Essex|Hudson|Hunterdon|Middlesex|Monmouth|Morris|Ocean|Passaic|Somerset|Sussex|Union) County$/, CONNECTICUT = /^(Fairfield|New Haven) County$/;
const SOURCES = {
  NY: { url: 'https://orthos.its.ny.gov/arcgis/rest/services/wms/Latest/MapServer/export', credit: 'Photo: NYS ITS Geospatial Services, 2022–2025' },
  NJ: { url: 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/export', credit: 'Photo: NJOIT, Office of GIS, 2020' },
  CT: { url: 'https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023/ImageServer/exportImage', credit: 'Photo: CT GIS Office and CT ECO, 2023' }
};
const WEBSITE = 'https://yardenmorad2003.github.io/subway-map/', WIDE = 640, HIGH = 400;
export const state = county => JERSEY.test(county) ? 'NJ' : CONNECTICUT.test(county) ? 'CT' : 'NY';

/** Where the picture is, for a point in map metres. Large buildings get a wider view. */
export function aerial(x, y, homes, county) {
  const half = homes > 100 ? 75 : homes > 6 ? 50 : 32, lat = LAT0 + y / KY, lon = LON0 + x / KX, dx = half / KX, dy = half * HIGH / WIDE / KY, { url, credit } = SOURCES[state(county)];
  const box = [lon - dx, lat - dy, lon + dx, lat + dy].map(v => v.toFixed(6)).join();
  return { src: `${url}?${new URLSearchParams({ bbox: box, bboxSR: 4326, imageSR: 3857, size: `${WIDE},${HIGH}`, format: 'jpg', f: 'image' })}`, credit, street: `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${lat.toFixed(6)},${lon.toFixed(6)}` };
}

// A page on claude.ai may not load pictures from other sites, and the browser reports that here.
let blocked = false; globalThis.document?.addEventListener('securitypolicyviolation', e => { if (/^img-src/.test(e.effectiveDirective)) blocked = true; });

/** The picture with its credit, and a link to see the front of the home. */
export function photo(l, county, el) {
  const { src, credit, street } = aerial((l.spot || l).x, (l.spot || l).y, l.homes || (l.kind > 3 ? 7 : 1), county), out = (href, text) => el('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
  const img = el('img', { alt: `${l.address || 'This home'} seen from above`, width: WIDE, height: HIGH, referrerpolicy: 'no-referrer', onload: () => frame.classList.add('ready'),
    onerror: () => setTimeout(() => { frame.remove(); note.replaceChildren(...(blocked ? ['Pictures only show on ', out(WEBSITE, 'the website version of this map'), '. '] : ['The picture couldn’t load. ']), out(street, 'See the front on Google Street View')); }) });
  const frame = el('div', { class: 'frame' }, img, el('i', { 'aria-hidden': 'true' }), el('small', {}, credit)), note = el('figcaption', {}, 'From above. The ring marks the building closest to the middle of the lot. ', out(street, 'See the front on Google Street View'));
  img.src = src; return el('figure', { class: 'photo' }, frame, note);
}
