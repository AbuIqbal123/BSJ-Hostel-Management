import { describe, expect, it, jest } from "@jest/globals";
import { Alert, Platform } from "react-native";

import { offerDocumentSource } from "@/offer-document-source";

describe("offer document source", () => {
  it("keeps the Android alert to three actions and dismissable cancel", () => {
    const alert = jest.spyOn(Alert, "alert").mockImplementation(() => undefined);
    const ios = Platform.OS;
    Object.defineProperty(Platform, "OS", { configurable: true, get: () => "android" });

    offerDocumentSource({
      takePhoto: () => undefined,
      choosePhoto: () => undefined,
      chooseFile: () => undefined,
    });

    expect(alert).toHaveBeenCalledTimes(1);
    const [, , buttons, options] = alert.mock.calls[0]!;
    expect(buttons).toHaveLength(3);
    expect(buttons?.map((button) => button.text)).toEqual([
      "Take a photo",
      "Choose a photo",
      "Choose a file",
    ]);
    expect(options).toEqual({ cancelable: true });

    Object.defineProperty(Platform, "OS", { configurable: true, get: () => ios });
    alert.mockRestore();
  });
});
