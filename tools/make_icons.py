"""icon.svg と同じ図柄の PNG アイコンを作る（iPhone は SVG のアイコンを使えず、Android のインストールやストアには PNG が要る）。
usage: python tools/make_icons.py   （Allergy_App フォルダで実行）
- icon-192.png / icon-512.png : 角丸（通常のアイコン）
- icon-maskable-512.png       : 全面塗り・図柄を縮小（Android が丸や角丸に切り抜くため）
- apple-touch-icon.png (180)  : 全面塗り（iPhone が自分で角を丸める）
- icon-1024.png               : 全面塗り（ストア掲載用）
"""
from PIL import Image, ImageDraw

GREEN, WHITE, RED = (47, 125, 109, 255), (255, 255, 255, 255), (192, 57, 43, 255)
LINE = (171, 203, 196, 255)   # 緑 35% を白の上に重ねた色

def draw(size, rounded, scale=1.0):
    S = 4   # 4倍で描いて縮小（ふちを滑らかに）
    W = size * S
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = W / 512
    if rounded: d.rounded_rectangle([0, 0, W - 1, W - 1], radius=112 * k, fill=GREEN)
    else: d.rectangle([0, 0, W, W], fill=GREEN)
    def P(x, y): return 256 * k + (x - 256) * k * scale, 256 * k + (y - 256) * k * scale
    def rr(x, y, w, h, r, c):
        (x0, y0), (x1, y1) = P(x, y), P(x + w, y + h); d.rounded_rectangle([x0, y0, x1, y1], radius=r * k * scale, fill=c)
    rr(136, 96, 240, 320, 28, WHITE)
    rr(176, 156, 160, 22, 11, LINE)
    rr(176, 206, 120, 22, 11, LINE)
    (cx, cy), r = P(256, 322), 52 * k * scale
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    rr(244, 290, 24, 64, 6, WHITE)
    rr(224, 310, 64, 24, 6, WHITE)
    return im.resize((size, size), Image.LANCZOS)

draw(192, True).save("icon-192.png")
draw(512, True).save("icon-512.png")
draw(512, False, 0.78).save("icon-maskable-512.png")
draw(180, False).convert("RGB").save("apple-touch-icon.png")
draw(1024, False).convert("RGB").save("icon-1024.png")
print("ok")
