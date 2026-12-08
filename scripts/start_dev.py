"""Single-command dev launcher for AL-MOUSTACHAR (FastAPI Backend + React Frontend)."""

import os
import subprocess
import sys
import time

def main():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_port = os.environ.get("VITE_PORT") or os.environ.get("PORT") or "3000"
    backend_port = os.environ.get("BACKEND_PORT") or "8000"

    print("=" * 65)
    print("   AL-MOUSTACHAR — DÉMARRAGE DE LA PLATEFORME (DEV)   ")
    print("=" * 65)
    print(f"Racine du projet : {root_dir}")

    python_exe = os.path.join(root_dir, ".venv", "Scripts", "python.exe")
    if not os.path.exists(python_exe):
        python_exe = sys.executable

    print(f"\n1. Lancement du Backend FastAPI sur http://127.0.0.1:{backend_port} ...")
    env = os.environ.copy()
    env["PYTHONPATH"] = root_dir
    backend_proc = subprocess.Popen(
        [python_exe, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", backend_port, "--reload"],
        cwd=root_dir,
        env=env,
    )

    print(f"2. Lancement du Frontend React Vite sur http://localhost:{frontend_port} ...")
    frontend_env = os.environ.copy()
    frontend_env["VITE_PORT"] = frontend_port
    frontend_proc = subprocess.Popen(
        ["npm", "run", "dev", "--prefix", "frontend", "--", "--port", frontend_port],
        cwd=root_dir,
        env=frontend_env,
        shell=True,
    )

    print("\n" + "=" * 65)
    print(" [PRÊT] AL-MOUSTACHAR est en cours d'exécution :")
    print(f"   - Interface Web (Frontend) : http://localhost:{frontend_port}")
    print(f"   - API & Swagger Docs       : http://127.0.0.1:{backend_port}/docs")
    print(" Appuyez sur Ctrl+C pour arrêter les serveurs.")
    print("=" * 65 + "\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nArrêt des services en cours...")
        backend_proc.terminate()
        frontend_proc.terminate()
        print("Services arrêtés.")

if __name__ == "__main__":
    main()
