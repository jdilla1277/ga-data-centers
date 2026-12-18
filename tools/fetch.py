#!/usr/bin/env python3
"""Snapshot the HeyRecap data-center graph into data/heyrecap.json (read-only endpoint, no token)."""
import json, os, re, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EP = "https://heyrecap.heyrecap.workers.dev/api/mcp"
HUB = "document/georgia-local-data-center-rules-status-tracker"
STATE = ["org/georgia-public-service-commission"]
EXTRA_ORGS = ["org/fulton-county-board-of-commissioners", "org/city-of-rincon"]
DC = re.compile(r"data.?center|moratori|nixon|camellia|technology (campus|center|district)|unified development|udc|voltagrid|rtp|large.?load|docket 57", re.I)
cache = {}
def get(s):
    if s in cache: return cache[s]
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "get_item", "arguments": {"id_or_slug": s}}}).encode()
    for t in range(4):
        try:
            req = urllib.request.Request(EP, data=body, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "kingfisher-site"})
            r = json.loads(urllib.request.urlopen(req, timeout=60).read())
            d = json.loads(r["result"]["content"][0]["text"]); break
        except Exception as e:
            if t == 3: raise
            time.sleep(2 + 3 * t)
    d["fieldmap"] = {f["name"]: f.get("value") for f in d.get("fields", [])}
    cache[s] = cache[d["id"]] = cache[d["slug"]] = d
    return d
def lite(d):
    return {k: d.get(k) for k in ("id", "slug", "type", "title", "summary", "image_url", "aliases", "fieldmap")}
hub = get(HUB)
out = {"fetched": time.strftime("%Y-%m-%d %H:%M"), "hub": lite(hub), "places": [], "items": {}}
def keep(d): out["items"][d["slug"]] = lite(d) | {"connections": [{k: c.get(k) for k in ("slug", "type", "title", "verb", "note", "direction", "image_url")} for c in d.get("connections", [])]}
keep(hub)
orgs = []
for c in hub["connections"]:
    if c["verb"] != "summarizes" or c["direction"] != "outgoing": continue
    doc = get(c["slug"]); keep(doc)
    org = next((x["slug"] for x in doc["connections"] if x["type"] == "government_org" and x["direction"] == "incoming" and x["verb"] in ("approved", "produced", "named in")), None)
    out["places"].append({"doc": doc["slug"], "org": org, "note": c.get("note")})
    if org and org not in orgs: orgs.append(org)
for o in orgs + STATE + EXTRA_ORGS:
    od = get(o); keep(od)
    for c in od["connections"]:
        if c["type"] in ("document", "meeting", "docket") and (DC.search(c["title"] or "") or c["type"] == "meeting"):
            d = get(c["slug"]); keep(d)
            for p in d["connections"]:
                if p["type"] in ("person", "business", "organization", "political_committee"):
                    keep(get(p["slug"]))
        elif c["type"] in ("person",):
            keep(get(c["slug"]))
json.dump(out, open(f"{ROOT}/data/heyrecap.json", "w"), indent=1)
print(len(out["places"]), "places;", len(out["items"]), "items")
