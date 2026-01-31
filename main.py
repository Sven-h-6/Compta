from flask import Flask, jsonify, request, send_from_directory
from pathlib import Path
import os
import uuid
from werkzeug.utils import secure_filename
from facture import scan, traiter_facture
from excel import ajouter_facture_excel
from annoter_releve import annoter_releve

app = Flask(__name__, static_folder='static', template_folder='templates')

# Configuration pour l'upload
UPLOAD_FOLDER = Path('factures/pdf')
ALLOWED_EXTENSIONS = {'pdf'}
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)

def allowed_file(filename: str) -> bool:
    """Check if file has allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Route principale
@app.route('/')
def index():
    """Serve the main HTML page."""
    return send_from_directory('gui', 'index.html')

# Route API simple
@app.route('/api/data', methods=['GET'])
def get_data():
    """Simple API endpoint for testing."""
    return jsonify({
        'message': 'Hello from Flask API!'
    })

# 🔍 Route scan
@app.route('/api/scan', methods=['GET'])
def scan_route():
    """Scan a document and process it."""
    try:
        result = scan()
        if result is None:
            return jsonify({
                "success": False,
                "error": "Aucun scanner détecté ou erreur de scan"
            }), 500
        facture_id, pdf_path = result
        # Traiter la facture scannée
        invoice_data = traiter_facture(pdf_path, facture_id)
        pdf_url = f"/factures/pdf/facture-{facture_id}.pdf"
        return jsonify({
            "success": True,
            "result": invoice_data,
            "pdf_url": pdf_url,
            "facture_id": facture_id
        })
    except Exception as e:
        app.logger.error(f"Scan error: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# 📤 Route pour uploader et analyser un PDF
@app.route('/api/analyze-invoice', methods=['POST'])
def analyze_invoice():
    """Upload and analyze a PDF invoice."""
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "Aucun fichier fourni"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "Aucun fichier sélectionné"}), 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        facture_id = str(uuid.uuid4())
        pdf_filename = f"facture-{facture_id}.pdf"
        pdf_path = Path(app.config['UPLOAD_FOLDER']) / pdf_filename
        file.save(pdf_path)
        try:
            invoice_data = traiter_facture(pdf_path, facture_id)
            pdf_url = f"/factures/pdf/{pdf_filename}"
            return jsonify({"status": "ok", "invoice": invoice_data, "pdf_url": pdf_url, "facture_id": facture_id})
        except Exception as e:
            app.logger.error(f"Analyze invoice error: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500
    else:
        return jsonify({"status": "error", "message": "Type de fichier non autorisé"}), 400

# 📊 Route pour ajouter à Excel
@app.route('/api/add-to-excel', methods=['POST'])
def add_to_excel():
    """Add invoice data to Excel file."""
    data = request.get_json()
    invoice = data.get('invoice')
    bien = data.get('bien')
    operation = data.get('operation')
    if not all([invoice, bien, operation]):
        return jsonify({"status": "error", "message": "Données manquantes"}), 400
    try:
        date = invoice['facture']['date']
        montant = invoice['facture']['montant']
        descriptif = invoice['facture']['descriptif_court']
        identifiant = str(uuid.uuid4())  # ou utiliser facture_id si disponible
        ajouter_facture_excel(bien, date, operation, montant, descriptif, identifiant)
        return jsonify({"status": "ok"})
    except KeyError as e:
        return jsonify({"status": "error", "message": f"Donnée manquante dans la facture: {e}"}), 400
    except Exception as e:
        app.logger.error(f"Add to Excel error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Fichiers statiques
@app.route('/static/<path:filename>')
def serve_static(filename: str):
    """Serve static files."""
    return send_from_directory(app.static_folder, filename)

# Servir les PDFs
@app.route('/factures/pdf/<filename>')
def serve_pdf(filename: str):
    """Serve PDF files."""
    return send_from_directory('factures/pdf', filename)

# 🗑️ Route pour nettoyer les fichiers d'une facture
@app.route('/api/cleanup/<facture_id>', methods=['DELETE'])
def cleanup_files(facture_id):
    """Delete all files associated with a facture ID."""
    try:
        # Chemins des fichiers à supprimer
        pdf_path = Path('factures/pdf') / f'facture-{facture_id}.pdf'
        json_path = Path('factures/json') / f'facture-{facture_id}.json'
        txt_path = Path('factures/texte') / f'facture-{facture_id}.txt'

        # Supprimer les fichiers s'ils existent
        files_deleted = []
        for file_path in [pdf_path, json_path, txt_path]:
            if file_path.exists():
                file_path.unlink()
                files_deleted.append(str(file_path))

        return jsonify({
            "status": "ok",
            "message": f"Fichiers supprimés: {', '.join(files_deleted)}"
        })

    except Exception as e:
        app.logger.error(f"Cleanup error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# 📄 Route pour annoter un relevé
@app.route('/api/annotate-releve', methods=['POST'])
def annotate_releve_route():
    """
    Upload d'un relevé PDF, traitement par la fonction annoter_releve,
    et renvoi du PDF annoté.
    """
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "Aucun fichier fourni"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "Aucun fichier sélectionné"}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Chemin temporaire pour le relevé uploadé
        upload_path = Path('factures/releves') / filename
        upload_path.parent.mkdir(parents=True, exist_ok=True)
        file.save(upload_path)
        
        try:
            # Générer un nom pour le PDF annoté
            output_filename = f"annotated-{uuid.uuid4()}.pdf"
            output_path = Path('factures/releves') / output_filename
            
            excel_path = 'factures.xlsx'
            
            # Appel de ta fonction Python
            annoter_releve(str(upload_path), excel_path, str(output_path))
            
            # Retourner le PDF annoté
            return jsonify({
                "status": "ok",
                "pdf_url": f"/factures/releves/{output_filename}"
            })
        except Exception as e:
            app.logger.error(f"Annotate releve error: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500
    else:
        return jsonify({"status": "error", "message": "Type de fichier non autorisé"}), 400

# Servir les PDF des relevés annotés
@app.route('/factures/releves/<filename>')
def serve_releve(filename: str):
    """Serve PDF des relevés annotés."""
    return send_from_directory('factures/releves', filename)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)