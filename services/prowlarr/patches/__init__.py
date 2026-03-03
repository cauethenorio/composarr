from .app_profile import SetAppProfile
from .auth import SetAuth
from .indexers import SetIndexers
from .sync_apps import SyncApps

ALL_PATCHES = [
    SetAuth,
    SetAppProfile,
    SetIndexers,
    SyncApps,
]

__all__ = ["ALL_PATCHES"]
