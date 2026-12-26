import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


class Settings:
    def __init__(self):
        self.models_dir = Path(os.getenv("MODELS_DIR", ROOT / "models"))
        self.database_url = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'phishguard.db'}")
        self.max_upload = int(float(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024)
        self.cors = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
