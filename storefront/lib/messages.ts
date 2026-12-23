// Messages affichés pour les codes d'erreur de l'API (ecrans.md, section 6.2).
const MESSAGES: Record<string, string> = {
  VARIANT_NOT_SELLABLE: "Ce produit n'est plus disponible.",
  CART_NOT_ACTIVE: "Votre panier a expiré ou a déjà été validé.",
  CART_EMPTY: "Votre panier est vide.",
  PAYMENT_PROVIDER_UNAVAILABLE: "Le service de paiement est momentanément indisponible.",
  PRICE_NOT_FOUND: "Ce produit n'est pas disponible dans la devise de votre panier.",
};

export const GENERIC_ERROR = "Un problème est survenu. Réessayez dans un instant.";

export function messageFor(code: string): string {
  return MESSAGES[code] ?? GENERIC_ERROR;
}
