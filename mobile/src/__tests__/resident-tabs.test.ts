import { describe, expect, it } from "@jest/globals";
import fs from "node:fs";
import path from "node:path";

const RESIDENT = path.resolve(__dirname, "..", "app", "(resident)");

function source(rel: string): string {
  return fs.readFileSync(path.join(RESIDENT, rel), "utf8");
}

describe("resident tabs", () => {
  it("are Home, Plan an outing, My hall pass and Settings, in that order", () => {
    const layout = source("(tabs)/_layout.tsx");
    const screens = [...layout.matchAll(/<Tabs\.Screen\s+name="([^"]+)"\s+options=\{\{\s+title: "([^"]+)",\s+tabBarIcon: [^\n]+<(\w+)/g)].map(
      (match) => ({ name: match[1], title: match[2], icon: match[3] }),
    );
    expect(screens).toEqual([
      { name: "home", title: "Home", icon: "TabIcon" },
      { name: "plan", title: "Plan an outing", icon: "TabIcon" },
      { name: "pass", title: "My hall pass", icon: "QrMark" },
      { name: "settings", title: "Settings", icon: "TabIcon" },
    ]);
    const files = fs.readdirSync(path.join(RESIDENT, "(tabs)")).filter((file) => file !== "_layout.tsx").sort();
    expect(files).toEqual(["home.tsx", "pass.tsx", "plan.tsx", "settings.tsx"]);
  });

  it("plans ordinary outings only and links to special permission", () => {
    const plan = source("(tabs)/plan.tsx");
    expect(plan).toContain("planOuting(");
    expect(plan).not.toMatch(/late_night|home_going|"\/permission"|"\/guest"/);
    expect(plan).toContain('label="Special permission"');
    expect(plan).toContain('router.push("/permissions")');
  });

  it("keeps Home a view with no plan form", () => {
    const home = source("(tabs)/home.tsx");
    expect(home).not.toContain("Plan an outing");
    expect(home).not.toMatch(/Confirm|planOuting|ChoiceField|WhenField/);
    expect(home).toContain("homePlace(result.home)");
    expect(home).toContain("Upcoming outings");
  });

  it("shows a chevron on rows that open another screen", () => {
    expect(source("(tabs)/home.tsx")).toContain('name="chevron-right"');
    const dense = fs.readFileSync(path.resolve(__dirname, "..", "components", "dense-row.tsx"), "utf8");
    expect(dense).toContain('name="chevron-right"');
    const residents = fs.readFileSync(path.resolve(__dirname, "..", "app", "staff", "office", "residents.tsx"), "utf8");
    expect(residents).toMatch(/<DenseRow[\s\S]*?\bchevron\b/);
  });

  it("does not repeat a request action in the empty state", () => {
    expect(source("permissions.tsx")).not.toContain("actionLabel");
  });

  it("keeps special permission reachable from Settings as a pushed screen", () => {
    expect(source("(tabs)/settings.tsx")).toContain('router.push("/permissions")');
    expect(fs.existsSync(path.join(RESIDENT, "permissions.tsx"))).toBe(true);
    expect(source("permissions.tsx")).toContain(">Special permission<");
  });
});
