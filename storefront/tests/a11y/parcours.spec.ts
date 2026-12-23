// Parcours d'achat V1 à V5 vérifié avec axe-core : aucune violation WCAG A ou AA
// (design-system.md, section 10), en thème clair, en thème sombre et sur mobile.
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22a", "wcag22aa"];

async function sansViolation(page: Page, ecran: string) {
  const resultat = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  const violations = resultat.violations.map(
    (v) => `${v.id} (${v.impact}) : ${v.help} -> ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`,
  );
  expect(violations, `${ecran} : violations axe-core`).toEqual([]);
  // axe-core classe « à vérifier » un contraste qu'il ne sait pas trancher, et même un texte
  // de la couleur de son fond (1:1), qu'il croit caché exprès. La vitrine n'a ni texte sur
  // image ni dégradé : tout contraste à vérifier est une erreur.
  const contrastes = resultat.incomplete
    .filter((v) => v.id === "color-contrast")
    .flatMap((v) => v.nodes.map((n) => `${n.target.join(" ")} : ${n.any[0]?.message ?? ""}`));
  expect(contrastes, `${ecran} : contrastes non vérifiés`).toEqual([]);
  await expect(page.locator("h1"), `${ecran} : un seul h1`).toHaveCount(1);
}

test.beforeEach(async ({ page }) => {
  // Pas de réseau vers Stripe dans les tests : le formulaire de carte est celui de Stripe,
  // dans une iframe qu'axe-core ne peut pas contrôler. On vérifie ce que la vitrine affiche.
  await page.route("https://js.stripe.com/**", (route) => route.abort());
});

test("le thème suit le réglage du système", async ({ page }, info) => {
  await page.goto("/");
  const attendu = info.project.use.colorScheme === "dark" ? "dark" : "light";
  await expect(page.locator("html")).toHaveAttribute("data-theme", attendu);
});

test("parcours d'achat V1 à V5 sans violation A ou AA", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle("Produits | CommerceHub");
  await sansViolation(page, "V1 liste des produits");

  await page.getByRole("link", { name: "T-shirt coton bio" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("T-shirt coton bio");
  await sansViolation(page, "V2 fiche produit");

  await page.getByLabel("Quantité").fill("2");
  await page.getByRole("button", { name: "Ajouter T-shirt coton bio au panier" }).click();
  await expect(page).toHaveURL(/\/panier/);
  await expect(page.getByText("Produit ajouté au panier.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Panier, 2 articles" })).toBeVisible();
  await sansViolation(page, "V3 panier");

  await page.getByRole("link", { name: "Passer commande" }).click();
  await expect(page).toHaveURL(/\/commande/);
  await sansViolation(page, "V4 checkout, coordonnées");

  await page.getByRole("button", { name: "Continuer vers le paiement" }).click();
  await expect(page.getByText("Saisissez votre adresse e-mail.")).toBeVisible();
  await expect(page.getByLabel("Adresse e-mail")).toHaveAttribute("aria-invalid", "true");
  await sansViolation(page, "V4 checkout, e-mail manquant");

  await page.getByLabel("Adresse e-mail").fill("client@example.com");
  await page.getByRole("button", { name: "Continuer vers le paiement" }).click();
  await expect(page.getByRole("heading", { name: "2. Paiement" })).toBeVisible();
  await expect(page.getByText(/Commande CH-\d{6}/)).toBeVisible();
  // Next.js ajoute sa propre zone role="alert" (annonce des changements de page) : on cible
  // le message par son texte, puis on vérifie qu'il est bien annoncé.
  const indisponible = page.getByText("Le service de paiement est momentanément indisponible.");
  await expect(indisponible).toBeVisible();
  await expect(indisponible).toHaveAttribute("role", "alert");
  await sansViolation(page, "V4 checkout, paiement");

  const numero = (await page.locator(".text-mono").first().textContent())?.trim();
  await page.goto(`/confirmation?commande=${numero}&redirect_status=succeeded`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Merci pour votre commande");
  await expect(page.getByRole("status")).toContainText("Votre paiement est accepté");
  await expect(page.getByText("Total TTC")).toBeVisible();
  await sansViolation(page, "V5 confirmation");
});

test("confirmation d'un paiement en cours ou refusé", async ({ page }) => {
  await page.goto("/confirmation?commande=CH-000042&redirect_status=processing");
  await expect(page.getByRole("status")).toContainText("en cours de confirmation");
  await sansViolation(page, "V5 en attente");

  await page.goto("/confirmation?commande=CH-000042&redirect_status=failed");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Paiement non abouti");
  await sansViolation(page, "V5 refusé");
});

test("panier vide", async ({ page }) => {
  await page.goto("/panier");
  await expect(page.getByText("Votre panier est vide.")).toBeVisible();
  await sansViolation(page, "V3 panier vide");
});
