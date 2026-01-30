import os

from matplotlib.pyplot import draw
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
        "faraway drone shot, keep the 50% above only sky,"
        "the top most section of the image should be dark blue sky "
        "golden hour lighting, hyper-realistic, no text, high resolution, "
        "50 storey"
    )

    try:
        response = image_model.generate_images(
            prompt=prompt,
            number_of_images=1,
            aspect_ratio="1:1"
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
Keep content short, premium, and impactful.The ammenities should be described in not more than 2 words each.
keep the subline short too. ans also the title should be powerful upto 5 words.
subline 2 should contain property type and its price in a cathy short phrase.
dont add any full stops in title, subline and subline 2

Property Type: {data['property_type']}
Location: {data['location']}
Price: {data['price']}
Builder: {data['builder']}

Return EXACT format:

TITLE:
SUBLINE:
SUBLINE 2: [A short phrase combining BHK and Price, e.g., 'Spacious 3 BHK starting at ₹1.35 Cr*']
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
            "title": "", "subline": "", "subline2": "", "amenities": [], "cta": "",
            "phone": data["phone"], "email": data["email"], "address": data["address"],
            "price": data["price"], "builder": data["builder"], "logo_path": data["logo_path"]
        }

        for line in text.splitlines():
            if line.startswith("TITLE:"):
                result["title"] = line.replace("TITLE:", "").strip()
            elif line.startswith("SUBLINE:"):
                result["subline"] = line.replace("SUBLINE:", "").strip()
            elif line.startswith("SUBLINE 2:"):
                result["subline2"] = line.replace("SUBLINE 2:", "").strip()
            elif line.startswith("-"):
                result["amenities"].append(line.replace("-", "").strip())
            elif line.startswith("CTA:"):
                result["cta"] = line.replace("CTA:", "").strip()

        return result

    except Exception:
        # Fallback if API fails
        return {
            "title": "Skyline Residences",
            "subline": "Luxury Living Redefined",
            "subline2": f"{data['bhk']} starting at {data['price']}",
            "amenities": ["Sky Pool", "Smart Homes", "Gym"],
            "cta": "Call Now",
            "phone": data["phone"], "email": data["email"], "logo_path": data["logo_path"]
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

    
    # 1. Load the Template as your Base
    # We use .convert("RGBA") to ensure we can handle transparency for the logo and rounding
    try:
        template = Image.open(template_path).convert("RGBA")
    except Exception as e:
        print(f"❌ Error loading template: {e}")
        return

    try:
        bg = Image.open(bg_path).convert("RGBA")
    except Exception as e:
        print(f"❌ Error loading background: {e}")
        return

    # Initialize logo as None so 'if logo:' works even if loading fails
    logo = None
    try:
        if data.get("logo_path") and os.path.exists(data["logo_path"]):
            logo = Image.open(data["logo_path"]).convert("RGBA")
    except Exception:
        pass 

    # 2. SET UP DIMENSIONS
    W, H = template.size
    
    # 3. LAYER 1: BASE + BUILDING
    canvas = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    
    # Adjust this to where your "window" is. 
    # If the window is the whole top half, 0,0 to W, 1200 works well.
    bg_resized = bg.resize((W, 1200), Image.Resampling.LANCZOS)
    canvas.paste(bg_resized, (0, 0))

    # 4. LAYER 2: THE DARK BLUE GRADIENT (For Title Definition)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    DARK_BLUE = (12, 48, 80) # Your brand blue
    grad_height = 600 
    for y in range(grad_height):
        # Starts dark at top, fades to transparent
        alpha = int(240 * (1 - (y / grad_height)**1.2))
        overlay_draw.line([(0, y), (W, y)], fill=(DARK_BLUE[0], DARK_BLUE[1], DARK_BLUE[2], alpha))

    canvas = Image.alpha_composite(canvas, overlay)

    # 5. LAYER 3: THE TEMPLATE (On top of building and gradient)
    canvas = Image.alpha_composite(canvas, template)
    
    # 6. LAYER 4: DRAWING TEXT
    draw = ImageDraw.Draw(canvas)

    # FONTS
    

    WHITE = (255, 255, 255)
    RED_FILL = (200, 30, 30)
    
    # 3. Load the Logo
    try:
        logo = Image.open(data["logo_path"]).convert("RGBA")
    except Exception as e:
        print(f"⚠️ Logo not found at {data['logo_path']}, skipping logo paste.")
        logo = None

   
    
    
    # ---------------- IMAGE ZONE (PASTING ON TOP) ----------------
    # These coordinates should match the 'white space' in your Canva template
    image_x, image_y = 0, 0
    image_w, image_h = 1800, 1500

    # Resize the AI building to fit the designated slot
    bg_resized = bg.resize((image_w, image_h), Image.Resampling.LANCZOS)
    
    # Apply your custom rounding logic (Top-Left corner)
    
    
    # Paste the building ONTO the template
    # The third argument (bg_rounded) acts as a mask to keep the rounded corners transparent
    canvas.paste(bg_resized, (image_x, image_y), bg_resized)

    # ---------------- PREPARE TO DRAW ----------------
    draw = ImageDraw.Draw(canvas)

    # ---------------- FONTS ----------------
    # Ensure these paths are correct for your Mac folder structure
    try:
        title_font = ImageFont.truetype("fonts/Cinzel-ExtraBold.ttf", 95)
        subtitle_font = ImageFont.truetype("fonts/DMSerifDisplay-Italic.ttf", 70)
        amenity_font = ImageFont.truetype("fonts/Inter-Medium.ttf", 40)
        bottom_font_phone = ImageFont.truetype("fonts/Montserrat-SemiBold.ttf", 85)
        sub2_font = ImageFont.truetype("fonts/Montserrat-Bold.ttf", 80)
    except Exception as e:
        print(f"⚠️ Font error: {e}. Using default fonts.")
        title_font = subtitle_font = amenity_font = ImageFont.load_default()

    DARK = (12, 48, 80)
    WHITE = (255, 255, 255)
    RED_FILL = (200, 30, 30)

    # ---------------- LOGO ----------------
    if logo:
        logo_resized = logo.resize((360, 180), Image.Resampling.LANCZOS)
        canvas.paste(logo_resized, (50, 1800), logo_resized)

    # ---------------- TITLE ----------------
    # Calculate width of the Title
    title_text = data["title"]
    t_bbox = draw.textbbox((0, 0), title_text, font=title_font)
    t_w = t_bbox[2] - t_bbox[0]

# (W - t_w) // 2 gives the exact center starting point
    draw.text(((W - t_w) // 2, 20), title_text, fill=WHITE, font=title_font)

    # ---------------- SUBTITLE (WITH WORD WRAP) ----------------
    # Wrap text at 550 pixels so it doesn't hit the building image
    # ---------------- SUBTITLE (CENTERED WORD WRAP) ----------------
    max_subtitle_width = 1000 # Keep this smaller than W for margins
    wrapped_subtitle = get_wrapped_text(data["subline"], subtitle_font, max_subtitle_width)

# Use textbbox to get the width of the entire wrapped block
    s_bbox = draw.multiline_textbbox((0, 0), wrapped_subtitle, font=subtitle_font, spacing=10)
    s_w = s_bbox[2] - s_bbox[0]

    draw.multiline_text(
        ((W - s_w) // 2, 1500), 
     wrapped_subtitle, 
     fill=WHITE, 
     font=subtitle_font, 
     spacing=10,
     align="center" # Centers individual lines relative to each other
    )

    sub2_text = data.get("subline2", "")
    
    # Center the Subline 2 text
    s2_bbox = draw.textbbox((0, 0), sub2_text, font=sub2_font)
    s2_w = s2_bbox[2] - s2_bbox[0]
    
    # Position: Adjust Y (1650) to sit nicely below Subline 1
    draw.text(((W - s2_w) // 2, 1600), sub2_text, fill=(255, 215, 0), font=sub2_font)

    # ---------------- AMENITIES ----------------
    # Loop through the first 3 amenities generated by Gemini
    amenity_y_positions = [1150, 1270, 1390]
    amenity_x_center = 250

    for text, y in zip(data["amenities"][:3], amenity_y_positions):
        bbox = draw.textbbox((0, 0), text, font=amenity_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        
        padding_x, padding_y = 40, 15
        box_coords = [
            amenity_x_center - (text_w // 2) - padding_x,
            y - (text_h // 2) - padding_y,
            amenity_x_center + (text_w // 2) + padding_x,
            y + (text_h // 2) + padding_y
        ]
        
        draw.rectangle(box_coords, fill=RED_FILL)
        draw.text(
            (amenity_x_center - text_w // 2, y - text_h // 2 - 4),
            text, fill=WHITE, font=amenity_font
        )

    # ---------------- CONTACT INFO (FOOTER) ----------------
    draw.text((770, 1800), data["phone"], fill=WHITE, font=bottom_font_phone)


    # ---------------- SAVE RESULT ----------------
    canvas.save(output_path)
    print(f"✅ Final flyer saved successfully → {output_path}")
# --------------------------------------------------
# 6. MAIN EXECUTION
# --------------------------------------------------

# --------------------------------------------------
# 6. MAIN EXECUTION
# --------------------------------------------------

def main():
    print("\n--- Starting Real Estate Flyer Task (Template 2) ---")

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

    # 1. Generate the AI image
    bg_file = generate_background(property_data["property_type"])
    if not bg_file:
        print("❌ Background generation failed")
        return

    # 2. Get the AI copywriting
    marketing_copy = generate_marketing_text(property_data)

    # 3. Assemble the layers (Building -> Template -> Text)
    # Ensure templates/template2.png exists!
    compose_flyer(
        template_path="templates/template2.png", 
        bg_path=bg_file,
        output_path="outputs/final_flyer_template2.png",
        data=marketing_copy
    )

    print("🎉 Flyer generation complete!")

# THIS IS THE PART THAT WAS MISSING OR NOT RUNNING:
if __name__ == "__main__":
    main()