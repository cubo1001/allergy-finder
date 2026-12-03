"""すかいらーくグループ（ガストなど）のアレルギー物質一覧表を共通JSONに変換する。
サイトは閲覧の順番（留意事項 → ブランド → アレルゲン選択 → 一覧表）でセッションが作られるため、その順に取得する。
usage: skylark_extract.py <brand_code> <chain_id> <out.json>   例: skylark_extract.py 010016 gusto out/gusto.json
"""
import sys, re, json, html, http.cookiejar, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
brand, chain, out = sys.argv[1:4]
BASE = "https://allergy.skylark.co.jp/"
import time
def fetch_chart():
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]
    titles, page = [], ""
    for path in ["consideration?mode=top", f"scene_irregular?brand={brand}", f"chart?brand={brand}&shop=&usage=1"]:
        page = opener.open(BASE + path, timeout=60).read().decode("utf-8")
        titles.append(re.search(r"<title>([^<]*)", page).group(1))
        time.sleep(1)
    return titles, page
# サーバーがまれに別ブランドのページを返すため、ブランド名が一致するまで取り直す
for attempt in range(4):
    titles, page = fetch_chart()
    bname = titles[1].split("｜")[1]
    if titles[2].split("｜")[:2] == ["アレルギー物質一覧表", bname]: break
    print(f"{chain}: 別ページが返ったので再取得 ({titles[2]})"); time.sleep(10)
else:
    sys.exit(f"{chain}: {bname} の一覧表を取得できませんでした")

def text(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
items, covered = {}, set()
# カテゴリごとのブロック（js-menu-allergy-header の後に表が続く）
blocks = re.split(r'<div class="_header js-menu-allergy-header">', page)[1:]
for b in blocks:
    cat = text(b.split("<div", 1)[0])
    header = None
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", b, re.S):
        cells = [text(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        if cells and cells[0] == "商品名":
            header = [c.replace("（ピーナッツ）", "") for c in cells[1:]]
            covered |= {h for h in header if h in ALL}
            continue
        if not header or len(cells) != len(header) + 1: continue
        if not all(c in ("●", "ー", "-", "") for c in cells[1:]): continue
        name = cells[0].lstrip("_").strip()
        a = {h: "c" for h, m in zip(header, cells[1:]) if m == "●" and h in ALL}
        if name and name not in items: items[name] = {"n": name, "c": cat, "a": a}
json.dump({"chain": chain, "covered": sorted(covered), "no_contam": True, "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(chain, "items", len(items), "covered", sorted(covered))
