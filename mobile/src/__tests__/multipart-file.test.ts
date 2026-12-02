import { describe, expect, it, jest } from "@jest/globals";

import { multipartFilePart } from "@/multipart-file";

const SAMPLE_FILE = {
  uri: "file:///var/mobile/Caches/student-id.jpg",
  name: "student-id.jpg",
  type: "image/jpeg",
};

describe("multipartFilePart", () => {
  it("builds an Expo-fetch-compatible part without a legacy uri field", async () => {
    const payload = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10]);
    const readBytes = jest.fn(async (_uri: string) => payload);

    const part = multipartFilePart(SAMPLE_FILE, readBytes) as unknown as {
      name: string;
      type: string;
      bytes: () => Promise<Uint8Array>;
    };

    expect(part.name).toBe(SAMPLE_FILE.name);
    expect(part.type).toBe(SAMPLE_FILE.type);
    expect("uri" in part).toBe(false);
    expect(typeof part.bytes).toBe("function");

    await expect(part.bytes()).resolves.toEqual(payload);
    // Re-reading on a 401 token-refresh retry keeps working without re-picking.
    await expect(part.bytes()).resolves.toEqual(payload);
    expect(readBytes).toHaveBeenCalledTimes(2);
    expect(readBytes).toHaveBeenNthCalledWith(1, SAMPLE_FILE.uri);
    expect(readBytes).toHaveBeenNthCalledWith(2, SAMPLE_FILE.uri);
  });
});
