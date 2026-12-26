from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "bundle"
MARKER = ".highway-inventory-bundle"


def build():
    if not (ROOT / "data" / "inventory.db").is_file():
        raise FileNotFoundError("Run prepare_snapshot.py before building the bundle")
    if BUNDLE.exists() and not (BUNDLE / MARKER).is_file():
        raise ValueError(f"Refusing to replace a directory that this script did not create: {BUNDLE}")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".build-") as directory:
        stage = Path(directory) / "bundle"
        stage.mkdir()
        (stage / MARKER).write_text("Generated Wasmer package filesystem\n")
        for filename in ("app.py", "metadata.json"):
            shutil.copy2(ROOT / filename, stage / filename)
        for directory_name in ("plugins", "templates", "assets"):
            shutil.copytree(
                ROOT / directory_name, stage / directory_name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        (stage / "data").mkdir()
        shutil.copy2(ROOT / "data" / "inventory.db", stage / "data" / "inventory.db")
        vendor = stage / "vendor"
        subprocess.run(
            [
                sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                "--quiet", "--no-compile", "--target", str(vendor),
                "-r", str(ROOT / "requirements.txt"),
            ],
            check=True,
        )
        # PyYAML and MarkupSafe have pure Python fallbacks. Keep the bundle
        # portable by omitting extensions built for the host operating system.
        for extension in vendor.rglob("*.so"):
            extension.unlink()
        # The packaged ASGI server uses dependencies installed on the build host.
        for installer in ("pip", "setuptools", "_distutils_hack"):
            shutil.rmtree(vendor / installer, ignore_errors=True)
        for installer in ("pip", "setuptools"):
            for metadata in vendor.glob(f"{installer}-*.dist-info"):
                shutil.rmtree(metadata)
        (vendor / "distutils-precedence.pth").unlink(missing_ok=True)
        shutil.rmtree(vendor / "bin", ignore_errors=True)
        if BUNDLE.exists():
            shutil.rmtree(BUNDLE)
        stage.rename(BUNDLE)


if __name__ == "__main__":
    build()
