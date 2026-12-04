import os
import json
import asyncio
import requests
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    VideoFileClip, AudioFileClip, ImageClip,
    CompositeVideoClip, concatenate_videoclips, ColorClip
)

TEMA = os.environ.get("TEMA", "¿Cuánto dinero puedes tener en el banco sin que Hacienda te investigue?")
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
PEXELS_KEY = os.environ["PEXELS_API_KEY"]

client = genai.Client(api_key=GEMINI_KEY)

def generar_guion(tema):
    prompt = f"""
    Eres el guionista experto del canal de YouTube 'Hacienda al Grano' (finanzas, impuestos, bancos y contabilidad en España).
    Crea un guion de vídeo largo (8-10 minutos, unas 1.200 palabras) sobre: "{tema}".
    Devuelve EXCLUSIVAMENTE un JSON válido con esta estructura:
    {{
      "titulo_youtube": "...",
      "descripcion": "...",
      "hashtags": ["#Hacienda", "#ImpuestosEspaña", "#FinanzasPersonales"],
      "secciones": [
        {{
          "texto_pantalla": "FRASES CORTAS CLAVE (MAX 6 PALABRAS)",
          "busqueda_pexels": "query in english like bank money accounting",
          "narracion": "Texto exacto que leerá el locutor en español de España, directo, claro y con ejemplos reales."
        }}
      ]
    }}
    Divide el guion en 10 a 12 secciones detalladas con gancho inicial fuerte, desarrollo práctico y cierre llamativo.
    """
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    return json.loads(resp.text)

async def crear_audio(texto, ruta_mp3):
    comunicador = edge_tts.Communicate(texto, "es-ES-AlvaroNeural", rate="+5%")
    await comunicador.save(ruta_mp3)

def descargar_clip_pexels(query, ruta_mp4):
    headers = {"Authorization": PEXELS_KEY}
    url = f"https://api.pexels.com/videos/search?query={query}&orientation=landscape&per_page=3"
    r = requests.get(url, headers=headers).json()
    for video in r.get("videos", []):
        for vf in video.get("video_files", []):
            if vf.get("width", 0) >= 1280 and vf.get("file_type") == "video/mp4":
                data = requests.get(vf["link"]).content
                with open(ruta_mp4, "wb") as f:
                    f.write(data)
                return True
    return False

def crear_banner_texto(texto, ruta_png):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(120, 860), (1800, 980)], fill=(15, 23, 42, 220))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)
    except Exception:
        font = ImageFont.load_default()
    draw.text((160, 895), texto.upper(), fill=(250, 204, 21, 255), font=font)
    img.save(ruta_png)

async def main():
    os.makedirs("salida", exist_ok=True)
    guion = generar_guion(TEMA)

    with open("salida/datos_youtube.txt", "w", encoding="utf-8") as f:
        f.write(f"TÍTULO:\n{guion['titulo_youtube']}\n\n")
        f.write(f"DESCRIPCIÓN:\n{guion['descripcion']}\n\n")
        f.write(f"HASHTAGS:\n{' '.join(guion['hashtags'])}\n")

    clips_finales = []
    for i, sec in enumerate(guion["secciones"]):
        mp3 = f"salida/voz_{i}.mp3"
        mp4 = f"salida/fondo_{i}.mp4"
        png = f"salida/texto_{i}.png"

        await crear_audio(sec["narracion"], mp3)
        audio = AudioFileClip(mp3)
        duracion = audio.duration

        ok = descargar_clip_pexels(sec["busqueda_pexels"], mp4)
        if ok:
            clip = VideoFileClip(mp4).without_audio().resize((1920, 1080))
            if clip.duration < duracion:
                clip = clip.loop(duration=duracion)
            else:
                clip = clip.subclip(0, duracion)
        else:
            clip = ColorClip(size=(1920, 1080), color=(15, 23, 42), duration=duracion)

        crear_
