# Data centers in Georgia

A living tracker of where every verified Georgia city and county stands on data centers: moratoriums, adopted rules, bans and pending votes, with dates to watch, short clips from public meetings, and links to each official's record on [HeyRecap](https://heyrecap.heyrecap.workers.dev/document/georgia-local-data-center-rules-status-tracker).

**View it here:** https://jdilla1277.github.io/ga-data-centers/

## Rebuild
```
python3 tools/fetch.py   # snapshot HeyRecap (public read-only endpoint)
python3 tools/build.py   # writes index.html
```
Status, people and next dates come from HeyRecap. Update the records there, then rebuild. Curated end dates for the status board live in `data/places.json`.

Prepared by Kingfisher.
