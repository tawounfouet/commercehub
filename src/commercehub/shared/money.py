"""Montants d'argent : ``Money``.

Règles (docs/modelisation.md, conventions ; docs/architecture.md, section 11) :

- un montant est un **entier en unités mineures** (les centimes pour l'euro) avec sa devise
  ISO 4217. Jamais de ``float``, ni en entrée ni dans les calculs ;
- on n'additionne, ne soustrait et ne compare que des montants **de même devise** ;
- tout calcul qui peut tomber entre deux centimes (taux de TVA, remise en pourcentage) passe
  par :meth:`Money.apply_rate`, avec **une seule règle d'arrondi** pour tout le projet :
  :data:`ROUNDING` ;
- répartir un montant (une remise sur plusieurs lignes, un paiement en plusieurs échéances)
  passe par :meth:`Money.allocate`, qui ne perd ni ne crée aucun centime.

La décision et sa comparaison avec Saleor et Medusa sont dans l'ADR 0002.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Self

ROUNDING = ROUND_HALF_UP
"""Règle d'arrondi unique : au plus proche, et à égale distance, en s'éloignant de zéro.

Exemples : 12,5 centimes donnent 13 ; -12,5 donnent -13. Voir l'ADR 0002.
"""

CURRENCIES: dict[str, int] = {
    # code ISO 4217 : nombre de décimales (exposant des unités mineures)
    "EUR": 2,
    "USD": 2,
    "GBP": 2,
    "CHF": 2,
    "CAD": 2,
    "JPY": 0,
    "XAF": 0,  # franc CFA d'Afrique centrale
    "XOF": 0,  # franc CFA d'Afrique de l'Ouest
    "KWD": 3,
}
"""Devises acceptées. Une devise absente est refusée plutôt que devinée."""


class MoneyError(ValueError):
    """Erreur de base des montants."""


class UnknownCurrency(MoneyError):
    """Le code de devise n'est pas dans :data:`CURRENCIES`."""


class CurrencyMismatch(MoneyError):
    """Opération entre deux montants de devises différentes."""


class InvalidAmount(MoneyError):
    """Valeur qui ne peut pas devenir un montant exact (flottant, trop de décimales...)."""


