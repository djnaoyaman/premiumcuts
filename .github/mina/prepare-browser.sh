#!/usr/bin/env bash
set -euo pipefail
# mcr.microsoft.com/playwright/python:v1.62.0-noble (linux/amd64)
IMAGE=mcr.microsoft.com/playwright/python@sha256:51d31fdfacb0cff99a1a724152e34ae408d2bd4e7da310ff157450f49261cc59
docker pull --platform linux/amd64 "$IMAGE"
mkdir "$RUNNER_TEMP/pwdeps"
cat > "$RUNNER_TEMP/pw.lock" <<'LOCK'
pillow==13.0.0 --hash=sha256:42d63be3af4f9b951b199b0a9d23365d37ab14687e6d77b74940432c8515c4ca
playwright==1.62.0 --hash=sha256:ba33bae6a13b3d9d354c751cb618af357d20fe1d57767cbcce52079bbef17ad3
greenlet==3.5.6 --hash=sha256:975736b002ed080d124cf81a79cb7e05cb26d6b3f5c7a7b651c0fcce70353aa1
pyee==13.0.1 --hash=sha256:af2f8fede4171ef667dfded53f96e2ed0d6e6bd7ee3bb46437f77e3b57689228
typing-extensions==4.16.0 --hash=sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8
LOCK
docker run --rm --pull=never --user "$(id -u):$(id -g)" --cap-drop=ALL --security-opt=no-new-privileges \
  -e HOME=/tmp -v "$RUNNER_TEMP/pwdeps:/deps" -v "$RUNNER_TEMP/pw.lock:/pw.lock:ro" "$IMAGE" \
  python3 -m pip install --disable-pip-version-check --no-cache-dir --target=/deps --only-binary=:all: --require-hashes -r /pw.lock
docker run --rm -i --pull=never --network none --user "$(id -u):$(id -g)" --cap-drop=ALL --security-opt=no-new-privileges \
  -e HOME=/tmp -e PYTHONPATH=/deps -v "$RUNNER_TEMP/pwdeps:/deps:ro" "$IMAGE" python3 - <<'PY'
from importlib.metadata import version
from pathlib import Path
import json, platform, sys
assert platform.freedesktop_os_release()["VERSION_ID"] == "24.04" and sys.version_info[:2] == (3, 12)
from PIL import Image, ImageChops
assert version("Pillow") == "13.0.0"
assert version("playwright") == "1.62.0"
builds = json.loads(Path("/deps/playwright/driver/package/browsers.json").read_text())["browsers"]
for name in ("chromium", "chromium-headless-shell", "webkit"):
    build = next(b for b in builds if b["name"] == name)
    directory = Path("/ms-playwright") / (name.replace("-", "_") + "-" + build["revision"])
    assert directory.is_dir(), directory
    print(directory, build["browserVersion"])
PY
echo "MINA_PW_IMAGE=$IMAGE" >> "$GITHUB_ENV"
