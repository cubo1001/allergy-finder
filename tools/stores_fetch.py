"""対象チェーンの全国店舗を OpenStreetMap(Overpass) から取得して stores.js を作る。
usage: stores_fetch.py <data.js> <stores.js>"""
import sys, json, re, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
src = open(sys.argv[1], encoding="utf-8").read()
chains = json.loads(re.search(r"window\.CHAINS = (.*);\n", src).group(1))
brands = [c["brand"] for c in chains]
alt = "|".join(brands)
q = f"""[out:json][timeout:180];
area["ISO3166-1"="JP"]->.jp;
(
  nwr["brand:ja"~"^({alt})$"](area.jp);
  nwr["amenity"~"restaurant|fast_food|cafe|pub|bar"]["name"~"^({alt})"](area.jp);
);
out center tags;"""
EPS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
# 取得結果は raw キャッシュに保存（同じチェーン構成なら --cached で再利用。混雑時の再取得を避ける）
import os, hashlib
RAW = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), "out", "osm_raw_" + hashlib.md5(alt.encode()).hexdigest()[:8] + ".json")
d = None
if "--cached" in sys.argv and os.path.exists(RAW):
    d = json.load(open(RAW, encoding="utf-8")); print("cached", RAW)
for attempt in range(0 if d else 8):
    ep = EPS[attempt % len(EPS)]
    try:
        req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "allergy-finder-builder/0.1"})
        d = json.load(urllib.request.urlopen(req, timeout=240)); print("ok from", ep)
        os.makedirs(os.path.dirname(RAW), exist_ok=True); json.dump(d, open(RAW, "w", encoding="utf-8")); break
    except Exception as e:
        print("retry", ep, e); time.sleep(30 * (attempt + 1))
if d is None: sys.exit("Overpass に接続できませんでした。時間をおいて再実行してください")
out, seen = [], set()
for e in d["elements"]:
    if (e["type"], e["id"]) in seen: continue
    seen.add((e["type"], e["id"]))
    t = e.get("tags", {}); b = t.get("brand:ja") or t.get("brand") or ""; n = t.get("name") or t.get("name:ja") or ""
    ci = next((i for i, c in enumerate(chains) if b in c["brand"].split("|")), None)
    # 店名一致は「チェーン名の直後がカタカナでない」ものだけ（「ガストロ◯◯」などの誤一致を防ぐ）
    def name_match(c):
        return any(re.match(re.escape(p) + r"(?:コーヒー)?(?![぀-ヿ])", n) for p in c["brand"].split("|") + [c["name"]])
    if ci is None: ci = next((i for i, c in enumerate(chains) if name_match(c)), None)
    if ci is None: continue
    lat = e.get("lat") or e.get("center", {}).get("lat"); lon = e.get("lon") or e.get("center", {}).get("lon")
    if lat is None: continue
    # 店名は「チェーン名」を省いて支店名だけにする
    br = t.get("branch") or n
    for p in sorted([x + "コーヒー" for x in chains[ci]["brand"].split("|")] + chains[ci]["brand"].split("|") + [chains[ci]["name"]], key=len, reverse=True): br = br.replace(p, "")
    br = br.strip(" 　・-")
    out.append([ci, round(lat, 5), round(lon, 5), br])
cnt = {}
for s in out: cnt[chains[s[0]]["name"]] = cnt.get(chains[s[0]]["name"], 0) + 1
print(cnt, "total", len(out))
js = "// 自動生成: tools/stores_fetch.py — 店舗位置 © OpenStreetMap contributors (ODbL)\n"
js += "window.STORES_UPDATED = " + json.dumps(time.strftime("%Y-%m-%d")) + ";\n"
js += "window.STORE_CHAINS = " + json.dumps([c["id"] for c in chains]) + ";\n"   # STORES の番号が指すチェーンID
js += "window.STORES = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
open(sys.argv[2], "w", encoding="utf-8").write(js)
print("bytes", len(js.encode()))
