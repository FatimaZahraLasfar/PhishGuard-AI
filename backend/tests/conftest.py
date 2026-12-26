"""Model tests use the smoke models (synthetic data). Build them first:
    python scripts/prepare_data.py --source smoke && python scripts/train.py --smoke
"""
import io
import sys
from pathlib import Path

import pytest
from PIL import Image

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
SMOKE = BACKEND.parent / "smoke" / "models"


def client_for(tmp_path, models_dir):
    from fastapi.testclient import TestClient
    from app.core.config import Settings
    from app.main import create_app
    s = Settings()
    s.database_url, s.models_dir = f"sqlite:///{tmp_path / 't.db'}", Path(models_dir)
    return TestClient(create_app(s))


@pytest.fixture
def empty_client(tmp_path):
    with client_for(tmp_path, tmp_path / "none") as c:
        yield c


@pytest.fixture
def client(tmp_path):
    if not (SMOKE / "meta.json").exists():
        pytest.skip("smoke models not built")
    with client_for(tmp_path, SMOKE) as c:
        yield c


@pytest.fixture
def png():
    b = io.BytesIO()
    Image.new("RGB", (320, 200), (30, 90, 160)).save(b, "PNG")
    return b.getvalue()
