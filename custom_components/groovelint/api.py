"""Client for version 1 of the API of groovelint."""

from __future__ import annotations

import json
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any, Self

import aiohttp
from yarl import URL

TIMEOUT = aiohttp.ClientTimeout(total=30)
# Previews are among the newest changes; older ones nobody waits for
NEWEST_CHANGES = 100


class GroovelintError(Exception):
    """groovelint can't be reached or refuses something."""


class GroovelintKeyError(GroovelintError):
    """The key is missing or not known."""


class GroovelintRefusedError(GroovelintError):
    """groovelint does not allow this, for example because of the right of the key."""


class GroovelintSwitchedOffError(GroovelintError):
    """The feature is switched off in groovelint."""


class GroovelintResponseError(GroovelintError):
    """Something answers at this address, but it is not groovelint."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Status:
    """What groovelint is doing."""

    version: str
    busy: bool
    done: int
    total: int
    errors: tuple[str, ...]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """Create it from the answer of /status."""
        return cls(
            version=str(data["version"]),
            busy=bool(data["busy"]),
            done=int(data["done"]),
            total=int(data["total"]),
            errors=tuple(str(error) for error in data["errors"]),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Summary:
    """The result of the last scan."""

    files: int
    albums: int
    albums_with_problems: int
    problems: int

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """Create it from the answer of /summary."""
        return cls(
            files=int(data["files"]),
            albums=int(data["albums"]),
            albums_with_problems=int(data["albums_with_problems"]),
            problems=int(data["problems"]),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Rule:
    """A rule and how many problems it has found."""

    name: str
    description: str
    problems: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Statistics:
    """Numbers about the collection."""

    artists: int
    genres: int
    size: int  # in bytes
    duration: int  # in milliseconds

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """Create it from the answer of /statistics."""
        collection = data["collection"]
        return cls(
            artists=int(collection["artists"]),
            genres=int(collection["genres"]),
            size=int(collection["total"]["bytes"]),
            duration=int(collection["total"]["ms"]),
        )


def normalize_url(text: str) -> str:
    """Return the base address, or raise ValueError if it can't be one."""
    text = text.strip()
    if "://" not in text:
        text = f"http://{text}"
    url = URL(text)
    if url.scheme not in ("http", "https") or not url.host:
        raise ValueError("not a web address")
    return str(url.with_query(None).with_fragment(None)).rstrip("/")


class GroovelintClient:
    """Client for the API of groovelint."""

    def __init__(
        self, session: aiohttp.ClientSession, url: str, key: str | None = None
    ) -> None:
        """Initialize the client with the address of the web UI."""
        self._session = session
        self._url = url
        # Not in "Authorization": a proxy in front may need that for itself
        self._headers = {"X-API-Key": key} if key else {}

    async def _request(self, method: str, path: str) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                f"{self._url}/api/v1/{path}",
                headers=self._headers,
                timeout=TIMEOUT,
                allow_redirects=False,
            ) as response:
                status = response.status
                text = await response.text()
        except (TimeoutError, aiohttp.ClientError) as err:
            raise GroovelintError(str(err) or type(err).__name__) from err
        except ValueError as err:
            raise GroovelintResponseError("the answer is not text") from err

        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            data = {}
        message = str(data.get("message") or f"unexpected answer ({status})")
        if status == HTTPStatus.UNAUTHORIZED:
            raise GroovelintKeyError(message)
        if status == HTTPStatus.FORBIDDEN:
            raise GroovelintRefusedError(message)
        if status == HTTPStatus.NOT_FOUND and "message" in data:
            raise GroovelintSwitchedOffError(message)
        if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
            raise GroovelintError(message)
        if status not in (HTTPStatus.OK, HTTPStatus.ACCEPTED) or not data:
            raise GroovelintResponseError(message)
        return data

    async def _get[T](self, path: str, read: Any) -> T:
        data = await self._request("GET", path)
        try:
            return read(data)
        except (KeyError, TypeError, ValueError, AttributeError) as err:
            raise GroovelintResponseError(f"{path} has an unknown form") from err

    async def status(self) -> Status:
        """Return what is running right now."""
        return await self._get("status", Status.from_json)

    async def summary(self) -> Summary:
        """Return the numbers of the last scan."""
        return await self._get("summary", Summary.from_json)

    async def rules(self) -> dict[str, Rule]:
        """Return all rules by name."""

        def read(data: dict[str, Any]) -> dict[str, Rule]:
            return {
                str(rule["name"]): Rule(
                    name=str(rule["name"]),
                    description=str(rule["description"]),
                    problems=int(rule["problems"]),
                )
                for rule in data["items"]
            }

        return await self._get("rules", read)

    async def previews(self) -> int:
        """Return how many previews wait for somebody to apply them."""

        def read(data: dict[str, Any]) -> int:
            return sum(
                change["preview"]
                and not change["busy"]
                and change["by_status"]["planned"] > 0
                for change in data["items"]
            )

        return await self._get(f"changes?limit={NEWEST_CHANGES}", read)

    async def statistics(self) -> Statistics | None:
        """Return the statistics, or None if they are switched off."""
        try:
            return await self._get("statistics", Statistics.from_json)
        except GroovelintSwitchedOffError:
            return None

    async def scan(self) -> None:
        """Start a scan."""
        await self._request("POST", "scan")

    async def backup(self) -> None:
        """Make a backup."""
        await self._request("POST", "backup")
