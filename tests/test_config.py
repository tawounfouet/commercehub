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


@pytest.mark.parametrize(
    ("environnement", "cle", "acceptee"),
    [
        ("dev", "sk_test_123", True),
        ("dev", "", True),
        ("dev", "sk_live_123", False),
        ("recette", "rk_live_123", False),
        ("prod", "sk_live_123", True),
    ],
)
def test_une_cle_stripe_live_est_refusee_hors_production(
    monkeypatch: pytest.MonkeyPatch, environnement: str, cle: str, acceptee: bool
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/ch")
    monkeypatch.setenv("ENVIRONMENT", environnement)
    monkeypatch.setenv("STRIPE_SECRET_KEY", cle)

    if acceptee:
        Settings(_env_file=None)  # type: ignore[call-arg]
    else:
        with pytest.raises(ValidationError, match="live"):
            Settings(_env_file=None)  # type: ignore[call-arg]
