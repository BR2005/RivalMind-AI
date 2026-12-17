import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
const chrome = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const browser =
  process.env.CHROME_PATH || (existsSync(chrome) ? chrome : undefined);
const baseURL = "http://127.0.0.1:5189";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  retries: 0,
  timeout: 60000,
  expect: { timeout: 9000 },
  use: {
    baseURL,
    launchOptions: { executablePath: browser },
    screenshot: "only-on-failure",
  },
});
