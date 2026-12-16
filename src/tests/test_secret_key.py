import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("configured_key", "expected_key"),
    [
        ("test-key-from-environment", "test-key-from-environment"),
        (None, "your-secret-key-here"),
    ],
    ids=["environment", "development-default"],
)
def test_flask_secret_key(monkeypatch, tmp_path, configured_key, expected_key):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(tmp_path / "metrics"))
    if configured_key is None:
        monkeypatch.delenv("SECRET_KEY", raising=False)
    else:
        monkeypatch.setenv("SECRET_KEY", configured_key)

    # Cada processo importa a aplicação com sua própria configuração inicial.
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from main import app; assert app.secret_key == sys.argv[1]",
            expected_key,
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
    )
