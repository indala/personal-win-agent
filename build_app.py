"""
Build helper script for packaging Raphael into a standalone Windows .exe application.

Usage:
    python build_app.py
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


def check_pyinstaller():
    """Verify PyInstaller is installed in the current Python environment."""
    try:
        import PyInstaller
        print(f"[Build App] PyInstaller version: {PyInstaller.__version__}")
        return True
    except ImportError:
        print("[Build App] ERROR: PyInstaller is not installed.")
        print("[Build App] Please run: pip install pyinstaller")
        return False


def sign_binary(file_path: Path):
    """Sign the binary using signtool.exe if the PFX is present."""
    password = os.environ.get("RAPHAEL_CODESIGN_PASSWORD")
    if not password:
        print("[Build App] WARNING: Code signing skipped: RAPHAEL_CODESIGN_PASSWORD is not set.")
        return False

    pfx_path = ROOT_DIR / "raphael_codesign.pfx"
    # Find signtool.exe from standard Windows Kit location
    signtool = Path(r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.18362.0\x64\signtool.exe")
    if not signtool.exists():
        # Fallback search if version differs
        sdk_bin = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
        if sdk_bin.exists():
            matches = list(sdk_bin.glob("**/x64/signtool.exe"))
            if matches:
                signtool = matches[0]

    if pfx_path.exists() and signtool.exists():
        print(f"[Build App] Signing {file_path.name}...")
        cmd = [
            str(signtool), "sign",
            "/f", str(pfx_path),
            "/p", password,
            "/fd", "SHA256",
            "/tr", "http://timestamp.digicert.com",
            "/td", "SHA256",
            str(file_path)
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                print(f"[Build App] Successfully signed {file_path.name}")
            else:
                print(f"[Build App] WARNING: SignTool failed: {res.stderr}")
        except Exception as e:
            print(f"[Build App] WARNING: Skipping signing: {e}")
    else:
        if not pfx_path.exists():
            print("[Build App] No signature applied (raphael_codesign.pfx not found).")
        elif not signtool.exists():
            print("[Build App] WARNING: signtool.exe not found. Code signing skipped.")


def run_pyinstaller_build(clean: bool = False):
    """Execute PyInstaller build with raphael.spec."""
    spec_path = ROOT_DIR / "raphael.spec"
    if not spec_path.exists():
        print("[Build App] ERROR: raphael.spec not found.")
        return False

    print(f"[Build App] Running PyInstaller build using {spec_path.name}...")
    cmd = [sys.executable, "-m", "PyInstaller", str(spec_path), "--noconfirm"]
    if clean:
        cmd.append("--clean")

    try:
        res = subprocess.run(cmd, text=True)
        if res.returncode == 0:
            exe_path = ROOT_DIR / "dist" / "Raphael" / "Raphael.exe"
            # Apply code signature
            sign_binary(exe_path)

            print("\n" + "=" * 60)
            print(" BUILD SUCCESSFUL!")
            print(f" Executable: {exe_path}")
            print(" Run 'iscc raphael.iss' to create the installer")
            print("=" * 60 + "\n")
            return True
        else:
            print(f"[Build App] PyInstaller exited with code {res.returncode}")
            return False
    except Exception as e:
        print(f"[Build App] ERROR during PyInstaller build: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Build helper script for Raphael standalone Windows app.")
    parser.add_argument("--clean", action="store_true", help="Force clean PyInstaller build (wipes cache)")
    args = parser.parse_args()

    print("=" * 60)
    print(" Starting Raphael Standalone Executable Build")
    print("=" * 60)

    if not check_pyinstaller():
        sys.exit(1)

    if run_pyinstaller_build(clean=args.clean):
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
