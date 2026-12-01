"""
Build every README picture and video from the files in this repository.

    python tools/make_readme_media.py            # everything
    python tools/make_readme_media.py charts     # or: stages | growth | plant | hero

Reads 02_pipeline_aug-nov/ (point clouds and result tables), writes media/.
Needs: numpy, scipy, pandas, matplotlib, plyfile, pillow, imageio, imageio-ffmpeg.
"""
import gzip
import io
import re
import sys
from pathlib import Path

import imageio.v2 as imageio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from plyfile import PlyData
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
PIPE = ROOT / "02_pipeline_aug-nov"
RES = PIPE / "results"
OUT = ROOT / "media"
OUT.mkdir(exist_ok=True)

DATES = [("DRD01-230601", "1 June 2023"), ("DRD02-230621", "21 June 2023"),
         ("DRD03-230629", "29 June 2023"), ("DRD04-230705", "5 July 2023"),
         ("DRD05-230711", "11 July 2023")]
BG = (13, 17, 23)
STEM, LEAF, UNSURE, SOIL = (240, 147, 62), (82, 190, 84), (205, 205, 205), (150, 98, 190)


# ───────────────────────── loading ─────────────────────────
def read_ply(path):
    if str(path).endswith(".gz"):
        path = io.BytesIO(gzip.decompress(Path(path).read_bytes()))
    v = PlyData.read(path)["vertex"].data
    xyz = np.c_[v["x"], v["y"], v["z"]].astype(np.float64)
    rgb = np.c_[v["red"], v["green"], v["blue"]].astype(np.float64) if "red" in v.dtype.names else None
    return xyz, rgb


def stem_leaf_colours(rgb):
    """Pipeline colour code (brown / green / black) -> brighter colours for a dark page."""
    out = np.empty_like(rgb)
    out[:] = UNSURE
    out[rgb[:, 0] == 150] = STEM
    out[rgb[:, 0] == 60] = LEAF
    return out


def height_colours(z, lo, hi):
    stops = np.array([[38, 84, 140], [45, 150, 170], [130, 200, 130], [245, 225, 120]], float)
    t = np.clip((z - lo) / (hi - lo), 0, 1) * (len(stops) - 1)
    i = np.minimum(t.astype(int), len(stops) - 2)
    return stops[i] + (stops[i + 1] - stops[i]) * (t - i)[:, None]


def lift(rgb, floor=0.18):
    """Lighten very dark instance colours so they read on the dark page."""
    return rgb + (255 - rgb) * floor


# ───────────────────────── renderer ─────────────────────────
def font(size, bold=False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), ("arialbd.ttf" if bold else "arial.ttf"),
                 ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def render(xyz, rgb, size, centre, scale, az=0.0, el=0.0, radius=1, ss=2, shade=0.35):
    """Orthographic splat renderer. Horizontal = row direction (y), vertical = height."""
    W, H = size[0] * ss, size[1] * ss
    d = xyz - centre
    a, e = np.radians(az), np.radians(el)
    u = d[:, 1] * np.cos(a) + d[:, 0] * np.sin(a)
    back = -d[:, 1] * np.sin(a) + d[:, 0] * np.cos(a)
    v = d[:, 2] * np.cos(e) + back * np.sin(e)
    depth = back * np.cos(e) - d[:, 2] * np.sin(e)
    px = np.round(W / 2 + u * scale * ss).astype(np.int64)
    py = np.round(H / 2 - v * scale * ss).astype(np.int64)
    r = radius * ss
    keep = (px >= r) & (px < W - r) & (py >= r) & (py < H - r)
    order = np.flatnonzero(keep)[np.argsort(-depth[keep], kind="stable")]   # far first
    span = np.ptp(depth) + 1e-9
    light = 1.0 - shade * (depth[order] - depth.min()) / span
    col = np.clip(rgb[order] * light[:, None], 0, 255).astype(np.uint8)
    off = np.arange(-r, r + 1)
    ox, oy = np.meshgrid(off, off)
    disk = ox**2 + oy**2 <= r * r + 0.5
    ox, oy = ox[disk], oy[disk]
    flat = ((py[order][:, None] + oy) * W + (px[order][:, None] + ox)).ravel()
    img = np.empty((H * W, 3), np.uint8)
    img[:] = BG
    img[flat] = np.repeat(col, len(ox), axis=0)
    return Image.fromarray(img.reshape(H, W, 3)).resize(size, Image.LANCZOS)


