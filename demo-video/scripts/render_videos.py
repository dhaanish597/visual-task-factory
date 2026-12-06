import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "out")
AUDIO_DIR = os.path.join(ROOT, "public", "audio")
os.makedirs(OUT_DIR, exist_ok=True)

# Theme palette
BG_DEEP = (7, 16, 30)
STEEL_BLUE = (91, 155, 213)
BRIGHT_BLUE = (56, 189, 248)
CORAL = (232, 111, 81)
TEAL = (46, 196, 182)
AMBER = (244, 162, 97)
ORANGE_RIM = (249, 115, 22)
GREEN_CHECK = (34, 197, 94)
ERROR_RED = (239, 68, 68)
WHITE = (248, 250, 252)
SLATE = (148, 163, 184)
PALETTE = [STEEL_BLUE, CORAL, TEAL, AMBER]


def load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
            "/Library/Fonts/Courier New.ttf",
        ]
        if mono
        else [
            "/System/Library/Fonts/SFNS.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                idx = 1 if (bold and path.endswith(".ttc")) else 0
                return ImageFont.truetype(path, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


FONT_CAPTION = load_font(32, bold=False)
FONT_TITLE = load_font(44, bold=True)
FONT_SUBTITLE = load_font(24, bold=False)
FONT_CARD_H = load_font(26, bold=True)
FONT_CARD_B = load_font(19, bold=False)
FONT_MONO_SM = load_font(15, mono=True)
FONT_MONO_MD = load_font(20, mono=True)
FONT_MONO_LG = load_font(32, mono=True, bold=True)


def make_studio_bg(show_grid: bool = True, key_str: float = 0.25, rim_str: float = 0.20) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = xx / W
    ny = yy / H

    # Base vertical dark navy gradient
    r = np.full((H, W), 7.0, dtype=np.float32) + 4.0 * np.sin(ny * math.pi)
    g = np.full((H, W), 15.0, dtype=np.float32) + 8.0 * np.sin(ny * math.pi)
    b = np.full((H, W), 28.0, dtype=np.float32) + 14.0 * np.sin(ny * math.pi)

    # Blue key light top-left
    d_key = ((nx - 0.18) / 0.52) ** 2 + ((ny - 0.14) / 0.55) ** 2
    key_falloff = np.exp(-d_key * 1.6) * key_str
    r += STEEL_BLUE[0] * key_falloff
    g += STEEL_BLUE[1] * key_falloff
    b += STEEL_BLUE[2] * key_falloff

    # Orange rim light bottom-right
    d_rim = ((nx - 0.86) / 0.48) ** 2 + ((ny - 0.84) / 0.50) ** 2
    rim_falloff = np.exp(-d_rim * 1.8) * rim_str
    r += ORANGE_RIM[0] * rim_falloff
    g += ORANGE_RIM[1] * rim_falloff
    b += ORANGE_RIM[2] * rim_falloff

    arr = np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    if show_grid:
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for x in range(0, W, 120):
            d.line([(x, 0), (x, H)], fill=(91, 155, 213, 24), width=1)
        for y in range(0, H, 120):
            d.line([(0, y), (W, y)], fill=(91, 155, 213, 24), width=1)
        img = Image.alpha_composite(img, overlay)
    return img


BG_STUDIO_GRID = make_studio_bg(True, 0.26, 0.20)
BG_STUDIO_CLEAN = make_studio_bg(False, 0.20, 0.18)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def draw_caption(img: Image.Image, text: str, frame: int, duration: int) -> None:
    fade = 10
    if frame < fade:
        alpha = ease_out_cubic(frame / fade)
    elif frame > duration - fade:
        alpha = ease_out_cubic((duration - frame) / fade)
    else:
        alpha = 1.0
    if alpha <= 0.01:
        return

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    bbox = d.textbbox((0, 0), text, font=FONT_CAPTION)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 24, 15
    x0 = 72
    y0 = H - 54 - th - pad_y * 2 + int((1.0 - alpha) * 10)
    x1 = x0 + tw + pad_x * 2
    y1 = y0 + th + pad_y * 2

    a_bg = int(205 * alpha)
    a_txt = int(255 * alpha)
    d.rounded_rectangle([x0, y0, x1, y1], radius=7, fill=(7, 16, 30, a_bg))
    d.rectangle([x0, y0 + 2, x0 + 4, y1 - 2], fill=(*STEEL_BLUE, a_txt))
    d.text((x0 + pad_x, y0 + pad_y - 3), text, font=FONT_CAPTION, fill=(*WHITE, a_txt))
    img.alpha_composite(overlay)


def draw_green_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, scale: float) -> None:
    if scale <= 0.02:
        return
    r = max(2, int(radius * scale))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 52, 32, 235), outline=(*GREEN_CHECK, 255), width=max(2, int(3 * scale)))
    # Checkmark
    p1 = (cx - int(r * 0.42), cy + int(r * 0.02))
    p2 = (cx - int(r * 0.10), cy + int(r * 0.34))
    p3 = (cx + int(r * 0.45), cy - int(r * 0.30))
    draw.line([p1, p2, p3], fill=(*GREEN_CHECK, 255), width=max(2, int(3.5 * scale)), joint="curve")


