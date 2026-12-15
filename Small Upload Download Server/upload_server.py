import os
import time
import hmac
from flask import Flask, request, abort
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200 MB limit per upload
UPLOAD_DIR = "uploads"
PASSWORD = os.environ.get("UPLOAD_PASSWORD", "change-this-password")
os.makedirs(UPLOAD_DIR, exist_ok=True)

PAGE = """
<h3>Upload file</h3>
<form method="post" enctype="multipart/form-data">
  <input type="password" name="password" placeholder="Password" required><br><br>
  <input type="file" name="file" required><br><br>
  <button type="submit">Upload</button>
</form>
"""


@app.route("/", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        if not hmac.compare_digest(request.form.get("password", ""), PASSWORD):
            abort(403)
        f = request.files.get("file")
        if not f or not f.filename:
            return "No file selected", 400
        name = f"{int(time.time())}_{secure_filename(f.filename)}"
        f.save(os.path.join(UPLOAD_DIR, name))
        return "Uploaded successfully."
    return PAGE


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
