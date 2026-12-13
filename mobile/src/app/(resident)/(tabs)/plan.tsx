import { useCallback, useEffect, useRef, useState } from "react";
import { router, useFocusEffect } from "expo-router";
import { BackHandler, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { ChoiceField, dismissOpenChoice } from "@/components/choice-field";
import { HallButton } from "@/components/hall-button";
import { SettingsRow } from "@/components/settings-row";
import { TextField } from "@/components/text-field";
import { useButtonFeedback } from "@/button-feedback";
import { utcInstant } from "@/format-when";
import { WhenField, leaveNote, notBefore, returnNote } from "@/outing-when";
import { useSession, type DestinationItem } from "@/session";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

function confirmLabel(phase: "idle" | "busy" | "done"): string {
  if (phase === "busy") {
    return "Confirming";
  }
  if (phase === "done") {
    return "Outing planned";
  }
  return "Confirm";
}

/** Plan an ordinary outing. Late-night, home going and guests are under Special permission. */
export default function PlanOutingScreen() {
  const colors = useHallColors();
  const insets = useSafeAreaInsets();
  const { loadDestinations, planOuting } = useSession();
  const [places, setPlaces] = useState<DestinationItem[] | null>(null);
  const [destinationId, setDestinationId] = useState<string | null>(null);
  const [leaveAt, setLeaveAt] = useState<Date | null>(null);
  const [backBy, setBackBy] = useState<Date | null>(null);
  const [where, setWhere] = useState("");
  const [error, setError] = useState<string | null>(null);
  const confirm = useButtonFeedback();
  const pending = useRef(false);
  const alive = useRef(true);
  const holdConfirm = useRef(0);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  useEffect(() => {
    const subscription = BackHandler.addEventListener("hardwareBackPress", () => dismissOpenChoice());
    return () => subscription.remove();
  }, []);

  useFocusEffect(
    useCallback(() => {
      if (places) {
        return;
      }
      let active = true;
      void loadDestinations().then((result) => {
        if (!active) {
          return;
        }
        if (result.error !== null) {
          setError(result.error);
          return;
        }
        setError(null);
        setPlaces(result.items);
      });
      return () => {
        active = false;
      };
    }, [loadDestinations, places]),
  );

  const chosen = places?.find((item) => item.id === destinationId) ?? null;
  const other = chosen?.other ?? false;
  const whereReady = !other || where.trim().length > 0;
  const leaveProblem = leaveNote(leaveAt);
  const returnProblem = returnNote(leaveAt, backBy);
  const planReady =
    destinationId !== null &&
    leaveAt !== null &&
    backBy !== null &&
    whereReady &&
    leaveProblem === null &&
    returnProblem === null;

  const holdPlan = useCallback(() => {
    holdConfirm.current = Date.now() + 700;
  }, []);

  const submit = useCallback(async () => {
    if (Date.now() < holdConfirm.current) {
      return;
    }
    if (pending.current || confirm.held || !planReady || !destinationId || !leaveAt || !backBy) {
      return;
    }
    pending.current = true;
    confirm.markBusy();
    const message = await planOuting({
      destination_id: destinationId,
      starts_at: utcInstant(leaveAt),
      expected_return_at: utcInstant(backBy),
      ...(other ? { destination_text: where.trim() } : {}),
    });
    if (!alive.current) {
      return;
    }
    if (message) {
      pending.current = false;
      confirm.markFailure();
      setError(message);
      return;
    }
    setError(null);
    confirm.markSuccess(() => {
      pending.current = false;
      if (!alive.current) {
        return;
      }
      setDestinationId(null);
      setLeaveAt(null);
      setBackBy(null);
      setWhere("");
      router.navigate("/home");
    });
  }, [backBy, confirm, destinationId, leaveAt, other, planOuting, planReady, where]);

  return (
    <ScrollView
      style={[styles.screen, { backgroundColor: colors.paper }]}
      contentContainerStyle={[
        styles.content,
        { paddingTop: insets.top + 28, paddingBottom: insets.bottom + 28 },
      ]}
      keyboardShouldPersistTaps="handled"
      keyboardDismissMode="interactive"
      showsVerticalScrollIndicator={false}
    >
      <Pressable style={styles.dismiss} onPress={dismissOpenChoice}>
        <Text style={[text.hallName, styles.title, { color: colors.ink }]}>Plan an outing</Text>
        {places ? (
          <View style={styles.fields} pointerEvents={confirm.succeeded ? "none" : "auto"}>
            <ChoiceField
              label="Place"
              valueLabel={chosen?.name ?? null}
              items={places.map((item) => ({ id: item.id, label: item.name }))}
              selectedId={destinationId}
              onPick={(id) => {
                setDestinationId(id);
                if (!places.find((item) => item.id === id)?.other) {
                  setWhere("");
                }
                setError(null);
              }}
              colors={colors}
              note={null}
              placeholder="Choose a place"
            />
            {other ? (
              <TextField
                label="Where"
                value={where}
                onChangeText={(value) => {
                  setWhere(value);
                  setError(null);
                }}
                autoCapitalize="sentences"
                autoComplete="off"
                returnKeyType="go"
                onSubmitEditing={() => {
                  void submit();
                }}
              />
            ) : null}
            <WhenField
              label="Leave at"
              value={leaveAt}
              note={leaveProblem}
              onAdjust={holdPlan}
              onChange={(date) => {
                if (!date) {
                  return;
                }
                setLeaveAt(date);
                setBackBy((current) => notBefore(date, current));
                setError(null);
              }}
            />
            <WhenField
              label="Back by"
              value={backBy}
              kind="return"
              note={returnProblem}
              onAdjust={holdPlan}
              onChange={(date) => {
                setBackBy(date);
                setError(null);
              }}
            />
            <HallButton
              label={confirmLabel(confirm.phase)}
              busy={confirm.busy}
              succeeded={confirm.succeeded}
              disabled={confirm.phase === "idle" && !planReady}
              onPress={() => {
                setTimeout(() => {
                  void submit();
                }, 50);
              }}
            />
          </View>
        ) : null}
        {error ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, styles.note, { color: colors.danger }]}>
            {error}
          </Text>
        ) : null}
        <SettingsRow
          label="Special permission"
          color={colors.ink}
          chevron
          onPress={() => router.push("/permissions")}
        />
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    flexGrow: 1,
    paddingHorizontal: 28,
  },
  dismiss: { flexGrow: 1, gap: 28 },
  title: { textAlign: "left" },
  fields: { gap: 16 },
  note: { textAlign: "center" },
});
