from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter
from datetime import datetime
import os

EXCEL_FILE = Path("factures.xlsx")
BIENS_PREDEF = ["Dep_Mais_Bil", "Dep_Grange_Bil", "Dep_Mazet", "Dep_C_Pinède", "Dep_Tignes_315"]
OPERATIONS_PREDEF = ["Travaux", "Equipement/Mobilier", "Electricité", "eau", "Copro", "Loyer", "Assurance", "Taxes", "Impots", "Divers"]
COMPTE_DEFAULT = "CMut"


def initialiser_excel() -> None:
    """
    Create the Excel file with predefined sheets and headers if it doesn't exist.
    """
    if EXCEL_FILE.exists():
        return

    wb = openpyxl.Workbook()
    # Remove default sheet
    default_sheet = wb.active
    wb.remove(default_sheet)

    for bien in BIENS_PREDEF:
        ws = wb.create_sheet(title=bien)
        ws.append(["Num", "Date", "Opération", "Montant", "Compte", "Description", "Identifiant"])

    wb.save(EXCEL_FILE)
    print(f"✅ Fichier Excel créé : {EXCEL_FILE}")


def ajouter_facture_excel(bien: str, date: str, operation: str, montant: str, descriptif_court: str, identifiant: str, compte: str = COMPTE_DEFAULT) -> None:
    """
    Add an invoice to the appropriate Excel sheet.

    Args:
        bien: Property name.
        date: Invoice date.
        operation: Operation type.
        montant: Amount.
        descriptif_court: Short description.
        identifiant: Unique identifier.
        compte: Account (default: CMut).

    Raises:
        ValueError: If bien or operation is invalid.
    """
    if bien not in BIENS_PREDEF:
        raise ValueError(f"Bien inconnu : {bien}. Choisir parmi {BIENS_PREDEF}")
    if operation not in OPERATIONS_PREDEF:
        raise ValueError(f"Opération inconnue : {operation}. Choisir parmi {OPERATIONS_PREDEF}")

    # Create file if necessary
    initialiser_excel()

    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb[bien]

    # Determine the row number (Num) automatically
    num = ws.max_row
    ws.append([num, date, operation, montant, compte, descriptif_court, identifiant])

    wb.save(EXCEL_FILE)
    print(f"✅ Facture ajoutée : Bien={bien}, Opération={operation}, Montant={montant}, Date={date}, ID={identifiant}")
