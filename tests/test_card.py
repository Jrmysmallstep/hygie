"""The card is served and announced to the dashboard."""

from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.hygie import CARD_URL, async_setup


async def test_card_is_registered():
    hass = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    with patch("custom_components.hygie.add_extra_js_url") as add:
        assert await async_setup(hass, {})
    path = hass.http.async_register_static_paths.call_args[0][0][0]
    assert path.url_path == CARD_URL
    with open(path.path, encoding="utf-8") as file:
        assert "customElements.define('hygie-card'" in file.read()
    assert add.call_args[0][1].startswith(CARD_URL)
