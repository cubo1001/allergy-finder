"""表の形が特殊なPDFを共通JSONに変換する。 usage: pdf2_extract.py <chain> <pdf> <out.json>
cocoichi: 見出しが結合セル（英語行で順番を判定）。凡例が無いため ○◎●▲ と「不明」はすべて「含む」扱い（安全側）
kappa:    2行が1セルに改行で結合されている（改行で分けて対応させる）
"""
import sys, re, json, unicodedata, pdfplumber
sys.stdout.reconfigure(encoding="utf-8")
chain, pdf, out = sys.argv[1:4]
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
items = {}
def add(name, cat, a):
    name = unicodedata.normalize("NFKC", name).replace("(cid:1)", "")
    name = name.translate(str.maketrans("⻄⻨⻑⻩⻝", "西麦長黄食"))   # NFKC で直らない部首文字
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) < 2 or not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", name): return
    m = items.setdefault(name, {"n": name, "c": cat, "a": {}})
    for k, v in a.items():
        if m["a"].get(k) != "c": m["a"][k] = v

if chain == "cocoichi":
    EN = [("Salmon roe","いくら"),("Macadamia nuts","マカダミアナッツ"),("Japanese yam","やまいも"),("Cashew nuts","カシューナッツ"),
          ("Eggs","卵"),("Milk","乳"),("Wheat","小麦"),("Buckwheat","そば"),("Peanuts","落花生"),("Shrimp","えび"),("Crab","かに"),
          ("Walnuts","くるみ"),("Abalone","あわび"),("Squid","いか"),("Oranges","オレンジ"),("Kiwi","キウイフルーツ"),("Beef","牛肉"),
          ("Salmon","さけ"),("Mackerel","さば"),("Soybeans","大豆"),("Chicken","鶏肉"),("Pork","豚肉"),("Peaches","もも"),
          ("Apples","りんご"),("Gelatin","ゼラチン"),("Bananas","バナナ"),("Sesame","ごま"),("almond","アーモンド")]
    def en_cols(cell):
        s = re.sub(r"\s+", " ", cell or "").strip(); res = []
        while s:
            for k, v in EN:
                if s.startswith(k): res.append(v); s = s[len(k):].strip(); break
            else: return None
        return res
    def jname(cell):
        lines = [l for l in (cell or "").split("\n") if re.search(r"[^\x00-\x7f]", l)]
        n = "".join(re.sub(r"\s+[A-Za-z][\x00-\x7f]*$", "", l).strip() for l in lines)
        return re.sub(r"\s*\*.*$", "", n).strip()   # 「* ポークソースをベースとした場合」などの注記を除く
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            if "Maker's Pier" in (pg.extract_text() or "")[:200]: continue   # 特殊店舗の表は除外
            for tb in pg.extract_tables():
                cols, cat = None, ""
                for r in tb:
                    if len(r) < 10: continue
                    if r[3] and r[3].startswith("卵"): cat = jname(r[1]); continue   # 日本語の見出し行（2列目がカテゴリ名）
                    ec = [en_cols(c) for c in r[3:]]
                    if all(x for x in ec): cols = ec; continue
                    if not cols: continue
                    marks = [re.sub(r"\s+", " ", c or "").strip() for c in r[3:]]
                    name = jname(r[1])
                    if not any(marks):
                        if name: cat = re.sub(r"\(.*", "", name).strip()
                        continue
                    a = {}
                    for col, m in zip(cols, marks):
                        toks = m.split(" ")
                        if len(toks) != len(col): a = None; break
                        for al, t in zip(col, toks):
                            if re.search(r"[○◎●▲]|不明", t): a[al] = "c"
                    if a is None: print("skip", name, marks); continue
                    add(name, cat, a)
    covered, no_contam = ALL, True
