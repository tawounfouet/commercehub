"""Interface publique du module payment.

Seul point d'entrée autorisé pour les autres modules (import-linter le vérifie). Le module
order crée l'intention avec ``PaymentService`` ; le paiement prévient la commande par
l'événement ``PaymentSucceeded``, sans dépendre du module order.
"""

from commercehub.modules.payment.application.payments import (
    PaymentIntentView,
    PaymentProvider,
    PaymentRepository,
    PaymentService,
    PaymentSucceeded,
)
from commercehub.modules.payment.domain.ids import PaymentId
from commercehub.modules.payment.domain.payment import (
    PaymentNotFound,
    PaymentProviderUnavailable,
    PaymentStatus,
)

__all__ = [
    "PaymentId",
    "PaymentIntentView",
    "PaymentNotFound",
    "PaymentProvider",
    "PaymentProviderUnavailable",
    "PaymentRepository",
    "PaymentService",
    "PaymentStatus",
    "PaymentSucceeded",
]
