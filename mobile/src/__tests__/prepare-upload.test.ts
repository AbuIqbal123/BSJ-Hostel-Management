import { describe, expect, it, jest } from "@jest/globals";
import { Image } from "react-native";

import { MAX_EVIDENCE_BYTES, PDF_TOO_LARGE } from "@/payment-file";
import {
  MAX_EDGE,
  QUALITY_FLOOR,
  QUALITY_START,
  TARGET_UPLOAD_BYTES,
  cacheFileName,
  qualitySteps,
  readImageSize,
  uploadDecision,
} from "@/prepare-upload";

describe("prepare upload", () => {
  it("gives each prepared file a distinct cache name so a replace refreshes the preview", () => {
    expect(cacheFileName("receipt.jpg", 1000, 0.1)).not.toBe(cacheFileName("receipt.jpg", 2000, 0.2));
    expect(cacheFileName("receipt.jpg", 1000, 0.1)).toMatch(/receipt\.jpg$/);
    expect(cacheFileName("desk.pdf", 1000, 0.1)).toMatch(/desk\.pdf$/);
  });

  it("aims under 1.5 MiB and starts at quality 0.8 with a readable floor", () => {
    expect(TARGET_UPLOAD_BYTES).toBe(Math.floor(1.5 * 1024 * 1024));
    expect(TARGET_UPLOAD_BYTES).toBeLessThan(MAX_EVIDENCE_BYTES);
    const steps = qualitySteps();
    expect(steps[0]).toBe(QUALITY_START);
    expect(steps[0]).toBe(0.8);
    expect(steps[steps.length - 1]).toBe(QUALITY_FLOOR);
    expect(QUALITY_FLOOR).toBeGreaterThanOrEqual(0.4);
    expect(steps.every((quality, index) => index === 0 || quality < steps[index - 1]!)).toBe(true);
    expect(steps.every((quality) => quality >= QUALITY_FLOOR && quality <= 0.8)).toBe(true);
  });

  it("turns HEIC, HEIF, and PNG into a JPEG whose long side is at most 2000", () => {
    for (const kind of ["convert", "png", "jpeg"] as const) {
      const plan = uploadDecision(kind, 4032, 3024);
      expect(plan).toEqual({
        action: "jpeg",
        width: 2000,
        height: 1500,
        qualities: qualitySteps(),
      });
    }
    const small = uploadDecision("png", 800, 600);
    expect(small).toEqual({ action: "jpeg", width: 800, height: 600, qualities: qualitySteps() });
    expect(MAX_EDGE).toBe(2000);
    if (small.action === "jpeg") {
      expect(Math.max(small.width, small.height)).toBeLessThanOrEqual(MAX_EDGE);
    }
  });

  it("keeps a PDF as a PDF and refuses one over the server limit", () => {
    expect(uploadDecision("pdf", 0, 0)).toEqual({ action: "pdf" });
    expect(uploadDecision("unsupported", 100, 100)).toEqual({
      action: "refuse",
      message: "Choose a photo or a PDF",
    });
    expect(uploadDecision("jpeg", 0, 0)).toEqual({
      action: "refuse",
      message: "That photo could not be read",
    });
    expect(PDF_TOO_LARGE).toBe(
      "That file is too large. Take a photo of the receipt instead or choose a smaller PDF.",
    );
  });

  it("reads size for a file-picker JPEG so prepareUpload does not refuse 0x0", async () => {
    const getSize = jest.spyOn(Image, "getSize").mockImplementation((uri, success) => {
      expect(uri).toBe("file:///cache/picked.jpg");
      success(1200, 900);
    });
    await expect(readImageSize("file:///cache/picked.jpg")).resolves.toEqual({
      width: 1200,
      height: 900,
    });
    expect(uploadDecision("jpeg", 1200, 900).action).toBe("jpeg");
    getSize.mockRestore();
  });

  it("refuses only when image size cannot be read", async () => {
    const getSize = jest.spyOn(Image, "getSize").mockImplementation((_uri, _success, failure) => {
      failure?.(new Error("unreadable"));
    });
    await expect(readImageSize("file:///missing.jpg")).resolves.toBeNull();
    getSize.mockRestore();
  });
});
