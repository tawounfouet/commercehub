"use server";
// Actions serveur de la vitrine : elles appellent l'API et gardent le panier dans un cookie.
// Elles fonctionnent aussi sans JavaScript (formulaires ordinaires).
import { redirect } from "next/navigation";

import {
  addLine,
  ApiError,
  completeCart,
  createCart,
  setCartEmail,
  type Money,
} from "@/lib/api";
import { readCartId, rememberCart } from "@/lib/cart-cookie";
import { GENERIC_ERROR, messageFor } from "@/lib/messages";

export type AddToCartState = { error?: string };

export async function addToCart(
  _previous: AddToCartState,
  form: FormData,
): Promise<AddToCartState> {
  const productId = String(form.get("product_id") ?? "");
  const quantity = Number(form.get("quantity") ?? 1);
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > 999) {
    return { error: "Choisissez une quantité entre 1 et 999." };
  }
  try {
    let cartId = await readCartId();
    if (!cartId) {
      cartId = (await createCart()).id;
      await rememberCart(cartId);
    }
    try {
      await addLine(cartId, productId, quantity);
    } catch (error) {
      // Panier validé ou inconnu (ancien cookie) : on en ouvre un nouveau, une fois.
      const stale =
        error instanceof ApiError && ["CART_NOT_ACTIVE", "NOT_FOUND"].includes(error.problem.code);
      if (!stale) throw error;
      cartId = (await createCart()).id;
      await rememberCart(cartId);
      await addLine(cartId, productId, quantity);
    }
  } catch (error) {
    if (error instanceof ApiError) return { error: messageFor(error.problem.code) };
    throw error;
  }
  redirect("/panier?ajout=1");
}

export type CheckoutState = {
  email?: string;
  fieldError?: string;
  formError?: string;
  payment?: {
    clientSecret: string;
    orderNumber: string;
    total: Money;
    lines: { title: string; quantity: number; total: Money }[];
  };
};

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/** Étape 1 du checkout : l'e-mail, puis la validation du panier (commande et intention).
 *
 * Aucun cookie n'est écrit ici : Next.js rechargerait alors la page côté serveur, et l'étape
 * du paiement disparaîtrait. La clé d'idempotence vient du navigateur (CheckoutForm), la même
 * pour tous les essais sur ce panier : un double clic ne crée qu'une commande.
 */
export async function startCheckout(
  _previous: CheckoutState,
  form: FormData,
): Promise<CheckoutState> {
  const email = String(form.get("email") ?? "").trim();
  const key = String(form.get("idempotency_key") ?? "");
  if (!email) return { email, fieldError: "Saisissez votre adresse e-mail." };
  const cartId = await readCartId();
  if (!cartId || !UUID.test(key)) return { email, formError: messageFor("CART_NOT_ACTIVE") };
  try {
    const cart = await setCartEmail(cartId, email);
    const completion = await completeCart(cartId, key);
    return {
      email,
      payment: {
        clientSecret: completion.payment.client_secret,
        orderNumber: completion.order.number,
        total: completion.order.total,
        lines: cart.lines.map((line) => ({
          title: line.title,
          quantity: line.quantity,
          total: line.total,
        })),
      },
    };
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    const field = error.problem.errors?.find((e) => e.field === "email");
    if (field) {
      return { email, fieldError: "Saisissez une adresse e-mail valide, par exemple nom@exemple.fr." };
    }
    return { email, formError: error.problem.code ? messageFor(error.problem.code) : GENERIC_ERROR };
  }
}
