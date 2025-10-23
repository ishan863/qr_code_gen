from __future__ import annotations

import os
from pathlib import Path
from flask import Flask, request, redirect, url_for, send_file, render_template, flash, send_from_directory
from werkzeug.utils import secure_filename
import pandas as pd

from generate_qr_excel import ensure_dirs, load_data, generate_all_qrs, compile_pdf, QRCODES_DIR, OUTPUT_DIR

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTENSIONS = {"xlsx", "xls"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "replace-with-secure-key"


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET"])
def index():
    # show upload form and preview of existing qrcodes if any
    ensure_dirs()
    qrs = []
    if os.path.exists(QRCODES_DIR):
        qrs = [os.path.basename(p) for p in sorted(Path(QRCODES_DIR).glob("*.png"))]
    pdf_exists = os.path.exists(os.path.join(OUTPUT_DIR, "Division_QR_Codes.pdf"))
    return render_template("index.html", qrs=qrs, pdf_exists=pdf_exists)


@app.route("/upload", methods=["POST"])
def upload_file():
    ensure_dirs()
    if "file" not in request.files:
        flash("No file part")
        return redirect(url_for("index"))

    file = request.files["file"]
    if file.filename == "":
        flash("No selected file")
        return redirect(url_for("index"))

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)

        try:
            df = load_data(save_path)
        except SystemExit:
            flash("Uploaded file is missing required columns or cannot be read.")
            return redirect(url_for("index"))

        # clear previous qrcodes
        for existing in Path(QRCODES_DIR).glob("*.png"):
            try:
                existing.unlink()
            except Exception:
                pass

        image_paths = generate_all_qrs(df, logo_path=None, format_type="professional")
        if image_paths:
            compile_pdf(image_paths, os.path.join(OUTPUT_DIR, "Division_QR_Codes.pdf"), per_row=3, per_col=3, qr_cm=6.0)
            flash(f"Generated {len(image_paths)} QR codes and PDF.")
        else:
            flash("No QR codes were generated from the uploaded file.")

        return redirect(url_for("index"))
    else:
        flash("Only Excel files are allowed (.xlsx, .xls)")
        return redirect(url_for("index"))


@app.route("/qrcodes/<filename>")
def serve_qr_image(filename):
    """Serve QR images directly from qrcodes/ directory"""
    return send_from_directory(QRCODES_DIR, filename)


@app.route("/download_pdf", methods=["GET"])
def download_pdf():
    path = os.path.join(OUTPUT_DIR, "Division_QR_Codes.pdf")
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    else:
        flash("PDF not found. Generate it first.")
        return redirect(url_for("index"))


if __name__ == "__main__":
    ensure_dirs()
    app.run(debug=True, host="127.0.0.1", port=5000)
