import { describe, expect, it } from "@jest/globals";

import { hallFailure } from "@/hall-http";

describe("hallFailure", () => {
  it("keeps the hall's error code with the message", async () => {
    const response = new Response(
      JSON.stringify({
        error: {
          code: "identity_document_required",
          message: "Upload an identity document before using the hall.",
        },
      }),
      { status: 403 },
    );
    expect(await hallFailure(response)).toEqual({
      code: "identity_document_required",
      message: "Upload an identity document before using the hall",
    });
  });

  it("has no code when the body carries none", async () => {
    const response = new Response("not json", { status: 500 });
    const failure = await hallFailure(response);
    expect(failure.code).toBeNull();
    expect(failure.message).toBe("The hall could not be reached. Try again.");
  });
});
