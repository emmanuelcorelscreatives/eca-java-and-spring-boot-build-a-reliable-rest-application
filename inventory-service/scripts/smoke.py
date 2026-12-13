#!/usr/bin/env python3
"""Bounded jar smoke check. Only starts/stops its own ephemeral loopback process."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.request

root = Path(__file__).resolve().parents[1]
jar = root / "target/inventory-service-0.1.0-SNAPSHOT.jar"
assert jar.is_file(), "Build first: ./mvnw clean verify"
java = str(Path(os.environ["JAVA_HOME"]) / "bin/java") if "JAVA_HOME" in os.environ else "java"
with tempfile.TemporaryDirectory(dir=root / "target") as scratch:
    log_path = Path(scratch) / "jar.log"
    with log_path.open("wb") as log:
        process = subprocess.Popen([java, "-jar", str(jar), "--server.address=127.0.0.1",
                                    "--server.port=0"], cwd=root, stdout=log, stderr=log)
    try:
        deadline = time.monotonic() + 75
        port = None
        while time.monotonic() < deadline:
            assert process.poll() is None, "Jar exited before startup"
            output = log_path.read_text(errors="replace")
            match = re.search(r"Tomcat started on port (\d+)", output)
            if match:
                port = int(match.group(1))
                break
            time.sleep(0.2)
        assert port is not None, "Startup deadline exceeded"
        # Never use a proxy for this isolated loopback request.
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        origin = f"http://127.0.0.1:{port}"
        def get(path):
            with client.open(origin + path, timeout=5) as response:
                assert response.status == 200
                return json.load(response)
        assert get("/api/inventory/PEN-01") == {"sku": "PEN-01", "available": 10}
        request = urllib.request.Request(origin + "/api/reservations",
            data=b'{"sku":"PEN-01","quantity":3}', headers={"Content-Type": "application/json"})
        with client.open(request, timeout=5) as response:
            assert response.status == 201
            location = response.headers["Location"]
            reservation = json.load(response)
        assert reservation == {"id": 1, "sku": "PEN-01", "quantity": 3}
        assert location == "/api/reservations/1"
        assert get(location) == reservation
        assert get("/api/inventory/PEN-01")["available"] == 7
        health = get("/actuator/health")
        assert health["status"] == "UP" and "components" not in health and "details" not in health
        print("PASS: packaged jar; fresh stock 10; POST 201; Location round-trip; stock 7; health UP")
    except Exception:
        print(log_path.read_text(errors="replace")[-4000:])
        raise
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        print(f"Own jar process stopped: pid={process.pid}, exit={process.returncode}")
