// Client de l'API CommerceHub, côté serveur seulement (composants serveur et actions).
// Les erreurs suivent le format Problem Details de l'API (docs/interfaces.md, section 9).

export type Money = { amount: number; currency: string };

export type Product = { id: string; title: string; slug: string; price: Money };

export type ProductList = { items: Product[]; next_cursor: string | null };

export type CartLine = {
  id: string;
  product_id: string;
  title: string;
  quantity: number;
  unit_price: Money;
  total: Money;
};

export type Cart = {
  id: string;
  status: "active" | "completed" | "abandoned";
  currency: string;
  email: string | null;
  lines: CartLine[];
  totals: { subtotal: Money; discount_total: Money; tax_total: Money; shipping_total: Money; total: Money };
};

export type Completion = {
  order: { id: string; number: string; status: string; total: Money };
  payment: { provider: "stripe"; client_secret: string };
};

export type Problem = {
  code: string;
  status: number;
  detail: string;
  errors?: { field: string; message: string }[];
};

export class ApiError extends Error {
  constructor(readonly problem: Problem) {
    super(`${problem.status} ${problem.code} : ${problem.detail}`);
  }
}

const API_URL = process.env.COMMERCEHUB_API_URL ?? "http://127.0.0.1:8000";

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      cache: "no-store",
      headers: { "Content-Type": "application/json", ...init.headers },
    });
  } catch {
    throw new ApiError({ code: "NETWORK_ERROR", status: 503, detail: "API injoignable." });
  }
  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as Problem | null;
    throw new ApiError(
      problem?.code
        ? problem
        : { code: "HTTP_ERROR", status: response.status, detail: response.statusText },
    );
  }
  return (await response.json()) as T;
}

export const listProducts = () => api<ProductList>("/store/v1/products?limit=100");

export const getProduct = (idOrSlug: string) =>
  api<Product>(`/store/v1/products/${encodeURIComponent(idOrSlug)}`);

export const createCart = () => api<Cart>("/store/v1/carts", { method: "POST", body: "{}" });

export const getCart = (cartId: string) =>
  api<Cart>(`/store/v1/carts/${encodeURIComponent(cartId)}`);

export const addLine = (cartId: string, productId: string, quantity: number) =>
  api<Cart>(`/store/v1/carts/${encodeURIComponent(cartId)}/lines`, {
    method: "POST",
    body: JSON.stringify({ product_id: productId, quantity }),
  });

export const setCartEmail = (cartId: string, email: string) =>
  api<Cart>(`/store/v1/carts/${encodeURIComponent(cartId)}`, {
    method: "PATCH",
    body: JSON.stringify({ email }),
  });

export const completeCart = (cartId: string, idempotencyKey: string) =>
  api<Completion>(`/store/v1/carts/${encodeURIComponent(cartId)}/complete`, {
    method: "POST",
    headers: { "Idempotency-Key": idempotencyKey },
  });
