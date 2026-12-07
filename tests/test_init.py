"""Setup / options / unload of the integration against a real (test) Home Assistant core."""

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_PANELS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.shadcn_ui.const import DOMAIN


async def _setup(hass: HomeAssistant, options: dict | None = None) -> MockConfigEntry:
    await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={}, options=options or {})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_registers_cards_without_custom_panel(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED

    assert "home-ui" not in hass.data.get(DATA_PANELS, {})
    assert any(u.startswith("/shadcn_ui_static/cards/hsu-cards.js?v=") for u in hass.data[DATA_EXTRA_MODULE_URL].urls)


async def test_dev_url_overrides_cards_bundle(hass: HomeAssistant) -> None:
    await _setup(
        hass,
        {
            "cards_dev_url": "http://mac.local:5174/src/index.ts",
        },
    )
    assert "http://mac.local:5174/src/index.ts" in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_unload_removes_cards(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not any("hsu-cards" in u for u in hass.data[DATA_EXTRA_MODULE_URL].urls)


async def test_options_flow_rejects_bad_url(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"cards_dev_url": "mac.local:5174"}
    )
    assert result["errors"] == {"base": "invalid_url"}


async def test_options_flow_reloads_with_dev_url(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"cards_dev_url": "http://mac.local:5174/src/index.ts"}
    )
    await hass.async_block_till_done()
    assert "http://mac.local:5174/src/index.ts" in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_config_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == "create_entry"