elif chain in ("kappa", "freshness", "gyukaku"):
    FIX = {"⼩⻨": "小麦", "鮭": "さけ", "桃": "もも", "キウイ": "キウイフルーツ", "マカダミア": "マカダミアナッツ", "カシュー": "カシューナッツ"}
    def canon(h):
        h = unicodedata.normalize("NFKC", (h or "").replace("\n", "")).replace(" ", "")
        for k, v in FIX.items():
            if h == unicodedata.normalize("NFKC", k) or h == k: h = v
        h = {"小麦": "小麦"}.get(h, h)
        return h if h in ALL else None
    covered = set()
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            for tb in pg.extract_tables():
                hdr = None
                for r in tb:
                    names = [canon(c) for c in r]
                    if sum(1 for x in names if x) >= 20:
                        hdr = {i: x for i, x in enumerate(names) if x}; covered |= set(hdr.values())
                        ci = next(i for i, c in enumerate(r) if c and "カテゴリ" in c); ni = next(i for i, c in enumerate(r) if c and "メニュー名" in c)
                        continue
                    if not hdr or len(r) <= max(hdr): continue
                    ns = (r[ni] or "").split("\n"); cs = (r[ci] or "").split("\n")
                    cols = {i: (r[i] or "").split("\n") for i in hdr}
                    if any(len(v) != len(ns) for v in cols.values()):
                        print("skip", ns); continue
                    for k, n in enumerate(ns):
                        add(n, cs[k] if k < len(cs) else "", {hdr[i]: "c" for i in hdr if cols[i][k].strip() == "●"})
    covered, no_contam = sorted(covered), True
elif chain == "kourakuen":
    # 見出しは縦書きで崩れるため、PDFの列順（小麦 乳 卵 そば…）を固定で使う。● 含む / ▲ 製造ライン・調理で共有・接触
    ORDER = ["小麦","乳","卵","そば","落花生","えび","かに","くるみ","牛肉","豚肉","鶏肉","大豆","あわび","いか","さけ","さば","いくら",
             "キウイフルーツ","マカダミアナッツ","もも","やまいも","りんご","ゼラチン","オレンジ","バナナ","ごま","アーモンド","カシューナッツ"]
    MK = {"●", "▲", "-", "―", "ー", "－"}
    cat = ""
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            for tb in pg.extract_tables():
                for r in tb:
                    r = [(c or "").strip() for c in r]
                    while r and not r[-1]: r.pop()   # 右端の空セルを除く
                    if len(r) < 31: continue
                    marks = r[-28:]
                    if not all(m in MK for m in marks) or not any(m in ("●", "▲", "-") for m in marks): continue
                    head = [c for c in r[:-28]]
                    if head[0]: cat = head[0].replace("\n", "")
                    name = next((c for c in head[1:] if c), "")
                    add(name.replace("\n", ""), cat, {al: ("c" if m == "●" else "x") for al, m in zip(ORDER, marks) if m in ("●", "▲")})
    covered, no_contam = ALL, False
