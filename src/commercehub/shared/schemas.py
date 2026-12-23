"""Schémas Pydantic communs aux API (docs/interfaces.md, section 2.1)."""

from pydantic import BaseModel, Field

from commercehub.shared.money import Money


class MoneyOut(BaseModel):
    """Montant en unités mineures et code de devise ISO 4217."""

    amount: int = Field(examples=[2990])
    currency: str = Field(pattern="^[A-Z]{3}$", examples=["EUR"])

    @classmethod
    def of(cls, money: Money) -> MoneyOut:
        return cls(amount=money.amount, currency=money.currency)
