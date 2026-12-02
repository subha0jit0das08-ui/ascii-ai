import math
import os
import random
import time
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

# --- PERSONALIZED SETTINGS ---
AUTO_IMAGE_FILE = "/Users/subha/project x/practice/ascii-portrait/subha1.jpeg"
HEADER_TEXT = "SUBHAJIT DAS"
LINE_1_TEXT = "I AM NOT HUMAN."
LINE_2_TEXT = "I AM AN ENGINEER."
HERO_NUMBER = "2027"
SUBTITLE_TEXT = "SOFTWARE ENGINEERING"


def get_mono_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Load a crisp monospace font on macOS, Windows, or Linux."""
    candidates = (
        [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
            "C:/Windows/Fonts/consolab.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Supplemental/Courier New.ttf",
            "C:/Windows/Fonts/consola.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                pass
    return ImageFont.load_default(size=size)


def choose_image_path() -> str:
    """Use 71874.jpg if present in the script folder, otherwise open a file picker."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    local_photo = os.path.join(script_dir, AUTO_IMAGE_FILE)
    if os.path.exists(local_photo):
        return local_photo

    picker = tk.Tk()
    picker.withdraw()
    picker.update()
    file_path = filedialog.askopenfilename(
        title="Select Your Portrait Photo",
        filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp")],
    )
    picker.destroy()
    return file_path


def prepare_portrait_mask(image_path: str, target_height: int) -> Image.Image:
    """Crop head-and-shoulders and enhance contrast so facial features & blazer pop."""
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("L")
    w, h = img.size

    # Tight bust crop so the portrait matches the reel framing and drops edge background clutter
    crop_box = (
        int(w * 0.16),
        int(h * 0.06),
        int(w * 0.82),
        int(h * 0.68),
    )
    img = img.crop(crop_box)

    aspect = img.width / img.height
    target_width = int(target_height * aspect)
    img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)

    # Boost facial & blazer contrast
    img = ImageOps.autocontrast(img, cutoff=2)
    img = ImageEnhance.Contrast(img).enhance(1.45)
    img = ImageEnhance.Sharpness(img).enhance(1.25)

    # Smooth elliptical vignette so outer background edges fade cleanly to black
    vignette = Image.new("L", (target_width, target_height), 0)
    cx, cy = target_width * 0.50, target_height * 0.54
    rx, ry = target_width * 0.47, target_height * 0.52
    v_pixels = vignette.load()
    for y in range(target_height):
        dy = (y - cy) / ry
        for x in range(target_width):
            dx = (x - cx) / rx
            dist = math.sqrt(dx * dx + dy * dy)
            if dist <= 0.72:
                v_pixels[x, y] = 255
            elif dist < 1.05:
                fade = 1.0 - (dist - 0.72) / 0.33
                v_pixels[x, y] = int(255 * (fade * fade))

    final_mask = Image.new("L", (target_width, target_height), 0)
    m_pix = img.load()
    f_pix = final_mask.load()
    for y in range(target_height):
        for x in range(target_width):
            f_pix[x, y] = int((m_pix[x, y] * v_pixels[x, y]) / 255)

    return final_mask


def create_text_mask(text: str, font_size: int, tracking: int = 2) -> Image.Image:
    """Render bold text into a grayscale mask to be filled with Matrix glyphs."""
    font = get_mono_font(font_size, bold=True)
    dummy = Image.new("L", (10, 10), 0)
    d = ImageDraw.Draw(dummy)

    char_widths = []
    max_h = 0
    for ch in text:
        bbox = d.textbbox((0, 0), ch, font=font)
        cw = max(1, bbox[2] - bbox[0])
        ch_h = max(1, bbox[3] - bbox[1])
        char_widths.append((ch, cw, bbox[0], bbox[1]))
        max_h = max(max_h, ch_h)

    total_w = sum(item[1] for item in char_widths) + tracking * max(0, len(text) - 1) + 16
    total_h = max_h + 16

    mask = Image.new("L", (total_w, total_h), 0)
    draw = ImageDraw.Draw(mask)
    cursor_x = 8
    for ch, cw, bx, by in char_widths:
        draw.text((cursor_x - bx, 8 - by), ch, fill=255, font=font)
        cursor_x += cw + tracking

    return mask


