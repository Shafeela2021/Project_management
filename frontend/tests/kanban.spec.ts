import { expect, test } from "@playwright/test";

const defaultBoard = {
  columns: [
    { id: "col-backlog", title: "Backlog", cardIds: ["card-1"] },
    { id: "col-discovery", title: "Discovery", cardIds: [] },
    { id: "col-progress", title: "In Progress", cardIds: [] },
    { id: "col-review", title: "Review", cardIds: [] },
    { id: "col-done", title: "Done", cardIds: [] },
  ],
  cards: { "card-1": { id: "card-1", title: "Align roadmap themes", details: "Test card" } },
};

const signIn = async (page: import("@playwright/test").Page, board = defaultBoard) => {
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({ status: 401 });
    if (path === "/api/auth/login") return route.fulfill({ json: { username: "user" } });
    if (path === "/api/board" && route.request().method() === "GET") return route.fulfill({ json: board });
    return route.fulfill({ status: 200, json: board });
  });
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
};

const dragCardToColumn = async (
  page: import("@playwright/test").Page,
  card: ReturnType<import("@playwright/test").Page["getByTestId"]>,
  targetColumn: ReturnType<import("@playwright/test").Page["getByTestId"]>,
  yOffset = 120
) => {
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }
  await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(columnBox.x + columnBox.width / 2, columnBox.y + yOffset, { steps: 12 });
  await page.mouse.up();
};

test("loads the kanban board", async ({ page }) => {
  await signIn(page);
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
});

test("adds a card to a column", async ({ page }) => {
  await signIn(page);
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Playwright card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Playwright card")).toBeVisible();
});

test("moves a card between columns", async ({ page }) => {
  await signIn(page);
  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  await dragCardToColumn(page, card, targetColumn);
  await expect(targetColumn.getByTestId("card-card-1")).toBeVisible();
});

test("moves a card into a column that became empty during the session", async ({ page }) => {
  const board = {
    columns: [
      { id: "col-backlog", title: "Backlog", cardIds: ["card-1"] },
      { id: "col-discovery", title: "Discovery", cardIds: ["card-2"] },
      { id: "col-progress", title: "In Progress", cardIds: [] },
      { id: "col-review", title: "Review", cardIds: [] },
      { id: "col-done", title: "Done", cardIds: [] },
    ],
    cards: {
      "card-1": { id: "card-1", title: "Align roadmap themes", details: "Test card" },
      "card-2": { id: "card-2", title: "Gather customer signals", details: "Test card" },
    },
  };
  await signIn(page, board);

  const backlog = page.getByTestId("column-col-backlog");
  const discovery = page.getByTestId("column-col-discovery");

  // Empty out Backlog by moving its only card elsewhere.
  await dragCardToColumn(page, page.getByTestId("card-card-1"), page.getByTestId("column-col-done"));
  await expect(backlog.locator('[data-testid^="card-"]')).toHaveCount(0);

  // Now drag a different card into the column that just became empty.
  await dragCardToColumn(page, page.getByTestId("card-card-2"), backlog);
  await expect(backlog.getByTestId("card-card-2")).toBeVisible();
  await expect(discovery.locator('[data-testid^="card-"]')).toHaveCount(0);
});
