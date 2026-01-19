import os
import subprocess
import shutil
from flask import Flask, request, render_template, redirect, url_for, session, jsonify
from music21 import converter, note, chord
from PIL import Image
import base64

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a random secret key
UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
AUDIVERIS_PATH = r"C:\Program Files\Audiveris\Audiveris.exe"  # adjust if needed

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def convert_to_pdf(input_path, output_path):
    """
    Convert any image file to PDF using Pillow.
    Supported formats: PNG, JPG, JPEG, WEBP, BMP, TIFF, GIF.
    Resizes large images to fit within Audiveris limits.
    Raises ValueError if input is not a valid image.
    """
    try:
        img = Image.open(input_path)
        # Check size
        max_pixels = 20_000_000  # Audiveris limit
        width, height = img.size
        pixels = width * height
        if pixels > max_pixels:
            # Calculate scale factor
            scale = (max_pixels / pixels) ** 0.5
            new_width = int(width * scale)
            new_height = int(height * scale)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            print(f"Resized image from {width}x{height} to {new_width}x{new_height}")
        img = img.convert("RGB")
        img.save(output_path, "PDF")
        return output_path
    except Exception as e:
        raise ValueError(f"Invalid image file: {e}")

def parse_notes_from_musicxml(filepath):
    """Parse notes from MusicXML file."""
    score = converter.parse(filepath)
    notes = []
    for element in score.recurse().notes:
        duration = float(element.duration.quarterLength) if hasattr(element, 'duration') else 1.0
        if isinstance(element, note.Note):
            notes.append({'name': element.nameWithOctave, 'duration': duration})
        elif isinstance(element, chord.Chord):
            notes.append({'name': "Chord: " + " ".join(n.nameWithOctave for n in element.notes), 'duration': duration})
    return notes

def save_notes_to_file(notes, filename):
    """Save notes to a text file in outputs folder."""
    output_path = os.path.join(OUTPUT_FOLDER, filename + "_notes.txt")
    with open(output_path, 'w') as f:
        for n in notes:
            f.write(f"{n['name']} (duration: {n['duration']})\n")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/camera")
def camera():
    return render_template("camera.html")

@app.route("/upload_image", methods=["GET", "POST"])
def upload_image():
    if request.method == "POST":
        file = request.files["file"]
        if file:
            if not file.content_type.startswith('image/'):
                return "Please upload an image file."
            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            # Process like camera image
            return process_uploaded_image_file(filepath, file.filename)
        else:
            return "No file uploaded"

    return render_template("upload_image.html")

def process_uploaded_image_file(filepath, filename):
    # Convert to PDF
    base, _ = os.path.splitext(filepath)
    pdf_path = base + ".pdf"
    try:
        filepath = convert_to_pdf(filepath, pdf_path)
    except ValueError as e:
        return str(e)

    # Run Audiveris with output to OUTPUT_FOLDER
    command = [AUDIVERIS_PATH, "-batch", "-export", "-output", OUTPUT_FOLDER, filepath]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        print("Audiveris stdout:", result.stdout)
        print("Audiveris stderr:", result.stderr)
    except subprocess.CalledProcessError as e:
        return f"Error running Audiveris: {e}\nStdout: {e.stdout}\nStderr: {e.stderr}"

    # Look for MusicXML output in OUTPUT_FOLDER
    base_name = os.path.splitext(filename)[0]
    output_file_mxl = os.path.join(OUTPUT_FOLDER, base_name + ".mxl")
    output_file_xml = os.path.join(OUTPUT_FOLDER, base_name + ".xml")

    if os.path.exists(output_file_mxl):
        output_file = output_file_mxl
    elif os.path.exists(output_file_xml):
        output_file = output_file_xml
    else:
        return "No MusicXML output found. Check Audiveris logs."

    # Parse notes
    notes = parse_notes_from_musicxml(output_file)
    # Save MusicXML to outputs (already there)
    # Save notes
    save_notes_to_file(notes, base_name)

    session['notes'] = notes
    return redirect(url_for("show_results"))

@app.route("/process_image", methods=["POST"])
def process_image():
    from flask import jsonify
    file = request.files["file"]
    if file:
        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)

        # Convert to PDF
        base, _ = os.path.splitext(filepath)
        pdf_path = base + ".pdf"
        try:
            filepath = convert_to_pdf(filepath, pdf_path)
        except ValueError as e:
            return jsonify({"error": str(e)})

        # Run Audiveris with output to OUTPUT_FOLDER
        command = [AUDIVERIS_PATH, "-batch", "-export", "-output", OUTPUT_FOLDER, filepath]
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            print("Audiveris stdout:", result.stdout)
            print("Audiveris stderr:", result.stderr)
        except subprocess.CalledProcessError as e:
            return jsonify({"error": f"Error running Audiveris: {e}\nStdout: {e.stdout}\nStderr: {e.stderr}"})

        # Look for MusicXML output in OUTPUT_FOLDER
        base_name = os.path.splitext(file.filename)[0]
        output_file_mxl = os.path.join(OUTPUT_FOLDER, base_name + ".mxl")
        output_file_xml = os.path.join(OUTPUT_FOLDER, base_name + ".xml")

        if os.path.exists(output_file_mxl):
            output_file = output_file_mxl
        elif os.path.exists(output_file_xml):
            output_file = output_file_xml
        else:
            return jsonify({"error": "No MusicXML output found. Check Audiveris logs."})

        # Parse notes
        notes = parse_notes_from_musicxml(output_file)
        # Save notes
        save_notes_to_file(notes, base_name)

        session['notes'] = notes
        return jsonify({"success": True})

    return jsonify({"error": "No file received"})

@app.route("/show_results")
def show_results():
    notes = session.get('notes', [])
    return render_template("results.html", notes=notes)

@app.route("/clear")
def clear_folders():
    """Clear uploads and outputs folders."""
    for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            os.makedirs(folder, exist_ok=True)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
