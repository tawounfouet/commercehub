// V4 - Checkout (ecrans.md). En N0 : l'e-mail, puis le paiement par carte (Payment Element).
// Adresses et livraison arrivent en N2.
import type { Metadata } from "next";

import { ButtonLink } from "@/components/ui/Button";
import { Price } from "@/components/ui/Price";
import { ApiError, getCart, type Cart } from "@/lib/api";
import { readCartId } from "@/lib/cart-cookie";

import { CheckoutForm } from "./CheckoutForm";

export const metadata: Metadata = { title: "Commande" };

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

export default async function CheckoutPage() {
  const cart = await loadCart();
  if (!cart) {
    return (
      <>
        <h1 className="text-heading-1">Commande</h1>
        <div className="mt-6 flex flex-col items-start gap-4">
          <p>Votre panier est vide ou a déjà été validé.</p>
          <ButtonLink href="/">Voir les produits</ButtonLink>
        </div>
      </>
    );
  }
  return (
    <>
      <h1 className="text-heading-1">Commande</h1>
      <div className="mt-8 grid gap-8 md:grid-cols-[1fr_320px]">
        <CheckoutForm
          cartId={cart.id}
          initialEmail={cart.email ?? ""}
          total={cart.totals.total}
          publishableKey={process.env.STRIPE_PUBLISHABLE_KEY ?? ""}
        />
        <section
          aria-labelledby="votre-commande"
          className="flex h-fit flex-col gap-4 rounded-lg border border-border bg-surface-100 p-4"
        >
          <h2 id="votre-commande" className="text-heading-2">
            Votre commande
          </h2>
          <ul className="flex list-none flex-col gap-2 p-0">
            {cart.lines.map((line) => (
              <li key={line.id} className="flex justify-between gap-4">
                <span>
                  {line.title} <span className="text-ink-muted">x {line.quantity}</span>
                </span>
                <Price amount={line.total.amount} currency={line.total.currency} />
              </li>
            ))}
          </ul>
          <p className="flex justify-between border-t border-border pt-2">
            <span className="font-semibold">Total TTC</span>
            <Price amount={cart.totals.total.amount} currency={cart.currency} size="lg" />
          </p>
        </section>
      </div>
    </>
  );
}
