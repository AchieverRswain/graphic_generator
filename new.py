import os
from PIL import Image, ImageDraw, ImageFont
from matplotlib.pyplot import draw
from sympy import content
from config import init_vertex
from PIL import ImageFilter

# ==================================================
# CONFIG
# ==================================================

OUTPUT_FOLDER = "outputs"
CANVAS_SIZE = (1080, 1350)

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ==================================================
# SAFE FONT LOADER
# ==================================================
SHADOW_COLOR = (0, 0, 0, 90)   # soft dark shadow
SHADOW_OFFSET = (0, 3)        # down only

TICK = "."
AMENITY_COLOR = "#222"
TICK_COLOR = "#000000"  # elegant green (premium, not loud)


def draw_amenities(
    draw,
    amenities,
    font,
    start_x,
    start_y,
    max_width,
    line_height=48,
    max_per_column=4
):
    """
    Draw amenities with tick marks.
    Auto-switches to 2 columns if amenities exceed max_per_column.
    """

    col_gap = 60
    col_width = max_width // 2

    for idx, amenity in enumerate(amenities):
        col = idx // max_per_column
        row = idx % max_per_column

        x = start_x + col * (col_width + col_gap)
        y = start_y + row * line_height

        # Draw tick
        draw.text(
            (x, y),
            TICK,
            font=font,
            fill=TICK_COLOR
        )

        # Draw amenity text
        draw.text(
            (x + 28, y),
            amenity,
            font=font,
            fill=AMENITY_COLOR
        )
def draw_text_with_shadow(
    draw,
    position,
    text,
    font,
    fill,
    shadow_offset=(0, 3),
    shadow_fill=(0, 0, 0, 90)
):
    x, y = position
    ox, oy = shadow_offset

    # Shadow
    draw.text(
        (x + ox, y + oy),
        text,
        font=font,
        fill=shadow_fill,
        anchor="mm"
    )

    # Main text
    draw.text(
        (x, y),
        text,
        font=font,
        fill=fill,
        anchor="mm"
    )

def load_icon(path, size=(28, 28)):
    if not os.path.exists(path):
        print(f"⚠️ Icon not found → {path}")
        return None
    try:
        return Image.open(path).convert("RGBA").resize(size)
    except Exception as e:
        print(f"⚠️ Failed to load icon → {e}")
        return None


def load_font(path, size, label=""):
    try:
        return ImageFont.truetype(path, size)
    except Exception as e:
        print(f"⚠️ Font load failed [{label}] → {path}")
        print(f"   Reason: {e}")
        return ImageFont.load_default()

# ==================================================
# SAFE LOGO LOADER
# ==================================================

def load_logo(path, size=(120, 120)):
    if not path:
        return None

    if not os.path.exists(path):
        print(f"⚠️ Logo not found → {path} (skipping)")
        return None

    try:
        return Image.open(path).convert("RGBA").resize(size)
    except Exception as e:
        print(f"⚠️ Failed to load logo → {e}")
        return None

# ==================================================
# TEXT WRAPPING
# ==================================================

def get_wrapped_text(text, font, max_width):
    words = text.split()
    lines = []
    current = []

    for word in words:
        test = " ".join(current + [word])
        try:
            width = font.getlength(test)
        except AttributeError:
            bbox = font.getbbox(test)
            width = bbox[2] - bbox[0]

        if width <= max_width:
            current.append(word)
        else:
            lines.append(" ".join(current))
            current = [word]

    if current:
        lines.append(" ".join(current))

    return "\n".join(lines)

# ==================================================
# BACKGROUND IMAGE (VERTEX IMAGEN)
# ==================================================

def generate_background(image_model, property_type):
    prompt = (
        f"Luxury {property_type}, professional architectural photography, "
        "golden hour lighting, cinematic, ultra realistic, no text, "
        "high resolution, clear sky , drone shot , big 60 floor towers from far "
        "mobile screen ratio"
    )

    response = image_model.generate_images(
        prompt=prompt,
        number_of_images=1,
        aspect_ratio="9:16"
    )

    path = os.path.join(OUTPUT_FOLDER, "background.png")
    response.images[0].save(
        location=path,
        include_generation_parameters=False
    )
    return path

