import openpyxl
import pandas as pd
import pdfplumber
import re
from spire.pdf.common import *
from spire.pdf import *

# -----------------------------
# Constantes
# -----------------------------
BIENS_PREDEF = ["Dep_Mais_Bil", "Dep_Grange_Bil", "Dep_Mazet", "Dep_C_Pinède", "Dep_Tignes_315"]

# -----------------------------
# 1️⃣ Lire Excel
# -----------------------------
def lire_excel(excel_file, biens_predef=BIENS_PREDEF):
    wb = openpyxl.load_workbook(excel_file, data_only=True)
    data_par_feuille = {}

    for sheet_name in wb.sheetnames:
        if sheet_name not in biens_predef:
            continue

        ws = wb[sheet_name]
        rows = list(ws.values)
        if len(rows) < 2:
            continue

        headers = [str(h).strip() for h in rows[0]]
        data = rows[1:]
        df = pd.DataFrame(data, columns=headers)
        df = df.where(pd.notnull(df), None)

        # Conversion montants
        df["Montant_float"] = df["Montant"].apply(convertir_montant)

        data_par_feuille[sheet_name] = df

    return data_par_feuille

# -----------------------------
# 2️⃣ Extraire PDF
# -----------------------------
def extraire_pdf(pdf_path):
    all_rows = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf.pages):
            table = page.extract_table({"vertical_strategy": "lines", "horizontal_strategy": "lines"})
            if not table or len(table) < 2:
                continue

            headers = [h.strip() for h in table[0]]
            for row in table[1:]:
                row_dict = dict(zip(headers, row))
                row_dict["page_index"] = page_index
                all_rows.append(row_dict)

    print(all_rows)
    return all_rows

# -----------------------------
# 3️⃣ Convertir montant
# -----------------------------
def convertir_montant(montant):
    if montant is None:
        return None

    s = str(montant).strip()
    if s == "":
        return None

    s = re.sub(r"[^\d,.\-]", "", s)
    if s == "" or s in ["-", ".", ","]:
        return None

    if "." in s and "," in s:
        s = s.replace(".", "")
        s = s.replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")

    try:
        return float(s)
    except ValueError:
        return None

# -----------------------------
# 4️⃣ Trouver toutes les correspondances pour un montant
# -----------------------------
def trouver_matchs_montant(excel_data, montant_pdf):
    matches = []
    for feuille, df in excel_data.items():
        matched_rows = df[df["Montant_float"].apply(lambda m: m == montant_pdf)]
        for _, row in matched_rows.iterrows():
            matches.append(row["Num"])
    return matches

# -----------------------------
# 5️⃣ Annoter PDF
# -----------------------------
def annoter_releve(pdf_path, excel_file, output_pdf):
    """
    Annoter un relevé PDF avec les Num correspondant aux montants Excel.
    Retourne un tableau des montants avec plusieurs correspondances (à traiter manuellement)
    """
    # Charger Excel directement
    excel_data = lire_excel(excel_file)

    doc = PdfDocument()
    doc.LoadFromFile(pdf_path)

    pdf_rows = extraire_pdf(pdf_path)
    ambiguites = []  # Liste des montants avec plusieurs correspondances

    font = PdfFont(PdfFontFamily.Helvetica, 8.0)
    brush = PdfSolidBrush(PdfRGBColor(Color.get_Red()))

    for row in pdf_rows:
        montant_pdf = convertir_montant(row.get("Débit EUROS") or row.get("Crédit EUROS"))
        if montant_pdf is None:
            continue

        page_index = row["page_index"]
        found_nums = trouver_matchs_montant(excel_data, montant_pdf)

        if len(found_nums) == 0:
            continue
        elif len(found_nums) == 1:
            found_num = found_nums[0]
        else:
            ambiguites.append({
                "montant": montant_pdf,
                "page_index": page_index,
                "nums": found_nums
            })
            found_num = ",".join(str(n) for n in found_nums)

        # Annotation PDF
        page = doc.Pages[page_index]
        text_finder = PdfTextFinder(page)
        find_options = PdfTextFindOptions()
        find_options.Parameter = TextFindParameter.IgnoreCase
        text_finder.Options = find_options

        search_text = str(row.get("Débit EUROS") or row.get("Crédit EUROS")).strip()
        find_results = text_finder.Find(search_text)

        if len(find_results) > 0:
            bounds = find_results[0].Bounds[0]
            x = 5.0
            y = float(bounds.Y)
            page.Canvas.DrawString(f"Num: {found_num}", font, brush, PointF(x, y))

    doc.SaveToFile(output_pdf)
    doc.Dispose()

    return ambiguites

if __name__ == "__main__":
    annoter_releve("releve.pdf", "factures.xlsx", "releve_annoté.pdf")