def draw_bar_chart(draw: ImageDraw.ImageDraw, x0: int, y0: int, w: int, h: int, variant: str, progress: float = 1.0) -> None:
    heights = [0.78, 0.79, 0.48, 0.62] if variant == "ambiguous" else [0.44, 0.86, 0.58, 0.71]
    ax_x, ax_y = x0 + 28, y0 + h - 24
    # Gridlines
    for frac in (0.25, 0.5, 0.75):
        gy = int(ax_y - frac * (h - 48))
        draw.line([(ax_x, gy), (x0 + w - 20, gy)], fill=(148, 163, 184, 45), width=1)
    draw.line([(ax_x, y0 + 18), (ax_x, ax_y)], fill=(148, 163, 184, 130), width=2)
    draw.line([(ax_x, ax_y), (x0 + w - 18, ax_y)], fill=(148, 163, 184, 130), width=2)
    bar_w = 34
    gap = 18
    for i, frac in enumerate(heights):
        bh = max(3, int(frac * (h - 54) * progress))
        bx = ax_x + 18 + i * (bar_w + gap)
        by = ax_y - bh
        draw.rounded_rectangle([bx, by, bx + bar_w, ax_y], radius=4, fill=(*PALETTE[i], 235))


def draw_pie_chart(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    slices = [(-90, 40, STEEL_BLUE), (40, 138, CORAL), (138, 216, TEAL), (216, 270, AMBER)]
    bbox = [cx - r, cy - r, cx + r, cy + r]
    for s, e, col in slices:
        draw.pieslice(bbox, start=s, end=e, fill=(*col, 240), outline=(*BG_DEEP, 255), width=3)
    draw.ellipse([cx - r // 3, cy - r // 3, cx + r // 3, cy + r // 3], fill=(*BG_DEEP, 180))


def draw_gauge(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, needle_deg: float = 36.0) -> None:
    bbox = [cx - r, cy - r, cx + r, cy + r]
    draw.ellipse(bbox, fill=(10, 22, 42, 220), outline=(*STEEL_BLUE, 240), width=3)
    inner = [cx - (r - 9), cy - (r - 9), cx + (r - 9), cy + (r - 9)]
    draw.arc(inner, start=135, end=345, fill=(*TEAL, 160), width=4)
    draw.arc(inner, start=345, end=405, fill=(*AMBER, 210), width=4)
    for i in range(19):
        deg = 135 + (i / 18.0) * 270.0
        rad = math.radians(deg)
        major = (i % 3 == 0)
        r1 = r - (18 if major else 11)
        r2 = r - 4
        draw.line(
            [(cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)), (cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))],
            fill=(*WHITE, 230) if major else (*SLATE, 150),
            width=2 if major else 1,
        )
    nrad = math.radians(needle_deg - 90.0)
    draw.line(
        [(cx, cy), (cx + (r - 16) * math.cos(nrad), cy + (r - 16) * math.sin(nrad))],
        fill=(*CORAL, 255),
        width=4,
    )
    draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(*AMBER, 255))


def draw_clock(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, h_deg: float = 308.0, m_deg: float = 72.0) -> None:
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 22, 42, 220), outline=(*TEAL, 240), width=3)
    for i in range(12):
        rad = math.radians(i * 30 - 90)
        q = (i % 3 == 0)
        r1 = r - (15 if q else 10)
        r2 = r - 4
        draw.line(
            [(cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)), (cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))],
            fill=(*AMBER, 240) if q else (*SLATE, 170),
            width=3 if q else 2,
        )
    hrad = math.radians(h_deg - 90)
    mrad = math.radians(m_deg - 90)
    draw.line([(cx, cy), (cx + r * 0.52 * math.cos(hrad), cy + r * 0.52 * math.sin(hrad))], fill=(*STEEL_BLUE, 255), width=5)
    draw.line([(cx, cy), (cx + r * 0.74 * math.cos(mrad), cy + r * 0.74 * math.sin(mrad))], fill=(*WHITE, 255), width=3)
    draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(*TEAL, 255))