class MatrixPortraitApp:
    SYMBOLS = list("01#@%&*+=<>?:;~^/\\|[]{}0101")

    def __init__(self, image_path: str):
        self.root = tk.Tk()
        self.root.title("CyberShield Matrix Reveal")
        self.root.configure(bg="#081019")
        self.root.attributes("-fullscreen", True)
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("q", lambda e: self.root.destroy())

        self.width = self.root.winfo_screenwidth()
        self.height = self.root.winfo_screenheight()

        self.canvas_widget = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg="#081019",
            highlightthickness=0,
        )
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self.font_cache = {}
        self.sprite_cache = {}
        self.particles = []
        self.ambient_particles = []

        self.bg_base = self._build_grid_background()
        self._build_scene(image_path)

        self.start_time = time.perf_counter()
        self.photo_ref = None
        self.update_frame()

    def _build_grid_background(self) -> Image.Image:
        """Create the dark cyber-blue minor/major grid canvas."""
        bg = Image.new("RGBA", (self.width, self.height), (8, 16, 25, 255))
        draw = ImageDraw.Draw(bg)
        grid = 36

        for x in range(0, self.width, grid):
            draw.line([(x, 0), (x, self.height)], fill=(18, 36, 37, 255), width=1)
        for y in range(0, self.height, grid):
            draw.line([(0, y), (self.width, y)], fill=(18, 36, 37, 255), width=1)

        for x in range(0, self.width, grid * 4):
            draw.line([(x, 0), (x, self.height)], fill=(23, 56, 57, 255), width=1)
        for y in range(0, self.height, grid * 4):
            draw.line([(0, y), (self.width, y)], fill=(23, 56, 57, 255), width=1)

        return bg

    def get_glyph_sprite(self, glyph: str, size: int, color: tuple) -> Image.Image:
        """Cache pre-rendered RGBA glyph sprites for smooth 60 FPS playback."""
        key = (glyph, size, color)
        if key in self.sprite_cache:
            return self.sprite_cache[key]

        if size not in self.font_cache:
            self.font_cache[size] = get_mono_font(size, bold=True)
        font = self.font_cache[size]

        pad = size + 4
        tile = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
        draw = ImageDraw.Draw(tile)
        draw.text((1, 0), glyph, fill=(*color, 255), font=font)
        self.sprite_cache[key] = tile
        return tile

    def add_symbols(
        self,
        mask: Image.Image,
        left: int,
        top: int,
        step: int,
        start: float,
        duration: float,
        base_color: tuple,
        caption: bool = False,
        sweep_horizontal: bool = False,
    ):
        """Convert a grayscale mask into timed Matrix glyph particles."""
        pixels = mask.load()
        mw, mh = mask.size

        for y in range(0, mh, step):
            for x in range(0, mw, step):
                brightness = pixels[x, y] / 255.0
                if brightness < 0.08:
                    continue

                glyph = random.choice(self.SYMBOLS)
                progress = (x / max(1, mw)) if sweep_horizontal else (y / max(1, mh))
                delay = start + progress * duration + random.uniform(-0.08, 0.08)

                if caption:
                    size = max(6, int(step * 1.35))
                    level = max(0.65, brightness)
                else:
                    size = max(7, int(step * (0.75 + 0.45 * brightness)))
                    level = brightness

                # Quantize color into 24 steps for fast sprite caching
                q = max(1, int(level * 24)) / 24.0
                if not caption and q > 0.82:
                    # Bright highlights shift slightly toward glowing mint-white
                    tint = (
                        min(255, int(base_color[0] * q + 70)),
                        min(255, int(base_color[1] * q + 25)),
                        min(255, int(base_color[2] * q + 65)),
                    )
                else:
                    tint = (
                        max(0, min(255, int(base_color[0] * q))),
                        max(0, min(255, int(base_color[1] * q))),
                        max(0, min(255, int(base_color[2] * q))),
                    )

                self.particles.append(
                    {
                        "delay": max(0.0, delay),
                        "x": left + x,
                        "y": top + y,
                        "glyph": glyph,
                        "size": size,
                        "color": tint,
                        "is_portrait": not caption,
                    }
                )

    def _build_scene(self, image_path: str):
        # 1. Subtle ambient background matrix particles at the top
        for _ in range(180):
            ax = random.randint(20, self.width - 20)
            ay = random.randint(12, int(self.height * 0.25))
            self.ambient_particles.append(
                {
                    "x": ax,
                    "y": ay,
                    "glyph": random.choice(self.SYMBOLS),
                    "size": random.randint(8, 11),
                    "color": (28, 72, 76),
                    "phase": random.uniform(0, 6.28),
                }
            )

        # 2. Left side: Matrix Portrait
        portrait_h = int(self.height * 0.86)
        portrait_mask = prepare_portrait_mask(image_path, portrait_h)
        portrait_left = int(self.width * 0.04)
        portrait_top = (self.height - portrait_h) // 2
        portrait_step = max(6, int(self.height / 112))

        self.add_symbols(
            portrait_mask,
            left=portrait_left,
            top=portrait_top,
            step=portrait_step,
            start=0.4,
            duration=4.6,
            base_color=(115, 255, 145),
            caption=False,
            sweep_horizontal=False,
        )

        # 3. Right side: Staggered Typography built from Matrix glyphs
        right_area_left = portrait_left + portrait_mask.width + int(self.width * 0.04)
        right_area_width = self.width - right_area_left - int(self.width * 0.04)
        right_center_x = right_area_left + right_area_width // 2

        def place_centered_text(
            text: str,
            font_px: int,
            center_y: int,
            step: int,
            start: float,
            duration: float,
            color: tuple,
            tracking: int = 3,
        ):
            t_mask = create_text_mask(text, font_px, tracking=tracking)
            # Scale down gently if screen is narrow
            max_w = int(right_area_width * 0.96)
            if t_mask.width > max_w:
                scale = max_w / t_mask.width
                t_mask = t_mask.resize(
                    (max_w, max(12, int(t_mask.height * scale))),
                    Image.Resampling.LANCZOS,
                )
            left_x = right_center_x - t_mask.width // 2
            top_y = center_y - t_mask.height // 2
            self.add_symbols(
                t_mask,
                left=left_x,
                top=top_y,
                step=step,
                start=start,
                duration=duration,
                base_color=color,
                caption=True,
                sweep_horizontal=True,
            )

        # Top right name header
        place_centered_text(
            HEADER_TEXT,
            font_px=max(22, int(self.height * 0.032)),
            center_y=int(self.height * 0.16),
            step=3,
            start=0.6,
            duration=1.4,
            color=(170, 230, 238),
            tracking=5,
        )

        # "I AM NOT HUMAN."
        place_centered_text(
            LINE_1_TEXT,
            font_px=max(34, int(self.height * 0.056)),
            center_y=int(self.height * 0.34),
            step=4,
            start=5.1,
            duration=1.5,
            color=(225, 246, 252),
            tracking=3,
        )

        # "I AM AN ENGINEER."
        place_centered_text(
            LINE_2_TEXT,
            font_px=max(34, int(self.height * 0.056)),
            center_y=int(self.height * 0.43),
            step=4,
            start=6.6,
            duration=1.5,
            color=(105, 255, 140),
            tracking=3,
        )

        # Hero Year "2027"
        place_centered_text(
            HERO_NUMBER,
            font_px=max(90, int(self.height * 0.155)),
            center_y=int(self.height * 0.61),
            step=5,
            start=8.2,
            duration=1.4,
            color=(255, 76, 92),
            tracking=8,
        )

        # Bottom Subtitle
        place_centered_text(
            SUBTITLE_TEXT,
            font_px=max(22, int(self.height * 0.033)),
            center_y=int(self.height * 0.77),
            step=3,
            start=9.6,
            duration=1.4,
            color=(75, 225, 235),
            tracking=4,
        )

    def update_frame(self):
        t = time.perf_counter() - self.start_time
        frame = self.bg_base.copy()

        # Ambient floating glyphs
        for amb in self.ambient_particles:
            if math.sin(t * 2.2 + amb["phase"]) > -0.2:
                sprite = self.get_glyph_sprite(amb["glyph"], amb["size"], amb["color"])
                frame.paste(sprite, (amb["x"], amb["y"]), sprite)

        # Active portrait & typography particles
        for p in self.particles:
            dt = t - p["delay"]
            if dt < 0:
                continue

            if dt < 0.18:
                # Bright flash & rapid symbol scramble during initial lock-in
                glyph = random.choice(self.SYMBOLS)
                color = (220, 255, 230)
            else:
                if p["is_portrait"] and random.random() < 0.015:
                    p["glyph"] = random.choice(self.SYMBOLS)
                glyph = p["glyph"]
                color = p["color"]

            sprite = self.get_glyph_sprite(glyph, p["size"], color)
            frame.paste(sprite, (p["x"], p["y"]), sprite)

        # Convert to Tkinter image
        from PIL import ImageTk

        self.photo_ref = ImageTk.PhotoImage(frame)
        self.canvas_widget.delete("all")
        self.canvas_widget.create_image(0, 0, anchor=tk.NW, image=self.photo_ref)

        self.root.after(20, self.update_frame)


if __name__ == "__main__":
    selected_path = choose_image_path()
    if selected_path and os.path.exists(selected_path):
        app = MatrixPortraitApp(selected_path)
        app.root.mainloop()