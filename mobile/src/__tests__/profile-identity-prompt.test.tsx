import { describe, expect, it, jest, beforeEach } from "@jest/globals";
import { createElement } from "react";
import TestRenderer, { act } from "react-test-renderer";
import { Text } from "react-native";
import { router } from "expo-router";

import { HallButton } from "@/components/hall-button";
import { IDENTITY_DOCUMENT_REQUIRED_MESSAGE } from "@/identity-document";
import type { ResidentHomeResult } from "@/resident-client";
import ProfileScreen from "@/app/(resident)/profile";

/** The home load the screen calls, set per test. */
const mockLoadResidentHome = jest.fn(
  async (): Promise<ResidentHomeResult> => {
    throw new Error("loadResidentHome not stubbed");
  },
);

jest.mock("expo-router", () => ({
  useFocusEffect: (callback: () => void | (() => void)) => {
    // Run the focus callback on mount, like the screen gaining focus.
    require("react").useEffect(() => callback(), [callback]);
  },
  useNavigation: () => ({}),
  router: { push: jest.fn() },
}));

jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }),
}));

jest.mock("@/session", () => ({
  useSession: () => ({ loadResidentHome: mockLoadResidentHome }),
}));

jest.mock("react-native-reanimated", () => {
  const { View } = require("react-native");
  return {
    __esModule: true,
    default: { View },
    Easing: { out: (fn: (value: number) => number) => fn, cubic: (value: number) => value },
    ReduceMotion: { System: "system" },
    useAnimatedStyle: (fn: () => object) => fn(),
    useReducedMotion: () => false,
    useSharedValue: (initial: number) => ({ value: initial }),
    withTiming: (toValue: number) => toValue,
  };
});

function textsOf(renderer: TestRenderer.ReactTestRenderer): string[] {
  return renderer.root.findAllByType(Text).map((node) => {
    const children = node.props.children;
    return Array.isArray(children) ? children.join("") : String(children ?? "");
  });
}

async function renderProfile(): Promise<TestRenderer.ReactTestRenderer> {
  let renderer: TestRenderer.ReactTestRenderer;
  await act(async () => {
    renderer = TestRenderer.create(createElement(ProfileScreen));
  });
  // Let the load the focus effect started finish, then apply its state.
  await act(async () => {});
  return renderer!;
}

describe("Profile with no identity document", () => {
  beforeEach(() => {
    (router.push as jest.Mock).mockClear();
    mockLoadResidentHome.mockReset();
  });

  it("shows the upload prompt, not the generic dead-end retry", async () => {
    mockLoadResidentHome.mockResolvedValue({
      error: "Upload an identity document before using the hall.",
      code: "identity_document_required",
    });
    const renderer = await renderProfile();
    const texts = textsOf(renderer);
    expect(texts).toContain(IDENTITY_DOCUMENT_REQUIRED_MESSAGE);
    expect(texts).not.toContain("Your profile could not be loaded");
    expect(texts).not.toContain("Try again");
  });

  it("takes her to the upload screen from the Upload button", async () => {
    mockLoadResidentHome.mockResolvedValue({
      error: "Upload an identity document before using the hall.",
      code: "identity_document_required",
    });
    const renderer = await renderProfile();
    const button = renderer.root
      .findAllByType(HallButton)
      .find((node) => node.props.label === "Upload student ID");
    expect(button).toBeDefined();
    await act(async () => {
      button!.props.onPress();
    });
    expect(router.push).toHaveBeenCalledWith("/identity-document");
  });

  it("still shows the generic message and a retry for any other failure", async () => {
    mockLoadResidentHome.mockResolvedValue({
      error: "The hall could not be reached. Try again.",
      code: null,
    });
    const renderer = await renderProfile();
    const texts = textsOf(renderer);
    expect(texts).toContain("Your profile could not be loaded");
    expect(texts).toContain("Try again");
    expect(texts).not.toContain(IDENTITY_DOCUMENT_REQUIRED_MESSAGE);
  });

  it("loads her profile once the home call succeeds", async () => {
    mockLoadResidentHome.mockResolvedValue({
      error: null,
      home: {
        fullName: "Zoya Parveen",
        enrolment: "GP6857",
        course: "BA LLB",
        hallName: "Begum Sultan Jahan Hall",
        blockName: "Block B",
        roomLabel: "B-204",
        out: false,
        permissionsRequested: 0,
        permissionsRejected: 0,
        ordinaryReturns: 0,
        lateNightReturns: 0,
        homeGoingReturns: 0,
        guestStays: 0,
        windowOpen: true,
        ordinaryHours: {
          summerOutingStart: "06:30",
          summerOutingEnd: "18:30",
          winterOutingStart: "06:30",
          winterOutingEnd: "17:30",
          summerSeasonStart: "04-01",
          winterSeasonStart: "10-01",
        },
        upcoming: [],
        notificationsUnread: 0,
        currentOuting: null,
        approvedPermissions: [],
      },
    });
    const renderer = await renderProfile();
    const texts = textsOf(renderer);
    expect(texts).toContain("Zoya Parveen");
    expect(texts).toContain("GP6857");
    expect(texts).not.toContain("Your profile could not be loaded");
  });
});
