import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from config import init_vertex

# ==================================================
# CONFIG
# ==================================================

OUTPUT_FOLDER = "outputs"
CANVAS_SIZE = (1080, 1350)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ==================================================
# COLORS
# ==================================================

AMENITY_COLOR = "#F1F1F1"

# Load tick icon ONCE
TICK_ICON = Image.open("assets/tick.png").convert("RGBA").resize((24, 24))

# ==================================================
# FONT LOADER
# ==================================================

def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

# ==================================================
# ICON / LOGO
# ==================================================

def load_icon(path, size=(90, 90)):
    if not os.path.exists(path):
        return None
    return Image.open(path).convert("RGBA").resize(size)

def load_logo(path, size=(220, 110)):
    if not os.path.exists(path):
        return None
    return Image.open(path).convert("RGBA").resize(size)

# ==================================================
# TEXT WITH SHADOW
# ==================================================

def draw_text_with_shadow(draw, pos, text, font, fill):
    x, y = pos
    draw.text((x, y + 3), text, font=font, fill=(0, 0, 0, 220), anchor="mm")
    draw.text((x, y), text, font=font, fill=fill, anchor="mm")

# ==================================================
# AMENITIES (HORIZONTAL + WRAPPED + PNG TICK)
# ==================================================

def draw_amenities_horizontal_wrapped(
    canvas,
    draw,
    items,
    font,
    start_x,
    start_y,
    max_width,
    icon_size=24,
    gap=16,
    row_gap=12
):
    x, y = start_x, start_y

    for item in items:
        text_width = draw.textlength(item, font=font)
        total_width = icon_size + gap + text_width + 30

        if x + total_width > start_x + max_width:
            x = start_x
            y += font.size + row_gap

        canvas.paste(
            TICK_ICON,
            (int(x), int(y + 6)),
            TICK_ICON
        )

        draw.text(
            (int(x + icon_size + gap), int(y)),
            item,
            font=font,
            fill=AMENITY_COLOR
        )

        x += total_width

# ==================================================
# DARK GRADIENT
# ==================================================

def add_bottom_gradient(canvas, height=520):
    grad = Image.new("L", (1, height))
    for y in range(height):
        grad.putpixel((0, y), int(255 * (y / height)))

    grad = grad.resize((CANVAS_SIZE[0], height))
    black = Image.new("RGBA", (CANVAS_SIZE[0], height), (0, 0, 0, 255))
    black.putalpha(grad)
    canvas.paste(black, (0, CANVAS_SIZE[1] - height), black)

# ==================================================
# BACKGROUND (IMAGEN)
# ==================================================

def generate_background(image_model, property_type):
    prompt = (
        f"Ultra luxury {property_type}, cinematic architectural photography, "
        "golden hour sunset, bright sky upper half, dark foreground lower half, "
        "no text, no logos, vertical poster"
    )

    res = image_model.generate_images(
        prompt=prompt,
        number_of_images=1,
        aspect_ratio="9:16"
    )

    path = os.path.join(OUTPUT_FOLDER, "background.png")
    res.images[0].save(location=path)
    return path

# ==================================================
# MARKETING TEXT
# ==================================================

def generate_marketing_text(text_model, data):
    user_amenities = ", ".join(data.get("amenities", []))
    prompt = f"""
You are a senior real estate copywriter.

User provided amenities keywords:
{user_amenities}

Rules:
- TITLE short
- SUBLINE offer or location driven
- AMENITIES  only 6 max 3 words
- CTA BOOK NOW ,limited offer
- No fullstops

Return format:
TITLE:
SUBLINE:
AMENITIES:
-
-
-
CTA:
"""

    res = text_model.generate_content(prompt)
    raw = res.text.replace("```", "").strip()

    result = {
        "title": "",
        "subline": "",
        "amenities": [],
        "cta": "",
        "phone": data["phone"],
        "logo": data["logo_path"]
    }

    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("TITLE:"):
            result["title"] = line.split(":", 1)[1].strip()
        elif line.startswith("SUBLINE:"):
            result["subline"] = line.split(":", 1)[1].strip()
        elif line.startswith("-"):
            result["amenities"].append(line.replace("-", "").strip())
        elif line.startswith("CTA:"):
            result["cta"] = line.split(":", 1)[1].strip().upper()

    if not result["title"]:
        result["title"] = "LUXURY REDEFINED"
    if not result["subline"]:
        result["subline"] = f"PREMIUM HOMES AT {data['location'].upper()}"
    if not result["amenities"]:
        result["amenities"] = ["Infinity Pool", "Gymnasium", "Clubhouse"]
    if not result["cta"]:
        result["cta"] = "BOOK NOW"

    return result

