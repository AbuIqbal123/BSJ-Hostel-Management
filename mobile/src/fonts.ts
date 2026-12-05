import { SourceSans3_400Regular } from "@expo-google-fonts/source-sans-3/400Regular";
import { SourceSans3_600SemiBold } from "@expo-google-fonts/source-sans-3/600SemiBold";
import { SourceSerif4_600SemiBold } from "@expo-google-fonts/source-serif-4/600SemiBold";
import { IBMPlexMono_500Medium } from "@expo-google-fonts/ibm-plex-mono/500Medium";

/**
 * The only fonts the app ships. Each weight is imported from its own
 * directory, not from the package root: the root index requires every
 * weight, and Metro bundles all of them (15 MB of TTFs for 4 used weights).
 */
export const hallFonts = {
  SourceSans3_400Regular,
  SourceSans3_600SemiBold,
  SourceSerif4_600SemiBold,
  IBMPlexMono_500Medium,
} as const;

export type HallFontFamily = keyof typeof hallFonts;
