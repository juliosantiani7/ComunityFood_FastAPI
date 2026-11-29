"""Lista modelos accesibles con tu clave. No imprime la clave ni ejecuta consultas generativas."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent/".env")
if not os.getenv("GOOGLE_API_KEY"):
    raise SystemExit("Falta GOOGLE_API_KEY en .env.")
try:
    from google import genai
except ImportError:
    raise SystemExit("Primero instala requirements-ia.txt.")
try:
    with genai.Client(api_key=os.environ["GOOGLE_API_KEY"]) as client:
        names=[m.name for m in client.models.list() if "generateContent" in (m.supported_actions or [])]
    print("Modelos accesibles para generar contenido:")
    print("\n".join(names))
    print("\nElige un identificador permitido y colócalo en GEMINI_MODEL, sin el prefijo models/.")
    print("La lista no garantiza cuota gratuita. Comprueba límites en tu cuenta.")
except Exception:
    raise SystemExit("No se pudo listar modelos. Revisa clave, conexión y permisos de AI Studio.")
