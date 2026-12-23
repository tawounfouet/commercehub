from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.shared.money import (
    CURRENCIES,
    CurrencyMismatch,
    InvalidAmount,
    Money,
    UnknownCurrency,
    sum_money,
)

# --- Construction --------------------------------------------------------------


def test_un_montant_est_un_entier_en_unites_mineures_avec_sa_devise() -> None:
    prix = Money(2990, "EUR")

    assert prix.amount == 2990
    assert prix.currency == "EUR"
    assert prix.as_dict() == {"amount": 2990, "currency": "EUR"}


@pytest.mark.parametrize("valeur", [29.9, Decimal("2990"), "2990", True])
def test_un_montant_refuse_tout_ce_qui_n_est_pas_un_entier(valeur: object) -> None:
    with pytest.raises(InvalidAmount):
        Money(valeur, "EUR")  # type: ignore[arg-type]


@pytest.mark.parametrize("devise", ["eur", "EURO", "ZZZ", ""])
def test_une_devise_inconnue_est_refusee(devise: str) -> None:
    with pytest.raises(UnknownCurrency):
        Money(100, devise)


@pytest.mark.parametrize(
    ("saisie", "devise", "centimes"),
    [
        ("29.90", "EUR", 2990),
        ("0.01", "EUR", 1),
        ("-5", "EUR", -500),
        (Decimal("12.3"), "EUR", 1230),
        (7, "EUR", 700),
        ("1500", "XAF", 1500),
        ("1.234", "KWD", 1234),
    ],
)
def test_of_convertit_des_unites_majeures_sans_arrondi(
    saisie: str | Decimal | int, devise: str, centimes: int
) -> None:
    assert Money.of(saisie, devise) == Money(centimes, devise)


@pytest.mark.parametrize(
    ("saisie", "devise"),
    [("29.905", "EUR"), ("1.5", "XAF"), ("abc", "EUR"), ("NaN", "EUR"), ("Infinity", "EUR")],
)
def test_of_refuse_ce_qui_demanderait_un_arrondi_ou_n_est_pas_un_nombre(
    saisie: str, devise: str
) -> None:
    with pytest.raises(InvalidAmount):
        Money.of(saisie, devise)


def test_of_refuse_les_flottants() -> None:
    with pytest.raises(InvalidAmount):
        Money.of(29.9, "EUR")  # type: ignore[arg-type]


def test_affichage_technique() -> None:
    assert str(Money(2990, "EUR")) == "29.90 EUR"
    assert str(Money(-5, "EUR")) == "-0.05 EUR"
    assert str(Money(1500, "XAF")) == "1500 XAF"
    assert Money(2990, "EUR").to_decimal() == Decimal("29.90")


# --- Arithmétique ----------------------------------------------------------------


def test_addition_soustraction_et_quantite() -> None:
    a, b = Money(1000, "EUR"), Money(250, "EUR")

    assert a + b == Money(1250, "EUR")
    assert a - b == Money(750, "EUR")
    assert b * 3 == Money(750, "EUR")
    assert 3 * b == Money(750, "EUR")
    assert -b == Money(-250, "EUR")
    assert abs(-b) == b


def test_on_ne_melange_jamais_deux_devises() -> None:
    euros, dollars = Money(100, "EUR"), Money(100, "USD")

    with pytest.raises(CurrencyMismatch):
        euros + dollars
    with pytest.raises(CurrencyMismatch):
        euros - dollars
    with pytest.raises(CurrencyMismatch):
        _ = euros < dollars
    assert euros != dollars


@pytest.mark.parametrize("facteur", [1.5, Decimal("2"), True])
def test_on_ne_multiplie_que_par_une_quantite_entiere(facteur: object) -> None:
    with pytest.raises(TypeError):
        Money(100, "EUR") * facteur  # type: ignore[operator]


def test_comparaisons() -> None:
    assert Money(100, "EUR") < Money(200, "EUR")
    assert Money(200, "EUR") >= Money(200, "EUR")
    assert max(Money(100, "EUR"), Money(300, "EUR"), Money(200, "EUR")) == Money(300, "EUR")


def test_somme_d_une_liste() -> None:
    assert sum_money([Money(100, "EUR"), Money(250, "EUR")], "EUR") == Money(350, "EUR")
    assert sum_money([], "EUR") == Money.zero("EUR")


