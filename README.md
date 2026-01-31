# Comptabilité Automatisée v2.1

Application Flask pour scanner, analyser et archiver des factures.

## Fonctionnalités

- Scan de documents via scanner
- Upload de PDFs
- OCR automatique
- Analyse IA avec Mistral
- Archivage dans Excel

## Installation

1. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

2. Installer Tesseract OCR :
   ```bash
   sudo apt install tesseract-ocr tesseract-ocr-fra
   ```

3. Installer scanimage (SANE) :
   ```bash
   sudo apt install sane-utils
   ```

4. Configurer la clé API Mistral :
   ```bash
   cp .env.example .env
   # Éditez .env et remplacez 'votre_clé_api_mistral' par votre vraie clé
   ```
   ⚠️ **Important** : Ne commitez jamais le fichier `.env` dans Git !

5. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

Lancer l'application :
```bash
python main.py
```

Ouvrir http://localhost:5000 dans le navigateur.

## Structure

- `main.py` : Serveur Flask
- `facture.py` : Traitement des factures (scan, OCR, IA)
- `excel.py` : Gestion Excel
- `gui/index.html` : Interface utilisateur
- `factures/` : Stockage des fichiers (PDF, texte, JSON)