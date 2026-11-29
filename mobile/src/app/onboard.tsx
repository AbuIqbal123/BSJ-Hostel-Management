import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { router, useNavigation } from "expo-router";
import { usePreventRemove } from "expo-router/react-navigation";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Gesture, GestureDetector } from "react-native-gesture-handler";
import {
  Animated,
  BackHandler,
  Easing,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  type LayoutChangeEvent,
} from "react-native";

import { BackButton } from "@/components/back-button";
import { ChoiceField, dismissOpenChoice } from "@/components/choice-field";
import { HallButton } from "@/components/hall-button";
import { TextField } from "@/components/text-field";
import {
  ONBOARD_COURSES as COURSES,
  isOnboardCourse as isCourse,
  onboardDigits as digits,
  onboardE164 as e164,
  onboardEnrolmentError as enrolmentError,
  onboardFailingPasswordRule as failingPasswordRule,
  onboardPersonError as personError,
  onboardPhoneError as phoneError,
} from "@/onboard-form";
import {
  IDENTITY_KINDS,
  identityKindLabel,
  uploadOwnIdentityDocument,
  type IdentityKind,
} from "@/identity-document";
import { passwordRulesMet } from "@/password-rules";
import { identityStepError, signupRecovery } from "@/onboard-room";
import { pickCameraPhoto, pickLibraryPhoto, pickPdf } from "@/pick-upload";
import { prepareUpload } from "@/prepare-upload";
import { isRecord } from "@/json";
import { ignore } from "@/safe";
import { errorMessage, hallFetch, useSession } from "@/session";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

const STEP_MS = 220;
const PAUSE_MS = 600;
const STEPS = [0, 1, 2, 3];

type RoomOption = {
  id: string;
  label: string;
};

type BlockOption = {
  id: string;
  name: string;
  rooms: RoomOption[];
};

const EMPTY_ROOMS = "No rooms are open";
const HALL_UNREACHABLE = "The hall could not be reached";

function readOptions(value: unknown): BlockOption[] | null {
  if (!Array.isArray(value)) {
    return null;
  }
  const blocks: BlockOption[] = [];
  for (const item of value) {
    if (
      !isRecord(item) ||
      typeof item.id !== "string" ||
      item.id.length === 0 ||
      typeof item.name !== "string" ||
      item.name.length === 0 ||
      !Array.isArray(item.rooms)
    ) {
      return null;
    }
    const rooms: RoomOption[] = [];
    for (const room of item.rooms) {
      if (
        !isRecord(room) ||
        typeof room.id !== "string" ||
        room.id.length === 0 ||
        typeof room.label !== "string" ||
        room.label.length === 0
      ) {
        return null;
      }
      rooms.push({ id: room.id, label: room.label });
    }
    blocks.push({ id: item.id, name: item.name, rooms });
  }
  return blocks;
}

function shown(visible: boolean, message: string | null): string | null {
  return visible ? message : null;
}

function useFieldMessage(): { visible: boolean; reveal: () => void; onEdit: () => void } {
  const [visible, setVisible] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const onEdit = useCallback(() => {
    setVisible(false);
    if (timer.current) {
      clearTimeout(timer.current);
    }
    timer.current = setTimeout(() => {
      timer.current = null;
      setVisible(true);
    }, PAUSE_MS);
  }, []);

  const reveal = useCallback(() => {
    if (timer.current) {
      clearTimeout(timer.current);
      timer.current = null;
    }
    setVisible(true);
  }, []);

  useEffect(
    () => () => {
      if (timer.current) {
        clearTimeout(timer.current);
      }
    },
    [],
  );

  return { visible, reveal, onEdit };
}

function dialCode(ink: string) {
  return (
    <View style={styles.dial}>
      <Text style={styles.flag} accessible={false}>
        🇮🇳
      </Text>
      <Text style={[text.field, { color: ink }]}>+91</Text>
    </View>
  );
}

type HeldIdentity = {
  uri: string;
  name: string;
  type: string;
  preview: boolean;
};

type SignupDraft = {
  step: number;
  fullName: string;
  enrolment: string;
  password: string;
  phone: string;
  identityKind: IdentityKind | null;
  identityNote: string;
  identityFile: HeldIdentity | null;
  guardianName: string;
  guardianPhone: string;
  course: string | null;
  blockId: string | null;
  roomId: string | null;
  blockTouched: boolean;
  accountCreated: boolean;
};

