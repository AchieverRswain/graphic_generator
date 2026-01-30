import os
from config import init_vertex
from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------
# 1. INITIALIZATION
# --------------------------------------------------

try:
    models = init_vertex()
    text_model = models["text"]
    image_model = models["image"]
    print("✅ Models initialized successfully!")
except Exception as e:
    print(f"❌ Initialization failed: {e}")
    exit(1)

OUTPUT_FOLDER = "outputs"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
from PIL import Image, ImageDraw, ImageFont

def get_wrapped_text(text, font, max_pixel_width):
    """
    Splits text into multiple lines so that no line exceeds max_pixel_width.
    """
    words = text.split(' ')
    lines = []
    current_line = []

    for word in words:
        # Check what the line would look like with the next word added
        test_line = ' '.join(current_line + [word])
        
        # Get width of the test line in pixels
        # Use getlength for newer Pillow versions; getbbox for older
        try:
            line_width = font.getlength(test_line)
        except AttributeError:
            # Fallback for older Pillow versions
            bbox = font.getbbox(test_line)
            line_width = bbox[2] - bbox[0]

        if line_width <= max_pixel_width:
            current_line.append(word)
        else:
            # Current line is full, start a new one
            lines.append(' '.join(current_line))
            current_line = [word]
    
    # Add the last remaining line
    if current_line:
        lines.append(' '.join(current_line))
    
    return "\n".join(lines)
# --------------------------------------------------
# 2. BACKGROUND IMAGE GENERATION
# --------------------------------------------------

def generate_background(property_type: str) -> str | None:
    prompt = (
        f"Professional architectural photography of a {property_type}, "
        "golden hour lighting, hyper-realistic, no text, high resolution, "
        "single outdoor building and sky should be prominently visible."
    )

    try:
        response = image_model.generate_images(
            prompt=prompt,
            number_of_images=1,
            aspect_ratio="9:16"
        )

        if not response.images:
            return None

        bg_path = os.path.join(OUTPUT_FOLDER, "generated_bg.png")
        response.images[0].save(
            location=bg_path,
            include_generation_parameters=False
        )
        return bg_path

    except Exception as e:
        print(f"❌ Image generation error: {e}")
        return None


# --------------------------------------------------
# 3. MARKETING TEXT GENERATION
# --------------------------------------------------

def generate_marketing_text(data: dict) -> dict:
    prompt = f"""
You are a senior real estate copywriter.
Keep content short, premium, and impactful.The ammenities should be described in not more than 3 words each.
keep the subline short too. ans also the title should be 3 words only.

Property Type: {data['property_type']}
Location: {data['location']}
Price: {data['price']}
Builder: {data['builder']}

Return EXACT format:

TITLE:
SUBLINE:
AMENITIES:
- 
- 
- 
CTA:
"""

    try:
        response = text_model.generate_content(prompt)
        text = response.text.strip()

        result = {
            "title": "",
            "subline": "",
            "amenities": [],
            "cta": "",
            "phone": data["phone"],
            "email": data["email"],
            "address": data["address"],
            "price": data["price"],
            "builder": data["builder"],
            "logo_path": data["logo_path"]
        }

        for line in text.splitlines():
            if line.startswith("TITLE:"):
                result["title"] = line.replace("TITLE:", "").strip()
            elif line.startswith("SUBLINE:"):
                result["subline"] = line.replace("SUBLINE:", "").strip()
            elif line.startswith("-"):
                result["amenities"].append(line.replace("-", "").strip())
            elif line.startswith("CTA:"):
                result["cta"] = line.replace("CTA:", "").strip()

        return result

    except Exception:
        return {
            "title": "Skyline Residences",
            "subline": "Luxury Living Redefined",
            "amenities": ["Sky Pool", "Smart Homes", "Clubhouse"],
            "cta": "Call Now",
            "phone": data["phone"],
            "email": data["email"],
            "address": data["address"],
            "price": data["price"],
            "builder": data["builder"],
            "logo_path": data["logo_path"]
        }


