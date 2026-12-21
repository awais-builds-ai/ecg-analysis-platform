# OSPP web interface

The Flask app serves the browser interface for [ECG Analysis Platform (OSPP)](../README.md), a distributed, real-time-capable biomedical signal processing platform. The browser uses WAMP to request analyses and receive results. Flask handles recording uploads.

See the [local startup instructions](../README.md#start-the-local-services) to run Flask and Crossbar together. The notes below describe the original uploader example.

## Fine Uploader Flask Traditional Example

## Supported Features
- Chunking
- Auto-resume
- Retrying
- Delete
- Handles multipart-encoded requests
- Handles a traditional endpoint


## How to ...

1. Install dependencies

```
pip install -r requirements.txt
```

2. Copy Fine Uploader sources into static files:

```
cp fine-uploader/* static/fine_uploader
```

3. Run server with:

```
python app.py
```

Uploads are stored in `./media/uploads`
This can be changed by editing `settings.py`.