def legend(draw, x, y, items, f):
    for colour, label in items:
        draw.ellipse([x, y + 5, x + 12, y + 17], fill=tuple(colour))
        draw.text((x + 18, y), label, font=f, fill=(201, 209, 217))
        x += 34 + draw.textlength(label, font=f)


def save_video(frames, name, fps, gif_width=None, gif_step=1, colours=128):
    """Full-size MP4 plus a smaller GIF (GitHub shows GIFs inline)."""
    with imageio.get_writer(OUT / f"{name}.mp4", fps=fps, codec="libx264", quality=7,
                            macro_block_size=2) as w:
        for f in frames:
            w.append_data(np.asarray(f))
    small = frames[::gif_step]
    if gif_width:
        small = [f.resize((gif_width, round(f.height * gif_width / f.width)), Image.LANCZOS) for f in small]
    # one shared palette keeps colours stable between frames
    strip = Image.new("RGB", (small[0].width, small[0].height * 5))
    for k, idx in enumerate(np.linspace(0, len(small) - 1, 5).astype(int)):
        strip.paste(small[idx], (0, k * small[0].height))
    pal = strip.quantize(colours, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in small]
    q[0].save(OUT / f"{name}.gif", save_all=True, append_images=q[1:], loop=0,
              duration=round(1000 * gif_step / fps), optimize=True)
    print(f"  {name}: {(OUT / f'{name}.gif').stat().st_size / 1e6:.1f} MB gif, "
          f"{(OUT / f'{name}.mp4').stat().st_size / 1e6:.1f} MB mp4")


# ───────────────────────── row segment shared by two figures ─────────────────────────
def row_segment():
    """A ~3 m stretch of the 29 June row at every pipeline stage."""
    name = "DRD03-230629"
    raw, _ = read_ply(PIPE / "data/2_downsampled" / f"{name}.ply.gz")
    plants, prgb = read_ply(RES / "instances" / f"G-{name}" / "_all_plants.ply")
    pred, srgb = read_ply(RES / "predictions" / f"G-{name}__pred.ply")
    leaf_parts = [read_ply(f) for f in sorted((RES / "leaves/D" / f"G-{name}").glob("plant_*_leaves.ply"))]
    leaves = np.vstack([p for p, _ in leaf_parts])
    lrgb = np.vstack([c for _, c in leaf_parts])

    y0 = pred[:, 1].min() + 1.0
    y1 = y0 + 3.2
    xlo, xhi = np.percentile(pred[:, 0], [0.5, 99.5])
    cut = lambda p: (p[:, 1] >= y0) & (p[:, 1] <= y1) & (p[:, 0] >= xlo - 0.15) & (p[:, 0] <= xhi + 0.15)
    raw, pred, srgb = raw[cut(raw)], pred[cut(pred)], srgb[cut(pred)]
    plants, prgb = plants[cut(plants)], prgb[cut(plants)]
    leaves, lrgb = leaves[cut(leaves)], lrgb[cut(leaves)]

    soil = cKDTree(pred).query(raw, k=1, workers=-1)[0] > 1e-3
    zlo, zhi = np.percentile(raw[:, 2], [1, 99.7])
    soil_rgb = height_colours(raw[:, 2], zlo, zhi)
    soil_rgb[soil] = SOIL
    soil_rgb[~soil] = LEAF
    stages = [
        ("1  Raw laser scan", "coloured by height", raw, height_colours(raw[:, 2], zlo, zhi), []),
        ("2  Soil found and removed", "cloth simulation filter + height above ground", raw, soil_rgb,
         [(SOIL, "soil (dropped)"), (LEAF, "plant (kept)")]),
        ("3  Stem or leaf", "random forest, 46 shape features per point", pred, stem_leaf_colours(srgb),
         [(STEM, "stem"), (LEAF, "leaf"), (UNSURE, "unsure")]),
        ("4  Individual plants", "stem-seeded growth along the surface", plants, lift(prgb), []),
        ("5  Individual leaves", "tip tracing + random walker", leaves, lift(lrgb, 0.08), []),
    ]
    centre = np.array([np.median(pred[:, 0]), (y0 + y1) / 2, (zlo + zhi) / 2])
    return stages, centre, y1 - y0, zhi - zlo