# ==================================================
# MARKETING TEXT (VERTEX TEXT MODEL)
# ==================================================

def generate_marketing_text(text_model, data):
    prompt = f"""
You are a senior real estate copywriter.dont add fullstops

Rules:
- TITLE: short
- SUBLINE: should be like "offer limited"
- AMENITIES: max 3 words each
- Keep everything concise

Property Type: {data['property_type']}
Location: {data['location']}
Builder: {data['builder']}
Price: {data['price']}

Return EXACT format:

TITLE:
SUBLINE:
AMENITIES:
-
-
-
CTA:
"""

    response = text_model.generate_content(prompt)

    result = {
        "title": "",
        "subline": "",
        "amenities": [],
        "cta": "",
        "phone": data["phone"],
        "email": data["email"],
        "logo": data["logo_path"]
    }

    for line in response.text.splitlines():
        if line.startswith("TITLE:"):
            result["title"] = line.replace("TITLE:", "").strip()
        elif line.startswith("SUBLINE:"):
            result["subline"] = line.replace("SUBLINE:", "").strip()
        elif line.startswith("-"):
            result["amenities"].append(line.replace("-", "").strip())
        elif line.startswith("CTA:"):
            result["cta"] = line.replace("CTA:", "").strip().upper()

    return result

# ==================================================
# POSTER CREATION (PILLOW ONLY)
# ==================================================

def create_poster(bg_path, content):
    canvas = Image.new("RGBA", CANVAS_SIZE)
    bg = Image.open(bg_path).convert("RGBA").resize(CANVAS_SIZE)
    canvas.paste(bg, (0, 0))

    draw = ImageDraw.Draw(canvas)

    # ---------- LOAD FONTS ----------
    title_font = load_font(
        "fonts/Cinzel-ExtraBold.ttf", 95, "TITLE"
    )
    subtitle_font = load_font(
        "fonts/Montserrat-Regular.ttf", 40, "SUBTITLE"
    )
    amenity_font = load_font(
        "fonts/Roboto_Condensed-SemiBold.ttf", 50, "AMENITY"
    )
    bottom_font_phone = load_font(
        "fonts/Montserrat-Bold.ttf", 60, "PHONE"
    )
    cta_font = load_font(
        "fonts/Oswald-Bold.ttf", 50, "EMAIL"
    )
    

    # ---------- TITLE ----------
    draw_text_with_shadow(
    draw,
    (540, 120),
    content["title"],
    font=title_font,
    fill="white",    shadow_offset=(6, 6),
    shadow_fill=(0, 0, 0, 255)
)

    draw_text_with_shadow(
    draw,
    (540, 210),
    content["subline"],
    font=subtitle_font,
    fill="#eeeeee",
    shadow_offset=(0, 2),
    shadow_fill=(0, 0, 0, 190)
)


    # ---------- INFO CARD ----------
    card_size = (900, 440)

# Transparency strength (0–255)
    CARD_ALPHA = 150   # try 50–90 for glass effect

# 1. Create card WITHOUT alpha first
    card = Image.new("RGBA", card_size, (255, 255, 255, 255))

# 2. Create mask with SAME transparency
    mask = Image.new("L", card_size, 0)
    mask_draw = ImageDraw.Draw(mask)

    radius = 27

    mask_draw.rounded_rectangle(
    (0, 0, card_size[0], card_size[1]),
    radius=radius,
    fill=CARD_ALPHA
)

# 3. Apply transparency mask
    card.putalpha(mask)

# 4. Paste onto canvas
    canvas.paste(card, (90, 770), card)

    draw_amenities(
    draw=draw,
    amenities=content["amenities"],
    font=amenity_font,
    start_x=140,
    start_y=900,
    max_width=720,
    line_height=48,
    max_per_column=4   # auto-2-column after 4
)


    # ---------- CTA RIBBON ----------
    # Ribbon size
    ribbon_w, ribbon_h = 600, 80
    ribbon_color = (200, 30, 30, 255)