def render_scene1_frame(frame: int) -> Image.Image:
    duration = 240
    canvas = BG_STUDIO_GRID.copy()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    entry = ease_out_cubic(frame / 18.0)

    cards = [
        ("BAR_MAX", STEEL_BLUE, 500, 185, 0.2, True),
        ("PIE_LARGEST", CORAL, 1060, 185, 1.8, False),
        ("GAUGE", AMBER, 500, 505, 3.1, False),
        ("CLOCK", TEAL, 1060, 505, 4.6, False),
    ]

    for idx, (label, accent, x, y, phase, is_bar) in enumerate(cards):
        cw, ch = 360, 260
        fy = int(math.sin(frame * 0.055 + phase) * 8)
        cx0, cy0 = x, y + fy
        cx1, cy1 = cx0 + cw, cy0 + ch

        alpha = entry
        border_col = (*accent, int(170 * alpha))
        orange_alpha = 0

        if is_bar:
            redrawn = frame >= 104
            scan_s, scan_e = (136, 162) if redrawn else (18, 52)
            check_f = 164
            if 54 <= frame < 102:
                pulse = 0.5 + 0.5 * math.sin((frame - 54) * 0.6)
                orange_alpha = int((65 + 65 * pulse))
                border_col = (*ORANGE_RIM, 255)
                if frame > 76:
                    alpha = clamp(1.0 - (frame - 76) / 26.0, 0.08, 1.0)
            elif 102 <= frame <= 126:
                alpha = clamp(0.08 + 0.92 * ease_out_cubic((frame - 102) / 24.0))
        elif idx == 1:
            scan_s, scan_e, check_f = 26, 64, 66
        elif idx == 2:
            scan_s, scan_e, check_f = 74, 112, 114
        else:
            scan_s, scan_e, check_f = 118, 154, 156

        if frame >= check_f:
            border_col = (*GREEN_CHECK, 220)

        card_img = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_img)
        cd.rounded_rectangle([20, 20, 20 + cw, 20 + ch], radius=16, fill=(14, 28, 50, 210), outline=border_col, width=2)
        cd.text((38, 34), label, font=FONT_MONO_SM, fill=(*SLATE, 220))

        if is_bar:
            redrawn = frame >= 104
            prog = ease_out_cubic((frame - 104) / 30.0) if redrawn else 1.0
            draw_bar_chart(cd, 50, 56, 280, 196, "clean" if redrawn else "ambiguous", prog)
        elif idx == 1:
            draw_pie_chart(cd, 20 + cw // 2, 20 + ch // 2 + 12, 74)
        elif idx == 2:
            draw_gauge(cd, 20 + cw // 2, 20 + ch // 2 + 14, 72, needle_deg=36.0)
        else:
            draw_clock(cd, 20 + cw // 2, 20 + ch // 2 + 12, 72, h_deg=308.0, m_deg=72.0)

        if orange_alpha > 0:
            cd.rounded_rectangle([20, 20, 20 + cw, 20 + ch], radius=16, fill=(*ORANGE_RIM, orange_alpha))

        if scan_s <= frame <= scan_e:
            sp = (frame - scan_s) / float(scan_e - scan_s)
            sy = int(24 + sp * (ch - 8))
            cd.rectangle([22, sy - 5, 18 + cw, sy + 5], fill=(*BRIGHT_BLUE, 55))
            cd.line([(22, sy), (18 + cw, sy)], fill=(*BRIGHT_BLUE, 255), width=3)

        if alpha < 0.99:
            arr = np.array(card_img)
            arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * alpha).astype(np.uint8)
            card_img = Image.fromarray(arr, mode="RGBA")

        layer.alpha_composite(card_img, (cx0 - 20, cy0 - 20))

        if frame >= check_f:
            chk_scale = ease_out_cubic((frame - check_f) / 8.0)
            draw_green_check(d, cx1 - 2, cy0 + 2, 22, chk_scale)

    # Slow camera push-in (1.00 -> 1.075)
    scale = 1.0 + 0.075 * (frame / float(duration))
    canvas.alpha_composite(layer)
    if scale > 1.001:
        nw, nh = int(W / scale), int(H / scale)
        x0 = (W - nw) // 2
        y0 = int((H - nh) * 0.48)
        canvas = canvas.crop((x0, y0, x0 + nw, y0 + nh)).resize((W, H), Image.Resampling.BILINEAR)

    draw_caption(canvas, "VeriVis: visual tasks with answers checked twice", frame, duration)
    return canvas.convert("RGB")


def render_scene2_frame(frame: int) -> Image.Image:
    duration = 510
    canvas = BG_STUDIO_GRID.copy()
    d = ImageDraw.Draw(canvas)

    if frame < 260:
        # Beat 1: Dashboard + Pressure meter read by AI, one number turns red
        alpha = ease_out_cubic(frame / 16.0) if frame < 16 else (ease_out_cubic((260 - frame) / 18.0) if frame > 242 else 1.0)
        is_err = frame >= 115
        pulse = 0.5 + 0.5 * math.sin((frame - 115) * 0.25) if is_err else 0.0

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)

        # Left top: Dashboard card
        ld.rounded_rectangle([230, 210, 660, 445], radius=16, fill=(14, 28, 50, 220), outline=(*STEEL_BLUE, 140), width=2)
        ld.text((260, 232), "DASHBOARD", font=FONT_MONO_SM, fill=(*STEEL_BLUE, 240))
        for i, bh in enumerate([44, 72, 110, 64, 92]):
            bx = 270 + i * 36
            ld.rounded_rectangle([bx, 405 - bh, bx + 24, 405], radius=3, fill=(*(TEAL if i == 2 else STEEL_BLUE), 230))
        pts = [(470, 385), (506, 362), (546, 370), (584, 322), (626, 336)]
        ld.line(pts, fill=(*AMBER, 245), width=4)
        ld.ellipse([578, 316, 590, 328], fill=(*AMBER, 255))

        # Left bottom: Industrial Meter card
        meter_border = (*ERROR_RED, 210) if is_err else (*STEEL_BLUE, 140)
        ld.rounded_rectangle([230, 485, 660, 720], radius=16, fill=(14, 28, 50, 220), outline=meter_border, width=2)
        ld.text((260, 512), "PRESSURE METER", font=FONT_MONO_SM, fill=(*AMBER, 245))
        ld.text((260, 558), "64.2 bar", font=FONT_MONO_LG, fill=(*WHITE, 255))
        ld.text((260, 610), "Ground truth", font=FONT_CARD_B, fill=(*SLATE, 220))
        draw_gauge(ld, 555, 605, 68, needle_deg=42.0)

        # Animated scan lines from left cards to right AI card
        dash_shift = (frame * 5) % 28
        for seg in range(0, 440, 28):
            t0 = clamp((seg + dash_shift) / 440.0)
            t1 = clamp((seg + dash_shift + 14) / 440.0)
            # Top curve
            p0 = (675 + t0 * 440, 330 + t0 * 135)
            p1 = (675 + t1 * 440, 330 + t1 * 135)
            ld.line([p0, p1], fill=(*STEEL_BLUE, 210), width=3)
            # Bottom curve
            q0 = (675 + t0 * 440, 605 - t0 * 140)
            q1 = (675 + t1 * 440, 605 - t1 * 140)
            ld.line([q0, q1], fill=(*(ERROR_RED if is_err else AMBER), 220), width=3)

        # Right: AI Vision Model Output card
        ai_border = (*ERROR_RED, 240) if is_err else (*BRIGHT_BLUE, 180)
        ld.rounded_rectangle([1135, 265, 1690, 665], radius=18, fill=(14, 28, 50, 232), outline=ai_border, width=2)
        # Lens icon
        ld.rounded_rectangle([1175, 305, 1223, 353], radius=10, fill=(24, 52, 86, 220), outline=(*STEEL_BLUE, 220), width=2)
        ld.ellipse([1187, 317, 1211, 341], outline=(*STEEL_BLUE, 255), width=2)
        ld.ellipse([1195, 325, 1203, 333], fill=(*BRIGHT_BLUE, 255))
        ld.text((1242, 306), "Vision Model Output", font=FONT_CARD_H, fill=(*WHITE, 255))
        ld.text((1242, 338), "AUTONOMOUS READING", font=FONT_MONO_SM, fill=(*SLATE, 210))

        # Row 1
        ld.rounded_rectangle([1175, 395, 1650, 468], radius=10, fill=(10, 20, 36, 220), outline=(148, 163, 184, 55), width=1)
        ld.text((1200, 419), "Peak Category", font=FONT_CARD_B, fill=(*SLATE, 230))
        ld.text((1580, 416), "Q3", font=FONT_MONO_MD, fill=(*WHITE, 255))

        # Row 2 (turns red!)
        r2_fill = (68, 18, 24, int(190 + 50 * pulse)) if is_err else (10, 20, 36, 220)
        r2_out = (*ERROR_RED, 255) if is_err else (148, 163, 184, 55)
        ld.rounded_rectangle([1175, 492, 1650, 580], radius=10, fill=r2_fill, outline=r2_out, width=2 if is_err else 1)
        ld.text((1200, 522), "Pressure Reading", font=FONT_CARD_B, fill=(252, 165, 165, 255) if is_err else (*SLATE, 230))
        ld.text((1462, 514), "48.7 bar" if is_err else "64.2 bar", font=FONT_MONO_LG, fill=(*ERROR_RED, 255) if is_err else (*WHITE, 255))

        if is_err:
            ld.text((1178, 608), "ERROR: OFF BY 15.5 BAR", font=FONT_MONO_SM, fill=(252, 165, 165, 255))

        if alpha < 0.99:
            arr = np.array(layer)
            arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * alpha).astype(np.uint8)
            layer = Image.fromarray(arr, mode="RGBA")
        canvas.alpha_composite(layer)
    else:
        # Beat 2: Small hand-labelled tests leak into training data
        f2 = frame - 260
        alpha = ease_out_cubic(f2 / 18.0) if f2 < 18 else (ease_out_cubic((510 - frame) / 16.0) if frame > 494 else 1.0)
        leak_p = ease_out_cubic((f2 - 40) / 150.0)

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)

        # Left card: Small static benchmark
        ld.rounded_rectangle([280, 290, 760, 650], radius=16, fill=(14, 28, 50, 225), outline=(*STEEL_BLUE, 150), width=2)
        ld.text((318, 322), "STATIC BENCHMARK", font=FONT_MONO_SM, fill=(*STEEL_BLUE, 240))
        ld.text((318, 355), "Hand-labelled test set", font=FONT_CARD_H, fill=(*WHITE, 255))
        leaked_n = int(leak_p * 8)
        for i in range(8):
            r, c = divmod(i, 4)
            bx = 318 + c * 102
            by = 418 + r * 68
            is_leaked = i < leaked_n
            ld.rounded_rectangle(
                [bx, by, bx + 86, by + 50],
                radius=8,
                fill=(249, 115, 22, 65) if is_leaked else (91, 155, 213, 52),
                outline=(*ORANGE_RIM, 220) if is_leaked else (*STEEL_BLUE, 140),
                width=2,
            )
        ld.text((318, 588), "Small, fixed, expensive to maintain", font=FONT_CARD_B, fill=(*SLATE, 225))

        # Center leak arrow + flowing dots
        dash_shift = (frame * 6) % 28
        for seg in range(0, 320, 28):
            x0 = 795 + seg + dash_shift
            x1 = min(1115, x0 + 14)
            if x0 < 1115:
                ld.line([(x0, 470), (x1, 470)], fill=(*ORANGE_RIM, 235), width=4)
        ld.polygon([(1130, 470), (1108, 456), (1108, 484)], fill=(*ORANGE_RIM, 255))
        for k in range(3):
            p = (leak_p + k * 0.33) % 1.0
            cx = int(805 + p * 295)
            ld.ellipse([cx - 7, 463, cx + 7, 477], fill=(*AMBER, 255))
        ld.text((842, 505), "CONTAMINATION / LEAK", font=FONT_MONO_SM, fill=(*ORANGE_RIM, 240))

        # Right card: Training data
        ld.rounded_rectangle([1155, 290, 1640, 650], radius=16, fill=(14, 28, 50, 225), outline=(*ORANGE_RIM, 170), width=2)
        ld.text((1192, 322), "MODEL TRAINING DATA", font=FONT_MONO_SM, fill=(*ORANGE_RIM, 245))
        ld.text((1192, 355), "Memorized answers", font=FONT_CARD_H, fill=(*WHITE, 255))
        ld.rounded_rectangle([1192, 420, 1602, 540], radius=12, fill=(249, 115, 22, 34), outline=(*ORANGE_RIM, 150), width=2)
        ld.text((1254, 468), "Static questions lose signal", font=FONT_MONO_MD, fill=(*AMBER, 245))
        ld.text((1192, 588), "Scores rise without real visual reading", font=FONT_CARD_B, fill=(*SLATE, 225))

        if alpha < 0.99:
            arr = np.array(layer)
            arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * alpha).astype(np.uint8)
            layer = Image.fromarray(arr, mode="RGBA")
        canvas.alpha_composite(layer)

    draw_caption(
        canvas,
        "AI misreads charts and meters. Hand-labelled tests are small and leak into training.",
        frame,
        duration,
    )
    return canvas.convert("RGB")


