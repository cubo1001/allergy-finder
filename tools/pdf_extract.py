"""公式アレルゲンPDFを共通JSONに変換する。 usage: pdf_extract.py <chain_id> <pdf> <out.json>"""
import sys, json, re, unicodedata, pdfplumber

ALIASES = {
 "卵":"卵","乳":"乳","乳成分":"乳","小麦":"小麦","えび":"えび","かに":"かに","そば":"そば","ソバ":"そば",
 "落花生":"落花生","落花生(ピーナッツ)":"落花生","落花生（ピーナッツ）":"落花生","くるみ":"くるみ","クルミ":"くるみ",
 "アーモンド":"アーモンド","あわび":"あわび","いか":"いか","いくら":"いくら","オレンジ":"オレンジ",
 "カシューナッツ":"カシューナッツ","キウイ":"キウイフルーツ","キウイフルーツ":"キウイフルーツ","牛肉":"牛肉",
 "ごま":"ごま","さけ":"さけ","さば":"さば","大豆":"大豆","鶏肉":"鶏肉","バナナ":"バナナ","豚肉":"豚肉",
 "マカダミアナッツ":"マカダミアナッツ","もも":"もも","モモ":"もも","やまいも":"やまいも","山芋":"やまいも",
 "りんご":"りんご","ゼラチン":"ゼラチン","ピスタチオ":"ピスタチオ",
 "海老":"えび","エビ":"えび","カニ":"かに","蟹":"かに","イカ":"いか","リンゴ":"りんご","鮭":"さけ","桃":"もも","山いも":"やまいも","乳及び乳製品":"乳","小⻨":"小麦","ゴマ":"ごま","蕎麦":"そば","鮑":"あわび","イクラ":"いくら",
}
def norm(s): return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or ""))
def canon(h):
    h = norm(h)
    if h in ALIASES: return ALIASES[h]
    if set("落花生") <= set(h) and len(h) <= 12: return "落花生"   # 縦書きで文字順が崩れた見出し
    for k in sorted(ALIASES, key=len, reverse=True):   # 途中で切れた見出し対策
        if len(h) >= 2 and k.startswith(h) and len(h) >= len(k) - 2: return ALIASES[k]
    # 縦書きで文字順が崩れ・欠けた長い見出し（例「アマナカッダ」→マカダミアナッツ）
    best = [k for k in ALIASES if len(k) >= 5 and len(set(h)) >= 4 and set(h) <= set(k)]
    if best: return ALIASES[max(best, key=lambda k: len(set(h) & set(k)))]
    return None

CONF = {
 "mos":      dict(contains="●", maybe="△▽◇", name_col=0, cat_rows=True),
 "sushiro":  dict(contains="●", maybe="○", name_col=1, cat_col=0),
 "kura":     dict(contains="●", maybe="▲", name_col=0),
 "hama":     dict(contains="●", maybe="△", name_col=1, cat_col=0),
 "sukiya":   dict(contains="●", maybe="△", name_col=2, cat_col=0),
 "nakau":    dict(contains="●", maybe="△", name_col=2, cat_col=0),
 "katsuan":  dict(contains="●", maybe="△", name_col=2, cat_col=0),
 "jolly":    dict(contains="●", maybe="△", name_col=1, cat_col=0, cat_carry=True, cat_map={"テピイックツアァウト": "テイクアウトピッツァ", "テイそクのア他ウト": "テイクアウトその他"}),   # 縦書き2列が混ざる
 "zetteria": dict(contains="●", maybe="△", name_col=2, cat_col=0),
 "ichiban":  dict(contains="●", maybe="△", name_col=1, cat_col=0),
 "tenya":    dict(contains="●", maybe="", name_col=0, cat_blank=True),
 "joyfull":  dict(contains="●", maybe="", name_col=0, cat_blank=True),
 "yoshinoya":dict(contains="○", maybe="▲", name_col=2, carry=True),
 "kuidon":   dict(contains="●", maybe="", name_col=0, cat_blank=True),
 "kisoji":   dict(contains="●", maybe="", name_col=0, cat_blank=True),
 "dennys":   dict(contains="●", maybe="", name_col=0, cat_blank=True, nfkc=True),
 "subway":   dict(contains="●", maybe="▲", name_col=0, carry=True),   # 商品名の下に構成要素（パン・具・ソース）が並ぶ → 和集合
 "pronto":   dict(contains="●", maybe="", name_col=0),
 "misdo":    dict(contains="●", maybe="", name_col=0, cat_none=True, cat_strip="▼"),
 "takakura": dict(contains="●", maybe="", name_col=0, cat_blank=True, cat_strip="【】"),
 "krispy":   dict(contains="●", maybe="△", name_col=0, cat_none=True),
 "gongcha":  dict(contains="○", maybe="", name_col=1, cat_col=0, nfkc=True),
 "yamaokaya":dict(contains="●", maybe="△", name_col=0, min_hits=10),   # 公開は16品目
 "kagetsu":  dict(contains="●", maybe="", name_col=0, cat_none=True),   # 旧品目表（松茸あり・マカダミアなし）
 "sato":     dict(contains="○", maybe="", name_col=1, cat_col=0, cat_first=True, min_hits=8),   # 特定原材料8品目のみ
 "katsuya":  dict(contains="○", maybe="△☆", name_col=1, blank_c=True, cat_fn=lambda n: "テイクアウト" if n.startswith("TO") else "店内"),   # △=工場ライン共有・☆=店舗で調理器具共有→混入の可能性、空欄=不明→含む
 "hanamaru": dict(contains="●", maybe="▲△", name_col=1, cat_col=0, carry=True, hdr_first=True, skip_none=True, cat_carry=True),   # △=うどん調理工程での卵の付着
 "yakinikuking": dict(contains="●", maybe="", name_col=1, cat_col=0, cat_carry=True, min_hits=8),
}

