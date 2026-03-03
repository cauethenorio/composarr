"""Shared helper for Bazarr settings API."""


def bazarr_settings(client, **kwargs) -> None:
    """POST settings to Bazarr's system settings API."""
    data = {k.replace("_", "-"): str(v) if not isinstance(v, str) else v
            for k, v in kwargs.items()}
    client.post("/api/system/settings", data=data)