def build_slot_base(scene_num: int, time_range: str, dur_sec: int, title: str, desc: str, filename: str) -> Image.Image:
    canvas = BG_STUDIO_GRID.copy()
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    x0, y0, x1, y1 = 104, 72, W - 104, H - 148
    d.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(10, 22, 42, 200), outline=(*STEEL_BLUE, 210), width=3)

    # Top pill badge
    pill_txt = f"SCREEN RECORDING SLOT {scene_num}  ·  {time_range} ({dur_sec}s)"
    pb = d.textbbox((0, 0), pill_txt, font=FONT_MONO_MD)
    pw = pb[2] - pb[0] + 56
    px0 = (W - pw) // 2
    d.rounded_rectangle([px0, 250, px0 + pw, 298], radius=24, fill=(44, 24, 18, 240), outline=(*ORANGE_RIM, 230), width=2)
    d.ellipse([px0 + 20, 269, px0 + 30, 279], fill=(*ORANGE_RIM, 255))
    d.text((px0 + 40, 262), pill_txt, font=FONT_MONO_MD, fill=(*AMBER, 255))

    # Centered title
    tb = d.textbbox((0, 0), title, font=FONT_TITLE)
    d.text(((W - (tb[2] - tb[0])) // 2, 348), title, font=FONT_TITLE, fill=(*WHITE, 255))

    # Centered description
    db = d.textbbox((0, 0), desc, font=FONT_SUBTITLE)
    d.text(((W - (db[2] - db[0])) // 2, 428), desc, font=FONT_SUBTITLE, fill=(*SLATE, 235))

    # Drop-in file pill
    drop_txt = f"Drop file at: demo-video/public/{filename}"
    fb = d.textbbox((0, 0), drop_txt, font=FONT_MONO_MD)
    fw = fb[2] - fb[0] + 56
    fx0 = (W - fw) // 2
    d.rounded_rectangle([fx0, 520, fx0 + fw, 574], radius=10, fill=(14, 34, 58, 245), outline=(*BRIGHT_BLUE, 180), width=2)
    d.text((fx0 + 28, 535), drop_txt, font=FONT_MONO_MD, fill=(*BRIGHT_BLUE, 255))
    canvas.alpha_composite(overlay)
    return canvas


def build_outro_wall() -> Image.Image:
    # Massive crisp wall of 24x16 = 384 verified miniature charts, gauges, clocks & shape grids
    cols, rows = 24, 16
    tw, th, gap = 132, 96, 14
    wall_w = cols * (tw + gap) + gap
    wall_h = rows * (th + gap) + gap
    wall = Image.new("RGBA", (wall_w, wall_h), (*BG_DEEP, 255))
    d = ImageDraw.Draw(wall)

    for r in range(rows):
        for c in range(cols):
            seed = r * 31 + c * 13 + 7
            kind = (r * 7 + c * 3) % 6
            x0 = gap + c * (tw + gap)
            y0 = gap + r * (th + gap)
            d.rounded_rectangle([x0, y0, x0 + tw, y0 + th], radius=8, fill=(13, 26, 47, 235), outline=(91, 155, 213, 85), width=1)

            if kind == 0:
                # Bar chart
                for b in range(4):
                    bh = 18 + ((seed * 17 + b * 29) % 48)
                    bx = x0 + 18 + b * 24
                    d.rounded_rectangle([bx, y0 + th - 14 - bh, bx + 15, y0 + th - 14], radius=2, fill=(*PALETTE[(seed + b) % 4], 235))
            elif kind == 1:
                # Pie chart
                cx, cy, rad = x0 + 62, y0 + 50, 27
                d.pieslice([cx - rad, cy - rad, cx + rad, cy + rad], 0, 140, fill=(*PALETTE[seed % 4], 235))
                d.pieslice([cx - rad, cy - rad, cx + rad, cy + rad], 140, 255, fill=(*PALETTE[(seed + 1) % 4], 235))
                d.pieslice([cx - rad, cy - rad, cx + rad, cy + rad], 255, 360, fill=(*PALETTE[(seed + 2) % 4], 235))
                d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(*BG_DEEP, 220))
            elif kind == 2:
                # Gauge
                cx, cy, rad = x0 + 62, y0 + 52, 27
                d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*STEEL_BLUE, 220), width=2)
                ang = math.radians((seed * 37) % 240 - 210)
                d.line([(cx, cy), (cx + 18 * math.cos(ang), cy + 18 * math.sin(ang))], fill=(*CORAL, 255), width=3)
                d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(*AMBER, 255))
            elif kind == 3:
                # Clock
                cx, cy, rad = x0 + 62, y0 + 50, 26
                d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*TEAL, 220), width=2)
                a1 = math.radians(seed * 43)
                a2 = math.radians(seed * 91)
                d.line([(cx, cy), (cx + 12 * math.cos(a1), cy + 12 * math.sin(a1))], fill=(*STEEL_BLUE, 255), width=3)
                d.line([(cx, cy), (cx + 18 * math.cos(a2), cy + 18 * math.sin(a2))], fill=(*WHITE, 255), width=2)
            elif kind == 4:
                # Shape grid
                for s in range(6):
                    sx = x0 + 28 + (s % 3) * 32
                    sy = y0 + 32 + (s // 3) * 32
                    col = PALETTE[(seed + s) % 4]
                    if s % 2 == 0:
                        d.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=(*col, 235))
                    else:
                        d.rounded_rectangle([sx - 7, sy - 7, sx + 7, sy + 7], radius=2, fill=(*col, 235))
            else:
                # Line chart
                pts = [
                    (x0 + 16, y0 + 68 - (seed % 20)),
                    (x0 + 40, y0 + 36 + (seed % 22)),
                    (x0 + 64, y0 + 54 - (seed % 24)),
                    (x0 + 88, y0 + 26 + (seed % 16)),
                    (x0 + 112, y0 + 42 + (seed % 18)),
                ]
                d.line(pts, fill=(*PALETTE[(seed + 3) % 4], 240), width=3)

            # Green check badge on every tile
            draw_green_check(d, x0 + tw - 12, y0 + 12, 9, 1.0)
    return wall.convert("RGB")


