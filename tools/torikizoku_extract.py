"""鳥貴族のアレルゲン検索（公式サイト）を共通JSONに変換する。 usage: torikizoku_extract.py <out.json>
アレルゲンごとに「含む」で検索した結果を集める。全メニューは「全てのアレルゲンを含む」＋「含まない」の和。
全メニューを同一の厨房で調理しているため混入の可能性あり（品目ごとの表示はなし）。旧品目表（まつたけあり・マカダミアなし）。
"""
import sys, re, json, html, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
B = "https://torikizoku.co.jp/allergy/"
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
def names(page):
    """検索結果ページから (分類, 品名) の一覧を返す"""
    res, cat = [], ""
    body = page[page.find("allergy__section2"):]
    for m in re.finditer(r'<h3 class="allergy__result-title">(.*?)</h3>|<h4 class="menu__list__container__items__title">(.*?)</h4>|<p class="drink__list__flex__box__title">(.*?)</p>', body, re.S):
        if m.group(1): cat = html.unescape(m.group(1)).strip(); continue
        n = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2) or m.group(3)))).strip()
        n = re.sub(r"\s*【純アルコール量[^】]*】", "", n).strip()
        if n: res.append((cat, n))
    return res
top = get(B)
ids = {html.unescape(n): v for n, v in re.findall(r'class="allergen\[([^\]]+)\]" name="allergen\[(\d+)\]"', top)}
items = {}
for cat, n in names(get(B + "result/?operator=IN")) + names(get(B + "result/?operator=NOT_IN")):
    items.setdefault(n, {"n": n, "c": cat, "a": {}})
covered = []
for al, i in ids.items():
    if al not in ALL: continue   # まつたけ は対象外
    covered.append(al)
    for _, n in names(get(B + f"result/?allergen%5B{i}%5D={i}&operator=IN")):
        if n not in items: print("?? 全件にない品目", n); items[n] = {"n": n, "c": "", "a": {}}
        items[n]["a"][al] = "c"
json.dump({"chain": "torikizoku", "covered": covered, "no_contam": True, "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("torikizoku items", len(items), "covered", len(covered))
