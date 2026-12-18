"""Start SkillGraph backend (FastAPI) + frontend (Vite) in local mode."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def main():
    print("Starting SkillGraph backend on http://localhost:8000 ...")
    be = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"],
        cwd=str(BACKEND),
    )
    print("Starting SkillGraph frontend on http://localhost:5173 ...")
    fe = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=str(FRONTEND),
        shell=True,
    )
    try:
        be.wait()
        fe.wait()
    except KeyboardInterrupt:
        print("\nStopping SkillGraph...")
        be.terminate()
        fe.terminate()


if __name__ == "__main__":
    main()