# --------------------------------------------------
# 4. IMAGE HELPER (LEFT RADIUS ONLY)
# --------------------------------------------------
def round_left_corners(image: Image.Image, radius: int) -> Image.Image:
    """
    Rounds ONLY the top-left corner of the image.
    The rest of the corners remain perfectly square.
    """
    # Ensure image has an alpha channel for transparency
    image = image.convert("RGBA")
    w, h = image.size

    # 1. Start with a solid white mask (everything visible)
    mask = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(mask)

    # 2. Draw a black square at the top-left (the area to be modified)
    draw.rectangle((0, 0, radius, radius), fill=0)

    # 3. Draw a white quarter-circle (pieslice) inside that black square
    # The angles 180 to 270 define the top-left curve
    draw.pieslice((0, 0, radius * 2, radius * 2), 180, 270, fill=255)

    # 4. Apply the mask to the image's alpha channel
    image.putalpha(mask)
    
    return image

# --------------------------------------------------
# 5. CANVA + PILLOW COMPOSITION
# --------------------------------------------------

def compose_flyer(template_path, bg_path, output_path, data):
    template = Image.open(template_path).convert("RGBA")
    bg = Image.open(bg_path).convert("RGBA")
    logo = Image.open(data["logo_path"]).convert("RGBA")

    W, H = template.size
    canvas = template.copy()
    draw = ImageDraw.Draw(canvas)

    # ---------------- IMAGE ZONE ----------------
    image_x, image_y = 650, 150
    image_w, image_h = 460, 1000

    bg = bg.resize((image_w, image_h))
    bg = round_left_corners(bg, radius=40)
    canvas.paste(bg, (image_x, image_y), bg)

    # ---------------- FONTS ----------------
    title_font = ImageFont.truetype("ffonts/BarlowCondensed-BlackItalic.ttf", 95)
    subtitle_font = ImageFont.truetype("fonts/Kanit-Black.ttf", 60)
    amenity_font = ImageFont.truetype("fonts/Inter-Medium.ttf", 40)
    bottom_font_phone = ImageFont.truetype("fonts/Montserrat-SemiBold.ttf", 22)
    bottom_font_email = ImageFont.truetype("fonts/Montserrat-SemiBold.ttf", 18)

    DARK = (12, 48, 80)
    WHITE = (255, 255, 255)

    # ---------------- LOGO ----------------
    logo = logo.resize((120, 80))
    canvas.paste(logo, (50, 60), logo)

    # ---------------- TITLE ----------------
    draw.text((200, 20), data["title"], fill=WHITE, font=title_font)

    # ---------------- SUBTITLE (WITH WORD WRAP) ----------------
    # Define the maximum width for the subtitle (e.g., leaving room for the image on the right)
    # Since your image starts at x=670, a safe wrap width is around 550 pixels.
    max_subtitle_width = 550 
    
    wrapped_subtitle = get_wrapped_text(data["subline"], subtitle_font, max_subtitle_width)
    
    # Use multiline_text to respect the \n characters generated by get_wrapped_text
    draw.multiline_text(
        (100, 250), 
        wrapped_subtitle, 
        fill=WHITE, 
        font=subtitle_font, 
        spacing=10  # Gap between lines
    )

    # ---------------- AMENITIES ----------------
    amenity_y = [745, 835, 915]
    amenity_x_center = 360

    for text, y in zip(data["amenities"][:3], amenity_y):
        w, h = draw.textbbox((0, 0), text, font=amenity_font)[2:]
        draw.text(
            (amenity_x_center - w // 2, y - h // 2),
            text,
            fill=WHITE,
            font=amenity_font
        )

    # ---------------- CONTACT ----------------
    draw.text((190, 1210), data["phone"], fill=DARK, font=bottom_font_phone)
    draw.text((460, 1210), data["email"], fill=DARK, font=bottom_font_email)

    canvas.save(output_path)
    print(f"✅ Final flyer saved → {output_path}")
# --------------------------------------------------
# 6. MAIN EXECUTION
# --------------------------------------------------

def main():
    print("\n--- Starting Real Estate Flyer Task ---")

    property_data = {
        "property_type": "3 BHK Luxury Apartment",
        "location": "Hinjewadi, Pune",
        "price": "₹1.35 Cr onwards",
        "phone": "+91 98765 43210",
        "email": "sales@skylinedevelopers.com",
        "address": "Phase 2, Hinjewadi, Pune",
        "builder": "Skyline Developers",
        "logo_path": "assets/logo.png"
    }

    bg_file = generate_background(property_data["property_type"])
    if not bg_file:
        print("❌ Background generation failed")
        return

    marketing_copy = generate_marketing_text(property_data)

    compose_flyer(
        template_path="templates/template.png",
        bg_path=bg_file,
        output_path="outputs/final_flyer.png",
        data=marketing_copy
    )

    print("🎉 Flyer generation complete!")


if __name__ == "__main__":
    main()