function emptySignupDraft(): SignupDraft {
  return {
    step: 0,
    fullName: "",
    enrolment: "",
    password: "",
    phone: "",
    identityKind: null,
    identityNote: "",
    identityFile: null,
    guardianName: "",
    guardianPhone: "",
    course: null,
    blockId: null,
    roomId: null,
    blockTouched: false,
    accountCreated: false,
  };
}

/** A token for the upload, without storing a session that would leave this screen. */
async function accessToken(
  username: string,
  password: string,
): Promise<{ token: string } | { message: string }> {
  try {
    const response = await hallFetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.trim(), password }),
    });
    if (!response.ok) {
      return { message: await errorMessage(response) };
    }
    const body = (await response.json()) as { access_token?: unknown };
    if (typeof body.access_token !== "string" || body.access_token.length === 0) {
      return { message: HALL_UNREACHABLE };
    }
    return { token: body.access_token };
  } catch {
    return { message: HALL_UNREACHABLE };
  }
}

let signupDraft = emptySignupDraft();

export default function OnboardScreen() {
  const colors = useHallColors();
  const insets = useSafeAreaInsets();
  const navigation = useNavigation();
  const { onboard, checkEnrolment, signIn, user } = useSession();
  const [step, setStep] = useState(signupDraft.step);
  const [entered, setEntered] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enrolmentTaken, setEnrolmentTaken] = useState<string | null>(null);
  const [choiceAttempt, setChoiceAttempt] = useState(false);
  const [fullName, setFullName] = useState(signupDraft.fullName);
  const [enrolment, setEnrolment] = useState(signupDraft.enrolment);
  const [password, setPassword] = useState(signupDraft.password);
  const passwordRef = useRef(signupDraft.password);
  const [phone, setPhone] = useState(signupDraft.phone);
  const [identityKind, setIdentityKind] = useState<IdentityKind | null>(signupDraft.identityKind);
  const [identityNote, setIdentityNote] = useState(signupDraft.identityNote);
  const [identityFile, setIdentityFile] = useState<HeldIdentity | null>(signupDraft.identityFile);
  const [identityIssue, setIdentityIssue] = useState<string | null>(null);
  const [guardianName, setGuardianName] = useState(signupDraft.guardianName);
  const [guardianPhone, setGuardianPhone] = useState(signupDraft.guardianPhone);
  const [course, setCourse] = useState<string | null>(signupDraft.course);
  const [blocks, setBlocks] = useState<BlockOption[]>([]);
  const [listNote, setListNote] = useState<string | null>(null);
  const [roomFull, setRoomFull] = useState<string | null>(null);
  const [blockId, setBlockId] = useState<string | null>(
    signupDraft.blockTouched ? signupDraft.blockId : null,
  );
  const [roomId, setRoomId] = useState<string | null>(
    signupDraft.blockTouched ? signupDraft.roomId : null,
  );
  const [paneWidth, setPaneWidth] = useState(0);
  const offset = useRef(new Animated.Value(0)).current;
  const widthRef = useRef(0);
  const stepRef = useRef(signupDraft.step);
  const furthestRef = useRef(signupDraft.step);
  const showStepRef = useRef<(next: number) => void>(() => {});
  const backLock = useRef(false);
  const blockTouched = useRef(signupDraft.blockTouched);
  const accountCreated = useRef(signupDraft.accountCreated);
  const pending = useRef(false);
  const keepDraft = useRef(true);
  const fullNameField = useFieldMessage();
  const enrolmentField = useFieldMessage();
  const phoneField = useFieldMessage();
  const passwordField = useFieldMessage();
  const guardianNameField = useFieldMessage();
  const guardianPhoneField = useFieldMessage();

  const block = blocks.find((item) => item.id === blockId) ?? null;
  const room = block?.rooms.find((item) => item.id === roomId) ?? null;
  const rooms = block?.rooms ?? [];
  const blockItems = useMemo(
    () => blocks.map((item) => ({ id: item.id, label: item.name })),
    [blocks],
  );
  const courseItems = useMemo(
    () => COURSES.map((label) => ({ id: label, label })),
    [],
  );
  const identityItems = useMemo(
    () => IDENTITY_KINDS.map((item) => ({ id: item.id, label: item.label })),
    [],
  );

  stepRef.current = step;

  useEffect(() => {
    if (!keepDraft.current) {
      return;
    }
    signupDraft = {
      step,
      fullName,
      enrolment,
      password,
      phone,
      identityKind,
      identityNote,
      identityFile,
      guardianName,
      guardianPhone,
      course,
      blockId,
      roomId,
      blockTouched: blockTouched.current,
      accountCreated: accountCreated.current,
    };
  }, [
    blockId,
    course,
    enrolment,
    fullName,
    guardianName,
    guardianPhone,
    identityFile,
    identityKind,
    identityNote,
    password,
    phone,
    roomId,
    step,
  ]);

  const loadOptions = useCallback(async () => {
    try {
      const response = await hallFetch("/api/v1/auth/onboard/options", { method: "GET" });
      if (!response.ok) {
        setBlocks([]);
        setListNote(await errorMessage(response));
        return;
      }
      const parsed = readOptions((await response.json()) as unknown);
      if (!parsed) {
        setBlocks([]);
        setListNote(HALL_UNREACHABLE);
        return;
      }
      setBlocks(parsed);
      setListNote(parsed.length === 0 ? EMPTY_ROOMS : null);
      setRoomId((current) => {
        if (current === null) {
          return current;
        }
        const stillOpen = parsed.some((item) => item.rooms.some((room) => room.id === current));
        return stillOpen ? current : null;
      });
    } catch {
      setBlocks([]);
      setListNote(HALL_UNREACHABLE);
    }
  }, []);

  useEffect(() => {
    void loadOptions();
  }, [loadOptions]);

  const showStep = useCallback(
    (next: number) => {
      if (next === stepRef.current || next < 0 || next > 2) {
        return;
      }
      stepRef.current = next;
      if (next > furthestRef.current) {
        furthestRef.current = next;
      }
      setStep(next);
      setError(null);
      const width = widthRef.current;
      if (width <= 0) {
        return;
      }
      Animated.timing(offset, {
        toValue: -next * width,
        duration: STEP_MS,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: true,
      }).start();
    },
    [offset],
  );
  showStepRef.current = showStep;

  useEffect(() => {
    const subscription = BackHandler.addEventListener("hardwareBackPress", () => dismissOpenChoice());
    return () => subscription.remove();
  }, []);

  usePreventRemove(step > 0 && !entered && !user, () => {
    if (dismissOpenChoice()) {
      return;
    }
    if (backLock.current) {
      return;
    }
    backLock.current = true;
    showStepRef.current(stepRef.current - 1);
    requestAnimationFrame(() => {
      backLock.current = false;
    });
  });

  const onViewport = useCallback(
    (event: LayoutChangeEvent) => {
      const next = Math.round(event.nativeEvent.layout.width);
      if (next <= 0 || next === widthRef.current) {
        return;
      }
      widthRef.current = next;
      setPaneWidth(next);
      offset.setValue(-stepRef.current * next);
    },
    [offset],
  );

  const chooseBlock = useCallback(
    (id: string) => {
      const item = blocks.find((entry) => entry.id === id);
      if (!item) {
        return;
      }
      blockTouched.current = true;
      if (id !== blockId) {
        setRoomId(null);
      }
      setBlockId(id);
      setRoomFull(null);
      setError(null);
    },
    [blockId, blocks],
  );

  const chooseRoom = useCallback(
    (id: string) => {
      if (!rooms.some((entry) => entry.id === id)) {
        return;
      }
      setRoomId(id);
      setRoomFull(null);
      setError(null);
    },
    [rooms],
  );

  const chooseCourse = useCallback((label: string) => {
    if (!isCourse(label)) {
      return;
    }
    setCourse(label);
    setError(null);
  }, []);

  const chooseKind = useCallback((id: string) => {
    if (id !== "aadhaar" && id !== "student_id" && id !== "passport") {
      return;
    }
    setIdentityKind(id);
    setIdentityIssue(null);
    setError(null);
  }, []);

  const acceptIdentity = useCallback(async (source: Parameters<typeof prepareUpload>[0]) => {
    setBusy(true);
    const prepared = await prepareUpload(source);
    setBusy(false);
    if (!prepared.ok) {
      setError(prepared.message);
      return;
    }
    setIdentityFile({
      uri: prepared.file.uri,
      name: prepared.file.name,
      type: prepared.file.type,
      preview: prepared.file.preview,
    });
    setIdentityIssue(null);
    setError(null);
  }, []);

  const takeIdentity = useCallback(async (picked: Awaited<ReturnType<typeof pickCameraPhoto>>) => {
    if (picked.status === "refused") {
      setError(picked.message);
      return;
    }
    if (picked.status === "picked") {
      await acceptIdentity(picked.source);
    }
  }, [acceptIdentity]);

  const onPhone = useCallback(
    (value: string) => {
      const next = digits(value);
      if (next === phone) {
        return;
      }
      setPhone(next);
      phoneField.onEdit();
      setError(null);
    },
    [phone, phoneField],
  );

  const onPassword = useCallback(
    (value: string) => {
      if (value === passwordRef.current) {
        return;
      }
      passwordRef.current = value;
      setPassword(value);
      passwordField.onEdit();
      setError(null);
    },
    [passwordField],
  );

  const onGuardianPhone = useCallback(
    (value: string) => {
      const next = digits(value);
      if (next === guardianPhone) {
        return;
      }
      setGuardianPhone(next);
      guardianPhoneField.onEdit();
      setError(null);
    },
    [guardianPhone, guardianPhoneField],
  );

  const personInvalid = useCallback(() => {
    return (
      personError(fullName, "Enter your full name") !== null ||
      enrolmentError(enrolment) !== null ||
      phoneError(phone) !== null ||
      !passwordRulesMet(password) ||
      password.length > 200
    );
  }, [enrolment, fullName, password, phone]);

  const contactInvalid = useCallback(() => {
    return (
      personError(guardianName, "Enter the guardian name") !== null ||
      phoneError(guardianPhone) !== null
    );
  }, [guardianName, guardianPhone]);

  const revealPerson = useCallback(() => {
    fullNameField.reveal();
    enrolmentField.reveal();
    phoneField.reveal();
    passwordField.reveal();
  }, [enrolmentField, fullNameField, passwordField, phoneField]);

  const revealContact = useCallback(() => {
    guardianNameField.reveal();
    guardianPhoneField.reveal();
  }, [guardianNameField, guardianPhoneField]);

  const submit = useCallback(async () => {
    if (pending.current) {
      return;
    }
    const selectedBlock = blocks.find((item) => item.id === blockId) ?? null;
    const selectedRoom = selectedBlock?.rooms.find((item) => item.id === roomId) ?? null;
    if (personInvalid()) {
      revealPerson();
      showStep(0);
      return;
    }
    const identityProblem = identityStepError(identityKind, identityFile !== null, identityNote);
    if (identityProblem) {
      setIdentityIssue(identityProblem);
      showStep(1);
      return;
    }
    if (contactInvalid()) {
      revealContact();
      showStep(2);
      return;
    }
    if (!selectedBlock || !selectedRoom || !isCourse(course)) {
      setChoiceAttempt(true);
      return;
    }
    pending.current = true;
    setBusy(true);
    try {
      if (!accountCreated.current) {
        const message = await onboard({
          full_name: fullName,
          enrolment_number: enrolment,
          password,
          phone: e164(phone),
          guardian_name: guardianName,
          guardian_phone: e164(guardianPhone),
          course,
          block_id: selectedBlock.id,
          room_id: selectedRoom.id,
        });
        if (message) {
          const recovery = signupRecovery(message);
          if (recovery?.step === 0) {
            setEnrolmentTaken(message);
            enrolmentField.reveal();
            showStep(0);
            return;
          }
          if (recovery?.refetchRooms) {
            setRoomFull(message);
            showStep(3);
            await loadOptions();
            return;
          }
          setError(message);
          return;
        }
        accountCreated.current = true;
        signupDraft = { ...signupDraft, accountCreated: true };
      }
      if (!identityKind || !identityFile) {
        setIdentityIssue(identityStepError(identityKind, identityFile !== null, identityNote));
        showStep(1);
        return;
      }
      const signed = await accessToken(enrolment, password);
      if (!("token" in signed)) {
        setError(signed.message);
        return;
      }
      const uploaded = await uploadOwnIdentityDocument(
        signed.token,
        identityFile,
        identityKind,
        identityNote,
      );
      if (uploaded) {
        setError(uploaded);
        return;
      }
      const signInError = await signIn(enrolment, password);
      void hallFetch("/api/v1/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${signed.token}` },
      }).then(ignore, ignore);
      if (signInError) {
        setError(signInError);
        return;
      }
      keepDraft.current = false;
      signupDraft = emptySignupDraft();
      setEntered(true);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }, [
    blockId,
    blocks,
    contactInvalid,
    course,
    enrolment,
    fullName,
    guardianName,
    guardianPhone,
    identityFile,
    identityKind,
    identityNote,
    enrolmentField,
    loadOptions,
    onboard,
    password,
    signIn,
    personInvalid,
    phone,
    revealContact,
    revealPerson,
    roomId,
    showStep,
  ]);

  const advance = useCallback(() => {
    if (pending.current) {
      return;
    }
    if (step === 0) {
      revealPerson();
      if (personInvalid()) {
        return;
      }
      pending.current = true;
      setBusy(true);
      void checkEnrolment(enrolment).then((message) => {
        pending.current = false;
        setBusy(false);
        if (message) {
          setEnrolmentTaken(message);
          enrolmentField.reveal();
          return;
        }
        showStep(1);
      });
      return;
    }
    if (step === 1) {
      const problem = identityStepError(identityKind, identityFile !== null, identityNote);
      setIdentityIssue(problem);
      if (problem) {
        return;
      }
      showStep(2);
      return;
    }
    if (step === 2) {
      revealContact();
      if (contactInvalid()) {
        return;
      }
      showStep(3);
    }
  }, [
    checkEnrolment,
    contactInvalid,
    enrolment,
    enrolmentField,
    identityFile,
    identityKind,
    identityNote,
    personInvalid,
    revealContact,
    revealPerson,
    showStep,
    step,
  ]);

  const onStepSwipe = useCallback(
    (translationX: number, translationY: number) => {
      if (Math.abs(translationX) < 48 || Math.abs(translationY) > Math.abs(translationX)) {
        return;
      }
      if (translationX > 0) {
        const previous = stepRef.current - 1;
        if (previous >= 0 && furthestRef.current > previous) {
          showStep(previous);
        }
        return;
      }
      advance();
    },
    [advance, showStep],
  );

  const stepSwipe = useMemo(
    () =>
      Gesture.Pan()
        .runOnJS(true)
        .activeOffsetX([-24, 24])
        .failOffsetY([-16, 16])
        .onEnd((event, success) => {
          if (!success) {
            return;
          }
          onStepSwipe(event.translationX, event.translationY);
        }),
    [onStepSwipe],
  );

  const leave = useCallback(() => {
    if (dismissOpenChoice()) {
      return;
    }
    if (stepRef.current > 0) {
      showStepRef.current(stepRef.current - 1);
      return;
    }
    if (navigation.canGoBack()) {
      navigation.goBack();
      return;
    }
    router.replace("/sign-in");
  }, [navigation]);

  const frame = {
    paddingTop: insets.top + 28,
    paddingBottom: insets.bottom + 28,
  };

  const nameNote = shown(fullNameField.visible, personError(fullName, "Enter your full name"));
  const enrolmentNote =
    enrolmentTaken ?? shown(enrolmentField.visible, enrolmentError(enrolment));
  const passwordNote = shown(
    passwordField.visible,
    password.length > 200 ? "Use 200 characters or fewer" : failingPasswordRule(password),
  );
  const ownPhoneNote = shown(phoneField.visible, phoneError(phone));
  const guardianNameNote = shown(
    guardianNameField.visible,
    personError(guardianName, "Enter the guardian name"),
  );
  const guardianPhoneNote = shown(guardianPhoneField.visible, phoneError(guardianPhone));
  const blockNote = choiceAttempt && block === null ? "Choose a block" : null;
  const roomNote = roomFull ?? (choiceAttempt && room === null ? "Choose a room" : null);
  const courseNote = choiceAttempt && !isCourse(course) ? "Choose a course" : null;
  const action = step < 3 ? "Continue" : "Sign up";

  const person = (
    <View style={styles.fields}>
      <View style={styles.noteBlock}>
        <TextField
          label="Full name"
          value={fullName}
          onChangeText={(value) => {
            setFullName(value);
            fullNameField.onEdit();
            setError(null);
          }}
          autoCapitalize="sentences"
          autoComplete="off"
          returnKeyType="next"
        />
        {nameNote ? <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{nameNote}</Text> : null}
      </View>
      <View style={styles.noteBlock}>
        <TextField
          label="Enrolment number"
          value={enrolment}
          onChangeText={(value) => {
            setEnrolment(value);
            setEnrolmentTaken(null);
            enrolmentField.onEdit();
            setError(null);
          }}
          autoComplete="off"
          returnKeyType="next"
        />
        {enrolmentNote ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{enrolmentNote}</Text>
        ) : null}
      </View>
      <View style={styles.noteBlock}>
        <TextField
          label="Phone"
          value={phone}
          onChangeText={onPhone}
          autoComplete="off"
          keyboardType="number-pad"
          maxLength={10}
          prefix={dialCode(colors.ink)}
          returnKeyType="next"
        />
        {ownPhoneNote ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{ownPhoneNote}</Text>
        ) : null}
      </View>
      <View style={styles.noteBlock}>
        <TextField
          label="Password"
          value={password}
          onChangeText={onPassword}
          secureTextEntry
          autoComplete="password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={advance}
        />
        {passwordNote ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{passwordNote}</Text>
        ) : null}
      </View>
    </View>
  );

  const identity = (
    <View style={styles.fields}>
      <ChoiceField
        label="Document"
        placeholder="Aadhaar, student ID, or passport"
        valueLabel={identityKind ? identityKindLabel(identityKind) : null}
        items={identityItems}
        selectedId={identityKind}
        onPick={chooseKind}
        colors={colors}
        note={identityIssue}
      />
      <HallButton
        kind="text"
        label="Take a photo"
        disabled={busy}
        onPress={() => {
          void pickCameraPhoto("Allow the camera in Settings to photograph your ID").then(takeIdentity);
        }}
      />
      <HallButton
        kind="text"
        label="Choose a photo"
        disabled={busy}
        onPress={() => {
          void pickLibraryPhoto("Allow photos in Settings to choose your ID").then(takeIdentity);
        }}
      />
      <HallButton
        kind="text"
        label="Choose a PDF"
        disabled={busy}
        onPress={() => {
          void pickPdf().then(takeIdentity);
        }}
      />
      {identityFile?.preview ? (
        <Image source={{ uri: identityFile.uri }} style={styles.preview} accessibilityIgnoresInvertColors />
      ) : null}
      {identityFile ? (
        <Text style={[text.field, { color: colors.inkSoft }]}>{identityFile.name}</Text>
      ) : null}
      <TextField
        label="Note"
        value={identityNote}
        onChangeText={(value) => {
          setIdentityNote(value);
          setIdentityIssue(null);
          setError(null);
        }}
        autoComplete="off"
        returnKeyType="go"
        onSubmitEditing={advance}
      />
    </View>
  );

  const contact = (
    <View style={styles.fields}>
      <View style={styles.noteBlock}>
        <TextField
          label="Guardian name"
          value={guardianName}
          onChangeText={(value) => {
            setGuardianName(value);
            guardianNameField.onEdit();
            setError(null);
          }}
          autoCapitalize="sentences"
          autoComplete="off"
          returnKeyType="next"
        />
        {guardianNameNote ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{guardianNameNote}</Text>
        ) : null}
      </View>
      <View style={styles.noteBlock}>
        <TextField
          label="Guardian phone"
          value={guardianPhone}
          onChangeText={onGuardianPhone}
          autoComplete="off"
          keyboardType="number-pad"
          maxLength={10}
          prefix={dialCode(colors.ink)}
          returnKeyType="go"
          onSubmitEditing={advance}
        />
        {guardianPhoneNote ? (
          <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>{guardianPhoneNote}</Text>
        ) : null}
      </View>
    </View>
  );

  const roomStep = (
    <View style={styles.fields}>
      <ChoiceField
        label="Block"
        placeholder="Select your block"
        valueLabel={block?.name ?? null}
        items={blockItems}
        selectedId={blockId}
        onPick={chooseBlock}
        colors={colors}
        hint={listNote}
        note={blockNote}
      />
      <ChoiceField
        label="Room"
        valueLabel={room?.label ?? null}
        items={rooms}
        selectedId={roomId}
        onPick={chooseRoom}
        colors={colors}
        hint={block && rooms.length === 0 ? EMPTY_ROOMS : null}
        note={roomNote}
      />
      <ChoiceField
        label="Course"
        valueLabel={course}
        items={courseItems}
        selectedId={course}
        onPick={chooseCourse}
        colors={colors}
        note={courseNote}
      />
    </View>
  );

  return (
    <ScrollView
      style={[styles.screen, { backgroundColor: colors.paper }]}
      contentContainerStyle={[styles.content, frame]}
      keyboardShouldPersistTaps="handled"
      keyboardDismissMode="interactive"
      showsVerticalScrollIndicator={false}
    >
      <BackButton
        label={step === 0 ? "Sign in" : "Back"}
        accessibilityLabel={step === 0 ? "Back to sign in" : "Back"}
        onPress={leave}
      />
      <Pressable style={styles.dismiss} onPress={dismissOpenChoice}>
      <View style={styles.progress}>
        <View style={styles.track}>
          {STEPS.map((index) => (
            <View
              key={index}
              style={[
                styles.segment,
                { backgroundColor: index < step ? colors.forest : colors.line },
              ]}
            />
          ))}
        </View>
        <View style={styles.hits}>
          {STEPS.map((index) => (
            <Pressable
              key={index}
              style={styles.hit}
              accessibilityRole="button"
              accessibilityLabel={
                index === step ? `Step ${index + 1} of 4, current` : `Step ${index + 1} of 4`
              }
              accessibilityState={{ selected: index === step }}
              onPress={() => {
                if (index < step) {
                  showStep(index);
                }
              }}
            />
          ))}
        </View>
      </View>
      <GestureDetector gesture={stepSwipe}>
        <View style={styles.viewport} onLayout={onViewport}>
          <Animated.View
            style={[
              styles.row,
              {
                width: paneWidth > 0 ? paneWidth * STEPS.length : undefined,
                transform: [{ translateX: offset }],
              },
            ]}
          >
            <View style={[styles.pane, paneWidth > 0 ? { width: paneWidth } : null]}>{person}</View>
            <View style={[styles.pane, paneWidth > 0 ? { width: paneWidth } : null]}>{identity}</View>
            <View style={[styles.pane, paneWidth > 0 ? { width: paneWidth } : null]}>{contact}</View>
            <View style={[styles.pane, paneWidth > 0 ? { width: paneWidth } : null]}>{roomStep}</View>
          </Animated.View>
        </View>
      </GestureDetector>
      <View style={styles.action}>
        <HallButton
          label={action}
          disabled={busy}
          onPress={() => {
            if (step < 3) {
              advance();
              return;
            }
            void submit();
          }}
        />
        <View
          pointerEvents="none"
          accessibilityElementsHidden={error === null}
          style={styles.errorSlot}
        >
          <Text accessibilityLiveRegion="polite"
            selectable={error !== null}
            style={[
              text.error,
              styles.error,
              {
                color: colors.danger,
                backgroundColor: colors.dangerBg,
                opacity: error ? 1 : 0,
              },
            ]}
          >
            {error ?? " "}
          </Text>
        </View>
      </View>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  dismiss: { flexGrow: 1 },
  content: {
    flexGrow: 1,
    paddingHorizontal: 28,
  },
  progress: {
    height: 28,
    justifyContent: "center",
    marginBottom: 20,
  },
  track: {
    flexDirection: "row",
    gap: 4,
    height: 4,
  },
  segment: {
    flex: 1,
    height: 4,
    borderRadius: 0,
  },
  hits: {
    ...StyleSheet.absoluteFill,
    flexDirection: "row",
  },
  hit: { flex: 1 },
  viewport: { overflow: "hidden" },
  row: { flexDirection: "row", flexShrink: 0 },
  pane: { flexShrink: 0 },
  fields: { gap: 16 },
  noteBlock: { gap: 8 },
  action: { marginTop: 16 },
  dial: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingLeft: 13,
  },
  flag: { fontSize: 17 },
  preview: { width: 120, height: 160 },

  errorSlot: {
    position: "absolute",
    left: 0,
    right: 0,
    top: "100%",
    marginTop: 12,
  },
  error: {
    borderRadius: 12,
    borderCurve: "continuous",
    padding: 12,
  },
});
