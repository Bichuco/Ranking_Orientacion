
from flask import Flask, render_template, request, jsonify
import os
import csv
import pdfplumber
import xml.etree.ElementTree as ET

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ranking = []

def time_to_seconds(time_str):
    parts = time_str.split(":")

    if len(parts) == 2:
        m, s = map(int, parts)
        return m * 60 + s

    if len(parts) == 3:
        h, m, s = map(int, parts)
        return h * 3600 + m * 60 + s

    return 0

def calculate_points(winner, athlete):
    return round((winner / athlete) * 100, 2)

def parse_pdf(path):
    data = []

    with pdfplumber.open(path) as pdf:
        text = ""

        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

    current_category = None

    for line in text.split("\n"):

        if "(" in line and "-" in line:
            current_category = line.split("(")[0].strip()

        if line[:1].isdigit():

            parts = line.split()

            try:
                position = int(parts[0])
                time = parts[-2]

                name = " ".join(parts[1:-4])

                data.append({
                    "categoria": current_category,
                    "nombre": name,
                    "tiempo": time,
                    "posicion": position
                })

            except:
                pass

    return data

def parse_csv_file(path):
    data = []

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            data.append(row)

    return data

def parse_xml(path):
    data = []

    tree = ET.parse(path)
    root = tree.getroot()

    for person in root.findall(".//PersonResult"):
        data.append({
            "raw": "resultado"
        })

    return data

@app.route("/")
def home():
    return render_template("index.html", ranking=ranking)

@app.route("/upload", methods=["POST"])
def upload():

    global ranking

    file = request.files["file"]

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)

    file.save(filepath)

    if file.filename.endswith(".pdf"):
        results = parse_pdf(filepath)

    elif file.filename.endswith(".csv"):
        results = parse_csv_file(filepath)

    elif file.filename.endswith(".xml"):
        results = parse_xml(filepath)

    else:
        return "Formato no soportado"

    categories = {}

    for r in results:

        categoria = r.get("categoria")

        if categoria not in categories:
            categories[categoria] = []

        categories[categoria].append(r)

    final_ranking = []

    for categoria, corredores in categories.items():

        corredores = sorted(corredores, key=lambda x: x["posicion"])

        winner_time = time_to_seconds(corredores[0]["tiempo"])

        for c in corredores:

            athlete_time = time_to_seconds(c["tiempo"])

            points = calculate_points(winner_time, athlete_time)

            final_ranking.append({
                "categoria": categoria,
                "nombre": c["nombre"],
                "tiempo": c["tiempo"],
                "puntos": points
            })

    ranking = final_ranking

    return render_template("index.html", ranking=ranking)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
