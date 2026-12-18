# Generates aurora and hazy-daytime backgrounds at 1920x1080 with film grain.
# Usage: python3 scenery.py <out_dir>
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
OUT = sys.argv[1]
Y = np.linspace(0, 1, H)[:, None]
X = np.linspace(0, 1, W)[None, :]


def smooth_noise(rng, n, scale):
    """1-D value noise along x, length W, feature size ~ W/scale."""
    pts = rng.normal(0, 1, scale + 3)
    xs = np.linspace(0, scale, n)
    i = np.floor(xs).astype(int)
    t = xs - i
    t = t * t * (3 - 2 * t)
    return pts[i] * (1 - t) + pts[i + 1] * t


def ridge(rng, base, amp, roughness=6):
    h = np.zeros(W)
    for k in range(1, roughness + 1):
        h += smooth_noise(rng, W, 2 ** k) * amp / (1.7 ** k)
    return base + h


def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def grain(img, rng, strength):
    g = rng.normal(0, strength, (H, W, 1))
    return img + g  # monochrome grain, like film


def dreamy(arr, soften, bloom, threshold=40):
    """Soft focus plus a glow that spreads from the bright areas."""
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    soft = np.array(img.filter(ImageFilter.GaussianBlur(soften)), float)
    glow = np.array(img.filter(ImageFilter.GaussianBlur(48)), float)
    return soft + np.clip(glow - threshold, 0, None) * bloom


def vivid(arr, amount):
    """Push colours away from grey by `amount` (1 = unchanged)."""
    lum = (arr * np.array([0.299, 0.587, 0.114])).sum(axis=2, keepdims=True)
    return lum + (arr - lum) * amount


def save(arr, name, rng, strength):
    arr = grain(arr, rng, strength)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(f"{OUT}/{name}.jpg", quality=86)


# ---------------- Auroras ----------------
AURORAS = [
    # name, low colour, high colour, sky top, sky horizon, foreground, reflection
    ("aurora-01", [60, 255, 150], [120, 90, 255], [3, 6, 18], [10, 24, 44], "ridges", False),
    ("aurora-02", [40, 230, 200], [60, 120, 255], [2, 5, 16], [8, 20, 40], "trees", False),
    ("aurora-03", [80, 255, 120], [255, 80, 170], [4, 4, 16], [18, 16, 40], "lake", True),
    ("aurora-04", [150, 255, 110], [60, 200, 160], [2, 8, 14], [10, 30, 34], "trees", True),
    ("aurora-05", [255, 90, 140], [140, 80, 255], [6, 3, 14], [30, 12, 34], "ridges", False),
    ("aurora-06", [50, 220, 255], [170, 110, 255], [2, 4, 14], [12, 18, 46], "lake", True),
]


