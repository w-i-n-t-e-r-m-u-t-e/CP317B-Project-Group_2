"""Start everything with one command:  .venv/bin/python run.py

Starts the backend if it is not already running, opens the app, and stops what it started.
"""
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

PROJECT_ROOT = Path(__file__).resolve().parent
FROZEN = bool(getattr(sys, "frozen", False))
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
URL = "http://localhost:8080/api/v1/devices"
WINDOWS = platform.system() == "Windows"
BACKEND_JAR = "cp317-backend-0.0.1-SNAPSHOT.jar"


def backend_up():
    try:
        urlopen(URL, timeout=2).close()
        return True
    except OSError:
        return False


def java_home():
    """JAVA_HOME if set, otherwise try to find JDK 25 on a Mac."""
    if os.environ.get("JAVA_HOME"):
        return os.environ["JAVA_HOME"]
    for path in ("/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home",
                 "/usr/local/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home"):
        if Path(path).exists():
            return path
    return None


def backend_working_directory():
    if not FROZEN:
        return PROJECT_ROOT / "cp317-backend"

    if WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif platform.system() == "Darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))

    directory = base / "PorchLight"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def backend_log_path():
    if FROZEN:
        return backend_working_directory() / "backend.log"
    return PROJECT_ROOT / "backend.log"


def bundled_backend_command():
    backend_dir = BUNDLE_ROOT / "backend"
    java = backend_dir / "jre" / "bin" / ("java.exe" if WINDOWS else "java")
    jar = backend_dir / BACKEND_JAR
    for required_file in (java, jar):
        if not required_file.is_file():
            raise FileNotFoundError(f"Bundled backend file is missing: {required_file}")
    return [str(java), "-jar", str(jar)]


def fail_startup(message):
    if FROZEN:
        from PySide6.QtWidgets import QApplication, QMessageBox

        application = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "PorchLight", message)
    else:
        print(message, file=sys.stderr)
    raise SystemExit(message)


def start_backend():
    env = dict(os.environ)
    if FROZEN:
        command = bundled_backend_command()
        folder = backend_working_directory()
    else:
        if java_home():
            env["JAVA_HOME"] = java_home()
        folder = PROJECT_ROOT / "cp317-backend"
        command = ([str(folder / "mvnw.cmd"), "-q", "spring-boot:run"] if WINDOWS
                   else ["sh", "mvnw", "-q", "spring-boot:run"])

    with backend_log_path().open("w", encoding="utf-8") as log:
        return subprocess.Popen(
            command,
            cwd=folder,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=not WINDOWS,
        )


def stop(process):
    if process.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, signal.SIGTERM)


def main():
    backend = None
    try:
        if not backend_up():
            print("Starting the backend (the first time can take a few minutes)...")
            try:
                backend = start_backend()
            except OSError as error:
                fail_startup(f"Could not start the backend: {error}\nSee {backend_log_path()}.")
            deadline = time.time() + 300
            while not backend_up():
                if backend.poll() is not None:
                    fail_startup(
                        f"The backend exited with status {backend.returncode}. "
                        f"See {backend_log_path()}."
                    )
                if time.time() > deadline:
                    fail_startup(f"The backend did not start before the timeout. See {backend_log_path()}.")
                time.sleep(1)
        if FROZEN:
            from main.main import main as run_ui

            run_ui()
        else:
            subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "main" / "main.py")],
                cwd=PROJECT_ROOT,
            )
    finally:
        if backend:
            stop(backend)


if __name__ == "__main__":
    main()
