"""Talks to a self-hosted HAVEZiT server. Read-only: one summary request."""

from __future__ import annotations

from typing import Any

import aiohttp

from .const import SUMMARY_PATH


class HavezitError(Exception):
    """HAVEZiT could not be reached or gave an answer that could not be read."""


class HavezitAuthError(HavezitError):
    """The connection key was refused (wrong, replaced or disconnected)."""


def normalise_url(url: str) -> str:
    """Accepts '192.168.1.20:9200' or a full address; no trailing slash."""
    url = url.strip().rstrip("/")
    if "://" not in url:
        url = "http://" + url
    return url


class HavezitApi:
    """Reads the Home Assistant summary with the household's connection key."""

    def __init__(self, session: aiohttp.ClientSession, url: str, key: str) -> None:
        self._session = session
        self._url = normalise_url(url)
        self._key = key.strip()

    async def summary(self) -> dict[str, Any]:
        try:
            async with self._session.get(
                self._url + SUMMARY_PATH,
                headers={"Authorization": f"Bearer {self._key}", "Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status in (401, 403):
                    raise HavezitAuthError("the connection key was refused")
                if resp.status != 200:
                    raise HavezitError(f"HAVEZiT answered {resp.status}")
                data = await resp.json(content_type=None)
        except HavezitError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise HavezitError(str(err) or "HAVEZiT could not be reached") from err
        if not isinstance(data, dict) or "meals" not in data or "counts" not in data:
            raise HavezitError("HAVEZiT gave an answer that could not be read")
        return data