def aurora(name, low, high, top, horizon, fg, reflect, seed):
    rng = np.random.default_rng(seed)
    sky = lerp(top, horizon, (Y ** 1.6)[..., None])
    sky = np.broadcast_to(sky, (H, W, 3)).copy()
    # Stars, brighter few, fading toward the horizon.
    stars = rng.random((H, W))
    starmask = (stars > 0.9988) * (1 - Y) ** 1.5
    sky += starmask[..., None] * rng.uniform(120, 230, (H, W, 1))
    light = np.zeros((H, W, 3))
    horizon_y = 0.72 if fg != "lake" else 0.6
    for band in range(rng.integers(2, 4)):
        center = 0.26 + 0.14 * rng.random() + 0.09 * smooth_noise(rng, W, 3)[None, :]
        center = np.clip(center, 0.12, horizon_y - 0.16)
        # Curtain: sharp lower edge, a shorter soft fade upward, so dark sky stays above.
        d = Y - center
        lower = np.exp(-np.clip(d, 0, None) / 0.014)
        upper = np.exp(-np.clip(-d, 0, None) / (0.1 + 0.08 * rng.random()))
        shape = np.where(d > 0, lower, upper)
        # Soft vertical rays: gentle, uneven, not a barcode.
        rays = 0.62 + 0.38 * np.clip(smooth_noise(rng, W, 80) * 0.7 + smooth_noise(rng, W, 24) * 0.3, -1, 1)[None, :]
        # Brightness comes and goes along the band.
        strength = np.clip(0.6 + smooth_noise(rng, W, 3) * 0.5, 0.15, 1)[None, :] ** 1.1 * (0.85 + 0.3 * rng.random())
        mix = np.clip(-d / 0.12, 0, 1)  # low colour at the base, high colour above
        colour = lerp(low, high, mix[..., None])
        light += (shape * rays * strength)[..., None] * colour * 1.9
    # Roll off highlights instead of clipping, so overlapping bands stay coloured.
    light = 235 * (1 - np.exp(-light / 170))
    light = np.array(Image.fromarray(np.clip(light, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), float)
    img = sky + light * 0.95
    # Faint glow on the horizon.
    img += (np.exp(-((Y - horizon_y) / 0.06) ** 2))[..., None] * np.array(low, float) * 0.08

    if fg == "lake":
        water = int(horizon_y * H)
        hills = ridge(rng, horizon_y - 0.03, 0.04)
        mask = Y >= hills[None, :]
        img = np.where(mask[..., None], np.array([3, 5, 10.]), img)
        if reflect:
            above = img[:water][::-1]
            n = H - water
            refl = above[:n] if above.shape[0] >= n else np.pad(above, ((0, n - above.shape[0]), (0, 0), (0, 0)), mode="edge")
            ripple = 0.55 + 0.1 * np.sin(np.arange(n)[:, None] * 0.9 + X * 40)
            img[water:] = refl * ripple[..., None] * 0.55 + np.array([2, 4, 9.]) * 0.45
    else:
        for i, (base, shade) in enumerate([(horizon_y - 0.02, 9), (horizon_y + 0.06, 5), (horizon_y + 0.16, 2)]):
            line = ridge(rng, base, 0.05 if fg == "ridges" else 0.02)
            img = np.where((Y >= line[None, :])[..., None], np.array([shade, shade + 2, shade + 6.]), img)
        if fg == "trees":
            pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
            draw = ImageDraw.Draw(pil)
            base_y = int((horizon_y + 0.1) * H)
            x = -20
            while x < W + 40:
                h = rng.uniform(60, 190)
                w = h * rng.uniform(0.28, 0.4)
                yb = base_y + rng.uniform(-10, 30)
                for tier in range(4):  # stacked triangles read as a pine
                    ty = yb - h * tier / 4.2
                    tw = w * (1 - tier * 0.2)
                    draw.polygon([(x - tw / 2, ty), (x + tw / 2, ty), (x, ty - h / 2.2)], fill=(2, 4, 8))
                draw.rectangle([0, yb, W, H], fill=(2, 4, 8))
                x += rng.uniform(14, 40)
            img = np.array(pil, float)
    save(dreamy(img, 4, 0.6), name, rng, 13)


# ---------------- Hazy daytime: lakes, rivers, plains ----------------
def noise2d(rng, rows, cols, octaves=4):
    """Smooth 2-D noise (-1..1) at full size, from small random grids scaled up."""
    total = np.zeros((H, W))
    amp = 1.0
    for o in range(octaves):
        r, c = rows * 2 ** o, cols * 2 ** o
        cell = Image.fromarray(((rng.random((r, c)) * 255)).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        total += (np.array(cell, float) / 127.5 - 1) * amp
        amp *= 0.5
    return total / 1.9


def sky_with_clouds(rng, top, horizon, horizon_y, sun_x, sun_y):
    t = np.clip(Y / horizon_y, 0, 1)
    sky = np.broadcast_to(lerp(top, horizon, (t ** 0.9)[..., None]), (H, W, 3)).copy()
    clouds = np.clip(noise2d(rng, 3, 5) * 1.4 - 0.1, 0, 1) * (1 - t) ** 0.5
    sky = lerp(sky, np.array(horizon, float) * 1.04 + 6, (clouds * 0.55)[..., None])
    sun = np.exp(-(((X - sun_x) / 0.06) ** 2 + ((Y - sun_y) / 0.1) ** 2))
    glow = np.exp(-(((X - sun_x) / 0.4) ** 2 + ((Y - sun_y) / 0.3) ** 2))
    return sky + sun[..., None] * 46 + glow[..., None] * np.array([22, 16, 8.])


def far_hills(img, rng, horizon_y, colour, height=0.035):
    line = ridge(rng, horizon_y - height, height * 0.6, roughness=4)
    mask = (Y >= line[None, :]) & (Y < horizon_y)
    return np.where(mask[..., None], lerp(img, colour, 0.55), img)


def lake(name, top, horizon, far, water_tint, sun_x, seed):
    rng = np.random.default_rng(seed)
    hy = 0.56
    img = sky_with_clouds(rng, top, horizon, hy, sun_x, 0.3)
    img = far_hills(img, rng, hy, far)
    water = int(hy * H)
    refl = img[:water][::-1][: H - water]
    if refl.shape[0] < H - water:
        refl = np.pad(refl, ((0, H - water - refl.shape[0]), (0, 0), (0, 0)), mode="edge")
    # Gentle horizontal ripples, longer near the viewer.
    rows = np.arange(H - water)[:, None]
    ripple = noise2d(rng, 60, 4, 2)[: H - water] * 0.06
    depth = (rows / (H - water))
    img[water:] = lerp(refl * (1 + ripple[..., None]), water_tint, (0.25 + 0.35 * depth)[..., None])
    return img


def river(name, top, horizon, far, ground, water_tint, sun_x, seed):
    rng = np.random.default_rng(seed)
    hy = 0.5
    img = sky_with_clouds(rng, top, horizon, hy, sun_x, 0.28)
    img = far_hills(img, rng, hy, far, 0.025)
    d = np.clip((Y - hy) / (1 - hy), 0, 1)  # 0 at the horizon, 1 at the bottom
    land = lerp(far, ground, (d ** 0.7)[..., None])
    land = land * (1 + noise2d(rng, 12, 3, 3)[..., None] * 0.05)
    img = np.where((Y >= hy)[..., None], land, img)
    # A meandering river that widens toward the viewer.
    phase = rng.uniform(0, 6.28)
    centre = 0.5 + 0.18 * np.sin(d * 7 + phase) * d ** 0.6 + 0.05 * np.sin(d * 19 + phase)
    width = 0.004 + 0.22 * d ** 1.9
    mask = (np.abs(X - centre) < width / 2) & (Y >= hy)
    sky_mirror = lerp(horizon, top, d[..., None] * 0.6)
    img = np.where(mask[..., None], lerp(sky_mirror, water_tint, 0.3), img)
    return img


def plains(name, top, horizon, far, ground, sun_x, seed):
    rng = np.random.default_rng(seed)
    hy = 0.6
    img = sky_with_clouds(rng, top, horizon, hy, sun_x, 0.34)
    d = np.clip((Y - hy) / (1 - hy), 0, 1)
    land = lerp(far, ground, (d ** 0.6)[..., None])
    # Soft field bands and gentle swells.
    bands = noise2d(rng, 30, 2, 2) * 0.06 + noise2d(rng, 4, 3, 3) * 0.05
    land = land * (1 + bands[..., None])
    horizon_line = hy + 0.012 * noise2d(rng, 1, 6, 2)[0][None, :]
    img = np.where((Y >= horizon_line)[..., None], land, img)
    # A few far trees, as soft blobs on the horizon.
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(pil)
    tree = tuple(int(c) for c in lerp(far, ground, 0.55))
    for _ in range(rng.integers(3, 7)):
        x = rng.uniform(0.05, 0.95) * W
        r = rng.uniform(8, 22)
        y = hy * H - r * 0.4
        draw.ellipse([x - r, y - r, x + r, y + r], fill=tree)
    return np.array(pil, float)


DAY = [
    ("day-01-lake-dawn", lake, dict(top=[120, 120, 214], horizon=[255, 170, 150], far=[200, 120, 170], water_tint=[150, 120, 210], sun_x=0.66)),
    ("day-02-lake-turquoise", lake, dict(top=[70, 160, 220], horizon=[200, 240, 236], far=[90, 170, 170], water_tint=[40, 190, 190], sun_x=0.3)),
    ("day-03-river-sunset", river, dict(top=[240, 120, 90], horizon=[255, 200, 120], far=[240, 150, 110], ground=[170, 90, 60], water_tint=[255, 180, 120], sun_x=0.55)),
    ("day-04-river-emerald", river, dict(top=[90, 180, 220], horizon=[214, 246, 220], far=[120, 200, 150], ground=[30, 140, 80], water_tint=[120, 210, 230], sun_x=0.75)),
    ("day-05-plains-golden", plains, dict(top=[90, 150, 230], horizon=[255, 220, 150], far=[250, 190, 90], ground=[230, 150, 30], sun_x=0.4)),
    ("day-06-plains-magenta", plains, dict(top=[150, 90, 200], horizon=[255, 180, 200], far=[230, 130, 190], ground=[150, 60, 150], sun_x=0.62)),
]


for k, a in enumerate(AURORAS):
    aurora(*a, seed=100 + k)
for k, (name, fn, kw) in enumerate(DAY):
    rng = np.random.default_rng(900 + k)
    img = fn(name, seed=200 + k, **kw)
    save(vivid(dreamy(img, 9, 0.6, threshold=215), 1.22), name, rng, 11)
print("done")
