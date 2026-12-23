"""Événements de domaine (docs/interfaces.md, section 6).

Un module annonce un fait par un événement plutôt que d'appeler le module qui en dépend : le
paiement prévient la commande sans l'importer, ce qui évite les cycles entre modules.

En N0, les événements sont traités tout de suite, dans la transaction qui les publie
(``entrypoints/wiring.py``). En N3, ils passeront par l'outbox : seul l'``EventPublisher``
changera, pas les modules.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import ClassVar, Protocol


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainEvent:
    """Base des événements : identifiant (pour dédupliquer) et date du fait."""

    TYPE: ClassVar[str] = "domain.event"

    event_id: uuid.UUID = field(default_factory=uuid.uuid7)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class EventPublisher(Protocol):
    def publish(self, event: DomainEvent) -> None: ...
