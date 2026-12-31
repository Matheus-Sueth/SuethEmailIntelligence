from pydantic import SecretStr

from app.config import Settings
from app.core.redis import get_queue


def test_database_password_is_url_encoded() -> None:
    settings = Settings(
        _env_file=None,
        mysql_user="custom",
        mysql_password=SecretStr("p@ss:/word"),
        database_host="database",
    )
    assert "p%40ss%3A%2Fword" in settings.database_url


def test_queue_names_are_validated() -> None:
    try:
        get_queue("unsupported")
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown queue must be rejected")
