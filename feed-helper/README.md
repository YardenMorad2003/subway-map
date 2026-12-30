# Live trains helper

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/YardenMorad2003/subway-map/tree/main/feed-helper)

A small program that keeps a copy of the MTA's live train feeds (subway, LIRR, Metro-North) and hands it to the subway map.
It exists because the [MTA's terms](https://www.mta.info/developers/terms-and-conditions) don't allow an app that lets its visitors read the feeds straight from the MTA's servers.

- **Needs no key and no password.** The feeds are free.
- **Runs on:** Cloudflare Workers, free plan: 100,000 requests a day. The map asks twice every 20 seconds, so that is about 275 hours of visitors watching per day.
- **Asks the MTA** at most once every 15 seconds for each feed, and only while someone has the map open.
- **Only answers** the map's own web address (`SITES` in `wrangler.jsonc`). That is a courtesy lock for browsers, not real security.

`GET /subway` gives the eight subway feeds in one answer and `GET /rail` those of LIRR and Metro-North, unchanged: for each, four bytes with its length, then the feed. A length of 0 means that this one is missing right now.
When there is nothing recent it answers 503.

After deploying, open the helper's address (it ends in `workers.dev`): it says that it is running. Then the address goes into `HELPER` in `site/js/live.js`.
Check it with `npm install && npm test`: that uses a pretend source.
