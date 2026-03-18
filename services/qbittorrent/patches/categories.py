"""qBittorrent categories patches.

One category per arr service, only created when that service is installed.
https://trash-guides.info/Downloaders/qBittorrent/How-to-add-categories/
"""

from __future__ import annotations

from ...base import Patch
from ...radarr.service import RadarrService
from ...sonarr.service import SonarrService
from ..service import QBittorrentService


class BaseCategoryPatch(Patch):
    target_class = QBittorrentService
    mandatory = True

    target: QBittorrentService

    category: str
    save_path: str

    def is_applied(self) -> bool:
        with self.target.client.authenticated():
            return self.category in self.target.client.get_categories()

    def apply(self) -> None:
        with self.target.client.authenticated():
            if self.category not in self.target.client.get_categories():
                self.target.client.create_category(self.category, self.save_path)


class SetMoviesCategory(BaseCategoryPatch):
    key = "movies_category"
    name = "Movies Category"
    description = "Create movies download category for Radarr"
    category = "movies"
    save_path = "/data/torrents/movies/"

    def __init__(self, *args, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.radarr = radarr


class SetTvCategory(BaseCategoryPatch):
    key = "tv_category"
    name = "TV Category"
    description = "Create TV download category for Sonarr"
    category = "tv"
    save_path = "/data/torrents/tv/"

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr
