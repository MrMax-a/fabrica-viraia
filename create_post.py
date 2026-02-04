import sys
import json
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

# --- Configuración ---
WIDTH, HEIGHT = 1080, 1350
LOGO_FILE = "VIRAIA_logo-removebg-preview.png"
COLORS = {"BLANCO": "#FFFFFF"}

# --- Carga de recursos ---
try:
    FONT_HEADLINE = ImageFont.truetype("Anton-Regular.ttf", 120)
    FONT_CONTEXT = ImageFont.truetype("Montserrat-Bold.ttf", 55)
    FONT_SLIDE = ImageFont.truetype("Montserrat-Bold.ttf", 30)
    LOGO = Image.open(LOGO_FILE).convert("RGBA")
except FileNotFoundError as e:
    print(f"Error: No se encontró un archivo necesario: {e}. Asegúrate de que las fuentes y el logo estén en el mismo directorio.")
    sys.exit(1)

def draw_text_with_keywords(draw, text_lines, font, initial_y, keywords, centered=False):
    """Dibuja el texto línea por línea, coloreando las palabras clave."""
    y = initial_y
    for line in text_lines:
        line = line.upper()
        words = line.split(' ')
        line_width = sum(draw.textbbox((0, 0), word, font=font)[2] for word in words) + draw.textbbox((0, 0), " ", font=font)[2] * (len(words) - 1)
        x = (WIDTH - line_width) / 2 if centered else 60

        for word in words:
            color = keywords.get(word, COLORS["BLANCO"])
            draw.text((x, y), word, font=font, fill=color)
            x += draw.textbbox((0, 0), word + " ", font=font)[2]
        
        y += draw.textbbox((0, 0), line, font=font)[3] + 20
    return y # Devuelve la posición final en Y

def create_image(slide_data, bg_path, output_path):
    """Crea una imagen de slide siguiendo las especificaciones."""
    is_final = slide_data.get("is_final", False)

    # 1. Fondo y ajustes
    bg_image = Image.open(bg_path).convert("RGB").resize((WIDTH, HEIGHT))
    enhancer = ImageEnhance.Brightness(bg_image); bg_image = enhancer.enhance(0.7)
    enhancer = ImageEnhance.Contrast(bg_image); bg_image = enhancer.enhance(1.2)
    enhancer = ImageEnhance.Color(bg_image); bg_image = enhancer.enhance(0.9)
    base_image = bg_image.convert("RGBA")

    # 2. Overlay oscuro
    overlay_opacity = int(255 * (0.70 if is_final else 0.55))
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), f"#0A0A0F{overlay_opacity:02x}")
    base_image = Image.alpha_composite(base_image, overlay)
    
    # 3. Gradiente inferior (solo en slides normales)
    if not is_final:
        gradient = Image.new('L', (1, HEIGHT))
        for y in range(HEIGHT):
            alpha = int(255 * max(0, (y - 600)) / (1100 - 600)) if y > 600 else 0
            gradient.putpixel((0, y), alpha)
        alpha_gradient = gradient.resize((WIDTH, HEIGHT))
        black_layer = Image.new('RGBA', (WIDTH, HEIGHT), color="#0A0A0F")
        black_layer.putalpha(alpha_gradient)
        base_image = Image.alpha_composite(base_image, black_layer)

    draw = ImageDraw.Draw(base_image)
    
    # 4. Dibujar texto
    text_lines = slide_data['text']
    font = FONT_HEADLINE if slide_data['font'] == 'headline' else FONT_CONTEXT
    keywords = slide_data['keywords']
    
    total_text_height = sum(draw.textbbox((0, 0), line, font=font)[3] for line in text_lines) + 20 * (len(text_lines) - 1)

    if is_final:
        # Lógica para slide final
        initial_y = (HEIGHT - total_text_height) / 2 - 50
        final_y = draw_text_with_keywords(draw, text_lines, font, initial_y, keywords, centered=True)
        
        # Logo grande debajo del texto
        logo_size = (250, 250)
        logo_resized = LOGO.resize(logo_size)
        logo_pos = ((WIDTH - logo_size[0]) // 2, int(final_y))
        base_image.paste(logo_resized, logo_pos, logo_resized)
    else:
        # Lógica para slides normales
        initial_y = HEIGHT - total_text_height - 150
        draw_text_with_keywords(draw, text_lines, font, initial_y, keywords)
        
        # Logo centrado arriba del texto
        logo_size = (200, 200)
        logo_resized = LOGO.resize(logo_size)
        logo_pos = ((WIDTH - logo_size[0]) // 2, initial_y - logo_size[1] - 20)
        base_image.paste(logo_resized, logo_pos, logo_resized)

        # Marca de agua
        wm_size = (120, 120)
        watermark = LOGO.resize(wm_size)
        alpha = watermark.split()[3]
        alpha = ImageEnhance.Brightness(alpha).enhance(0.9)
        watermark.putalpha(alpha)
        base_image.paste(watermark, (WIDTH - wm_size[0] - 60, HEIGHT - wm_size[1] - 40), watermark)
        
        # Texto "DESLIZA"
        slide_text = "DESLIZA →"
        text_bbox = draw.textbbox((0, 0), slide_text, font=FONT_SLIDE)
        draw.text((WIDTH - wm_size[0] - 80 - text_bbox[2], HEIGHT - 75), slide_text, font=FONT_SLIDE, fill=COLORS["BLANCO"])

    # Guardar imagen
    base_image.convert("RGB").save(output_path)
    print(f"Imagen guardada en {output_path}")

if __name__ == "__main__":
    # El script espera 3 argumentos: JSON de slides, ruta de imagen de fondo, prefijo de salida
    slide_data_json = sys.argv[1]
    background_image_path = sys.argv[2]
    output_prefix = sys.argv[3]
    
    slide_data = json.loads(slide_data_json)
    
    create_image(slide_data, background_image_path, f"{output_prefix}.png")

