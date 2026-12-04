"""既存 stores.js に指定チェーンの店舗だけ追加する。 usage: stores_add.py <data.js> <stores.js> id ..."""
import sys, json, re, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
chains = json.loads(re.search(r"window\.CHAINS = (.*);\n", open(sys.argv[1], encoding="utf-8").read()).group(1))
js = open(sys.argv[2], encoding="utf-8").read()
sc = json.loads(re.search(r"window\.STORE_CHAINS = (.*);\n", js).group(1))
st = json.loads(re.search(r"window\.STORES = (.*);\n", js).group(1))
# 指定チェーンが既にあれば、その店舗をいったん外して取り直す
for cid in sys.argv[3:]:
    if cid in sc: st = [x for x in st if x[0] != sc.index(cid)]
new = [c for c in chains if c["id"] in sys.argv[3:]]
alt = "|".join(c["brand"] for c in new)
q = f'[out:json][timeout:120];area["ISO3166-1"="JP"]->.jp;(nwr["brand:ja"~"^({alt})$"](area.jp);nwr["name"~"^({alt})"](area.jp););out center tags;'
d = None
for a in range(10):
    ep = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"][a % 2]
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "allergy-finder-builder/0.1"}), timeout=180)); assert r["elements"], "empty"; d = r; print("ok", ep, len(d["elements"])); break
    except Exception as e: print("retry", ep, e); time.sleep(20 * (a + 1))
if d is None: sys.exit("failed")
seen, cnt = set(), {}
for e in d["elements"]:
    if (e["type"], e["id"]) in seen: continue
    seen.add((e["type"], e["id"])); t = e.get("tags", {}); b = t.get("brand:ja") or t.get("brand") or ""; n = t.get("name") or ""
    c = next((c for c in new if b in c["brand"].split("|")), None) or next((c for c in new if any(re.match(re.escape(p) + r"(?![぀-ヿ])", n) for p in c["brand"].split("|"))), None)
    if not c or t.get("amenity") not in ("restaurant", "fast_food", "cafe", "food_court", "pub", "bar", None) or "disused" in t.get("amenity",""): continue
    lat = e.get("lat") or e.get("center", {}).get("lat"); lon = e.get("lon") or e.get("center", {}).get("lon")
    if lat is None: continue
    if c["id"] not in sc: sc.append(c["id"])   # 既にあれば同じ番号を使う
    br = t.get("branch") or n
    for p in sorted(c["brand"].split("|") + [c["name"]], key=len, reverse=True): br = br.replace(p, "")
    st.append([sc.index(c["id"]), round(lat, 5), round(lon, 5), br.strip(" 　・-")]); cnt[c["name"]] = cnt.get(c["name"], 0) + 1
print(cnt, "total", len(st))
js = re.sub(r"window\.STORE_CHAINS = .*;\n", lambda m: "window.STORE_CHAINS = " + json.dumps(sc) + ";\n", js)
js = re.sub(r"window\.STORES = .*;\n", lambda m: "window.STORES = " + json.dumps(st, ensure_ascii=False, separators=(",", ":")) + ";\n", js)
open(sys.argv[2], "w", encoding="utf-8").write(js)
