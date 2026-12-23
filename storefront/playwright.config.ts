import { defineConfig, devices } from "@playwright/test";

const API = "http://127.0.0.1:8765";
const SITE = "http://127.0.0.1:3100";

export default defineConfig({
  testDir: "tests/a11y",
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: { baseURL: SITE, trace: "retain-on-failure" },
  // Le thème suit le réglage du système : chaque page est vérifiée en clair et en sombre.
  projects: [
    { name: "clair", use: { ...devices["Desktop Chrome"], colorScheme: "light" } },
    { name: "sombre", use: { ...devices["Desktop Chrome"], colorScheme: "dark" } },
    { name: "mobile", use: { ...devices["Pixel 7"], colorScheme: "light" } },
  ],
  webServer: [
    {
      command: "node tests/mock-api.mjs",
      url: `${API}/health`,
      reuseExistingServer: false,
    },
    {
      // La vitrine doit être construite avant (npm run build).
      command: "npx next start -p 3100 -H 127.0.0.1",
      url: SITE,
      reuseExistingServer: false,
      env: { COMMERCEHUB_API_URL: API, STRIPE_PUBLISHABLE_KEY: "pk_test_commercehub_a11y" },
    },
  ],
});
