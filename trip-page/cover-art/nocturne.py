# Nocturne Strata — layered winter night (1600x900), rendered at 2x then downsampled.
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
import sys

W, H = 3200, 1800
rng = np.random.default_rng(20270102)
out = sys.argv[1] if len(sys.argv) > 1 else 'nocturne.png'

def hexrgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)

def lerp(a, b, t): return a + (b - a) * t

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def fbm1d(n, octaves=6, seed=0, base=6):
    r = np.random.default_rng(seed); x = np.linspace(0, 1, n); y = np.zeros(n); amp = 1.0; tot = 0
    for o in range(octaves):
        k = base * 2 ** o; pts = r.standard_normal(k + 2)
        y += amp * np.interp(x * k, np.arange(k + 2), pts); tot += amp; amp *= 0.5
    return y / tot

def blur(arr, r):
    """blur a float HxW or HxWx3 array via PIL"""
    if arr.ndim == 2:
        im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(r))
        return np.asarray(im, float) / 255
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, float)

yy, xx = np.mgrid[0:H, 0:W]
u, v = xx / W, yy / H
img = np.zeros((H, W, 3))

def comp(mask, color, alpha=1.0):
    global img
    m = (mask * alpha)[..., None]
    c = color if np.ndim(color) == 3 else np.broadcast_to(color, img.shape)
    img = img * (1 - m) + c * m

# 1. Sky: ink at the top, slate in the middle, a held ember at the horizon
top, mid, low, ember = hexrgb('#070d1c'), hexrgb('#18284a'), hexrgb('#3a3d63'), hexrgb('#b8644f')
t = v[..., None]
sky = np.where(t < .45, lerp(top, mid, smoothstep(0, .45, t)), lerp(mid, low, smoothstep(.45, .62, t)))
emb = np.exp(-((v - .60) / .055) ** 2) * (0.35 + 0.65 * smoothstep(.25, .95, u))
sky = lerp(sky, ember, (emb * .8)[..., None])
img[:] = sky

