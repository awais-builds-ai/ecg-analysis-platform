import json
import re
import os
import os.path
import shutil
import sys

from flask import current_app, Flask, jsonify, render_template, request
from flask.views import MethodView

# Meta
##################
__version__ = '0.1.0'

# Config
##################
DEBUG = False
from configuration.settings import ROOT
SECRET_KEY = os.getenv("OSPP_FLASK_SECRET") or os.urandom(32)

BASE_DIR = str(ROOT / "flaskapp")

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
UPLOAD_DIRECTORY = os.path.join(MEDIA_ROOT, 'upload')
CHUNKS_DIRECTORY = os.path.join(MEDIA_ROOT, 'chunks')

app = Flask(__name__)
app.config.from_object(__name__)

# Utils
##################
def make_response(status=200, content=None):
    """ Construct a response to an upload request.
    Success is indicated by a status of 200 and { "success": true }
    contained in the content.

    Also, content-type is text/plain by default since IE9 and below chokes
    on application/json. For CORS environments and IE9 and below, the
    content-type needs to be text/html.
    """
    return current_app.response_class(json.dumps(content,
        indent=None if request.headers.get("X-Requested-With") == "XMLHttpRequest" else 2), status=status, mimetype='application/json')


def validate(attrs):
    name = attrs.get("qqfilename", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", attrs.get("qquuid", "")):
        return False
    if not name.endswith(".zip") or any(c in name for c in ("/", chr(92), chr(0))):
        return False
    try:
        parts = int(attrs.get("qqtotalparts", 1))
        return parts == 1 or (parts > 1 and 0 <= int(attrs["qqpartindex"]) < parts
                              and "qqtotalfilesize" in attrs)
    except (ValueError, KeyError):
        return False


def handle_upload(f, attrs):
    """ Handle a chunked or non-chunked upload.
    """

    chunked = False
    dest_folder = os.path.join(app.config['UPLOAD_DIRECTORY'], attrs['qquuid'])
    dest = os.path.join(dest_folder, attrs['qqfilename'])

    # Chunked
    if 'qqtotalparts' in attrs.keys() and int(attrs['qqtotalparts']) > 1:
        chunked = True
        dest_folder = os.path.join(app.config['CHUNKS_DIRECTORY'], attrs['qquuid'])
        dest = os.path.join(dest_folder, attrs['qqfilename'], str(attrs['qqpartindex']))

    save_upload(f, dest)

    if chunked and (int(attrs['qqtotalparts']) - 1 == int(attrs['qqpartindex'])):

        combine_chunks(attrs['qqtotalparts'],
            attrs['qqtotalfilesize'],
            source_folder=os.path.dirname(dest),
            dest=os.path.join(app.config['UPLOAD_DIRECTORY'], attrs['qquuid'],
                attrs['qqfilename']))

        shutil.rmtree(os.path.dirname(os.path.dirname(dest)))


def save_upload(f, path):
    """ Save an upload.
    Uploads are stored in media/uploads
    """
    if not os.path.exists(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    with open(path, 'wb+') as destination:
        destination.write(f.read())


def combine_chunks(total_parts, total_size, source_folder, dest):
    """ Combine a chunked file into a whole file again. Goes through each part
    , in order, and appends that part's bytes to another destination file.

    Chunks are stored in media/chunks
    Uploads are saved in media/uploads
    """

    if not os.path.exists(os.path.dirname(dest)):
        os.makedirs(os.path.dirname(dest))

    with open(dest, 'wb+') as destination:
        for i in range(int(total_parts)):
            part = os.path.join(source_folder, str(i))
            with open(part, 'rb') as source:
                destination.write(source.read())

# Views
##################
@app.route("/")
def login():
	return render_template("login.html")

@app.route("/home")
def home():
	return render_template("home.html")

@app.route("/patients")
def patients():
	return render_template("patients.html")

@app.route("/patient_recording_segments")
def patientRecordingSegments():
	return render_template("patient_recording_segments.html")

@app.route("/recording_segment_analysis")
def recordingSegmentAnalysis():
	return render_template("recording_segment_analysis.html")

@app.route("/upload_requests")
def uploadRequests():
	return render_template("upload_requests.html")

@app.route("/upload_request_detail")
def uploadRequestDetail():
	return render_template("upload_request_detail.html")


class UploadAPI(MethodView):
    """ View which will handle all upload requests sent by Fine Uploader.

    Handles POST and DELETE requests.
    """
    def post(self):
        """A POST request. Validate the form and then handle the upload
        based ont the POSTed data. Does not handle extra parameters yet.
        """
        if "qqfile" in request.files and validate(request.form):
            handle_upload(request.files['qqfile'], request.form)
            return make_response(200, { "success": True })
        else:
            return make_response(400, { "error": "Invalid request" })


upload_view = UploadAPI.as_view('upload_view')
app.add_url_rule('/upload', view_func=upload_view, methods=['POST',])


# Main
##################
def main():
    app.run('127.0.0.1')
    return 0

if __name__ == '__main__':
    status = main()
    sys.exit(status)
