// V3 - Panier (ecrans.md). Changer une quantité, retirer une ligne et le code promo : N2 et N5.
import type { Metadata } from "next";
import Link from "next/link";

import { ButtonLink } from "@/components/ui/Button";
import { Price } from "@/components/ui/Price";
import { ApiError, getCart, type Cart } from "@/lib/api";
import { readCartId } from "@/lib/cart-cookie";

export const metadata: Metadata = { title: "Votre panier" };

async function loadCart(): Promise<Cart | null> {
  const cartId = await readCartId();
  if (!cartId) return null;
  try {
    const cart = await getCart(cartId);
    return cart.status === "active" && cart.lines.length > 0 ? cart : null;
  } catch (error) {
    if (error instanceof ApiError) return null;
    throw error;
  }
}

export default async function CartPage({
  searchParams,
}: {
  searchParams: Promise<{ ajout?: string }>;
}) {
  const [cart, { ajout }] = await Promise.all([loadCart(), searchParams]);
  return (
    <>
      <h1 className="text-heading-1">Votre panier</h1>
      <p aria-live="polite" className="mt-2 min-h-[18px] text-body-sm text-success">
        {ajout && cart ? "Produit ajouté au panier." : ""}
      </p>
      {!cart ? (
        <div className="mt-6 flex flex-col items-start gap-4">
          <p>Votre panier est vide.</p>
          <ButtonLink href="/">Voir les produits</ButtonLink>
        </div>
      ) : (
        <div className="mt-6 grid gap-8 md:grid-cols-[1fr_320px]">
          <ul className="flex list-none flex-col gap-4 p-0">
            {cart.lines.map((line) => (
              <li
                key={line.id}
                className="flex items-start justify-between gap-4 rounded-lg border border-border bg-surface-100 p-4"
              >
                <div className="flex flex-col gap-1">
                  <h2 className="text-heading-3">{line.title}</h2>
                  <p className="text-body-sm text-ink-muted">
                    Quantité : <span className="tabular-nums">{line.quantity}</span>, prix unitaire{" "}
                    <Price
                      amount={line.unit_price.amount}
                      currency={line.unit_price.currency}
                      size="sm"
                      className="text-ink-muted"
                    />
                  </p>
                </div>
                <Price amount={line.total.amount} currency={line.total.currency} />
              </li>
            ))}
          </ul>
          <section
            aria-labelledby="recapitulatif"
            className="flex h-fit flex-col gap-4 rounded-lg border border-border bg-surface-100 p-4"
          >
            <h2 id="recapitulatif" className="text-heading-2">
              Récapitulatif
            </h2>
            <dl className="flex flex-col gap-2">
              <div className="flex justify-between">
                <dt>Sous-total</dt>
                <dd>
                  <Price amount={cart.totals.subtotal.amount} currency={cart.currency} />
                </dd>
              </div>
              <div className="flex justify-between border-t border-border pt-2">
                <dt className="font-semibold">Total TTC</dt>
                <dd>
                  <Price amount={cart.totals.total.amount} currency={cart.currency} size="lg" />
                </dd>
              </div>
            </dl>
            <ButtonLink href="/commande" variant="primary">
              Passer commande
            </ButtonLink>
            <Link href="/" className="text-label">
              Continuer mes achats
            </Link>
          </section>
        </div>
      )}
    </>
  );
}