def stages_figure():
    stages, centre, length, height = row_segment()
    W, H = 1600, 540
    scale = (W - 80) / length
    panels = []
    for title, sub, p, c, items in stages:
        im = render(p, c, (W, H), centre + [0, 0, 55 / scale], scale, az=0, el=12, radius=1)
        d = ImageDraw.Draw(im)
        d.text((24, 12), title, font=font(30, True), fill=(240, 246, 252))
        d.text((26, 54), sub, font=font(20), fill=(139, 148, 158))
        if items:
            legend(d, 26, 84, items, font(19))
        panels.append(im)
    sheet = Image.new("RGB", (W, H * len(panels) + 4 * (len(panels) - 1)), (48, 54, 61))
    for i, im in enumerate(panels):
        sheet.paste(im, (0, i * (H + 4)))
    sheet.save(OUT / "pipeline_stages.png", optimize=True)
    print("  pipeline_stages.png")


def hero_video():
    stages, centre, length, height = row_segment()
    W, H, per = 1280, 720, 30
    scale = (W - 120) / length
    frames, n = [], per * len(stages)
    for i in range(n):
        s, k = divmod(i, per)
        title, sub, p, c, items = stages[s]
        az = 32 * np.sin(2 * np.pi * i / n)
        im = render(p, c, (W, H), centre + [0, 0, 55 / scale], scale, az=az, el=16, radius=1)
        if k < 6 and i >= 6:                      # cross-fade from the previous stage
            _, _, p0, c0, _ = stages[s - 1]
            prev = render(p0, c0, (W, H), centre + [0, 0, 55 / scale], scale, az=az, el=16, radius=1)
            im = Image.blend(prev, im, (k + 1) / 7)
        d = ImageDraw.Draw(im)
        d.text((32, 22), title, font=font(38, True), fill=(240, 246, 252))
        d.text((34, 76), sub, font=font(23), fill=(139, 148, 158))
        if items:
            legend(d, 34, 112, items, font(22))
        for j in range(len(stages)):              # progress bar
            d.rectangle([34 + j * 70, H - 30, 94 + j * 70, H - 22],
                        fill=(88, 166, 255) if j <= s else (48, 54, 61))
        d.text((W - 340, H - 44), "maize row, 29 June 2023", font=font(19), fill=(139, 148, 158))
        frames.append(im)
    save_video(frames, "hero_pipeline", fps=15, gif_width=880, gif_step=2, colours=160)