# cloud strata: stretched noise, very low alpha, lit from below by the ember
cl = np.zeros((H // 8, W // 8))
r = np.random.default_rng(7)
for k, a in [(3, 1), (6, .5), (12, .25), (24, .12)]:
    g = r.standard_normal((k + 2, k * 4 + 2))
    gi = np.asarray(Image.fromarray(((g - g.min()) / (np.ptp(g)) * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BICUBIC), float) / 255
    cl += a * gi
cl = cl / 1.87
cl = np.asarray(Image.fromarray((np.clip(cl, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
band = np.exp(-((v - .40) / .16) ** 2)
cmask = smoothstep(.42, .72, cl) * band
cloudcol = lerp(hexrgb('#2a3560'), hexrgb('#7b5566'), smoothstep(.3, .58, v)[..., None])
comp(cmask * .75, cloudcol)

# 2. Stars: thinning toward the horizon, quieter on the left field
n = 1500
sx, sy = rng.uniform(0, W, n), rng.beta(1.1, 2.6, n) * H * .55
sb = rng.power(4, n)
star = np.zeros((H, W))
for x, y, b in zip(sx.astype(int), sy.astype(int), sb):
    star[y, x] = max(star[y, x], b * (1 - y / (H * .6)) * (0.55 + 0.45 * x / W))
star = np.maximum(star, blur(star, 1.6) * 3.5)
star *= (1 - cmask * .9)
img += star[..., None] * hexrgb('#e9eefc') * .95

# 3. Moon: thin crescent with a wide cold halo
mx, my, mr = W * .865, H * .15, 46
d = np.hypot(xx - mx, yy - my)
halo = np.exp(-(d / 260) ** 2) * .22 + np.exp(-(d / 70) ** 2) * .35
img += halo[..., None] * hexrgb('#c9d3f2')
disk = smoothstep(mr + 2, mr - 2, d)
cut = smoothstep(mr - 2, mr + 2, np.hypot(xx - (mx + 22), yy - (my - 14)))
crescent = disk * cut
comp(crescent, hexrgb('#f6f1df'))

# 4. Ridges: atmospheric perspective — far planes take the colour of the air
def ridge(seed, base_y, amp, octs, col, haze_top=None, snow=0.0, bump=None):
    y = base_y + amp * fbm1d(W, octs, seed)
    if bump is not None:
        cx, w, hgt = bump
        y = y - hgt * np.exp(-((np.arange(W) - cx) / w) ** 2)
    m = smoothstep(-1.5, 1.5, yy - y[None, :])
    colr = np.broadcast_to(col, img.shape).copy()
    if snow:
        crest = np.exp(-np.clip(yy - y[None, :], 0, None) / 28)
        speck = (rng.random((H, W)) < .5) * 1.0
        colr = colr + (crest * snow * (.55 + .45 * blur(speck, 3)))[..., None] * (hexrgb('#c6d0ea') - col)
    comp(m, colr)
    return y

ridge(11, H * .555, 70, 7, hexrgb('#3b4670'), snow=.35)
# ember glow sits behind the nearer ridges
ridge(23, H * .60, 55, 7, hexrgb('#2b3459'), snow=.45)
TX = W * .735
hill = ridge(37, H * .665, 60, 8, hexrgb('#1b2341'), snow=.6, bump=(TX, W * .13, H * .2))
peak_y = hill[int(TX)]
below = np.clip(yy - hill[None, :], 0, None)
forest = blur((rng.random((H, W)) < .5) * 1.0, 2.5)
fm = smoothstep(18, 60, below) * np.exp(-((xx - TX) / (W * .16)) ** 2) * (yy < H * .71)
comp(fm * smoothstep(.45, .6, forest) * .55, hexrgb('#0e1530'))


# low mist over the city
mist = np.exp(-((v - .665) / .03) ** 2) * .45
comp(mist, hexrgb('#4a5277'))

# 5. Spire: one slender vertical, luminous
spire = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(spire)
base = peak_y + 6
sd.polygon([(TX - 13, base), (TX + 13, base), (TX + 7, base - 170), (TX - 7, base - 170)], fill=255)
sd.rounded_rectangle([TX - 26, base - 214, TX + 26, base - 170], radius=12, fill=255)
sd.rectangle([TX - 9, base - 236, TX + 9, base - 214], fill=255)
sd.polygon([(TX - 3, base - 236), (TX + 3, base - 236), (TX + 1.2, base - 330), (TX - 1.2, base - 330)], fill=255)
sm = np.asarray(spire, float) / 255
spg = blur(sm, 22)
img += (spg * 1.25)[..., None] * hexrgb('#e3c8e6')
shaft = np.clip(1 - np.abs(yy - (base - 200)) / 260, 0, 1)
spcol = lerp(hexrgb('#f2e6f2'), hexrgb('#9aa6d6'), smoothstep(base - 330, base, yy)[..., None])
comp(sm, spcol)
for lyy, c in [(base - 330, '#ff5a5a'), (base - 192, '#ffe2b0')]:
    dl = np.hypot(xx - TX, yy - lyy)
    img += (np.exp(-(dl / 10) ** 2) * .9 + np.exp(-(dl / 40) ** 2) * .2)[..., None] * hexrgb(c)
# a scatter of lights on the crown of the hill
for _ in range(240):
    lx = rng.normal(TX, W * .05); ly = hill[int(np.clip(lx, 0, W - 1))] + abs(rng.normal(0, 26)) + 6
    if 0 < lx < W and ly < H:
        img[int(ly), int(lx)] += hexrgb('#ffd59a') * rng.uniform(.4, 1)

# 6. City: a horizontal band of towers, windows in amber
city = np.zeros((H, W)); win = np.zeros((H, W))
skyline_base = H * .705
x = 0
while x < W:
    w = int(rng.uniform(22, 70)); far_left = x < W * .38
    near_hill = np.exp(-((x - TX) / (W * .09)) ** 2)
    h = rng.uniform(16, 60) if far_left else rng.uniform(26, 120) * (1 + .9 * np.exp(-((x - W * .55) / (W * .07)) ** 2)) * (1 - .55 * near_hill)
    if rng.random() < .12 and not far_left: h *= 1.6
    top_y = int(skyline_base - h)
    city[top_y:int(skyline_base), x:x + w - 3] = 1
    dens = .1 if far_left else .34
    for wy in range(top_y + 8, int(skyline_base) - 6, 12):
        for wx in range(x + 5, x + w - 8, 9):
            if rng.random() < dens:
                win[wy:wy + 4, wx:wx + 3] = rng.uniform(.35, 1)
    x += w
city = city * smoothstep(W * .02, W * .3, xx)
far = np.zeros((H, W)); x = 0
while x < W:
    w = int(rng.uniform(18, 50)); h = rng.uniform(20, 90) * (1 - .6 * np.exp(-((x - TX) / (W * .08)) ** 2))
    far[int(skyline_base - 14 - h):int(skyline_base), x:x + w - 2] = 1; x += w
far = far * smoothstep(W * .15, W * .45, xx)
comp(far, hexrgb('#262f52'), .85)
farwin = (rng.random((H, W)) < .006) * far
img += blur(farwin, 1.2)[..., None] * hexrgb('#ffcf8a') * 3  # left side stays low and quiet
win = win * city
comp(city, hexrgb('#0f162b'))
wcol = lerp(hexrgb('#ffcf86'), hexrgb('#ff9a62'), rng.random((H, W))[..., None] * .4)
img += (win[..., None] * wcol * .95) + blur(win, 6)[..., None] * hexrgb('#ffb070') * .9

# 7. Bridge: a dark span with a chain of lamps
by = int(H * .73)
bridge = np.zeros((H, W)); bridge[by - 5:by + 4, int(W * .18):] = 1
for px in range(int(W * .2), W, 120):
    bridge[by:by + 46, px:px + 10] = 1
comp(bridge, hexrgb('#0c1226'))
lamps = np.zeros((H, W))
for px in range(int(W * .19), W, 40):
    lamps[by - 9, px] = 1
img += blur(lamps, 2.2)[..., None] * hexrgb('#ffd08a') * 26 + blur(lamps, 10)[..., None] * hexrgb('#ff9f60') * 10

# 8. Water: dark glass broken into threads of reflected light
wy0 = by + 46
water = smoothstep(wy0 - 2, wy0 + 2, yy) * (yy < H * .93)
wcolr = lerp(hexrgb('#141f3d'), hexrgb('#0a1124'), smoothstep(wy0, H, yy)[..., None])
comp(water, wcolr)
colsum = win[int(H * .4):by, :].sum(axis=0)
src = np.clip(colsum / 6, 0, 1) * (rng.random(W) < .55) + lamps[by - 9, :] * 1.0
src = blur(np.clip(src, 0, 1)[None, :].repeat(5, 0), 2.5)[2] * 2.2
refl = np.zeros((H, W))
for y in range(wy0, int(H * .93)):
    k = (y - wy0) / (H * .93 - wy0)
    shift = int(rng.normal(0, 3 + 10 * k))
    row = np.roll(src, shift) * (rng.random() < (.75 - .5 * k)) * (1 - k) ** 1.6
    refl[y] = row
refl = blur(np.clip(refl, 0, 1), 1.6)
ripple = (np.sin(yy * .9 + rng.random((H, W)) * 2) > .2)
img += (refl * ripple)[..., None] * hexrgb('#ffc37e') * 1.5
# the spire's own long reflection
sref = np.exp(-((xx - TX) / 9) ** 2) * smoothstep(wy0, wy0 + 40, yy) * (1 - smoothstep(wy0, H * .93, yy)) * (yy < H * .93)
img += (sref * ripple * .8)[..., None] * hexrgb('#d9c6ee')

# 9. Near bank: a band of snow, softly lit from the river
bank_top = H * .925 + 18 * fbm1d(W, 5, 51)
bank = smoothstep(-1.5, 1.5, yy - bank_top[None, :])
bankcol = lerp(hexrgb('#46527a'), hexrgb('#1c2442'), smoothstep(H * .92, H, yy)[..., None])
comp(bank, bankcol)

# 10. Left field: deepen to hold silence (and white words)
left = (1 - smoothstep(.05, .62, u)) ** 1.4 * .62
comp(left, hexrgb('#060b18'))
vign = smoothstep(.55, 1.05, np.hypot((u - .62) * 1.1, (v - .45) * 1.4)) * .55
comp(vign, hexrgb('#050913'))

# 11. Snow in three depths
def snow(n, rmin, rmax, blur_r, alpha, seed):
    r = np.random.default_rng(seed)
    layer = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = r.uniform(0, W), r.uniform(0, H); rad = r.uniform(rmin, rmax)
        dr.ellipse([x - rad, y - rad, x + rad, y + rad], fill=int(255 * r.uniform(.5, 1)))
    a = np.asarray(layer.filter(ImageFilter.GaussianBlur(blur_r)), float) / 255
    return a * alpha

flakes = snow(2200, .8, 1.6, .6, .55, 1) + snow(520, 2.2, 3.6, 1.0, .75, 2) + snow(70, 7, 12, 5, .55, 3)
img = img + flakes[..., None] * (hexrgb('#eef2ff') - img) * .9

# 12. Grain: paper fibre over everything
grain = rng.normal(0, 4.2, (H, W))
img = img + grain[..., None]

final = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.LANCZOS)
final.save(out)
print('saved', out, final.size)
