import { useCallback, useState } from "react";
import { router, useFocusEffect, useNavigation } from "expo-router";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { goBackOr } from "@/back";
import { BackButton } from "@/components/back-button";
import { HallButton } from "@/components/hall-button";
import { IDENTITY_DOCUMENT_REQUIRED_MESSAGE, isIdentityDocumentRequired } from "@/identity-document";
import { type ResidentHome, useSession } from "@/session";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

function Line({ label, value }: { label: string; value: string }) {
  const colors = useHallColors();
  return (
    <View style={styles.line}>
      <Text style={[text.body, { color: colors.inkSoft }]}>{label}</Text>
      <Text selectable style={[text.button, { color: colors.ink }]}>
        {value}
      </Text>
    </View>
  );
}

function Stat({ value, label }: { value: number; label: string }) {
  const colors = useHallColors();
  return (
    <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.line }]}>
      <Text selectable style={[styles.count, { color: colors.ink }]}>
        {value}
      </Text>
      <Text
        numberOfLines={1}
        adjustsFontSizeToFit
        minimumFontScale={0.72}
        style={[text.body, styles.cardLabel, { color: colors.inkSoft }]}
      >
        {label}
      </Text>
    </View>
  );
}

export default function ProfileScreen() {
  const colors = useHallColors();
  const insets = useSafeAreaInsets();
  const navigation = useNavigation();
  const { loadResidentHome } = useSession();
  const [home, setHome] = useState<ResidentHome | null>(null);
  const [failed, setFailed] = useState(false);
  const [failureCode, setFailureCode] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useFocusEffect(
    useCallback(() => {
      let active = true;
      void loadResidentHome().then((result) => {
        if (!active) {
          return;
        }
        if (result.error !== null) {
          setHome(null);
          setFailed(true);
          setFailureCode(result.code);
          return;
        }
        setFailed(false);
        setFailureCode(null);
        setHome(result.home);
      });
      return () => {
        active = false;
      };
    }, [attempt, loadResidentHome]),
  );

  const needsIdentity = isIdentityDocumentRequired(failureCode);

  const back = () => goBackOr(navigation, "/settings");
  const place = [home?.roomLabel, home?.blockName].filter((part) => part && part.length > 0).join(", ");

  return (
    <ScrollView
      style={[styles.screen, { backgroundColor: colors.paper }]}
      contentContainerStyle={[
        styles.content,
        { paddingTop: insets.top + 28, paddingBottom: insets.bottom + 28 },
      ]}
    >
      <BackButton onPress={back} />
      <Text style={[text.hallName, styles.title, { color: colors.ink }]}>Profile</Text>
      {failed ? (
        needsIdentity ? (
          <Text accessibilityLiveRegion="polite" style={[text.body, { color: colors.inkSoft }]}>
            {IDENTITY_DOCUMENT_REQUIRED_MESSAGE}
          </Text>
        ) : (
          <Text accessibilityLiveRegion="polite" style={[text.body, { color: colors.inkSoft }]}>
            Your profile could not be loaded
          </Text>
        )
      ) : home ? (
        <View style={styles.lines}>
          <Text selectable style={[text.name, { color: colors.ink }]}>
            {home.fullName}
          </Text>
          {home.hallName ? <Line label="Hall" value={home.hallName} /> : null}
          {place.length > 0 ? <Line label="Room" value={place} /> : null}
          {home.enrolment ? <Line label="Enrolment" value={home.enrolment} /> : null}
          {home.course ? <Line label="Course" value={home.course} /> : null}
          <View style={styles.stats}>
            <Text style={[text.button, { color: colors.ink }]}>Stats</Text>
            <View style={styles.grid}>
              <Stat value={home.permissionsRequested} label="Permissions requested" />
              <Stat value={home.permissionsRejected} label="Permissions rejected" />
              <Stat value={home.ordinaryReturns} label="Ordinary returns" />
              <Stat value={home.lateNightReturns} label="Late-night returns" />
              <Stat value={home.homeGoingReturns} label="Home-going returns" />
              <Stat value={home.guestStays} label="Guest stays" />
            </View>
          </View>
        </View>
      ) : (
        <Text style={[text.body, { color: colors.inkSoft }]}>Loading your profile</Text>
      )}
      {failed ? (
        needsIdentity ? (
          <HallButton
            kind="primary"
            label="Upload student ID"
            onPress={() => router.push("/identity-document")}
          />
        ) : (
          <HallButton kind="text" label="Try again" onPress={() => setAttempt((value) => value + 1)} />
        )
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    flexGrow: 1,
    paddingHorizontal: 28,
    gap: 28,
  },

  title: { textAlign: "left" },
  lines: { gap: 16 },
  line: { gap: 2 },
  stats: { gap: 12 },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12,
  },
  card: {
    width: "47%",
    flexGrow: 1,
    borderWidth: 1,
    borderRadius: 16,
    borderCurve: "continuous",
    padding: 16,
    gap: 8,
  },
  count: {
    fontFamily: "SourceSerif4_600SemiBold",
    fontSize: 34,
    letterSpacing: -0.4,
    fontVariant: ["tabular-nums"],
  },
  cardLabel: { fontSize: 15, width: "100%" },
});
