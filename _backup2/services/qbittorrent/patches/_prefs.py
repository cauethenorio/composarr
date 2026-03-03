"""Base classes for qBittorrent preference patches."""

from __future__ import annotations

import json
from typing import Generic, TypeVar

from ...base import Patch

T = TypeVar("T")


class _QbtPrefsPatch(Patch[bool]):
    """Private base for hidden qBittorrent preference patches.

    Subclasses set ``_prefs`` to the dict of preferences to apply.
    push() POSTs them via /api/v2/app/setPreferences.
    """

    type = "bool"
    default = True
    hidden = True
    _prefs: dict

    def push(self) -> None:
        self.client.post(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps(self._prefs)},
        )


class QbtPrefPatch(Patch[T], Generic[T]):
    """Base for qBittorrent patches that read/write a single preference key.

    Subclasses set ``_remote_key`` and optionally ``_extra_prefs``.
    """

    _remote_key: str
    _extra_prefs: dict = {}

    @property
    def current(self) -> T:
        prefs = self.client.get("/api/v2/app/preferences").json()
        return prefs.get(self._remote_key, self.default)

    def push(self) -> None:
        payload = {self._remote_key: self.desired, **self._extra_prefs}
        self.client.post(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps(payload)},
        )
