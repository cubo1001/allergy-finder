"""OSM のショッピングモール・百貨店・フードコートの形を malls.js にまとめる。
usage: malls_build.py <overpass_geom.json> <stores.js> <malls.js>
Overpass クエリ（out geom）:
  [out:json][timeout:300];area["ISO3166-1"="JP"]->.jp;
  (nwr["shop"~"^(mall|department_store)$"](area.jp);nwr["amenity"="food_court"](area.jp););out geom tags;
出力: window.MALLS = [[名前, 種別(m=モール d=百貨店), 中心lat, 中心lon, 外形[[lat,lon],...] or 半径m]]
      window.FOODCOURTS = [[外形 or [lat,lon,半径m]]]
店舗の判定（モール内か・フードコートか）は index.html 側で行う。今いるモールを正しく判定するため、対応店舗がないモールも残す。
"""
import sys, json, re, math
sys.stdout.reconfigure(encoding="utf-8")
els = json.load(open(sys.argv[1], encoding="utf-8"))["elements"]
js = open(sys.argv[2], encoding="utf-8").read()
stores = json.loads(re.search(r"window\.STORES = (.*);\n", js).group(1))
TOL = 0.00025   # 約25m：建物の外周に描かれた店舗も拾う

def simplify(pts, eps=0.00004):   # Douglas-Peucker（約4m）
    if len(pts) < 4: return pts
    a, b = pts[0], pts[-1]; dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]; dx, dy = b[0] - a[0], b[1] - a[1]
        d = abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / (math.hypot(dx, dy) or 1e-12) if (dx or dy) else math.hypot(p[0] - a[0], p[1] - a[1])
        if d > dmax: dmax, idx = d, i
    if dmax <= eps: return [a, b]
    return simplify(pts[:idx + 1], eps)[:-1] + simplify(pts[idx:], eps)

def rings(e):
    if e["type"] == "way" and e.get("geometry"):
        return [[[g["lat"], g["lon"]] for g in e["geometry"]]]
    if e["type"] == "relation":
        out = [[[g["lat"], g["lon"]] for g in m["geometry"]] for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        closed = [r for r in out if r and r[0] == r[-1]]
        if closed: return closed
        if e.get("bounds"):   # 外周が複数の線に分かれている場合は外接矩形で代用
            b = e["bounds"]; return [[[b["minlat"], b["minlon"]], [b["minlat"], b["maxlon"]], [b["maxlat"], b["maxlon"]], [b["maxlat"], b["minlon"]], [b["minlat"], b["minlon"]]]]
    return []

def inring(lat, lon, r):
    ins = False; j = len(r) - 1
    for i in range(len(r)):
        (yi, xi), (yj, xj) = r[i], r[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi: ins = not ins
        j = i
    return ins

def contains(shape, lat, lon):
    if isinstance(shape, (int, float)): return None
    return any(inring(lat + dy, lon + dx, r) for r in shape for dy, dx in ((0, 0), (TOL, 0), (-TOL, 0), (0, TOL), (0, -TOL)))

malls, fcs = [], []
for e in els:
    t = e.get("tags", {}); kind = "m" if t.get("shop") == "mall" else "d" if t.get("shop") == "department_store" else "f" if t.get("amenity") == "food_court" else None
    if not kind: continue
    rs = [simplify(r) for r in rings(e)]
    if e["type"] == "node": lat, lon = e["lat"], e["lon"]
    elif rs: lat = sum(p[0] for p in rs[0]) / len(rs[0]); lon = sum(p[1] for p in rs[0]) / len(rs[0])
    else: continue
    shape = [[[round(a, 5), round(b, 5)] for a, b in r] for r in rs] if rs else (60 if kind == "f" else 120)
    if kind == "f": fcs.append([round(lat, 5), round(lon, 5), shape]); continue
    name = t.get("name") or t.get("name:ja")
    if not name: continue
    malls.append([name, kind, round(lat, 5), round(lon, 5), shape])

def near(lat, lon, la, lo, m): return math.hypot((lat - la) * 111000, (lon - lo) * 91000) <= m
def inside(m, s):
    sh = m[4]
    return near(s[1], s[2], m[2], m[3], sh) if isinstance(sh, (int, float)) else contains(sh, s[1], s[2])

# 店舗を緯度で並べて、モールごとに近くの店舗だけ判定する
import bisect
stores.sort(key=lambda s: s[1]); lats = [s[1] for s in stores]
keep, n_in, m_with = [], 0, 0
for m in malls:
    sh = m[4]
    if isinstance(sh, (int, float)): lo, hi = m[2] - sh / 111000, m[2] + sh / 111000
    else: ys = [p[0] for r in sh for p in r]; lo, hi = min(ys) - TOL, max(ys) + TOL
    cnt = sum(1 for s in stores[bisect.bisect_left(lats, lo):bisect.bisect_right(lats, hi)] if inside(m, s))
    keep.append(m); n_in += cnt; m_with += bool(cnt)
# 同じ施設が百貨店・モールの両方で描かれていることがある → 名前と位置が同じものは1つに
seen, uniq = set(), []
for m in sorted(keep, key=lambda m: (m[1] != "m", m[0])):
    k = (m[0], round(m[2], 3), round(m[3], 3))
    if k not in seen: seen.add(k); uniq.append(m)
out = ("// 自動生成: tools/malls_build.py（© OpenStreetMap contributors）\n"
       "window.MALLS = " + json.dumps(uniq, ensure_ascii=False, separators=(",", ":")) + ";\n"
       "window.FOODCOURTS = " + json.dumps(fcs, ensure_ascii=False, separators=(",", ":")) + ";\n")
open(sys.argv[3], "w", encoding="utf-8").write(out)
print("malls", len(malls), "with stores", m_with, "kept", len(uniq), "store hits", n_in, "foodcourts", len(fcs), "bytes", len(out.encode()))
