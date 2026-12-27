import pytest


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    """Load Hygie from this repository."""


@pytest.fixture(scope="session", autouse=True)
def mock_bluetooth_adapters():
    """Hygie has no Bluetooth; skip the plugin's adapter mocks."""
    yield
