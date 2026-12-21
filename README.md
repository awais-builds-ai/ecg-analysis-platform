# ECG Analysis Platform (OSPP)

OSPP is a distributed, real-time-capable biomedical signal processing platform for ECG analysis. It builds processing pipelines on demand for tasks such as arrhythmia detection and heart rate variability analysis. Components exchange data and results through the Web Application Messaging Protocol (WAMP).

## Streaming and batch processing

A session can accept incoming three-channel ECG samples or retrieve a stored recording segment by ID. For incoming samples, the segmentation component carries one second of signal into the next segment to help detect beats near the boundary. Batch workers process queued recordings and link ECG segments with accelerometer data.

Crossbar routes messages and remote procedure calls between components. The architecture supports distributing components across hosts. The included configuration runs on a single machine, and neither multi-host operation nor end-to-end latency has been verified.

The wavelet delineator in `segmentation/delineator.py` credits the Center for Machine Vision and Signal Analysis at the University of Oulu.

The standalone demo runs on Python 3.12 without a database. The web interface and WAMP services can start locally. Login, queued imports and stored analysis require a compatible MySQL database. The schema and user records are outside this repository.

## Run the synthetic demo

From the repository root on macOS or Linux, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python playground.py
python -m unittest -v test_ospp
```

On an existing installation, keep your local `.env`. The demo generates one minute of fictional data in `data_files/demo.zip`. Each text file contains one JSON object with three sample arrays, a fictional subject ID, a start time in milliseconds and a recording type. The ECG has 250 samples per second per channel and the accelerometer has 16.

The demo reads the ECG back, subtracts channel three from channel one and runs the segmentation component. The regular waveform produces 60 R peaks and 59 intervals between successive peaks, averaging 60 bpm. This checks processing and timing on a known input. The algorithms have no demonstrated clinical validation here.

## How processing works

1. Flask accepts uploads in `flaskapp/server.py`. The browser uses WAMP calls to request imports. The import worker reads queued ZIP files, stores channel data and links ECG and accelerometer segments.
2. The session controller allocates a session and the pipeline controller selects components for the requested outputs. For example, heart rate variability uses segmentation followed by feature extraction. Several rhythm event detectors also require beat classification.
3. `segmentation/segment.py` uses BioSPPy's Hamilton detector and tracks sample offsets across segments. It carries one second of signal into the next segment to handle peaks near boundaries. The separate wavelet delineator is outside this default path.
4. `api/ospp_session.py` coordinates results. The browser requests recordings and analysis through `middleware/interface_api.py`. The batch worker uses a predefined set of rhythm and heart rate variability outputs. The ST and QT components are registered separately and excluded from that default set.

## Start the local services

Run `./launch.sh` and open [the login page](http://127.0.0.1:8000/). Crossbar serves Flask and routes WebSocket traffic at `/ws` in the `ospp-engine` realm. Allow about a minute for all 18 components to join. Stop the server with Ctrl+C.

Use an isolated development machine and synthetic inputs. The router binds to loopback and allows anonymous local WAMP clients broad access. Keep it off public networks. Some browser assets load from external CDNs.

## Optional database configuration

The root `.env.example` lists the available variables. Process environment values take precedence over `.env`. Leave credentials blank for the standalone demo.

- Set `OSPP_DB_HOST`, `OSPP_DB_PORT`, `OSPP_DB_NAME`, `OSPP_DB_USER` and `OSPP_DB_PASSWORD` for a compatible MySQL instance. The expected tables and queries are in `middleware/database_interface/database_api.py`.
- Leave `OSPP_SSH_HOST` blank for a direct connection. Setting it enables the tunnel and requires an SSH user and password. The database host is then resolved from the SSH server.
- Set `OSPP_FLASK_SECRET` for a stable Flask signing key. Otherwise the server generates one per process.

After provisioning the database and starting Crossbar, `./launch_file_import.sh` processes queued uploads and `./launch_data_process.sh` analyzes pending segments. Generating a demo ZIP does not enqueue it. Run `python -m middleware.cronjobs` to print example schedules without modifying the crontab.

Git ignores local environment files, runtime keys, uploaded media and recording archives. Keep real credentials and patient data out of source control.
