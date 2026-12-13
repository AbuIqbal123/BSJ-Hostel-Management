import { useCallback, useEffect, useRef, useState } from "react";
import Feather from "@expo/vector-icons/Feather";
import { router, useFocusEffect } from "expo-router";
import { AppState, InteractionManager, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import Animated, { FadeIn, FadeOut, LinearTransition, ReduceMotion } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Bell } from "@/components/bell";
import { HallButton } from "@/components/hall-button";
import { ListError } from "@/components/list-state";
import { formatWhenParts, hallNow } from "@/format-when";
import { onHallRefresh } from "@/hall-refresh";
import { IDENTITY_DOCUMENT_REQUIRED_MESSAGE, isIdentityDocumentRequired } from "@/identity-document";
import { setBadge } from "@/push";
import { homePlace } from "@/resident-client";
import { syncResidentReminders } from "@/return-reminders";
import { welcomeName } from "@/person-name";
import { outingLocked, takeOutingLeft, useSession, type UpcomingOuting } from "@/session";
import { useHallColors } from "@/theme/colors";
import { EASE_OUT } from "@/theme/motion";
import { text } from "@/theme/text";
import { hallDay } from "@/outing-when";

const ROW_ENTER = FadeIn.duration(180).easing(EASE_OUT).reduceMotion(ReduceMotion.System);
const ROW_EXIT = FadeOut.duration(160).easing(EASE_OUT).reduceMotion(ReduceMotion.System);
const ROW_MOVE = LinearTransition.duration(220).easing(EASE_OUT).reduceMotion(ReduceMotion.System);
let rowsMayEnter = false;

function OutingFrame({ item }: { item: UpcomingOuting }) {
  const entering = useRef(rowsMayEnter ? ROW_ENTER : undefined);
  return (
    <Animated.View
      collapsable={false}
      entering={entering.current}
      exiting={ROW_EXIT}
      layout={ROW_MOVE}
    >
      <OutingRow item={item} />
    </Animated.View>
  );
}

function outingWhen(item: UpcomingOuting): { day: string; span: string } {
  const back = formatWhenParts(item.expectedReturnAt);
  const leave = item.startsAt ? formatWhenParts(item.startsAt) : null;
  if (!back) {
    return { day: item.expectedReturnAt, span: "" };
  }
  if (!leave) {
    return { day: back.day, span: `Back ${back.clock}` };
  }
  if (leave.day === back.day) {
    return { day: leave.day, span: `${leave.clock} to ${back.clock}` };
  }
  return { day: leave.day, span: `${leave.clock} to ${back.clock}, ${back.day}` };
}

function leaveIsToday(item: UpcomingOuting): boolean {
  if (!item.startsAt) {
    return false;
  }
  const leave = new Date(item.startsAt);
  if (Number.isNaN(leave.getTime())) {
    return false;
  }
  return hallDay(leave) === hallDay(hallNow());
}

