from .credentials import SetCredentials
from .download_client import SetDownloadClient
from .jellyfin_notification import SetJellyfinNotification
from .media_management import SetMediaManagement
from .root_folders import SetRootFolders

ALL_PATCHES = [
    SetCredentials,
    SetRootFolders,
    SetDownloadClient,
    SetMediaManagement,
    SetJellyfinNotification,
]

__all__ = ["ALL_PATCHES"]
