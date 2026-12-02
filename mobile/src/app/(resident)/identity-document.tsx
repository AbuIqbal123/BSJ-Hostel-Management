import { useCallback, useRef, useState } from "react";
import { useNavigation } from "expo-router";
import { ScrollView, StyleSheet, Text } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { goBackOr } from "@/back";
import { BackButton } from "@/components/back-button";
import { DocumentUploadControl } from "@/components/document-upload-control";
import { HallButton } from "@/components/hall-button";
import { TextField } from "@/components/text-field";
import { identityStepError } from "@/onboard-room";
import type { IdentityFile } from "@/identity-document";
import type { PickOutcome } from "@/pick-upload";
import { prepareUpload } from "@/prepare-upload";
import { useSession } from "@/session";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

type HeldIdentity = IdentityFile & { preview: boolean };

/** Upload her student ID after signup, when the hall has none on file. */
export default function IdentityDocumentScreen() {
  const colors = useHallColors();
  const insets = useSafeAreaInsets();
  const navigation = useNavigation();
  const { uploadIdentityDocument } = useSession();
  const [identityFile, setIdentityFile] = useState<HeldIdentity | null>(null);
  const [identityNote, setIdentityNote] = useState("");
  const [identityIssue, setIdentityIssue] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(false);

  const back = useCallback(() => goBackOr(navigation, "/home"), [navigation]);

  const acceptIdentity = useCallback(async (source: Parameters<typeof prepareUpload>[0]) => {
    setBusy(true);
    const prepared = await prepareUpload(source, "identity");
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

  const takeIdentity = useCallback(
    async (picked: PickOutcome) => {
      if (picked.status === "refused") {
        setError(picked.message);
        return;
      }
      if (picked.status === "picked") {
        await acceptIdentity(picked.source);
      }
    },
    [acceptIdentity],
  );

  const upload = useCallback(async () => {
    if (pending.current) {
      return;
    }
    const problem = identityStepError(identityFile !== null, identityNote);
    if (problem) {
      setIdentityIssue(problem);
      return;
    }
    if (!identityFile) {
      return;
    }
    pending.current = true;
    setBusy(true);
    const message = await uploadIdentityDocument(identityFile, "student_id", identityNote);
    pending.current = false;
    setBusy(false);
    if (message) {
      setError(message);
      return;
    }
    back();
  }, [back, identityFile, identityNote, uploadIdentityDocument]);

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
      <BackButton onPress={back} />
      <Text style={[text.hallName, styles.title, { color: colors.ink }]}>Student ID</Text>
      <Text style={[text.body, { color: colors.inkSoft }]}>
        We do not have your student ID yet. Upload a photo or file of your student ID card to use
        the hall.
      </Text>
      <Text style={[text.label, { color: colors.inkSoft }]}>Student ID</Text>
      <Text style={[text.caption, { color: colors.inkSoft }]}>
        Upload a photo or file of your student ID card.
      </Text>
      <DocumentUploadControl
        label="Upload document"
        fileName={identityFile?.name ?? null}
        previewUri={identityFile?.preview ? identityFile.uri : null}
        disabled={busy}
        cameraDenied="Allow the camera in Settings to photograph your student ID"
        libraryDenied="Allow photos in Settings to choose your student ID"
        onPicked={(picked) => {
          void takeIdentity(picked);
        }}
      />
      {identityIssue ? (
        <Text accessibilityLiveRegion="polite" style={[text.error, { color: colors.danger }]}>
          {identityIssue}
        </Text>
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
        onSubmitEditing={() => {
          void upload();
        }}
      />
      <HallButton
        kind="primary"
        label={busy ? "Uploading" : "Upload student ID"}
        disabled={busy}
        onPress={() => {
          void upload();
        }}
      />
      {error ? (
        <Text accessibilityLiveRegion="polite" selectable style={[text.error, { color: colors.danger }]}>
          {error}
        </Text>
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
});
