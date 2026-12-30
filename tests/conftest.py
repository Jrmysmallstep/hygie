import pytest


@pytest.fixture(autouse=True)
def _custom(request):
    """Load Hygie from this repository. The recorder's database must be ready before Home Assistant."""
    if "recorder_mock" in request.fixturenames:
        request.getfixturevalue("recorder_db_url")
    request.getfixturevalue("enable_custom_integrations")


@pytest.fixture(scope="session", autouse=True)
def mock_bluetooth_adapters():
    """Hygie has no Bluetooth; skip the plugin's adapter mocks."""
    yield
