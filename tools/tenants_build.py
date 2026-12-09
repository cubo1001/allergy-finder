"""公式サイトの飲食テナント一覧（mall_tenants.py の出力）を malls.js に組み込む。
usage: tenants_build.py <tenants_raw.json> <data.js> <malls.js>
- 店名をチェーン（data.js の brand 別名）に当てはめる。いちばん長く一致した別名のチェーンを採用（「ステーキガスト」が「ガスト」にならないように）
- モールは OSM の外形（malls.js の MALLS）と名前で対応づける。見つからなければ住所を Nominatim で調べて半径250mの円にする
出力（malls.js に追記）: window.TENANTS = [[モール名, 情報元URL, [[店名, フロア, フードコート(1/0/null), キッズ(1/0/null), チェーンID or ""], ...]], ...]
  MALLS の6番目の要素に TENANTS の番号を入れる
"""
import sys, re, json, time, math, unicodedata, urllib.request, urllib.parse, os
sys.stdout.reconfigure(encoding="utf-8")
raw = json.load(open(sys.argv[1], encoding="utf-8"))
chains = json.loads(re.search(r"window\.CHAINS = (.*);\n", open(sys.argv[2], encoding="utf-8").read()).group(1))
mjs = open(sys.argv[3], encoding="utf-8").read()
MALLS = json.loads(re.search(r"window\.MALLS = (.*);\n", mjs).group(1))
FCS = re.search(r"window\.FOODCOURTS = .*;\n", mjs).group(0)
MALLS = [m[:5] for m in MALLS]   # 前回の TENANTS 対応は付け直す
def nrm(t): return re.sub(r"[\s・\-‐－ー〜~!！'’&＆.。、,()（）「」『』®]", "", unicodedata.normalize("NFKC", t or "").lower())

aliases = sorted(((nrm(a), c["id"]) for c in chains for a in c["brand"].split("|") + [c["name"]] if len(nrm(a)) >= 2), key=lambda x: -len(x[0]))
# 同じブランドでもメニューが別の業態（フードコート版など）は対応させない
NOT_SAME = {"gyukaku": "焼肉食堂"}
def chain_of(name):
    n = nrm(name)
    for a, cid in aliases:
        if a in n: return "" if cid in NOT_SAME and nrm(NOT_SAME[cid]) in n else cid
    return ""

