/**
 * Network failure wording. expo-network is the vendor seam for the phone's
 * own network state; everything else reads these messages.
 */

import * as Network from "expo-network";

export const OFFLINE_MESSAGE = "You're offline. Check your connection and try again.";
export const UNREACHABLE_MESSAGE = "The hall could not be reached. Try again.";

export type PhoneNetworkState = {
  isConnected?: boolean | null;
  isInternetReachable?: boolean | null;
};

// Only the connection decides offline. A connected phone that cannot reach
// the internet may still reach the hall, because the dev hall lives on the
// local network. An unknown state reads as the hall being unreachable.
export function messageForNetworkState(state: PhoneNetworkState): string {
  return state.isConnected === false ? OFFLINE_MESSAGE : UNREACHABLE_MESSAGE;
}

// What a failed call should tell the user. A network check that itself
// fails cannot prove the phone is offline.
export async function networkFailureMessage(): Promise<string> {
  try {
    return messageForNetworkState(await Network.getNetworkStateAsync());
  } catch {
    return UNREACHABLE_MESSAGE;
  }
}

// What a catch block should show. A failure that already carries one of the
// two messages keeps it; anything else reads as the hall being unreachable.
export function transportMessage(error: unknown): string {
  if (
    error instanceof Error &&
    (error.message === OFFLINE_MESSAGE || error.message === UNREACHABLE_MESSAGE)
  ) {
    return error.message;
  }
  return UNREACHABLE_MESSAGE;
}
