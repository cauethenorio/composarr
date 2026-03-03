from .auth import SetAuth
from .download_client import SetDownloadClient
from .media_management import SetMediaManagement
from .naming import SetNaming
from .quality_defs import SetQualityDefs
from .root_folders import SetRootFolders

ALL_PATCHES = [
    SetAuth,
    SetRootFolders,
    SetDownloadClient,
    SetNaming,
    SetQualityDefs,
    SetMediaManagement,
]

__all__ = ["ALL_PATCHES"]