GEO_CACHE = os.path.join(os.path.dirname(sys.argv[1]), "geocode_cache.json")
geo = json.load(open(GEO_CACHE, encoding="utf-8")) if os.path.exists(GEO_CACHE) else {}
def geocode(q):
    if q in geo: return geo[q]
    time.sleep(1.1)   # Nominatim の利用規約：1秒に1回まで
    u = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"format": "jsonv2", "countrycodes": "jp", "limit": 1, "q": q})
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "allergy-finder-builder/0.1"}), timeout=30))
        geo[q] = [float(r[0]["lat"]), float(r[0]["lon"])] if r else None
    except Exception as e:
        print("geocode failed", q, e); return None
    json.dump(geo, open(GEO_CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return geo[q]

def mall_key(n):   # 「イオンモール幕張新都心」「三井ショッピングパーク ららぽーとTOKYO-BAY」などを比べやすく
    n = nrm(n)
    for p in ("三井ショッピングパーク", "mitsuishoppingpark"): n = n.replace(nrm(p), "")
    return n

TEN, linked, added, hits = [], 0, 0, 0
osm_by_key = {}
for i, m in enumerate(MALLS): osm_by_key.setdefault(mall_key(m[0]), []).append(i)
for mall in raw:
    if not mall["t"]: continue
    ti = len(TEN)
    rows = []
    for name, fl, fc, kids in mall["t"]:
        cid = chain_of(name); hits += bool(cid)
        rows.append([name, fl, fc, kids, cid])
    TEN.append([mall["mall"], mall["src"], rows])
    k = mall_key(mall["mall"])
    cands = osm_by_key.get(k) or [i for kk, ii in osm_by_key.items() if len(k) >= 6 and (k in kk or kk in k) for i in ii]
    pos = geocode(mall["addr"]) if mall.get("addr") else None
    if cands and pos:   # 同名・似た名前が複数あるときは住所の位置に近いもの
        cands = [i for i in cands if abs(MALLS[i][2] - pos[0]) < 0.05 and abs(MALLS[i][3] - pos[1]) < 0.05] or ([] if len(cands) > 1 else cands)
    if cands:
        best = min(cands, key=lambda i: (abs(MALLS[i][2] - pos[0]) + abs(MALLS[i][3] - pos[1])) if pos else 0)
        if len(MALLS[best]) == 5: MALLS[best].append(ti); linked += 1; continue
    # 名前で位置を調べ、だめなら住所を町名までにして調べる → 近くの OSM の同じブランドの外形に対応づける
    rad = 300
    p_name = geocode(re.sub(r"[（(].*", "", mall["mall"]).replace("／", " "))
    p_town = geocode(re.sub(r"[0-9０-９一二三四五六七八九十丁目番地号字大\-－ー].*$", "", mall["addr"])) if mall.get("addr") else None
    if p_name and p_town and math.hypot(p_name[0] - p_town[0], (p_name[1] - p_town[1]) * 0.8) > 0.15: p_name = None   # 名前で別の場所に当たった
    pos = p_name or p_town or pos
    if not p_name: rad = 800
    if pos:
        suffix = re.sub(r"^(イオンモール|イオンタウン|イオン|ららぽーと|アリオ|ゆめタウン|ゆめモール)", "", re.sub(r"[（(／].*", "", mall["mall"]))
        def ok(m):
            n = nrm(m[0])
            return len(m) == 5 and (n in ("イオンモール", "イオン", "aeonmall", "lalaport", "ららぽーと", "イオンタウン", "aeontown", "アリオ", "ario", "ゆめタウン", "youmetown") or (len(suffix) >= 2 and nrm(suffix)[:2] in n and re.match(r"(三井ショッピングパーク|mitsuishoppingpark)?(イオン|aeon|ららぽーと|lalaport|アリオ|ario|ゆめタウン|ゆめモール|youme)", n)))
        near = [i for i, m in enumerate(MALLS) if ok(m) and abs(m[2] - pos[0]) < (0.012 if rad == 300 else 0.03) and abs(m[3] - pos[1]) < (0.015 if rad == 300 else 0.035)]
        if near:
            best = min(near, key=lambda i: abs(MALLS[i][2] - pos[0]) + abs(MALLS[i][3] - pos[1]))
            MALLS[best].append(ti); linked += 1; print("  近くの外形に対応", mall["mall"], "→", MALLS[best][0]); continue
        MALLS.append([mall["mall"], "m", round(pos[0], 5), round(pos[1], 5), rad, ti]); added += 1
        print("  円で追加", mall["mall"], rad)
    else:
        print("位置不明のため除外", mall["mall"], mall.get("addr"))
out = ("// 自動生成: tools/malls_build.py ＋ tools/tenants_build.py（© OpenStreetMap contributors／各モール公式サイト）\n"
       "window.MALLS = " + json.dumps(MALLS, ensure_ascii=False, separators=(",", ":")) + ";\n" + FCS +
       "window.TENANTS_UPDATED = " + json.dumps(time.strftime("%Y-%m-%d")) + ";\n"
       "window.TENANTS = " + json.dumps(TEN, ensure_ascii=False, separators=(",", ":")) + ";\n")
open(sys.argv[3], "w", encoding="utf-8").write(out)
print("malls", len(TEN), "linked to OSM", linked, "added by address", added, "tenants", sum(len(t[2]) for t in TEN), "chain matches", hits, "bytes", len(out.encode()))
