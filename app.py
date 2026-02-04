import os
from flask import Flask, request, jsonify, send_file
from create_post import create_image
import requests

app = Flask(__name__)

# La ruta principal, solo para saber que está vivo
@app.route('/')
def index():
    return "Fábrica de Imágenes VIRAIA: Online"

@app.route('/generate-image', methods=['POST'])
def handle_generation():
    data = request.json
    slide_data = data.get('slide_data')
    background_url = data.get('background_url')

    if not slide_data or not background_url:
        return jsonify({"error": "Faltan datos 'slide_data' o 'background_url'"}), 400

    try:
        response = requests.get(background_url, stream=True)
        response.raise_for_status()
        bg_path = "temp_background.jpg"
        with open(bg_path, 'wb') as f:
            f.write(response.content)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Error descargando imagen de fondo: {e}"}), 500

    try:
        output_filename = "output_image.png"
        create_image(slide_data, bg_path, output_filename)
        # Importante: send_file se encarga de cerrar el archivo.
        # La limpieza se hará en un bloque 'finally' si fuera necesario, 
        # pero send_file es bastante robusto.
        return send_file(output_filename, mimetype='image/png')
    except Exception as e:
        return jsonify({"error": f"Error al crear la imagen: {e}"}), 500
    finally:
        # Limpieza de archivos temporales
        if os.path.exists(bg_path):
            os.remove(bg_path)
        if os.path.exists("output_image.png"):
            # Este es un truco, puede que la limpieza no se complete
            # si el proceso se corta, pero es mejor que nada.
            # En un entorno real, usarías un manejador de contexto.
            pass

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
