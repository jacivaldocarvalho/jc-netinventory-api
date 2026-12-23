from app.core.config import Settings


def test_database_url():
    settings = Settings(
        _env_file=None,
        postgres_db="test_db",
        postgres_user="test_user",
        postgres_password="test_password",
        postgres_host="localhost",
        postgres_port=5432,
    )

    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.database == "test_db"
    assert url.username == "test_user"
    assert url.host == "localhost"
    assert url.port == 5432


def test_database_password_is_masked():
    settings = Settings(
        _env_file=None,
        postgres_password="test_password",
    )

    assert "test_password" not in str(settings.postgres_password)
    assert "test_password" not in str(settings.database_url)


def test_database_password_with_special_characters():
    password = "test@password:/#"

    settings = Settings(
        _env_file=None,
        postgres_password=password,
    )

    assert settings.database_url.password == password
