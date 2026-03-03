"""Jellyfin media libraries patch.

Media paths follow TRaSH folder structure under /data/media/.
https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
"""

from __future__ import annotations

from ...base import Patch
from ..service import JellyfinService

_LIBRARIES = [
    {"name": "Movies", "collectionType": "movies", "path": "/data/media/movies"},
    {"name": "TV Shows", "collectionType": "tvshows", "path": "/data/media/tv"},
]

_LIBRARY_OPTIONS = {
    "EnableRealtimeMonitor": True,
    "EnableChapterImageExtraction": False,
    "ExtractChapterImagesDuringLibraryScan": False,
    "EnableEmbeddedTitles": False,
    "EnableInternetProviders": True,
    "SaveLocalMetadata": False,
    "PreferredMetadataLanguage": "en",
    "MetadataCountryCode": "US",
}


class SetLibraries(Patch):
    key = "libraries"
    name = "Media Libraries"
    description = "Create Movies and TV Shows libraries for Jellyfin"
    target = JellyfinService
    mandatory = True

    def is_applied(self) -> bool:
        try:
            resp = self.client.get("/Library/VirtualFolders")
            if resp.status_code == 200:
                existing = {f["Name"] for f in resp.json()}
                return all(lib["name"] in existing for lib in _LIBRARIES)
        except Exception:
            pass
        return False

    def apply(self) -> None:
        try:
            resp = self.client.get("/Library/VirtualFolders")
            existing = {f["Name"] for f in resp.json()} if resp.status_code == 200 else set()
        except Exception:
            existing = set()

        for lib in _LIBRARIES:
            if lib["name"] in existing:
                continue
            self.client.post(
                "/Library/VirtualFolders",
                params={
                    "name": lib["name"],
                    "collectionType": lib["collectionType"],
                    "refreshLibrary": "false",
                },
                json={
                    "LibraryOptions": _LIBRARY_OPTIONS,
                    "PathInfos": [{"Path": lib["path"]}],
                },
            )
