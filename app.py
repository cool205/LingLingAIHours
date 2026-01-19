import os
import subprocess
import shutil
from flask import Flask, request, render_template, redirect, url_for
from music21 import converter, note, chord
from PIL import Image

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
AUDIVERIS_PATH = r"C:\Program Files\Audiveris\Audiveris.exe"  # adjust if needed

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def convert_to_pdf(input_path, output_path):
    """
    Convert any image file to PDF using Pillow.
    Supported formats: PNG, JPG, JPEG, WEBP, BMP, TIFF, GIF.
    """
    try:
        img = Image.open(input_path).convert("RGB")
        img.save(output_path, "PDF")
        return output_path
    except Exception:
        # If it's already a PDF or unsupported, just return the original path
        return input_path


@app.route("/", methods=["GET", "POST"])
def upload_file():
    if request.method == "POST":
        file = request.files["file"]
        if file:
            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            # Always convert to PDF
            base, _ = os.path.splitext(filepath)
            pdf_path = base + ".pdf"
            filepath = convert_to_pdf(filepath, pdf_path)

            # Run Audiveris
            command = [AUDIVERIS_PATH, "-batch", filepath, "-export"]
            try:
                subprocess.run(command, check=True)
            except Exception as e:
                return f"Error running Audiveris: {e}"

            # Look for MusicXML output
            output_file_xml = base + ".xml"
            output_file_mxl = base + ".mxl"

            if os.path.exists(output_file_mxl):
                output_file = output_file_mxl
            elif os.path.exists(output_file_xml):
                output_file = output_file_xml
            else:
                return "No MusicXML output found. Check Audiveris logs."

            # Parse notes
            score = converter.parse(output_file)
            notes = []
            for element in score.recurse().notes:
                if isinstance(element, note.Note):
                    notes.append(element.nameWithOctave)
                elif isinstance(element, chord.Chord):
                    notes.append("Chord: " + " ".join(n.nameWithOctave for n in element.notes))

            return render_template("results.html", notes=notes)

    return render_template("upload.html")

@app.route("/clear")
def clear_folders():
    """Clear uploads and outputs folders."""
    for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            os.makedirs(folder, exist_ok=True)
    return redirect(url_for("upload_file"))

if __name__ == "__main__":
    app.run(debug=True)
