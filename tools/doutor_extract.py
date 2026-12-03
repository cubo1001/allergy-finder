"""ドトール系（allergy.doutor.co.jp）の検索結果を共通JSONに変換する。
usage: doutor_extract.py <brand_path> <chain_id> <out.json>   例: doutor_extract.py doutor_coffee_shop doutor out/doutor.json
アレルゲンごとに「含む」メニューを検索し、全メニュー（卵を含む＋含まない）と突き合わせる。混入の可能性は非公開。
"""
import sys, re, json, html, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
brand, chain, out = sys.argv[1:4]
BASE = f"https://allergy.doutor.co.jp/allergy_check/{brand}/search/"
ALL = ["卵","乳","小麦","えび","かに","くるみ","そば","落花生","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
# サイトの番号 3-1-〜3-28- は上の順番（3-29- は魚介類なので使わない）
def search(code, inc):
    u = f"{BASE}?allergy%5B%5D={code}&include_allergy={inc}&menu_category=all"
    s = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8")
    time.sleep(1)
    res = {}
    for sec in re.split(r'<section class="section" id="anc\d+"', s)[1:]:
        cat = html.unescape(re.search(r'<h2 class="title">(.*?)</h2>', sec).group(1)).strip()
        for mid, name in re.findall(r'item/detail/(\d+)".*?<p class="cards_title">(.*?)</p>', sec, re.S):
            res[mid] = (html.unescape(name).strip(), cat)
    return res
menus = {**search("3-1-", 1), **search("3-1-", 0)}
print("menus", len(menus))
a = {m: {} for m in menus}
for i, al in enumerate(ALL, 1):
    for mid in search(f"3-{i}-", 1):
        if mid in a: a[mid][al] = "c"
items = [{"n": menus[m][0], "c": menus[m][1], "a": a[m]} for m in menus]
json.dump({"chain": chain, "covered": ALL, "no_contam": True, "items": items}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(chain, "items", len(items))