function OutingRow({ item }: { item: UpcomingOuting }) {
  const colors = useHallColors();
  const when = outingWhen(item);
  const editable = item.canModify && !outingLocked(item.id);
  const lines = (
    <View style={styles.rowTop}>
      <View style={styles.rowLines}>
        <Text style={[styles.place, { color: colors.ink }]}>{item.place}</Text>
        <Text style={[text.body, { color: colors.inkSoft }]}>{when.day}</Text>
        {when.span ? <Text style={[text.mono, { color: colors.ink }]}>{when.span}</Text> : null}
      </View>
      {editable ? <Feather name="chevron-right" size={18} color={colors.inkFaint} /> : null}
    </View>
  );
  const shell = [styles.outing, { backgroundColor: colors.surface, borderColor: colors.line }];
  if (!editable) {
    return <View style={shell}>{lines}</View>;
  }
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${item.place}. ${when.day}. ${when.span}`}
      style={shell}
      onPress={() => {
        router.push({
          pathname: "/edit-outing",
          params: {
            outing: item.id,
            place: item.place,
            startsAt: item.startsAt ?? "",
            expectedReturnAt: item.expectedReturnAt,
          },
        });
      }}
    >
      {lines}
    </Pressable>
  );
}

export default function HomeScreen() {
  const colors = useHallColors();
  const insets = useSafeAreaInsets();
  const { user, loadResidentHome } = useSession();
  const [fullName, setFullName] = useState<string | null>(null);
  const [place, setPlace] = useState<string | null>(null);
  const [out, setOut] = useState(false);
  const [upcoming, setUpcoming] = useState<UpcomingOuting[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [notificationsUnread, setNotificationsUnread] = useState(0);
  const [homeError, setHomeError] = useState<string | null>(null);
  const [homeErrorCode, setHomeErrorCode] = useState<string | null>(null);

  const refresh = useCallback(() => {
    let active = true;
    const left = takeOutingLeft();
    if (left) {
      setUpcoming((items) => items.filter((item) => item.id !== left));
    }
    void loadResidentHome().then((result) => {
      if (!active) {
        return;
      }
      if (result.error !== null) {
        setHomeError(result.error);
        setHomeErrorCode(result.code);
        setLoaded(true);
        return;
      }
      setHomeError(null);
      setHomeErrorCode(null);
      setFullName(result.home.fullName);
      setPlace(homePlace(result.home));
      setOut(result.home.out);
      setUpcoming(result.home.upcoming);
      setNotificationsUnread(result.home.notificationsUnread);
      setBadge(result.home.notificationsUnread);
      syncResidentReminders(result.home);
      setLoaded(true);
    });
    return () => {
      active = false;
    };
  }, [loadResidentHome]);

  useEffect(() => {
    let stop = () => {};
    const run = () => {
      stop();
      stop = refresh();
    };
    const app = AppState.addEventListener("change", (state) => {
      if (state === "active") {
        run();
      }
    });
    const off = onHallRefresh(run);
    return () => {
      app.remove();
      off();
      stop();
    };
  }, [refresh]);

  const opened = useRef(false);

  useFocusEffect(
    useCallback(() => {
      if (!opened.current) {
        opened.current = true;
        return refresh();
      }
      let stop = () => {};
      const task = InteractionManager.runAfterInteractions(() => {
        stop = refresh();
      });
      return () => {
        task.cancel();
        stop();
      };
    }, [refresh]),
  );

  useEffect(() => {
    if (loaded) {
      rowsMayEnter = true;
    }
  }, [loaded]);

  const today = upcoming.filter(leaveIsToday);
  const later = upcoming.filter((item) => !leaveIsToday(item));

  if (!user) {
    return null;
  }

  const rows = (items: UpcomingOuting[]) =>
    items.map((item) => <OutingFrame key={item.id} item={item} />);

  return (
    <ScrollView
      style={[styles.screen, { backgroundColor: colors.paper }]}
      contentContainerStyle={[
        styles.content,
        { paddingTop: insets.top + 28, paddingBottom: insets.bottom + 28 },
      ]}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.block}>
        <View style={styles.identity}>
          <View style={styles.welcomeRow}>
            <Text selectable numberOfLines={1} style={[text.hallName, styles.title, { color: colors.ink }]}>
              {`Welcome, ${welcomeName(fullName ?? user.full_name)}`}
            </Text>
            <Bell count={notificationsUnread} href="/notifications" />
          </View>
          {place ? (
            <Text selectable style={[text.body, { color: colors.inkSoft }]}>
              {place}
            </Text>
          ) : null}
        </View>
        {homeError ? (
          isIdentityDocumentRequired(homeErrorCode) ? (
            <View style={styles.identity}>
              <Text accessibilityLiveRegion="polite" style={[text.body, { color: colors.inkSoft }]}>
                {IDENTITY_DOCUMENT_REQUIRED_MESSAGE}
              </Text>
              <HallButton
                kind="secondary"
                label="Upload student ID"
                onPress={() => router.push("/identity-document")}
              />
            </View>
          ) : (
            <ListError message={homeError} onRetry={() => { refresh(); }} />
          )
        ) : null}
        {loaded && out ? (
          <Text style={[text.body, { color: colors.ink }]}>You are out</Text>
        ) : null}
        {today.length > 0 || later.length > 0 ? (
          <Animated.View
            collapsable={false}
            layout={ROW_MOVE}
            exiting={ROW_EXIT}
            style={[styles.upcoming, { borderTopColor: colors.line }]}
          >
            <Text style={[text.button, { color: colors.ink }]}>Upcoming outings</Text>
            <Animated.View style={styles.list} layout={ROW_MOVE}>
              {today.length > 0 && later.length > 0 ? (
                <Animated.Text
                  exiting={ROW_EXIT}
                  layout={ROW_MOVE}
                  style={[text.label, { color: colors.inkSoft }]}
                >
                  Today
                </Animated.Text>
              ) : null}
              {rows(today)}
              {today.length > 0 && later.length > 0 ? (
                <Animated.Text
                  exiting={ROW_EXIT}
                  layout={ROW_MOVE}
                  style={[text.label, { color: colors.inkSoft }]}
                >
                  Later
                </Animated.Text>
              ) : null}
              {rows(later)}
            </Animated.View>
          </Animated.View>
        ) : loaded && !homeError ? (
          <View style={[styles.upcoming, { borderTopColor: colors.line }]}>
            <Text style={[text.body, { color: colors.inkSoft }]}>No upcoming outings</Text>
          </View>
        ) : null}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    flexGrow: 1,
    paddingHorizontal: 28,
  },
  block: { gap: 28 },
  identity: { gap: 16 },
  welcomeRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
  },
  title: { flex: 1, textAlign: "left" },
  upcoming: {
    borderTopWidth: StyleSheet.hairlineWidth,
    paddingTop: 24,
    gap: 13,
  },
  list: { gap: 12 },
  outing: {
    borderWidth: 1,
    borderRadius: 12,
    borderCurve: "continuous",
    paddingHorizontal: 13,
    paddingVertical: 12,
  },
  rowTop: { flexDirection: "row", alignItems: "center", gap: 12 },
  rowLines: { flex: 1, gap: 4 },
  place: {
    fontFamily: "SourceSerif4_600SemiBold",
    fontSize: 17,
    letterSpacing: -0.2,
  },
});
