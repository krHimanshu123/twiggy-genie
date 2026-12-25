import os
from tempfile import TemporaryDirectory
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
suite=TemporaryDirectory()
# Only an explicit disposable test database may override the SQLite fixture.
test_url = os.environ.get("TWIGGY_TEST_DATABASE_URL")
if test_url:
    from sqlalchemy.engine import make_url
    if not (make_url(test_url).database or "").endswith("_test"):
        raise RuntimeError("Use a dedicated database ending in _test")
os.environ["DATABASE_URL"]=test_url or "sqlite:///"+(Path(suite.name)/"tests.db").as_posix()
os.environ["LLM_PROVIDER"]="none"
os.environ["MCP_TRANSPORT"]="direct"
os.environ["APP_ENV"]="test"
os.environ.pop("TWIGGY_DB_PASSWORD", None)

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    # Unit tests advance persisted events explicitly. No sleeping thread should
    # reopen the disposable SQLite file while pytest tears it down on Windows.
    from app import main, simulator
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(main, "start_order_simulation", lambda order_id: None)
        mp.setattr(simulator, "start_order_simulation", lambda order_id: None)
        with TestClient(app,base_url="http://127.0.0.1:8001") as test_client:
            yield test_client
    from app.db import engine
    engine.dispose()
    suite.cleanup()
