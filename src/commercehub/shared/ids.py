"""Identifiants des entités : UUID v7 en base, forme préfixée dans l'API.

Décision : ADR 0003.

- En base, un identifiant est un ``uuid`` version 7 : le début est l'horodatage, donc les
  valeurs se trient dans l'ordre de création et restent groupées dans les index.
- Dans l'API et les journaux, il s'écrit ``<préfixe>_<26 caractères>`` : le préfixe dit de
  quel type d'entité il s'agit (``prod``, ``ord``...), les 26 caractères sont les 128 bits de
  l'UUID en base32 de Crockford, en minuscules. L'encodage garde l'ordre : trier les formes
  préfixées d'un même type revient à trier par date de création.
- Chaque type d'entité a sa classe (``ProductId``, ``OrderId``...), déclarée dans le
  ``public.py`` de son module. Deux types différents ne sont jamais égaux, même avec le même
  UUID, et mypy refuse de passer un ``CartId`` là où un ``OrderId`` est attendu.

Déclarer un type :

>>> class ExempleId(EntityId, prefix="exemple"):
...     pass
>>> identifiant = ExempleId.parse("exemple_01jfk3n6q4cj2t4h8v0p7d9x5e")
>>> str(identifiant)
'exemple_01jfk3n6q4cj2t4h8v0p7d9x5e'
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import ClassVar, Self

ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
"""Base32 de Crockford en minuscules : sans i, l, o ni u, pour éviter les confusions."""

ENCODED_LENGTH = 26
"""128 bits en base32 : 26 caractères (130 bits, les 2 bits de tête sont nuls)."""

_DECODE = {char: index for index, char in enumerate(ALPHABET)}
_PREFIX_PATTERN = re.compile(r"[a-z][a-z0-9]{1,9}")


class InvalidId(ValueError):
    """Chaîne qui n'est pas un identifiant valide du type attendu."""


def encode(value: uuid.UUID) -> str:
    """Encode les 128 bits d'un UUID en 26 caractères de base32 de Crockford."""
    number = value.int
    chars = []
    for _ in range(ENCODED_LENGTH):
        number, index = divmod(number, 32)
        chars.append(ALPHABET[index])
    return "".join(reversed(chars))


def decode(text: str) -> uuid.UUID:
    """Inverse de :func:`encode`. Refuse toute forme qui n'est pas canonique."""
    if len(text) != ENCODED_LENGTH:
        raise InvalidId(f"{ENCODED_LENGTH} caractères attendus, {len(text)} reçus")
    number = 0
    for char in text:
        index = _DECODE.get(char)
        if index is None:
            raise InvalidId(f"caractère interdit : {char!r}")
        number = number * 32 + index
    if number >> 128:
        raise InvalidId("valeur trop grande pour un UUID")
    return uuid.UUID(int=number)


@dataclass(frozen=True, slots=True)
class EntityId:
    """Base des identifiants typés. Ne s'instancie pas directement : voir les sous-classes."""

    PREFIX: ClassVar[str]
    _registry: ClassVar[dict[str, type[EntityId]]] = {}

    value: uuid.UUID

    def __init_subclass__(cls, *, prefix: str, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if not _PREFIX_PATTERN.fullmatch(prefix):
            raise TypeError(f"préfixe invalide : {prefix!r} (2 à 10 caractères, a-z et 0-9)")
        if prefix in EntityId._registry:
            existing = EntityId._registry[prefix].__name__
            raise TypeError(f"préfixe {prefix!r} déjà utilisé par {existing}")
        cls.PREFIX = prefix
        EntityId._registry[prefix] = cls

    def __post_init__(self) -> None:
        if type(self) is EntityId:
            raise TypeError("EntityId est une base : utiliser un type précis (ProductId...)")
        if not isinstance(self.value, uuid.UUID):
            raise InvalidId(f"un UUID est attendu, pas {type(self.value).__name__}")

    @classmethod
    def new(cls) -> Self:
        """Nouvel identifiant, UUID version 7."""
        return cls(uuid.uuid7())

    @classmethod
    def parse(cls, text: str) -> Self:
        """Lit la forme de l'API ; refuse un autre préfixe que celui du type."""
        prefix, separator, encoded = text.partition("_")
        if not separator or prefix != cls.PREFIX:
            raise InvalidId(f"identifiant {cls.__name__} attendu (« {cls.PREFIX}_... »)")
        return cls(decode(encoded))

    @staticmethod
    def parse_any(text: str) -> EntityId:
        """Lit un identifiant de n'importe quel type déclaré, d'après son préfixe."""
        prefix, separator, encoded = text.partition("_")
        id_type = EntityId._registry.get(prefix) if separator else None
        if id_type is None:
            raise InvalidId(f"préfixe inconnu dans {text!r}")
        return id_type(decode(encoded))

    def __str__(self) -> str:
        return f"{self.PREFIX}_{encode(self.value)}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self}')"


def registered_prefixes() -> dict[str, str]:
    """Préfixes déclarés et nom de leur type, pour la documentation et les tests."""
    return {prefix: id_type.__name__ for prefix, id_type in EntityId._registry.items()}
