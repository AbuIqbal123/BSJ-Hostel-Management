import { describe, expect, it } from "@jest/globals";

import { hallFonts } from "@/fonts";

describe("hallFonts", () => {
  it("ships exactly the four font weights the app uses", () => {
    expect(Object.keys(hallFonts).sort()).toEqual([
      "IBMPlexMono_500Medium",
      "SourceSans3_400Regular",
      "SourceSans3_600SemiBold",
      "SourceSerif4_600SemiBold",
    ]);
  });

  it("has a font asset for every family", () => {
    for (const family of Object.keys(hallFonts)) {
      expect(hallFonts[family as keyof typeof hallFonts]).toBeDefined();
    }
  });
});