# ==================================================
# POSTER
# ==================================================

def create_poster(bg_path, content, data):
    canvas = Image.new("RGBA", CANVAS_SIZE)
    bg = Image.open(bg_path).convert("RGBA").resize(CANVAS_SIZE)
    canvas.paste(bg, (0, 0))

    add_bottom_gradient(canvas)
    draw = ImageDraw.Draw(canvas)

    title_font = load_font("fonts/Cinzel-ExtraBold.ttf", 70)
    subtitle_font = load_font("fonts/Montserrat-Regular.ttf", 36)
    price_font = load_font("fonts/Montserrat-Bold.ttf", 44)
    amenity_font = load_font("fonts/Roboto_Condensed-SemiBold.ttf", 36)
    phone_font = load_font("fonts/Montserrat-Bold.ttf", 56)
    cta_font = load_font("fonts/Oswald-Bold.ttf", 42)

    draw_text_with_shadow(draw, (540, 120), content["title"], title_font, "white")
    draw_text_with_shadow(draw, (540, 200), content["subline"].upper(), subtitle_font, "#E63946")

    price = f"{data['bhk']}  |  {data['price']}"
    draw_text_with_shadow(draw, (540, 260), price, price_font, "white")

    # ==================================================
    # CTA RIBBON (TILTED)
    # ==================================================

    cta_text = content["cta"]

    ribbon_w, ribbon_h = 600, 78
    ribbon_color = (200, 30, 30, 255)

    ribbon = Image.new("RGBA", (ribbon_w, ribbon_h), ribbon_color)

    mask = Image.new("L", (ribbon_w, ribbon_h), 255)
    mdraw = ImageDraw.Draw(mask)
    cut = 35

    mdraw.polygon(
        [(ribbon_w, 0), (ribbon_w - cut, ribbon_h // 2), (ribbon_w, ribbon_h)],
        fill=0
    )
    ribbon.putalpha(mask)

    rdraw = ImageDraw.Draw(ribbon)
    tw = rdraw.textlength(cta_text, font=cta_font)
    tx = (ribbon_w - cut - tw) // 2
    ty = (ribbon_h - cta_font.size) // 2 - 4

    rdraw.text((tx, ty), cta_text, font=cta_font, fill="white")

    ribbon = ribbon.rotate(8, expand=True, resample=Image.Resampling.BICUBIC)
    ribbon = ribbon.crop(ribbon.getbbox())

    canvas.paste(ribbon, (-10, 620), ribbon)

    # ---------- AMENITIES ----------
    draw_amenities_horizontal_wrapped(
        canvas,
        draw,
        content["amenities"],
        amenity_font,
        start_x=120,
        start_y=1000,
        max_width=840
    )

    # ---------- FOOTER ----------
    footer = Image.new("RGBA", (1080, 90), (200, 30, 30, 255))
    canvas.paste(footer, (0, 1150))

    icon = load_icon("assets/call.png")
    if icon:
        canvas.paste(icon, (220, 1160), icon)

    draw.text((330, 1170), data["phone"], font=phone_font, fill="white")

    logo = load_logo(data["logo_path"])
   # if logo:
       # canvas.paste(logo, (820, 1250), logo)

    canvas.save(os.path.join(OUTPUT_FOLDER, "final_output.png"))

# ==================================================
# MAIN
# ==================================================

def main():
    models = init_vertex()
    data = {
        "property_type": "Luxury High Rise Apartments",
        "location": "Mahalunge",
        "builder": "Vertex Group",
        "price": "₹2.5 Cr Onwards",
        "bhk": "3 & 4 BHK",
        "phone": "+91 98765 43210",
        "logo_path": "assets/logo.PNG",
        "amenities": [
                     "pool",
                    "gym",
                    "parking",
                    "clubhouse",
                    "kids play"
    ]
    }

    bg = generate_background(models["image"], data["property_type"])
    content = generate_marketing_text(models["text"], data)
    create_poster(bg, content, data)

    print("✅ Poster generated successfully")

if __name__ == "__main__":
    main()
