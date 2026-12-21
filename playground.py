"""Generate fictional recordings and exercise OSPP's segmentation component."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from segmentation.segment import segmentation


def recording(kind):
    fs = {"ECG": 250, "ACC": 16}[kind]
    t = np.arange(60 * fs) / fs
    if kind == "ECG":
        wave = sum(a * np.exp(-((t % 1 - b) / w) ** 2)
                   for a, b, w in [(0.1, .15, .03), (-.15, .27, .01),
                                   (1, .3, .012), (-.2, .33, .015), (.25, .55, .06)])
        channels = [wave, -.25 * wave, .5 * wave]
    else:
        channels = [float(i == 2) + .05 * np.sin(2 * np.pi * t + i) for i in range(3)]
    data = dict(patientId="DEMO001", recStart=946684800000, type=kind)
    for name, values in zip(("chOne", "chTwo", "chThree"), channels):
        data[name] = values.round(5).tolist()
    return data


def write_demo(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for kind in ("ECG", "ACC"):
            archive.writestr(f"local_storage/{kind}_000101000000.txt",
                             json.dumps(recording(kind)) + "\n")


def analyze(data):
    node = segmentation(None, "", "", "demo", ["rpeaks", "rrintervals"], "Demo")
    node.fs = 250
    node.segment = np.subtract(data["chOne"], data["chThree"])
    node.processSegmentSignal()
    return node.output["ext"]


if __name__ == "__main__":
    path = Path("data_files/demo.zip")
    write_demo(path)
    with ZipFile(path) as archive:
        result = analyze(json.loads(archive.read("local_storage/ECG_000101000000.txt")))
    if not result["signal"]:
        raise RuntimeError("The synthetic ECG produced no RR intervals")
    print(f"{path} | {len(result['locS'])} R peaks | "
          f"{60 / np.mean(result['signal']):.1f} bpm")
