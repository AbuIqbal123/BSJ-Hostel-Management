import { describe, expect, it, jest, beforeEach } from "@jest/globals";
import { createElement } from "react";
import TestRenderer, { act } from "react-test-renderer";
import { Text } from "react-native";

import type { ResidentHomeResult } from "@/resident-client";
import type { UpcomingOuting } from "@/session";
import HomeScreen from "@/app/(resident)/(tabs)/home";

const mockLoadResidentHome = jest.fn(
  async (): Promise<ResidentHomeResult> => {
    throw new Error("loadResidentHome not stubbed");
  },
);

jest.mock("expo-router", () => ({
  useFocusEffect: (callback: () => void | (() => void)) => {
    require("react").useEffect(() => callback(), [callback]);
  },
  router: { push: jest.fn() },
}));

jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }),
}));

jest.mock("@/session", () => ({
  useSession: () => ({
    user: { full_name: "Aisha Khan", role: "resident" },
    loadResidentHome: mockLoadResidentHome,
  }),
  outingLocked: () => false,
  takeOutingLeft: () => null,
}));

jest.mock("@/components/bell", () => ({ Bell: () => null }));
jest.mock("@/push", () => ({ setBadge: jest.fn() }));
jest.mock("@/return-reminders", () => ({ syncResidentReminders: jest.fn() }));
jest.mock("@/hall-refresh", () => ({ onHallRefresh: () => () => {} }));

jest.mock("react-native-reanimated", () => {
  const { View, Text: RNText } = require("react-native");
  return {
    __esModule: true,
    default: { View, Text: RNText },
    FadeIn: { duration: () => ({ easing: () => ({ reduceMotion: () => undefined }) }) },
    FadeOut: { duration: () => ({ easing: () => ({ reduceMotion: () => undefined }) }) },
    LinearTransition: { duration: () => ({ easing: () => ({ reduceMotion: () => undefined }) }) },
    ReduceMotion: { System: "system" },
    Easing: { bezier: () => (value: number) => value },
  };
});

function home(upcoming: UpcomingOuting[]): ResidentHomeResult {
  return {
    error: null,
    home: {
      fullName: "Aisha Khan",
      enrolment: "24-GLLB-118",
      course: "BA LLB",
      hallName: "Begum Sultan Jahan Hall",
      blockName: "Block A",
      roomLabel: "A-1",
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
      upcoming,
      notificationsUnread: 0,
      currentOuting: null,
      approvedPermissions: [],
    },
  };
}

function textsOf(renderer: TestRenderer.ReactTestRenderer): string[] {
  return renderer.root.findAllByType(Text).map((node) => {
    const children = node.props.children;
    return Array.isArray(children) ? children.join("") : String(children ?? "");
  });
}

async function renderHome(): Promise<string[]> {
  let renderer: TestRenderer.ReactTestRenderer;
  await act(async () => {
    renderer = TestRenderer.create(createElement(HomeScreen));
  });
  await act(async () => {});
  return textsOf(renderer!);
}

describe("Home with no upcoming outings", () => {
  beforeEach(() => {
    mockLoadResidentHome.mockReset();
  });

  it("shows one quiet line when there are no upcoming outings", async () => {
    mockLoadResidentHome.mockResolvedValue(home([]));
    const texts = await renderHome();
    expect(texts.filter((line) => line === "No upcoming outings")).toHaveLength(1);
    expect(texts).not.toContain("Upcoming outings");
  });

  it("does not show it when an upcoming outing exists", async () => {
    mockLoadResidentHome.mockResolvedValue(
      home([
        {
          id: "outing-1",
          place: "Maulana Azad Library",
          startsAt: "2026-12-14T05:00:00Z",
          expectedReturnAt: "2026-12-14T10:00:00Z",
          canModify: true,
        },
      ]),
    );
    const texts = await renderHome();
    expect(texts).toContain("Upcoming outings");
    expect(texts).toContain("Maulana Azad Library");
    expect(texts).not.toContain("No upcoming outings");
  });
});
