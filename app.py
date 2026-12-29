
import os
import uuid
import subprocess

from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join("static", "uploads")
EXPORT_FOLDER = os.path.join("static", "exports")

ALLOWED_EXTENSIONS = {"mp4", "mov", "avi", "mkv", "webm"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(EXPORT_FOLDER, exist_ok=True)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/")
def home():
    return render_template("index.html")


# Upload video
@app.route("/upload", methods=["POST"])
def upload_video():
    if "video" not in request.files:
        return jsonify({"error": "No video provided"}), 400

    file = request.files["video"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported video format"}), 400

    original_name = secure_filename(file.filename)
    extension = original_name.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{extension}"

    save_path = os.path.join(UPLOAD_FOLDER, unique_name)
    file.save(save_path)

    return jsonify({
        "message": "Video uploaded successfully",
        "filename": unique_name
    }), 201


# Trim and export video using FFmpeg
@app.route("/export", methods=["POST"])
def export_video():
    filename = request.form.get("filename", "")
    
    try:
        start = float(request.form.get("start", 0))
        end = float(request.form.get("end", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid start or end time"}), 400

    filename = secure_filename(filename)

    input_path = os.path.join(UPLOAD_FOLDER, filename)

    if not filename or not os.path.isfile(input_path):
        return jsonify({"error": "Uploaded video not found"}), 404

    if start < 0 or end <= start:
        return jsonify({"error": "End time must be greater than start time"}), 400

    selected_filter = request.form.get("filter", "none")

    filters = {
        "none": None,
        "grayscale": "hue=s=0",
        "sepia": "colorchannelmixer=.393:.769:.189:.349:.686:.168:.272:.534:.131",
        "contrast": "eq=contrast=1.5"
    }

    if selected_filter not in filters:
        return jsonify({"error": "Invalid video filter"}), 400

    output_name = f"edited_{uuid.uuid4().hex}.mp4"
    output_path = os.path.join(EXPORT_FOLDER, output_name)

    command = [
        "ffmpeg",
        "-y",
        "-ss", str(start),
        "-i", input_path,
        "-t", str(end - start),
    ]

    video_filter = filters[selected_filter]

    if video_filter:
        command.extend(["-vf", video_filter])

    command.extend([
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-c:a", "aac",
        "-movflags", "+faststart",
        output_path
    ])

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=600
        )

        if result.returncode != 0:
            print("FFmpeg error:", result.stderr[-2000:])
            return jsonify({"error": "Video processing failed"}), 500

        return jsonify({
            "message": "Video exported successfully",
            "filename": output_name,
            "download_url": f"/exports/{output_name}"
        })

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Video processing timed out"}), 504

    except FileNotFoundError:
        return jsonify({"error": "FFmpeg was not found. Check installation and PATH."}), 500


# Download exported video
@app.route("/exports/<filename>")
def download_export(filename):
    filename = secure_filename(filename)

    return send_from_directory(
        EXPORT_FOLDER,
        filename,
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)
