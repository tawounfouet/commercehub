// Le panier de la vitrine est repéré par un cookie. Un panier validé y reste jusqu'au
// prochain ajout, qui en ouvre un nouveau (actions.ts).
import { cookies } from "next/headers";

const CART = "ch_cart";
const OPTIONS = {
  httpOnly: true,
  sameSite: "lax",
  secure: process.env.NODE_ENV === "production",
  path: "/",
  maxAge: 60 * 60 * 24 * 7,
} as const;

export async function readCartId(): Promise<string | undefined> {
  return (await cookies()).get(CART)?.value;
}

export async function rememberCart(cartId: string): Promise<void> {
  (await cookies()).set(CART, cartId, OPTIONS);
}
