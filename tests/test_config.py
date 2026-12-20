import pytest
from pydantic import ValidationError

from commercehub.shared.config import Settings


def test_la_configuration_vient_des_variables_d_environnement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/ch")
    monkeypatch.setenv("API_PORT", "9000")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.database_url == "postgresql+psycopg://u:p@db:5432/ch"
    assert settings.api_port == 9000
    assert settings.environment == "dev"


def test_sans_url_de_base_la_configuration_est_refusee(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)  # type: ignore[call-arg]