def growth():
    clouds = []
    for name, label in DATES:
        p, c = read_ply(RES / "predictions" / f"G-{name}__pred.ply")
        clouds.append((label, p, stem_leaf_colours(c)))
    ys = np.concatenate([p[:, 1] for _, p, _ in clouds])
    ymid = (ys.min() + ys.max()) / 2
    length = ys.max() - ys.min()
    ground = min(np.percentile(p[:, 2], 0.5) for _, p, _ in clouds)
    xmid = np.median(clouds[2][1][:, 0])
    W, H = 1800, 350
    scale = (W - 60) / length
    centre = np.array([xmid, ymid, ground + 0.52 + 38 / scale])
    panels = []
    for label, p, c in clouds:
        im = render(p, c, (W, H), centre, scale, az=0, el=8, radius=1, ss=2, shade=0.25)
        d = ImageDraw.Draw(im)
        d.text((22, 10), label, font=font(28, True), fill=(240, 246, 252))
        d.text((22, 46), f"{len(p):,} plant points", font=font(19), fill=(139, 148, 158))
        panels.append(im)
    sheet = Image.new("RGB", (W, H * 5 + 16), (48, 54, 61))
    for i, im in enumerate(panels):
        sheet.paste(im, (0, i * (H + 4)))
    d = ImageDraw.Draw(sheet)
    legend(d, W - 330, 14, [(STEM, "stem"), (LEAF, "leaf"), (UNSURE, "unsure")], font(21))
    sheet.save(OUT / "growth_five_dates.png", optimize=True)
    print("  growth_five_dates.png")

    frames = []
    for i, im in enumerate(panels):
        big = Image.new("RGB", (1280, 340), BG)
        big.paste(im.crop((0, 80, W, H)).resize((1280, 192), Image.LANCZOS), (0, 100))
        d = ImageDraw.Draw(big)
        label, p, _ = clouds[i]
        d.text((28, 14), label, font=font(34, True), fill=(240, 246, 252))
        d.text((30, 60), f"{len(p):,} plant points", font=font(18), fill=(139, 148, 158))
        legend(d, 950, 24, [(STEM, "stem"), (LEAF, "leaf"), (UNSURE, "unsure")], font(20))
        for j in range(5):
            d.rectangle([30 + j * 62, 316, 84 + j * 62, 324], fill=(88, 166, 255) if j <= i else (48, 54, 61))
        frames += [big] * (12 if i < 4 else 22)
    save_video(frames, "growth_timelapse", fps=10, gif_width=960, gif_step=2)


def plant_turntable():
    name, plant = "G-DRD03-230629", "plant_15"
    p, srgb = read_ply(RES / "instances" / name / f"{plant}.ply")
    q, lrgb = read_ply(RES / "leaves/D" / name / f"{plant}_leaves.ply")
    lo, hi = p.min(0), p.max(0)
    centre = (lo + hi) / 2
    W, H = 430, 520
    reach = max(np.hypot(hi[0] - lo[0], hi[1] - lo[1]), (hi[2] - lo[2]))
    scale = min(W, H - 90) / reach * 1.04
    columns = [("Scan", p, height_colours(p[:, 2], lo[2], hi[2])),
               ("Stem / leaf", p, stem_leaf_colours(srgb)),
               ("Single leaves", q, lift(lrgb, 0.08))]
    frames = []
    for i in range(72):
        im = Image.new("RGB", (W * 3, H), BG)
        d = ImageDraw.Draw(im)
        for j, (title, pts, col) in enumerate(columns):
            tile = render(pts, col, (W, H - 60), centre, scale, az=i * 5, el=18, radius=1)
            im.paste(tile, (j * W, 60))
            f = font(28, True)
            d.text((j * W + (W - d.textlength(title, font=f)) / 2, 14), title, font=f, fill=(240, 246, 252))
        frames.append(im)
    save_video(frames, "plant_turntable", fps=15, gif_width=860, gif_step=2)


# ───────────────────────── charts (light and dark) ─────────────────────────
THEMES = {
    "light": dict(bg="#ffffff", ink="#1f2328", mute="#59636e", grid="#e6e8eb", base="#c4c9cf",
                  s1="#257de0", s2="#00b894", other="#b8bec6", ramp=["#f3f8fe", "#0f4a96"]),
    "dark": dict(bg="#0d1117", ink="#f0f6fc", mute="#9198a1", grid="#21262d", base="#3d444d",
                 s1="#338ced", s2="#00a888", other="#4b535d", ramp=["#131b26", "#338ced"]),
}


def style(t):
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11,
                         "figure.facecolor": t["bg"], "axes.facecolor": t["bg"], "savefig.facecolor": t["bg"],
                         "text.color": t["ink"], "axes.labelcolor": t["mute"], "xtick.color": t["mute"],
                         "ytick.color": t["mute"], "axes.edgecolor": t["base"], "legend.frameon": False})


