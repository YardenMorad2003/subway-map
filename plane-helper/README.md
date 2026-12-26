# Live planes helper

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/YardenMorad2003/subway-map/tree/main/plane-helper)

A small program that fetches live plane positions around New York and hands them to the subway map.
It exists because the plane source needs a private key, which can't be put in a public web page.

- **Source:** [FlyItalyADSB](https://flyitalyadsb.com/), free plan: 30 requests a minute, 300,000 a month. The helper asks once every 10 seconds at most (267,840 a month), and only while someone has the map open.
- **Runs on:** Cloudflare Workers, free plan: 100,000 requests a day, about 270 hours of visitors watching per day at one request per 10 seconds each.
- **Credit the map must show, with a link:** Flight data: FlyItalyADSB (flyitalyadsb.com), CC BY-SA 4.0
- **Left out on purpose:** airport vehicles, military planes, and planes whose owners asked for privacy (PIA, LADD).
- **Only answers** the map's own web address (`SITES` in `wrangler.jsonc`). That is a courtesy lock for browsers, not real security.

`GET /planes` gives `{ time, now, credit, planes: [{ id, flight, type, kind, lat, lon, ground, feet, real, climb, knots, track, age, from, to }] }`.
`from` and `to` are where that flight number usually goes, not a promise about today. When there is nothing recent it answers 503.

The key is the secret `PLANES_KEY`. Never write it in a file here.
Check it with `npm install && npm test`: that uses a pretend source, so it needs no key.