OUTRO_WALL = build_outro_wall()


def render_scene8_frame(frame: int) -> Image.Image:
    duration = 240
    t = ease_out_cubic(frame / float(duration))
    wall_w, wall_h = OUTRO_WALL.size

    # Pull back from close-up crop (1480x832) to full wall (wall_w x wall_h*aspect)
    crop_w = int(1480 + t * (wall_w - 1540))
    crop_h = int(crop_w * H / W)
    if crop_h > wall_h:
        crop_h = wall_h
        crop_w = int(crop_h * W / H)

    # Gentle drift while pulling back
    cx = int(wall_w * 0.56 - t * wall_w * 0.06)
    cy = int(wall_h * 0.54 - t * wall_h * 0.04)
    x0 = max(0, min(wall_w - crop_w, cx - crop_w // 2))
    y0 = max(0, min(wall_h - crop_h, cy - crop_h // 2))

    canvas = OUTRO_WALL.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")
    draw_caption(canvas, "VeriVis. Built for the Innodata AI Hackathon.", frame, duration - 16)

    # Fade to black in final 1.4s (frames 198-240)
    if frame >= duration - 42:
        fade = clamp((frame - (duration - 42)) / 42.0) ** 1.4
        black = Image.new("RGBA", (W, H), (0, 0, 0, int(255 * fade)))
        canvas.alpha_composite(black)
    return canvas.convert("RGB")


def mix_scene1_audio(out_wav: str, full_length: bool = False) -> None:
    synth = os.path.join(AUDIO_DIR, "ambient_synth_120s.wav")
    click = os.path.join(AUDIO_DIR, "check_click.wav")
    reject = os.path.join(AUDIO_DIR, "reject_blip.wav")
    vol_synth = "0.18" if full_length else "0.35"
    dur_args = [] if full_length else ["-t", "8.0"]
    cmd = [
        "/opt/homebrew/bin/ffmpeg", "-y",
        *dur_args, "-i", synth,
        "-i", reject,
        "-i", click,
        "-i", click,
        "-i", click,
        "-i", click,
        "-filter_complex",
        (
            f"[0:a]volume={vol_synth}[bg];"
            "[1:a]adelay=1800|1800,volume=0.45[r1];"
            "[2:a]adelay=2200|2200,volume=0.55[c1];"
            "[3:a]adelay=3800|3800,volume=0.55[c2];"
            "[4:a]adelay=5200|5200,volume=0.55[c3];"
            "[5:a]adelay=5466|5466,volume=0.55[c4];"
            "[bg][r1][c1][c2][c3][c4]amix=inputs=6:duration=first:normalize=0[out]"
        ),
        "-map", "[out]",
        out_wav,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def open_ffmpeg_writer(out_mp4: str, audio_wav: str) -> subprocess.Popen:
    cmd = [
        "/opt/homebrew/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_wav,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart",
        out_mp4,
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> None:
    print("Mixing audio beds...")
    audio_s1 = os.path.join(OUT_DIR, "_tmp_s1.wav")
    audio_s8 = os.path.join(OUT_DIR, "_tmp_s8.wav")
    audio_full = os.path.join(OUT_DIR, "_tmp_full.wav")
    mix_scene1_audio(audio_s1, full_length=False)
    mix_scene1_audio(audio_full, full_length=True)
    subprocess.run(
        [
            "/opt/homebrew/bin/ffmpeg", "-y",
            "-ss", "112", "-t", "8", "-i", os.path.join(AUDIO_DIR, "ambient_synth_120s.wav"),
            "-af", "volume=0.35,afade=t=out:st=6.2:d=1.8",
            audio_s8,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # 1. Render Scene 1 standalone (8s)
    print("Rendering scene1-intro.mp4 (240 frames)...")
    p1 = open_ffmpeg_writer(os.path.join(OUT_DIR, "scene1-intro.mp4"), audio_s1)
    s1_frames_bytes = []
    for f in range(240):
        img = render_scene1_frame(f)
        if f == 175:
            img.save(os.path.join(OUT_DIR, "preview_scene1.png"))
        raw = img.tobytes()
        s1_frames_bytes.append(raw)
        p1.stdin.write(raw)
    p1.stdin.close()
    p1.wait()

    # 2. Render Scene 8 standalone (8s)
    print("Rendering scene8-outro.mp4 (240 frames)...")
    p8 = open_ffmpeg_writer(os.path.join(OUT_DIR, "scene8-outro.mp4"), audio_s8)
    s8_frames_bytes = []
    for f in range(240):
        img = render_scene8_frame(f)
        if f == 120:
            img.save(os.path.join(OUT_DIR, "preview_scene8.png"))
        raw = img.tobytes()
        s8_frames_bytes.append(raw)
        p8.stdin.write(raw)
    p8.stdin.close()
    p8.wait()

    # 3. Render full 2:00 demo video (3600 frames)
    print("Rendering verivis-demo-full.mp4 (3600 frames)...")
    pf = open_ffmpeg_writer(os.path.join(OUT_DIR, "verivis-demo-full.mp4"), audio_full)

    # Scene 1 (reuse already rendered frames!)
    for raw in s1_frames_bytes:
        pf.stdin.write(raw)

    # Scene 2 (510 frames)
    for f in range(510):
        img = render_scene2_frame(f)
        if f == 145:
            img.save(os.path.join(OUT_DIR, "preview_scene2.png"))
        pf.stdin.write(img.tobytes())

    # Scenes 3-7 placeholders
    slots = [
        (3, "0:25 - 0:50", 25, "CLI Generation, Rejection Log & Determinism Check",
         "Terminal running python -m vtf generate, rejection log, and determinism check",
         "recordings/scene3_cli.mp4", "Every answer verified from the pixels"),
        (4, "0:50 - 1:10", 20, "Streamlit Browse Tab",
         "Browse tab showing images, questions, expected answers, and verifier readings",
         "recordings/scene4_browse.mp4", "8 families, 3 difficulty levels"),
        (5, "1:10 - 1:30", 20, "Streamlit Evaluate Tab (Gemini)",
         "Evaluate tab running Gemini, accuracy grid by family & difficulty, and failure cases",
         "recordings/scene5_evaluate.mp4", "Where the model gets it wrong"),
        (6, "1:30 - 1:45", 15, "Breaking Points Sweep Curve",
         "Breaking points tab showing the accuracy-vs-difficulty sweep curve",
         "recordings/scene6_breaking_points.mp4", "The exact point accuracy collapses"),
        (7, "1:45 - 1:52", 7, "Mutation Report & Pytest Passing",
         "Mutation test report and pytest suite passing",
         "recordings/scene7_tests.mp4", "Mutation-tested verifier"),
    ]
    for snum, trange, dsec, title, desc, fname, cap in slots:
        base = build_slot_base(snum, trange, dsec, title, desc, fname)
        dur_f = dsec * FPS
        static_frame = None
        for f in range(dur_f):
            if 10 <= f <= dur_f - 10:
                if static_frame is None:
                    tmp = base.copy()
                    draw_caption(tmp, cap, f, dur_f)
                    if snum == 3:
                        tmp.convert("RGB").save(os.path.join(OUT_DIR, "preview_slot3.png"))
                    static_frame = tmp.convert("RGB").tobytes()
                pf.stdin.write(static_frame)
            else:
                tmp = base.copy()
                draw_caption(tmp, cap, f, dur_f)
                pf.stdin.write(tmp.convert("RGB").tobytes())

    # Scene 8 (reuse already rendered frames!)
    for raw in s8_frames_bytes:
        pf.stdin.write(raw)

    pf.stdin.close()
    pf.wait()

    for tmp_wav in (audio_s1, audio_s8, audio_full):
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)
    print("All videos rendered successfully to", OUT_DIR)


if __name__ == "__main__":
    main()
