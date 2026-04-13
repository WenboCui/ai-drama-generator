import shutil
import tempfile
import pytest


@pytest.fixture
def temp_dir():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d)


@pytest.fixture
def anyio_backend():
    return "asyncio"