def clean_name(s):
    s = re.sub(r"\s*\n\s*", " ", s or "").strip()
    s = re.sub(r"※.*$", "", s).strip().lstrip("∞").strip()
    s = s.split("／")[0].strip()          # モスの英語名を削除
    return s

def main(chain, pdf, out):
    c = CONF[chain]; items = {}; order = []; covered = set()
    header = None; cat = ""; carry_name = ""
    for one in pdf.split("+"):
      with pdfplumber.open(one) as p:
        for page in p.pages:
            if len(re.findall(r"[぀-ヿ]", page.extract_text() or "")) < 50: continue  # 外国語版ページは除外
            for t in page.extract_tables():
                for row in t:
                    cols = {i: canon((x or "").split("\n")[0] if c.get("hdr_first") else x) for i, x in enumerate(row)}   # hdr_first: 多言語見出しの1行目だけ
                    hits = {i: a for i, a in cols.items() if a}
                    if len(hits) >= c.get("min_hits", 10):
                        header = hits; covered |= set(hits.values()); continue
                    if not header or len(row) <= max(header): continue
                    raw = row[c["name_col"]] if c["name_col"] < len(row) else ""
                    name = clean_name(raw)
                    if c.get("nfkc"): name = unicodedata.normalize("NFKC", name)
                    if c.get("skip_none") and any(row[i] is None for i in header): continue   # 記号欄が読み取れていない行は判定しない（安全側）
                    marks = {header[i]: norm(row[i]) for i in header}
                    has_marks = any(marks.values())
                    if c.get("cat_rows") and name.startswith("【"):
                        cat = name.strip("【】").split("／")[0]; continue
                    if c.get("cat_none") and name and all(row[i] is None for i in header):
                        cat = name.strip(c.get("cat_strip", "")); continue          # 記号欄が結合セルの行だけを分類見出しにする（空欄の行はアレルゲンなしの商品）
                    if c.get("cat_blank") and name and not has_marks and not any(norm(x) for x in row[1:min(header)]):
                        cat = name.strip(c.get("cat_strip", "")); continue          # 記号も数値もない行は分類見出し
                    if c.get("carry"):
                        if name: carry_name = name
                        elif has_marks or any(norm(x) for x in row[c["name_col"]+1:min(header)]): name = carry_name
                    if not name or name in ("商品名","メニュー名称","品名","メニュー","Menu item"): continue
                    if len(name) < 2 or re.search(r"[가-힯]", name) or not re.search(r"[぀-ヿ一-鿿]", name): continue
                    if c.get("cat_col") is not None:
                        cc = clean_name(row[c["cat_col"]])
                        if c.get("cat_carry"): cc = cc.replace(" ", "")   # 縦書きのカテゴリ名
                        if c.get("cat_first"): cc = cc.split(" ")[0].strip("（）()")   # 結合セルに複数の分類名が入る
                        cat = c.get("cat_map", {}).get(cc, cc) or cat
                    if c.get("cat_fn"): cat = c["cat_fn"](name)
                    a = {}
                    for al, m in marks.items():
                        if c.get("blank_c") and has_marks and not m: a[al] = "c"; continue   # 記号の抜け＝不明なので含む扱い
                        if any(ch in m for ch in c["contains"]): a[al] = "c"
                        elif any(ch in m for ch in c["maybe"]): a[al] = "x"
                    if name not in items:
                        items[name] = {"n": name, "c": cat, "a": a}; order.append(name)
                    else:   # サイズ違い等は和集合（含む>可能性）
                        for al, v in a.items():
                            if items[name]["a"].get(al) != "c": items[name]["a"][al] = v
    data = {"chain": chain, "covered": sorted(covered), "items": [items[k] for k in order]}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(chain, "items", len(order), "covered", len(covered))

main(*sys.argv[1:])
