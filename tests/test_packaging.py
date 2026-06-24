"""Packaging test — verifies the wheel installs and imports work in isolation.

Run manually:  python tests/test_packaging.py
Not included in pytest suite (requires build + venv creation).
"""

import os
import subprocess
import sys
import tempfile
import venv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, **kw):
    print(f"  $ {' '.join(cmd)}")
    subprocess.check_call(cmd, **kw)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dist_dir = os.path.join(tmp, "dist")
        venv_dir = os.path.join(tmp, "venv")

        # 1. Build
        print("[1/4] Building wheel …")
        run([sys.executable, "-m", "build", "--outdir", dist_dir], cwd=ROOT)

        wheel = None
        for f in os.listdir(dist_dir):
            if f.endswith(".whl"):
                wheel = os.path.join(dist_dir, f)
                break
        if wheel is None:
            sys.exit("ERROR: no .whl found in dist/")
        print(f"  Wheel: {wheel}")

        # 2. Create venv
        print("[2/4] Creating venv …")
        venv.create(venv_dir, with_pip=True)
        pip = os.path.join(venv_dir, "bin", "pip")
        python = os.path.join(venv_dir, "bin", "python")

        # 3. Install
        print("[3/4] Installing wheel …")
        run([pip, "install", wheel])

        # 4. Verify imports
        print("[4/4] Verifying imports …")
        run([python, "-c", (
            "from primer3plus_core.boulder import prepare_input; "
            "from primer3plus_core.settings import load_default_settings; "
            "from primer3plus_core.files import new_uuid; "
            "s = load_default_settings(); "
            "assert s.startswith('{'), repr(s[:20]); "
            "print('OK — load_default_settings()[:20]:', s[:20]); "
            "assert prepare_input('A\\r\\nB') == 'A\\nB'; "
            "print('OK — prepare_input works'); "
            "print('OK — all imports verified')"
        )])

        # 5. Run pytest inside venv
        print("[bonus] Running pytest in venv …")
        pytest = os.path.join(venv_dir, "bin", "pytest")
        run([pip, "install", "pytest"])
        run([pytest, os.path.join(ROOT, "tests"), "-q",
             "--rootdir", ROOT, "-p", "no:cacheprovider",
             "--ignore=" + os.path.join(ROOT, "tests", "test_packaging.py")])

    print("\n✅ Packaging test passed.")


if __name__ == "__main__":
    main()
