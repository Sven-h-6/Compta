import os
import uuid
import json
import re
import requests
from pathlib import Path
from dotenv import load_dotenv
from pdf2image import convert_from_path
import pytesseract
import pyinsane2
from PIL import Image

load_dotenv()

# ================= BASE PATH =================
BASE_DIR = Path(__file__).resolve().parent
PDF_DIR = BASE_DIR / "factures" / "pdf"
TEXT_DIR = BASE_DIR / "factures" / "texte"
JSON_DIR = BASE_DIR / "factures" / "json"

PDF_DIR.mkdir(parents=True, exist_ok=True)
TEXT_DIR.mkdir(parents=True, exist_ok=True)
JSON_DIR.mkdir(parents=True, exist_ok=True)

# ================= OCR CONFIG WINDOWS =================
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\poppler\Library\bin"
LANG = "fra"

# ================= MISTRAL CONFIG =================
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
MODEL = "mistral-large-latest"
API_URL = "https://api.mistral.ai/v1/chat/completions"

# ===================== SCAN WINDOWS =====================
def scan() -> tuple[str, Path] | tuple[None, None]:
    facture_id = str(uuid.uuid4())
    filepath = PDF_DIR / f"facture-{facture_id}.pdf"

    print("📠 Scan Windows en cours...")

    try:
        pyinsane2.init()
        devices = pyinsane2.get_devices()

        if not devices:
            print("❌ Aucun scanner détecté")
            return None, None

        scanner = devices[0]

        # Qualité
        if 'resolution' in scanner.options:
            scanner.options['resolution'].value = 300
        if 'mode' in scanner.options:
            scanner.options['mode'].value = 'Color'

        scan_session = scanner.scan(multiple=False)

        while True:
            try:
                scan_session.scan.read()
            except EOFError:
                break

        image = scan_session.images[0]
        image.save(filepath, "PDF", resolution=300.0)

        print("✅ Scan terminé :", filepath)
        return facture_id, filepath

    except Exception as e:
        print("❌ Erreur scan Windows :", e)
        return None, None

# ===================== OCR =====================
def ocr_pdf(pdf_path: Path) -> str:
    print("🔍 OCR en cours...")
    pages = convert_from_path(pdf_path, poppler_path=POPPLER_PATH)
    texte = []
    for i, page in enumerate(pages, start=1):
        print(f"   → page {i}")
        texte.append(pytesseract.image_to_string(page, lang=LANG))
    return "\n".join(texte)

def save_text(facture_id: str, texte: str) -> Path:
    text_path = TEXT_DIR / f"facture-{facture_id}.txt"
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(texte)
    print("📝 Texte enregistré :", text_path)
    return text_path

# ===================== MISTRAL =====================
def nettoyer_json_brut(texte: str) -> dict:
    texte = texte.strip()
    texte = re.sub(r"^```json\s*", "", texte)
    texte = re.sub(r"^```\s*", "", texte)
    texte = re.sub(r"\s*```$", "", texte)
    return json.loads(texte)

def analyse_facture_mistral(texte_facture: str) -> dict:
    prompt = f"""
Tu es un programme qui retourne UNIQUEMENT du JSON valide.

FACTURE :
{texte_facture}

Format :

{{
  "facture": {{
    "date": "DD-MM-YYYY",
    "montant": "XX.XX",
    "fournisseur": "string",
    "descriptif_court": "max 10 mots"
  }}
}}
"""
    headers = {"Authorization": f"Bearer {MISTRAL_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}

    response = requests.post(API_URL, headers=headers, json=payload)
    response.raise_for_status()
    brut = response.json()["choices"][0]["message"]["content"]
    return nettoyer_json_brut(brut)

def save_json(facture_id: str, data: dict) -> Path:
    json_path = JSON_DIR / f"facture-{facture_id}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("💾 JSON enregistré :", json_path)
    return json_path

# ===================== PIPELINE COMPLET =====================
def traiter_facture(pdf_path: Path, facture_id: str) -> dict:
    texte = ocr_pdf(pdf_path)
    save_text(facture_id, texte)
    data = analyse_facture_mistral(texte)
    save_json(facture_id, data)
    return data
