#!/usr/bin/env python3
"""앱 아이콘 생성 (그림책 + 별 + ABC)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 1024
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))

# 대각선 그라데이션 배경
bg = Image.new('RGB', (S, S))
d = ImageDraw.Draw(bg)
c1 = (139, 116, 255)   # violet
c2 = (255, 128, 150)   # coral pink
for y in range(S):
    for_x = y / (S - 1)
    r = int(c1[0] + (c2[0] - c1[0]) * for_x)
    g = int(c1[1] + (c2[1] - c1[1]) * for_x)
    b = int(c1[2] + (c2[2] - c1[2]) * for_x)
    d.line([(0, y), (S, y)], fill=(r, g, b))
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=190, fill=255)
img.paste(bg, (0, 0), mask)

dr = ImageDraw.Draw(img)

# 부드러운 하이라이트
hi = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(hi).ellipse([-S * 0.25, -S * 0.45, S * 0.75, S * 0.25], fill=(255, 255, 255, 46))
img = Image.alpha_composite(img, hi)
dr = ImageDraw.Draw(img)

# 펼친 책 (흰색 두 페이지)
white = (255, 253, 248, 255)
shadow = (60, 30, 110, 70)
dr.rounded_rectangle([140 + 14, 470 + 18, 512 + 14, 830 + 18], radius=46, fill=shadow)
dr.rounded_rectangle([512 - 14 + 14, 470 + 18, 884 + 14, 830 + 18], radius=46, fill=shadow)
dr.rounded_rectangle([140, 470, 512, 830], radius=46, fill=white)
dr.rounded_rectangle([512, 470, 884, 830], radius=46, fill=(245, 240, 255, 255))
# 책등
dr.rounded_rectangle([498, 470, 526, 830], radius=10, fill=(226, 216, 250, 255))

# 페이지 위 글자 ABC
def font(size, bold=True):
    paths = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
        '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

f = font(190)
txt = 'ABC'
tw = dr.textlength(txt, font=f)
dr.text((512 - tw / 2, 610), txt, font=f, fill=(123, 97, 255, 255))

f2 = font(104)
for i, ch in enumerate('가나다'):
    w = dr.textlength(ch, font=f2)
    dr.text((205 + i * 100 - w / 2 + 40, 470), '', font=f2, fill=(255, 255, 255, 0))

# 별 (오른쪽 위)
def star(cx, cy, r_out, r_in, fill, outline=None, w=0):
    import math
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    dr.polygon(pts, fill=fill, outline=outline, width=w)

star(760, 292, 118, 50, (255, 196, 46, 255), (255, 255, 255, 255), 10)

img.save(os.path.join(ROOT, 'tools', 'icon-master.png'))

for size, name in [(1024, 'icon-1024.png'), (512, 'icon-512.png'), (192, 'icon-192.png'),
                   (180, 'apple-touch-icon.png'), (32, 'icon-32.png')]:
    out = img.resize((size, size), Image.LANCZOS)
    if name == 'apple-touch-icon.png':
        # iOS: 투명도 없이 꽉 찬 사각형
        flat = Image.new('RGB', (size, size), (139, 116, 255))
        flat.paste(out, (0, 0), out)
        flat.save(os.path.join(ROOT, name))
    else:
        out.save(os.path.join(ROOT, name))
print('icons ok')
