from .app_profile import SetAppProfile
from .credentials import SetCredentials
from .indexers import SetIndexers
from .sync_apps import SyncApps

ALL_PATCHES = [
    SetCredentials,
    SetAppProfile,
    SetIndexers,
    SyncApps,
]

__all__ = ["ALL_PATCHES"]