@dataclass(frozen=True, slots=True)
class Money:
    """Montant immuable : ``amount`` en unités mineures, ``currency`` en code ISO 4217.

    >>> Money(2990, "EUR")
    Money(amount=2990, currency='EUR')
    >>> str(Money.of("29.90", "EUR"))
    '29.90 EUR'
    """

    amount: int
    currency: str

    def __post_init__(self) -> None:
        # bool est une sous-classe de int : True ne doit pas valoir 1 centime.
        if type(self.amount) is not int:
            kind = type(self.amount).__name__
            raise InvalidAmount(f"le montant doit être un entier en unités mineures, pas {kind}")
        if self.currency not in CURRENCIES:
            raise UnknownCurrency(f"devise inconnue : {self.currency!r}")

    # --- Construction ----------------------------------------------------------

    @classmethod
    def zero(cls, currency: str) -> Self:
        return cls(0, currency)

    @classmethod
    def of(cls, value: str | Decimal | int, currency: str) -> Self:
        """Crée un montant à partir d'unités majeures : ``Money.of("29.90", "EUR")``.

        Refuse ce qui demanderait un arrondi (``"29.905"`` en euros) : une saisie se
        corrige, elle ne s'arrondit pas en silence. Refuse aussi les flottants.
        """
        if isinstance(value, float | bool):
            raise InvalidAmount("utiliser une chaîne ou un Decimal, jamais un float")
        if currency not in CURRENCIES:
            raise UnknownCurrency(f"devise inconnue : {currency!r}")
        try:
            decimal_value = Decimal(value)
        except InvalidOperation as error:
            raise InvalidAmount(f"montant illisible : {value!r}") from error
        if not decimal_value.is_finite():
            raise InvalidAmount(f"montant non fini : {value!r}")
        minor_units = decimal_value.scaleb(CURRENCIES[currency])
        if minor_units != minor_units.to_integral_value():
            raise InvalidAmount(
                f"{value!r} a plus de {CURRENCIES[currency]} décimales en {currency}"
            )
        return cls(int(minor_units), currency)

    # --- Lecture ---------------------------------------------------------------

    @property
    def exponent(self) -> int:
        """Nombre de décimales de la devise : 2 pour l'euro, 0 pour le franc CFA."""
        return CURRENCIES[self.currency]

    def to_decimal(self) -> Decimal:
        """Montant en unités majeures, exact.

        >>> Money(2990, "EUR").to_decimal()
        Decimal('29.90')
        """
        return Decimal(self.amount).scaleb(-self.exponent)

    def as_dict(self) -> dict[str, int | str]:
        """Forme de l'API (docs/interfaces.md) : ``{"amount": 2990, "currency": "EUR"}``."""
        return {"amount": self.amount, "currency": self.currency}

    def __str__(self) -> str:
        """Pour les journaux et le débogage ; l'affichage aux clients est fait par la vitrine."""
        return f"{self.to_decimal():.{self.exponent}f} {self.currency}"

    def is_zero(self) -> bool:
        return self.amount == 0

    # --- Arithmétique ------------------------------------------------------------

    def _check_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatch(f"{self.currency} et {other.currency}")

    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._check_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._check_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __neg__(self) -> Money:
        return Money(-self.amount, self.currency)

    def __abs__(self) -> Money:
        return Money(abs(self.amount), self.currency)

    def __mul__(self, quantity: int) -> Money:
        """Multiplication par une quantité entière. Pour un taux, voir :meth:`apply_rate`."""
        if type(quantity) is not int:
            return NotImplemented
        return Money(self.amount * quantity, self.currency)

    __rmul__ = __mul__

    def apply_rate(self, rate: Decimal) -> Money:
        """Montant multiplié par un taux, arrondi à l'unité mineure selon :data:`ROUNDING`.

        Le taux est un ``Decimal`` (une chaîne décimale côté API), jamais un float.

        >>> Money(1000, "EUR").apply_rate(Decimal("0.2"))
        Money(amount=200, currency='EUR')
        """
        if not isinstance(rate, Decimal):
            raise InvalidAmount("le taux doit être un Decimal")
        if not rate.is_finite():
            raise InvalidAmount(f"taux non fini : {rate!r}")
        result = (Decimal(self.amount) * rate).quantize(Decimal(1), rounding=ROUNDING)
        return Money(int(result), self.currency)

    def allocate(self, *weights: int) -> list[Money]:
        """Répartit le montant selon des poids entiers, sans perdre ni créer de centime.

        Chaque part reçoit la partie entière de sa part exacte ; les centimes restants vont,
        un par un, aux parts dont le reste est le plus grand (à égalité, la première).

        >>> [m.amount for m in Money(100, "EUR").allocate(1, 1, 1)]
        [34, 33, 33]
        """
        if not weights:
            raise InvalidAmount("il faut au moins un poids")
        if any(type(w) is not int or w < 0 for w in weights):
            raise InvalidAmount("les poids doivent être des entiers positifs ou nuls")
        total_weight = sum(weights)
        if total_weight == 0:
            raise InvalidAmount("la somme des poids ne peut pas être nulle")

        sign = -1 if self.amount < 0 else 1
        to_split = abs(self.amount)
        parts = [to_split * w // total_weight for w in weights]
        remainders = [to_split * w % total_weight for w in weights]
        leftover = to_split - sum(parts)
        by_largest_remainder = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
        for i in by_largest_remainder[:leftover]:
            parts[i] += 1
        return [Money(sign * part, self.currency) for part in parts]

    # --- Comparaisons (même devise uniquement) -----------------------------------

    def __lt__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount >= other.amount


def sum_money(amounts: Iterable[Money], currency: str) -> Money:
    """Additionne des montants de même devise ; aucun montant donne zéro dans ``currency``."""
    total = Money.zero(currency)
    for amount in amounts:
        total = total + amount
    return total
