from pathlib import Path

from services.base import Env


def test_env_fields():
    env = Env(
        config_dir=Path("/config"),
        media_dir=Path("/data"),
        output_dir=Path("/out"),
        puid="1000",
        pgid="1000",
        tz="UTC",
    )
    assert env.config_dir == Path("/config")
    assert env.media_dir == Path("/data")
    assert env.output_dir == Path("/out")
    assert env.puid == "1000"
    assert env.tz == "UTC"
