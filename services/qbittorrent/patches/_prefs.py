"""Base classes for qBittorrent preference patches."""

from __future__ import annotations

from ...base import Patch
from ..service import QBittorrentService


class QbtPrefsPatch(Patch):
    """Base for patches that apply a fixed dict of preferences.

    Subclasses set ``_prefs`` to the dict of preferences to enforce.
    """

    target_class = QBittorrentService
    mandatory = True
    _prefs: dict

    target: QBittorrentService

    def is_applied(self) -> bool:
        current = self.target.client.get_preferences()
        return all(current.get(k) == v for k, v in self._prefs.items())

    def apply(self) -> None:
        self.target.client.set_preferences(self._prefs)


class QbtPrefPatch(Patch):
    """Base for patches that check/apply a single preference key.

    Subclasses set ``_remote_key``, ``_value``, and optionally ``_extra_prefs``.
    """

    target_class = QBittorrentService
    mandatory = True
    _remote_key: str
    _value: str
    _extra_prefs: dict = {}

    target: QBittorrentService

    def is_applied(self) -> bool:
        prefs = self.target.client.get_preferences()
        if prefs.get(self._remote_key) != self._value:
            return False
        return all(prefs.get(k) == v for k, v in self._extra_prefs.items())

    def apply(self) -> None:
        payload = {self._remote_key: self._value, **self._extra_prefs}
        self.target.client.set_preferences(payload)