# --- Taux et arrondi -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("centimes", "taux", "attendu"),
    [
        (1000, "0.2", 200),  # TVA à 20 % sur 10,00 €
        (2990, "0.055", 164),  # 164,45 -> 164
        (25, "0.5", 13),  # 12,5 -> 13 : à égale distance, on s'éloigne de zéro
        (-25, "0.5", -13),  # -12,5 -> -13
        (35, "0.5", 18),  # 17,5 -> 18 (un arrondi « au pair » donnerait 18 aussi)
        (45, "0.5", 23),  # 22,5 -> 23 (un arrondi « au pair » donnerait 22)
    ],
)
def test_apply_rate_arrondit_selon_la_regle_unique(centimes: int, taux: str, attendu: int) -> None:
    assert Money(centimes, "EUR").apply_rate(Decimal(taux)) == Money(attendu, "EUR")


def test_apply_rate_refuse_un_taux_flottant() -> None:
    with pytest.raises(InvalidAmount):
        Money(1000, "EUR").apply_rate(0.2)  # type: ignore[arg-type]


# --- Répartition -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("centimes", "poids", "attendu"),
    [
        (100, (1, 1, 1), [34, 33, 33]),
        (100, (1, 2), [33, 67]),
        (5, (1, 1, 1, 1), [2, 1, 1, 1]),
        (-100, (1, 1, 1), [-34, -33, -33]),
        (100, (0, 1), [0, 100]),
        (0, (3, 1), [0, 0]),
    ],
)
def test_allocate_repartit_sans_perdre_de_centime(
    centimes: int, poids: tuple[int, ...], attendu: list[int]
) -> None:
    parts = Money(centimes, "EUR").allocate(*poids)

    assert [p.amount for p in parts] == attendu


@pytest.mark.parametrize("poids", [(), (0, 0), (1, -1)])
def test_allocate_refuse_des_poids_impossibles(poids: tuple[int, ...]) -> None:
    with pytest.raises(InvalidAmount):
        Money(100, "EUR").allocate(*poids)


# --- Propriétés (Hypothesis) -----------------------------------------------------------

devises = st.sampled_from(sorted(CURRENCIES))
entiers = st.integers(min_value=-(10**12), max_value=10**12)


@st.composite
def deux_montants(draw: st.DrawFn) -> tuple[Money, Money]:
    devise = draw(devises)
    return Money(draw(entiers), devise), Money(draw(entiers), devise)


@given(deux_montants())
def test_propriete_addition_commutative_et_reversible(paire: tuple[Money, Money]) -> None:
    a, b = paire
    assert a + b == b + a
    assert (a + b) - b == a


@given(entiers, devises, st.integers(min_value=0, max_value=1000))
def test_propriete_quantite_egale_addition_repetee(
    centimes: int, devise: str, quantite: int
) -> None:
    montant = Money(centimes, devise)
    assert montant * quantite == sum_money([montant] * quantite, devise)


@given(entiers, devises)
def test_propriete_aller_retour_par_les_unites_majeures(centimes: int, devise: str) -> None:
    montant = Money(centimes, devise)
    assert Money.of(montant.to_decimal(), devise) == montant


@given(entiers, st.lists(st.integers(min_value=0, max_value=10_000), min_size=1, max_size=20))
def test_propriete_allocate_conserve_le_total_et_reste_a_un_centime_pres(
    centimes: int, poids: list[int]
) -> None:
    if sum(poids) == 0:
        poids[0] = 1
    total = Money(centimes, "EUR")

    parts = total.allocate(*poids)

    assert sum_money(parts, "EUR") == total
    for part, p in zip(parts, poids, strict=True):
        exacte = Decimal(centimes) * p / sum(poids)
        assert abs(Decimal(part.amount) - exacte) < 1


@given(entiers, st.decimals(min_value=-10, max_value=10, places=4, allow_nan=False))
def test_propriete_apply_rate_est_au_plus_a_un_demi_centime_du_resultat_exact(
    centimes: int, taux: Decimal
) -> None:
    resultat = Money(centimes, "EUR").apply_rate(taux)
    assert abs(Decimal(resultat.amount) - Decimal(centimes) * taux) <= Decimal("0.5")
