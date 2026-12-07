"""shadcn UI for Home Assistant.

Ships the shadcn Lovelace cards (`custom:hsu-*`, built to www/cards/hsu-cards.js, auto-loaded
on every page). Installed and updated through HACS (Marketplace) from GitHub releases.
For development, the options flow can point the cards bundle at a Vite dev server on your Mac.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARDS_FILE, CONF_CARDS_DEV_URL, DOMAIN, URL_BASE

_LOGGER = logging.getLogger(__name__)

WWW = Path(__file__).parent / "www"


def _cache_buster(version: str) -> str:
    """Version + build mtime, so a redeployed build is picked up after an integration reload."""
    stamps = []
    path = WWW / CARDS_FILE
    if path.exists():
        stamps.append(str(path.stat().st_mtime_ns // 1_000_000))
    return "-".join([version, *stamps])


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Register static files and the Lovelace cards bundle."""
    integration = await async_get_integration(hass, DOMAIN)
    version = str(integration.version)
    data: dict = hass.data.setdefault(DOMAIN, {})

    if not data.get("static_registered"):
        # Static paths can't be unregistered, so register once per HA run.
        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL_BASE, str(WWW), cache_headers=False)]
        )
        data["static_registered"] = True

    v = await hass.async_add_executor_job(_cache_buster, version)
    opts = entry.options

    # --- Lovelace cards -----------------------------------------------------------
    cards_dev = opts.get(CONF_CARDS_DEV_URL)
    cards_url = cards_dev or f"{URL_BASE}/{CARDS_FILE}?v={v}"
    frontend.add_extra_js_url(hass, cards_url)
    data["cards_url"] = cards_url

    if cards_dev:
        _LOGGER.warning("shadcn UI is loading cards from a dev server (cards=%s)", cards_dev)

    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the cards script."""
    data: dict = hass.data.get(DOMAIN, {})
    if cards_url := data.pop("cards_url", None):
        frontend.remove_extra_js_url(hass, cards_url)
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Options changed → re-register with the new settings."""
    await hass.config_entries.async_reload(entry.entry_id)
