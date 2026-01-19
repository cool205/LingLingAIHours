# LingLing AI Hours - Sheet Music Processor

A Flask web application for processing sheet music through camera capture or MusicXML upload.

## Features

- **Camera Capture**: Take photos of sheet music using your device's camera and automatically extract musical notes.
- **Image Upload**: Upload image files of sheet music for optical music recognition and note extraction.
- **MusicXML Upload**: Directly upload MusicXML files (.xml or .mxl) for note extraction.
- **Optical Music Recognition**: Uses Audiveris for converting images to MusicXML.
- **Note Extraction**: Parses MusicXML to extract individual notes and chords.
- **Data Storage**: Saves processed MusicXML and extracted notes to the `outputs/` folder.

## Requirements

- Python 3.8+
- Flask
- Music21
- Pillow
- Audiveris (for image processing)

## Installation

1. Install Python dependencies:
   ```bash
   pip install flask music21 pillow
   ```

2. Install Audiveris from [https://audiveris.org/](https://audiveris.org/) and update the path in `app.py` if necessary.

## Usage

1. Run the application:
   ```bash
   python app.py
   ```

2. Open your browser and go to `http://127.0.0.1:5000`

3. Choose an option:
   - **Take Photo with Camera**: Access your camera, capture an image of sheet music, and process it.
   - **Upload Image File**: Select and upload an image file (PNG, JPG, etc.) of sheet music for processing.
   - **Upload MusicXML File**: Select and upload a MusicXML file directly.

4. View the extracted notes on the results page.

## Project Structure

- `app.py`: Main Flask application
- `templates/`: HTML templates
  - `index.html`: Main menu
  - `camera.html`: Camera capture interface
  - `upload.html`: File upload form
  - `results.html`: Display extracted notes
- `uploads/`: Temporary storage for uploaded files
- `outputs/`: Storage for processed MusicXML and notes

## Notes

- Currently processes single pages. Multi-page support can be added later.
- Ensure your browser allows camera access for the camera feature.
- Processed data is stored in the `outputs/` folder for later use.