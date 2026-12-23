from pathlib import Path

import pytest

from commercehub.entrypoints.demo import Level, configuration_checks
from commercehub.shared.config import Settings


def reglages(monkeypatch: pytest.MonkeyPatch, **valeurs: str) -> Settings:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/ch")
    for nom in ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "RESEND_API_KEY", "EMAIL_FROM"):
        monkeypatch.delenv(nom, raising=False)
    for nom, valeur in valeurs.items():
        monkeypatch.setenv(nom, valeur)
    return Settings(_env_file=None)  # type: ignore[call-arg]


def niveaux(checks: list) -> dict[str, Level]:  # type: ignore[type-arg]
    return {check.subject: check.level for check in checks}


def test_tout_est_pret(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    vitrine = tmp_path / ".env.local"
    vitrine.write_text("# vitrine\nSTRIPE_PUBLISHABLE_KEY=pk_test_123\n", encoding="utf-8")
    settings = reglages(
        monkeypatch,
        STRIPE_SECRET_KEY="sk_test_1",
        STRIPE_WEBHOOK_SECRET="whsec_1",
        RESEND_API_KEY="re_1",
        EMAIL_FROM="CommerceHub <commandes@exemple.fr>",
    )

    assert set(niveaux(configuration_checks(settings, vitrine)).values()) == {Level.OK}


def test_rien_n_est_configure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    resultat = niveaux(configuration_checks(reglages(monkeypatch), tmp_path / "absent"))

    assert resultat == {
        "Stripe, clé secrète": Level.FAILURE,
        "Stripe, webhooks": Level.FAILURE,
        "E-mail": Level.WARNING,
        "Vitrine": Level.FAILURE,
    }


def test_l_expediteur_de_test_de_resend_est_signale(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = reglages(monkeypatch, RESEND_API_KEY="re_1")

    (email,) = [c for c in configuration_checks(settings, tmp_path) if c.subject == "E-mail"]

    assert email.level is Level.WARNING
    assert "adresse du compte Resend" in email.detail


def test_une_cle_publiable_live_n_est_pas_acceptee(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    vitrine = tmp_path / ".env.local"
    vitrine.write_text('STRIPE_PUBLISHABLE_KEY="pk_live_123"\n', encoding="utf-8")

    resultat = niveaux(configuration_checks(reglages(monkeypatch), vitrine))

    assert resultat["Vitrine"] is Level.FAILURE
