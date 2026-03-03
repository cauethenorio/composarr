"""Tests for Jellyfin notification patches in Sonarr and Radarr."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from services.sonarr.patches import SetJellyfinNotification as SonarrJellyfinNotif
from services.radarr.patches import SetJellyfinNotification as RadarrJellyfinNotif
from services.base import Patch, Infra


class TestSonarrJellyfinNotification:
    def test_is_patch(self):
        assert issubclass(SonarrJellyfinNotif, Patch)

    def test_depends_on_jellyfin(self):
        assert SonarrJellyfinNotif.depends_on == {"jellyfin"}

    def test_hidden(self):
        assert SonarrJellyfinNotif.hidden is True

    def test_guide_url(self):
        assert SonarrJellyfinNotif.guide_url is not None
        assert "sonarr" in SonarrJellyfinNotif.guide_url.lower()

    def test_current_checks_mediabrowser(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [{"implementation": "MediaBrowser"}]
        inst = SonarrJellyfinNotif(
            client=client, infra=infra, shared_auth={}, saved_config={},
        )
        assert inst.current is True

    def test_current_false_when_missing(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = []
        inst = SonarrJellyfinNotif(
            client=client, infra=infra, shared_auth={}, saved_config={},
        )
        assert inst.current is False


class TestRadarrJellyfinNotification:
    def test_is_patch(self):
        assert issubclass(RadarrJellyfinNotif, Patch)

    def test_depends_on_jellyfin(self):
        assert RadarrJellyfinNotif.depends_on == {"jellyfin"}

    def test_hidden(self):
        assert RadarrJellyfinNotif.hidden is True

    def test_guide_url(self):
        assert RadarrJellyfinNotif.guide_url is not None
        assert "radarr" in RadarrJellyfinNotif.guide_url.lower()

    def test_in_radarr_patches(self):
        from services.radarr.service import RadarrService
        patches = RadarrService.patches()
        keys = [p.key for p in patches]
        assert "jellyfin_notification" in keys
        # Should be last
        assert keys[-1] == "jellyfin_notification"
