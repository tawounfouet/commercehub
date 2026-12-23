// API CommerceHub simulée pour les tests de la vitrine : mêmes routes et mêmes formats que
// l'API FastAPI (docs/interfaces.md, sections 3 et 9), données en mémoire, aucune dépendance.
import { createServer } from "node:http";

const PORT = Number(process.env.MOCK_API_PORT ?? 8765);
const products = [
  { id: "prod_01kd0000000000000000000001", title: "T-shirt coton bio", slug: "t-shirt-coton-bio", price: { amount: 2990, currency: "EUR" } },
  { id: "prod_01kd0000000000000000000002", title: "Tasse émaillée", slug: "tasse-emaillee", price: { amount: 1450, currency: "EUR" } },
];
const carts = new Map();
let orders = 0;

const money = (amount) => ({ amount, currency: "EUR" });
function view(cart) {
  const lines = cart.lines.map((l) => ({ ...l, total: money(l.unit_price.amount * l.quantity) }));
  const subtotal = lines.reduce((sum, l) => sum + l.total.amount, 0);
  return {
    id: cart.id, status: cart.status, currency: "EUR", email: cart.email, lines,
    totals: { subtotal: money(subtotal), discount_total: money(0), tax_total: money(0), shipping_total: money(0), total: money(subtotal) },
  };
}
function problem(res, status, code, detail, errors) {
  res.writeHead(status, { "content-type": "application/problem+json" });
  res.end(JSON.stringify({ status, code, detail, ...(errors ? { errors } : {}) }));
}
function json(res, status, body) {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}
async function body(req) {
  let raw = "";
  for await (const chunk of req) raw += chunk;
  return raw ? JSON.parse(raw) : {};
}

createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const parts = url.pathname.split("/").filter(Boolean); // store v1 carts {id} ...
  try {
    if (url.pathname === "/health") return json(res, 200, { status: "ok" });
    if (req.method === "GET" && url.pathname === "/store/v1/products") {
      return json(res, 200, { items: products, next_cursor: null });
    }
    if (req.method === "GET" && parts[2] === "products" && parts[3]) {
      const product = products.find((p) => p.slug === parts[3] || p.id === parts[3]);
      return product ? json(res, 200, product) : problem(res, 404, "NOT_FOUND", "Produit inconnu.");
    }
    if (parts[2] === "carts") {
      if (req.method === "POST" && parts.length === 3) {
        const cart = { id: `cart_01kd${String(carts.size + 1).padStart(22, "0")}`, status: "active", email: null, lines: [] };
        carts.set(cart.id, cart);
        return json(res, 201, view(cart));
      }
      const cart = carts.get(parts[3]);
      if (!cart) return problem(res, 404, "NOT_FOUND", "Panier inconnu.");
      if (req.method === "GET" && parts.length === 4) return json(res, 200, view(cart));
      if (cart.status !== "active") return problem(res, 409, "CART_NOT_ACTIVE", "Panier figé.");
      if (req.method === "PATCH" && parts.length === 4) {
        const { email } = await body(req);
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email ?? "")) {
          return problem(res, 422, "VALIDATION_ERROR", "Paramètres invalides.", [{ field: "email", message: "invalide" }]);
        }
        cart.email = email;
        return json(res, 200, view(cart));
      }
      if (req.method === "POST" && parts[4] === "lines") {
        const { product_id, quantity } = await body(req);
        const product = products.find((p) => p.id === product_id);
        if (!product) return problem(res, 409, "VARIANT_NOT_SELLABLE", "Produit non vendable.");
        const line = cart.lines.find((l) => l.product_id === product_id);
        if (line) line.quantity += quantity;
        else cart.lines.push({ id: `cli_${cart.lines.length + 1}`, product_id, title: product.title, quantity, unit_price: product.price });
        return json(res, 201, view(cart));
      }
      if (req.method === "POST" && parts[4] === "complete") {
        if (!cart.email) return problem(res, 422, "VALIDATION_ERROR", "Paramètres invalides.", [{ field: "email", message: "requis" }]);
        cart.status = "completed";
        orders += 1;
        const number = `CH-${String(orders).padStart(6, "0")}`;
        return json(res, 201, {
          order: { id: `ord_${orders}`, number, status: "pending_payment", total: view(cart).totals.total },
          payment: { provider: "stripe", client_secret: `pi_test_${orders}_secret_a11y` },
        });
      }
    }
    return problem(res, 404, "NOT_FOUND", "Cette adresse n'existe pas.");
  } catch (error) {
    return problem(res, 500, "HTTP_ERROR", String(error));
  }
}).listen(PORT, "127.0.0.1", () => console.log(`API simulée sur http://127.0.0.1:${PORT}`));
