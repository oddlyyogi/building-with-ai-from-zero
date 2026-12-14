import pytest

import seed
import tools


@pytest.fixture
def shop_db(tmp_path, monkeypatch):
    """A fresh shop.db in a temp folder, used by tools.py."""
    path = tmp_path / "shop.db"
    seed.seed(path)
    monkeypatch.setattr(tools, "DB", str(path))
    return path
