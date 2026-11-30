import { beforeEach, describe, expect, it, jest } from "@jest/globals";

const mockGetNetworkState = jest.fn(async () => ({ isConnected: true }));

jest.mock("expo-network", () => ({
  getNetworkStateAsync: () => mockGetNetworkState(),
}));

import {
  OFFLINE_MESSAGE,
  UNREACHABLE_MESSAGE,
  messageForNetworkState,
  networkFailureMessage,
  transportMessage,
} from "@/network-state";

describe("offline and unreachable wording", () => {
  it("uses the agreed words", () => {
    expect(OFFLINE_MESSAGE).toBe("You're offline. Check your connection and try again.");
    expect(UNREACHABLE_MESSAGE).toBe("The hall could not be reached. Try again.");
  });

  it("says offline when the phone has no connection", () => {
    expect(messageForNetworkState({ isConnected: false })).toBe(OFFLINE_MESSAGE);
  });

  it("says the hall could not be reached when the phone is connected", () => {
    expect(messageForNetworkState({ isConnected: true })).toBe(UNREACHABLE_MESSAGE);
  });

  it("says the hall could not be reached when the state is unknown", () => {
    expect(messageForNetworkState({})).toBe(UNREACHABLE_MESSAGE);
    expect(messageForNetworkState({ isConnected: null })).toBe(UNREACHABLE_MESSAGE);
  });

  it("does not call the phone offline for a connected network without internet", () => {
    // The dev hall lives on the local network, so a connected phone that
    // cannot reach the internet may still reach the hall.
    expect(messageForNetworkState({ isConnected: true, isInternetReachable: false })).toBe(
      UNREACHABLE_MESSAGE,
    );
  });
});

describe("networkFailureMessage", () => {
  beforeEach(() => {
    mockGetNetworkState.mockReset();
  });

  it("says offline when the phone has no connection", async () => {
    mockGetNetworkState.mockResolvedValue({ isConnected: false });
    await expect(networkFailureMessage()).resolves.toBe(OFFLINE_MESSAGE);
  });

  it("says the hall could not be reached when the phone is connected", async () => {
    mockGetNetworkState.mockResolvedValue({ isConnected: true });
    await expect(networkFailureMessage()).resolves.toBe(UNREACHABLE_MESSAGE);
  });

  it("says the hall could not be reached when the network check itself fails", async () => {
    mockGetNetworkState.mockRejectedValue(new Error("no network info"));
    await expect(networkFailureMessage()).resolves.toBe(UNREACHABLE_MESSAGE);
  });
});

describe("transportMessage", () => {
  it("keeps the offline message a failed call already carried", () => {
    expect(transportMessage(new Error(OFFLINE_MESSAGE))).toBe(OFFLINE_MESSAGE);
  });

  it("keeps the unreachable message a failed call already carried", () => {
    expect(transportMessage(new Error(UNREACHABLE_MESSAGE))).toBe(UNREACHABLE_MESSAGE);
  });

  it("falls back to unreachable for any other failure", () => {
    expect(transportMessage(new Error("Network request failed"))).toBe(UNREACHABLE_MESSAGE);
    expect(transportMessage(new Error("boom"))).toBe(UNREACHABLE_MESSAGE);
    expect(transportMessage("offline")).toBe(UNREACHABLE_MESSAGE);
    expect(transportMessage(null)).toBe(UNREACHABLE_MESSAGE);
  });
});
