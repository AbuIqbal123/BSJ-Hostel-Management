import { describe, expect, it } from "@jest/globals";
import fs from "node:fs";
import path from "node:path";

const APP_DIR = path.resolve(__dirname, "..", "app");

function walk(dir: string): string[] {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  const files: string[] = [];
  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...walk(full));
    } else {
      files.push(full);
    }
  }
  return files.sort();
}

describe("Expo Router src/app route hygiene", () => {
  it("contains only .tsx route files with default exports", () => {
    const files = walk(APP_DIR);
    expect(files.length).toBeGreaterThan(0);
    for (const file of files) {
      const rel = path.relative(APP_DIR, file);
      expect(rel.endsWith(".tsx")).toBe(true);
      const source = fs.readFileSync(file, "utf8");
      expect(source).toMatch(/\bexport\s+default\b/);
    }
  });
});