def clean(ax, t, grid="y"):
    for s in ("top", "right", "left" if grid == "y" else "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    if grid:
        ax.grid(axis=grid, color=t["grid"], lw=1)
        ax.set_axisbelow(True)


def finish(fig, name, mode):
    fig.savefig(OUT / f"chart_{name}_{mode}.png", dpi=160, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def charts():
    soil = pd.read_csv(PIPE / "data/3_ground_removed/ground_removal_summary.csv")
    days = ["1 Jun", "21 Jun", "29 Jun", "5 Jul", "11 Jul"]
    stage = pd.read_csv(RES / "reports/per_stage_scores.csv")
    log = pd.read_csv(RES / "reports/tuning_log.csv").set_index("experiment")
    leaf = pd.read_csv(RES / "reports/leaf_method_comparison.csv").set_index("method")
    report = (RES / "reports/train_report.txt").read_text(encoding="utf-8")
    cm = np.array([[int(a), int(b)] for a, b in re.findall(r"\[\s*(\d+)\s+(\d+)\]", report)[:2]])
    feats = re.findall(r"^\s{2}(\S+)\s+(0\.\d+)$", report.split("TOP 20 FEATURES")[1], re.M)[:10]

    # steps of the stem-score story; first five values are the round-1 search
    steps = [("Random forest, first try", log.loc["algo_rf_baseline", "loso_stem_iou"], 1),
             ("ExtraTrees", log.loc["algo_extratrees", "loso_stem_iou"], 1),
             ("Neighbourhoods 20 / 50 / 100", 0.583, 1),
             ("Deeper settings tuned", 0.598, 1),
             ("Probability smoothing", log.loc["B_baseline_et_reproduce", "loso_stem_iou"], 1),
             ("+ 4 column features", log.loc["B_et_plus_column_feats", "loso_stem_iou"], 2),
             ("Back to random forest", log.loc["B_rf_colfeats", "loso_stem_iou"], 2),
             ("2 smoothing rounds", log.loc["B_rf_colfeats_smooth_k96_r2", "loso_stem_iou"], 2),
             ("Stem blob clean-up", log.loc["B_rf_colfeats_r2_stemcleanup150", "loso_stem_iou"], 2)]

    for mode, t in THEMES.items():
        style(t)
        # soil
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
        for a, vals, title, fmt, col in [
                (ax[0], soil.pct_removed, "Share of points removed as soil (%)", "{:.0f}%", t["s1"]),
                (ax[1], soil.plant_kept / 1000, "Plant points kept (thousands)", "{:.0f}k", t["s2"])]:
            a.bar(days, vals, width=0.56, color=col)
            for i, v in enumerate(vals):
                a.text(i, v + vals.max() * 0.025, fmt.format(v), ha="center", fontsize=10)
            a.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=12)
            a.set_yticks([])
            clean(a, t, grid=None)
            a.spines["left"].set_visible(False)
        fig.tight_layout(w_pad=4)
        finish(fig, "soil", mode)

        # tuning story
        fig, ax = plt.subplots(figsize=(10, 4.6))
        y = np.arange(len(steps))[::-1]
        for yy, (label, v, rnd) in zip(y, steps):
            ax.barh(yy, v * 100, height=0.6, color=t["s1"] if rnd == 1 else t["s2"])
            ax.text(v * 100 + 0.8, yy, f"{v*100:.1f}", va="center", fontsize=10)
        ax.set_yticks(y, [s[0] for s in steps])
        ax.set_xlim(0, 80)
        ax.set_title("Stem overlap score (IoU, %) on a growth stage the model never saw",
                     loc="left", fontsize=12, fontweight="bold", pad=34)
        ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=t["s1"]), plt.Rectangle((0, 0), 1, 1, color=t["s2"])],
                  labels=["round 1: settings search", "round 2: model improvement"], loc="lower left",
                  bbox_to_anchor=(-0.01, 1.0), ncol=2)
        clean(ax, t, grid="x")
        finish(fig, "tuning", mode)

        # per stage
        fig, ax = plt.subplots(figsize=(10, 3.6))
        x = np.arange(len(stage))
        for off, col, key, label in [(-0.19, "s1", "stem_iou_smoothed", "stem IoU"),
                                     (0.19, "s2", "mIoU", "mean IoU (stem + leaf)")]:
            ax.bar(x + off, stage[key] * 100, 0.36, color=t[col], label=label)
            for i, v in enumerate(stage[key] * 100):
                ax.text(i + off, v + 1.5, f"{v:.1f}", ha="center", fontsize=10)
        names = {"P2": "21 June", "P3": "29 June", "P5": "11 July"}
        ax.set_xticks(x, [f"held out: {names[s]}" for s in stage.held_out_stage])
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_title("Train on the other stages, test on the held-out one (%)", loc="left",
                     fontsize=12, fontweight="bold", pad=34)
        ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=2)
        clean(ax, t)
        finish(fig, "per_stage", mode)

        # confusion matrix + features
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1, 1.35]})
        share = cm / cm.sum(1, keepdims=True)
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list("b", t["ramp"])
        ax[0].imshow(share, cmap=cmap, vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                strong = share[i, j] > 0.5
                ax[0].text(j, i, f"{share[i,j]*100:.1f}%\n{cm[i,j]:,}", ha="center", va="center", fontsize=11,
                           color="#ffffff" if strong else t["ink"])
        ax[0].set_xticks([0, 1], ["predicted stem", "predicted leaf"])
        ax[0].set_yticks([0, 1], ["true stem", "true leaf"])
        ax[0].set_title("Random 30% hold-out", loc="left", fontsize=12, fontweight="bold", pad=12)
        ax[0].tick_params(length=0)
        for s in ax[0].spines.values():
            s.set_visible(False)
        vals = [float(v) * 100 for _, v in feats][::-1]
        ax[1].barh([n for n, _ in feats][::-1], vals, height=0.6, color=t["s1"])
        for i, v in enumerate(vals):
            ax[1].text(v + 0.15, i, f"{v:.1f}", va="center", fontsize=9)
        ax[1].set_title("Ten most useful features (% importance)", loc="left", fontsize=12,
                        fontweight="bold", pad=12)
        ax[1].set_xticks([])
        clean(ax[1], t, grid=None)
        ax[1].spines["bottom"].set_visible(False)
        fig.tight_layout(w_pad=3)
        finish(fig, "model", mode)

        # leaf methods: D emphasised, the rest in grey
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.3))
        labels = ["A  grow from\nleaf bases", "B  connected\npieces", "C  crease-\naware", "D  tip\ntracing"]
        for a, vals, title, fmt in [
                (ax[0], leaf.syn_hard_iou * 100, "Synthetic maize: mean leaf IoU (%)\nhigher is better", "{:.0f}"),
                (ax[1], leaf.real_offrib * 100, "Real plants: points far from own midrib (%)\nlower is better", "{:.1f}")]:
            a.bar(labels, vals, width=0.56, color=[t["other"]] * 3 + [t["s1"]])
            for i, v in enumerate(vals):
                a.text(i, v + vals.max() * 0.025, fmt.format(v), ha="center", fontsize=10,
                       fontweight="bold" if i == 3 else "normal")
            a.set_title(title, loc="left", fontsize=11.5, fontweight="bold", pad=12)
            a.set_yticks([])
            a.tick_params(axis="x", labelsize=9.5)
            clean(a, t, grid=None)
            a.spines["left"].set_visible(False)
        fig.tight_layout(w_pad=4)
        finish(fig, "leaf_methods", mode)
    print("  charts")


if __name__ == "__main__":
    jobs = dict(charts=charts, stages=stages_figure, growth=growth, plant=plant_turntable, hero=hero_video)
    for j in sys.argv[1:] or jobs:
        jobs[j]()