elif chain == "royalhost":
    # 表ではなくテキスト行：「品名 ｴﾈﾙｷﾞｰ たんぱく質 脂質 炭水化物 食塩 記号×29」。記号が次の行に続くことがある
    # 列順は見出しの x 座標で確認（カシューナッツ・キウイ・マカダミアは2段見出しで、えびの次・オレンジの次・豚肉の次）
    # ● 含む / △ 製造元でのコンタミ / 調査中（ピスタチオ以外なら安全側で「含む」）
    ORDER = ["えび","カシューナッツ","かに","くるみ","小麦","そば","卵","乳","落花生","アーモンド","あわび","いか","いくら","オレンジ",
             "キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","ピスタチオ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
    TOK = {"-", "●", "△", "調査中"}
    row = re.compile(r"^(.+?)\s+\d+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+(.*)$")
    with pdfplumber.open(pdf) as p:
        lines = []
        for pg in p.pages: lines += (pg.extract_text() or "").splitlines()
    cat, i = "", 0
    while i < len(lines):
        l = unicodedata.normalize("NFKC", lines[i]).strip(); i += 1
        if "エネルギー" in l: cat = l.split("エネルギー")[0].strip(); continue
        m = row.match(l)
        if not m: continue
        name, rest = m.group(1), m.group(2).split()
        toks = [t for t in rest if t in TOK]
        while len(toks) < len(ORDER) and i < len(lines):   # 続きの行（「調査中」だけの行や記号だけの行）
            nxt = unicodedata.normalize("NFKC", lines[i]).split()
            if not nxt or not all(t in TOK for t in nxt): break
            # 28個で「調査中」が別行に出るのはピスタチオ欄
            if nxt == ["調査中"] and len(toks) == len(ORDER) - 1: toks.insert(ORDER.index("ピスタチオ"), "調査中")
            else: toks += nxt
            i += 1
        if len(toks) == len(ORDER) - 1: toks.insert(ORDER.index("ピスタチオ"), "-")
        if len(toks) != len(ORDER): print("skip", name, len(toks)); continue
        a = {}
        for al, t in zip(ORDER, toks):
            if al not in ALL: continue
            if t in ("●", "調査中"): a[al] = "c"
            elif t == "△": a[al] = "x"
        add(name, cat, a)
    covered, no_contam = ALL, False
elif chain in ("pepper", "ikinari"):
    # テキスト行「品名 記号×29」。○ 含む / △ 製造元でのコンタミ / ※ 魚醤由来（魚介類の列のみ）。旧品目表（まつたけあり・マカダミアなし）
    # ikinari（同じペッパーフードサービス）は28品目・〇／―。品名の先頭に飾り文字「2」が入る
    ORDER = ["小麦","卵","乳","そば","落花生","えび","かに","くるみ","あわび","いか","いくら","オレンジ","キウイフルーツ","牛肉","さけ","さば",
             "大豆","鶏肉","豚肉","まつたけ","もも","やまいも","りんご","ゼラチン","バナナ","ごま","カシューナッツ","アーモンド","魚介類"]
    if chain == "ikinari":
        ORDER = ["小麦","卵","乳","そば","落花生","くるみ","えび","かに","あわび","いか","いくら","オレンジ","キウイフルーツ","牛肉","さけ","さば",
                 "大豆","鶏肉","豚肉","もも","やまいも","りんご","ゼラチン","バナナ","ごま","カシューナッツ","アーモンド","マカダミアナッツ"]
    TOK = {"○", "〇", "-", "－", "―", "△", "※"}
    cat = ""
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            for l in (pg.extract_text() or "").splitlines():
                w = l.split()
                if "小麦" in w and "卵" in w:   # 見出し行（先頭がカテゴリ名）
                    cat = w[0] if w[0] != "小麦" else cat; continue
                k = len(w)
                while k > 0 and w[k - 1] in TOK: k -= 1
                if len(w) - k != len(ORDER) or k == 0: continue
                name = " ".join(w[:k])
                if chain == "ikinari": name = re.sub(r"^[12]", "", name)
                a = {}
                for al, t in zip(ORDER, w[k:]):
                    if al not in ALL: continue
                    if t in ("○", "〇"): a[al] = "c"
                    elif t == "△": a[al] = "x"
                add(name, cat, a)
    covered, no_contam = [x for x in ORDER if x in ALL], False
elif chain == "osakaohsho":
    # 見出しは3行に分かれた縦書き。列の並び（2〜29列目）は固定: 小麦 卵 乳 落花生 そば えび かに くるみ …
    ORDER = ["小麦","卵","乳","落花生","そば","えび","かに","くるみ","あわび","いか","いくら","オレンジ","キウイフルーツ","牛肉","さけ","さば",
             "大豆","鶏肉","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン","バナナ","ごま","カシューナッツ","アーモンド"]
    cat = ""
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            for tb in pg.extract_tables():
                for r in tb:
                    r = [(c or "").strip() for c in r]
                    if len(r) != 32 or not r[1] or r[1] == "商品名": continue
                    # 見出し行の確認（2行目の3列目が「小麦」）
                    if r[2].replace("\n", "") == "小麦": continue
                    if r[0]: cat = r[0].replace("\n", "")
                    marks = r[2:30]
                    if not all(m in ("", "●", "△", "▲") for m in marks): continue
                    add(r[1].replace("\n", " "), cat, {al: ("c" if m == "●" else "x") for al, m in zip(ORDER, marks) if m})
    covered, no_contam = ALL, True
elif chain == "steakdon":
    # 5つのPDF（+ でつなぐ）。○ 含む / ▲ 原材料のコンタミ。「※小麦由来原料」「※ごま由来原料」列は注釈なので無視。アーモンド・マカダミアは未掲載
    H = {"卵":"卵","小麦":"小麦","乳":"乳","えび":"えび","かに":"かに","そば":"そば","落花生":"落花生","くるみ":"くるみ","Cナッツ":"カシューナッツ",
         "大豆":"大豆","鶏肉":"鶏肉","豚肉":"豚肉","牛肉":"牛肉","あわび":"あわび","いか":"いか","さば":"さば","鮭":"さけ","イクラ":"いくら",
         "山芋":"やまいも","オレンジ":"オレンジ","キウイ":"キウイフルーツ","桃":"もも","りんご":"りんご","バナナ":"バナナ","ゼラチン":"ゼラチン","ごま":"ごま"}
    CAT = {"st":"ステーキ・ハンバーグ","side":"サイド・ソース","lunch":"ランチ","gentei":"期間限定","to":"テイクアウト"}
    for one in pdf.split("+"):
        fcat = next((v for k, v in CAT.items() if re.sub(r".pdf$", "", one).endswith("_" + k)), "")
        with pdfplumber.open(one) as p:
            for pg in p.pages:
                for tb in pg.extract_tables():
                    cols = None
                    for r in tb:
                        c = [re.sub(r"\s+", "", x or "") for x in r]
                        if c and c[0] == "メニュー名" and "卵" in c:
                            cols = {i: H[h] for i, h in enumerate(c) if h in H}; continue
                        if not cols or not c[0]: continue
                        marks = [c[i] for i in cols if i < len(c)]
                        if len(marks) != len(cols) or not all(m in ("-", "－", "○", "▲") for m in marks): continue
                        add(c[0], fcat, {al: ("c" if c[i] == "○" else "x") for i, al in cols.items() if c[i] in ("○", "▲")})
    covered, no_contam = sorted(set(H.values())), False
elif chain.startswith("stm_"):
    # サンマルクグループ共通（stm_cafe / stm_kamakura / stm_kurashiki / stm_saintmarc）。2〜9列目に特定原材料8品目の名前、10列目「その他」に残り20品目の名前を列挙
    ORDER = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "くるみ"]
    AL = {"キウイ": "キウイフルーツ", "桃": "もも", "山芋": "やまいも", "乳成分": "乳", "麦": "小麦", "りん": "りんご"}   # 「りん」はセル幅で切れた りんご
    cat = ""
    with pdfplumber.open(pdf) as p:
        for pg in p.pages:
            for tb in pg.extract_tables():
                for r in tb:
                    c = [re.sub(r"\s+", " ", x or "").strip() for x in r]
                    if len(c) < 10 or not c[0] or c[0] == "メニュー名称": continue
                    if all(x is None for x in r[1:10]): cat = c[0]; continue
                    a = {al: "c" for al, x in zip(ORDER, c[1:9]) if x}
                    ws = [AL.get(w, w) for w in re.split(r"[ 、,・]+", unicodedata.normalize("NFKC", c[9])) if w]
                    k = 0
                    while k < len(ws):
                        w = ws[k]
                        if w not in ALL and k + 1 < len(ws) and AL.get(w + ws[k + 1], w + ws[k + 1]) in ALL:   # セル内で折り返された名前
                            w = AL.get(w + ws[k + 1], w + ws[k + 1]); k += 1
                        if w in ALL: a[w] = "c"
                        else: print("?? unknown", w, "in", c[0])
                        k += 1
                    add(re.sub(r"^[0-9０-９]+\s*", "", c[0]), cat, a)
    covered, no_contam = ALL, True
json.dump({"chain": chain, "covered": sorted(covered), "no_contam": no_contam, "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(chain, "items", len(items), "covered", len(covered))
