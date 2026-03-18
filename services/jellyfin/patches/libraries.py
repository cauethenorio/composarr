"""Jellyfin media libraries patches.

Media paths follow TRaSH folder structure under /data/media/.
https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ...radarr.service import RadarrService
from ...sonarr.service import SonarrService
from ..service import JellyfinService


class BaseLibrary(Patch):
    target_class = JellyfinService
    mandatory = True

    target: JellyfinService

    library_name: str
    collection_type: str
    library_path: str

    library_options = {
        "EnableRealtimeMonitor": True,
        "EnableChapterImageExtraction": False,
        "ExtractChapterImagesDuringLibraryScan": False,
        "EnableEmbeddedTitles": False,
        "EnableInternetProviders": True,
        "SaveLocalMetadata": False,
        "PreferredMetadataLanguage": "en",
        "MetadataCountryCode": "US",
    }

    def is_applied(self) -> bool:
        with self.target.client.authenticated():
            libraries = self.target.client.get_libraries()
            return any(f["Name"] == self.library_name for f in libraries)

    def apply(self) -> None:
        with self.target.client.authenticated():
            self.target.client.create_library(
                self.library_name,
                self.collection_type,
                self.library_path,
                self.library_options,
            )


class SetMoviesLibrary(BaseLibrary):
    key = "movies_library"
    name = "Movies Library"
    description = "Create Movies library (requires Radarr)"

    library_name = "Movies"
    collection_type = "movies"

    def __init__(self, *args, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.radarr = radarr
        self.library_path = radarr.root_folder


class SetTVShowsLibrary(BaseLibrary):
    key = "tv_library"
    name = "TV Shows Library"
    description = "Create TV Shows library (requires Sonarr)"

    library_name = "TV Shows"
    collection_type = "tvshows"

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr
        self.library_path = sonarr.root_folder