# 1. Create ribbon
    ribbon = Image.new("RGBA", (ribbon_w, ribbon_h), ribbon_color)

# 2. Create mask
    mask = Image.new("L", (ribbon_w, ribbon_h), 255)
    mask_draw = ImageDraw.Draw(mask)

    cut_size = 35

# 3. Cut triangle from RIGHT end
    mask_draw.polygon(
    [
        (ribbon_w, 0),
        (ribbon_w - cut_size, ribbon_h // 2),
        (ribbon_w, ribbon_h)
    ],
    fill=0
)

# 4. Apply mask
    ribbon.putalpha(mask)

# ==================================================
# 🔥 DRAW CTA TEXT *BEFORE* ROTATION (THIS IS THE FIX)
# ==================================================

    cta_draw = ImageDraw.Draw(ribbon)

    bbox = cta_draw.textbbox((0, 0), content["cta"], font=cta_font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    text_x = (ribbon_w - cut_size - text_w) // 2
    text_y = (ribbon_h - text_h) // 2 -20

    cta_draw.text(
    (text_x, text_y),
    content["cta"],
    font=cta_font,
    fill="white"
)

# ==================================================
# 5. CREATE SHADOW (same base ribbon)
# ==================================================

    shadow_color = (0, 0, 0, 100)
    shadow = Image.new("RGBA", (ribbon_w, ribbon_h), shadow_color)
    shadow.putalpha(mask)

# Rotate shadow
    shadow = shadow.rotate(
    8, expand=True, resample=Image.Resampling.BICUBIC
).filter(ImageFilter.GaussianBlur(8))

# Rotate ribbon (text rotates WITH it)
    ribbon = ribbon.rotate(
    8, expand=True, resample=Image.Resampling.BICUBIC
)

# Crop transparent padding (important)
    shadow = shadow.crop(shadow.getbbox())
    ribbon = ribbon.crop(ribbon.getbbox())

# ==================================================
# 6. PASTE
# ==================================================

    base_x, base_y = -10, 630

    canvas.paste(shadow, (base_x + 5, base_y + 18), shadow)
    canvas.paste(ribbon, (base_x, base_y), ribbon)


    # ---------- FOOTER ----------
    footer = Image.new("RGBA", (1080, 140), (15, 30, 50, 255))
    canvas.paste(footer, (0, 1210), footer)

    draw.text(
        (250, 1240),
        content["phone"],
        font=bottom_font_phone,
        fill="white"
    )
    
    # Phone text position
    text_x, text_y = 250, 1240

# Load call icon
    call_icon = load_icon("assets/call.png", size=(110, 110))

    if call_icon:
       icon_x = text_x - 105  # space before text
       icon_y = text_y - 20  # vertical alignment tweak

       canvas.paste(call_icon, (icon_x, icon_y), call_icon)

# Draw phone number (gold + shine or normal)
    draw.text(
    (text_x, text_y),
    content["phone"],
    font=bottom_font_phone,
    fill=(255,255,255)  
)

   

    # ---------- LOGO ----------
    logo = load_logo(content["logo"], size=(230, 110))
    if logo:
        canvas.paste(logo, (800, 1220), logo)

    output_path = os.path.join(OUTPUT_FOLDER, "new.png")
    canvas.save(output_path)

    return output_path

# ==================================================
# MAIN
# ==================================================

def main():
    models = init_vertex()
    text_model = models["text"]
    image_model = models["image"]

    data = {
        "property_type": "Luxury High-Rise Apartments",
        "location": "Gemini Hills",
        "price": "₹2.5 Cr Onwards",
        "builder": "Vertex Group",
        "phone": "+91 98765 43210",
        "email": "sales@vertexresidences.com",
        "logo_path": "assets/logo.PNG"  # ✅ EXACT PATH & CASE
    }

    print("🎨 Generating background...")
    bg_path = generate_background(image_model, data["property_type"])

    print("✍️ Generating marketing text...")
    content = generate_marketing_text(text_model, data)

    print("🖼 Creating poster...")
    final_image = create_poster(bg_path, content)

    print(f"✅ Poster generated successfully → {final_image}")

# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":
    main()
