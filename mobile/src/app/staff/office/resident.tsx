import { useCallback, useEffect, useState } from "react";
import { Alert, Image, StyleSheet, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";

import { DenseRow } from "@/components/dense-row";
import { HallButton } from "@/components/hall-button";
import { ListError } from "@/components/list-state";
import { ChoiceLine, OfficeError, OfficeFrame, replyError } from "@/components/office-frame";
import { SearchField } from "@/components/search-field";
import { SkeletonRows } from "@/components/skeleton";
import { TextField } from "@/components/text-field";
import { useKeyedButtonFeedback } from "@/button-feedback";
import { useDelayedLoading } from "@/use-delayed-loading";
import { pageQuery } from "@/list-page";
import {
  OFFBOARD_CONFIRM,
  REISSUE_CONFIRM,
  RESET_CONFIRM,
  canResetPassword,
  canSuspendAccounts,
  passwordBody,
  readCreatedResident,
  readPage,
  readPass,
  readResident,
  readRoom,
  residentCreate,
  residentPatch,
  type IssuedPass,
  type OfficeResident,
  type OfficeRoom,
  type ResidentDraft,
} from "@/office";
import {
  IDENTITY_KINDS,
  identityKindLabel,
  type IdentityKind,
} from "@/identity-document";
import { PASSWORD_RULES } from "@/password-rules";
import { pickCameraPhoto, pickLibraryPhoto, pickPdf } from "@/pick-upload";
import { prepareUpload } from "@/prepare-upload";
import { useSession } from "@/session";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

const BLANK: ResidentDraft = {
  fullName: "",
  enrolmentNumber: "",
  course: "",
  roomId: "",
  phone: "",
  guardianName: "",
  guardianPhone: "",
  status: "active",
  temporaryPassword: "",
};

function fromAccount(account: OfficeResident): ResidentDraft {
  return {
    fullName: account.fullName,
    enrolmentNumber: account.enrolmentNumber,
    course: account.course ?? "",
    roomId: account.roomId,
    phone: account.phone ?? "",
    guardianName: account.guardianName,
    guardianPhone: account.guardianPhone,
    status: account.status,
    temporaryPassword: "",
  };
}

function ResidentIdentity({ residentId }: { residentId: string }) {
  const colors = useHallColors();
  const { staffRequest, staffFile, staffPreview } = useSession();
  const [kind, setKind] = useState<IdentityKind>("aadhaar");
  const [note, setNote] = useState("");
  const [stored, setStored] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [file, setFile] = useState<{ uri: string; name: string; type: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const path = `/admin/residents/${encodeURIComponent(residentId)}/identity-document`;
    const reply = await staffRequest(path);
    if (!reply.ok) {
      if (reply.code === "not_found") {
        setStored(null);
        setPreview(null);
        return;
      }
      setError(reply.message);
      return;
    }
    const body = reply.data;
    const record = body && typeof body === "object" ? (body as Record<string, unknown>) : {};
    const original = typeof record.original_name === "string" ? record.original_name : "Stored";
    const storedKind = typeof record.kind === "string" ? record.kind : "";
    setStored(`${identityKindLabel(storedKind)} · ${original}`);
    if (storedKind === "aadhaar" || storedKind === "student_id" || storedKind === "passport") {
      setKind(storedKind);
    }
    setNote(typeof record.note === "string" ? record.note : "");
    const contentType = typeof record.content_type === "string" ? record.content_type : "";
    if (!contentType.startsWith("image/")) {
      setPreview(null);
      return;
    }
    const shot = await staffPreview(`${path}/file`);
    setPreview(shot.ok ? shot.uri : null);
  }, [residentId, staffPreview, staffRequest]);

  useEffect(() => {
    void load();
  }, [load]);

  const accept = async (picked: Awaited<ReturnType<typeof pickCameraPhoto>>) => {
    if (picked.status === "refused") {
      setError(picked.message);
      return;
    }
    if (picked.status !== "picked") {
      return;
    }
    const prepared = await prepareUpload(picked.source);
    if (!prepared.ok) {
      setError(prepared.message);
      return;
    }
    setFile({ uri: prepared.file.uri, name: prepared.file.name, type: prepared.file.type });
    setError(null);
  };

  const upload = async () => {
    if (!file || busy) {
      return;
    }
    setBusy(true);
    const extra: Record<string, string> = { kind };
    if (note.trim().length > 0) {
      extra.note = note.trim();
    }
    const reply = await staffFile(
      `/admin/residents/${encodeURIComponent(residentId)}/identity-document`,
      file,
      { name: "document", extra },
    );
    setBusy(false);
    if (!reply.ok) {
      setError(reply.message);
      return;
    }
    setFile(null);
    setError(null);
    await load();
  };

  return (
    <View style={styles.password}>
      <Text style={[text.body, { color: colors.ink }]}>Identity document</Text>
      {stored ? <Text style={[text.error, { color: colors.inkSoft }]}>{stored}</Text> : null}
      {preview ? (
        <Image source={{ uri: preview }} style={styles.preview} accessibilityIgnoresInvertColors />
      ) : null}
      <ChoiceLine
        label="Kind"
        value={kind}
        options={IDENTITY_KINDS.map((item) => ({ value: item.id, label: item.label }))}
        onChange={(value) => {
          if (value === "aadhaar" || value === "student_id" || value === "passport") {
            setKind(value);
          }
        }}
      />
      <TextField label="Note" value={note} onChangeText={setNote} maxLength={200} />
      <HallButton kind="text" label="Take a photo" disabled={busy} onPress={() => { void pickCameraPhoto("Allow the camera in Settings to photograph an ID").then(accept); }} />
      <HallButton kind="text" label="Choose a photo" disabled={busy} onPress={() => { void pickLibraryPhoto("Allow photos in Settings to choose an ID").then(accept); }} />
      <HallButton kind="text" label="Choose a PDF" disabled={busy} onPress={() => { void pickPdf().then(accept); }} />
      {file ? <Text style={[text.error, { color: colors.inkSoft }]}>{file.name}</Text> : null}
      <HallButton
        kind="secondary"
        label="Upload identity document"
        disabled={!file || busy}
        busy={busy}
        onPress={() => void upload()}
      />
      {error ? <Text style={[text.error, { color: colors.danger }]}>{error}</Text> : null}
    </View>
  );
}

export default function OfficeResident() {
  const colors = useHallColors();
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id?: string }>();
  const { user, staffRequest } = useSession();
  const actorRole = user?.role ?? "";
  const showSuspend = canSuspendAccounts(actorRole);
  const showReset = canResetPassword(actorRole, "resident");
  const showOffboard = canSuspendAccounts(actorRole);
  const [account, setAccount] = useState<OfficeResident | null>(null);
  const [draft, setDraft] = useState<ResidentDraft>(BLANK);
  const [rooms, setRooms] = useState<OfficeRoom[]>([]);
  const [roomQuery, setRoomQuery] = useState("");
  const [pass, setPass] = useState<IssuedPass | null>(null);
  const [reset, setReset] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [roomsError, setRoomsError] = useState<string | null>(null);
  const cue = useKeyedButtonFeedback<"save" | "reissue" | "reset" | "offboard">();

  const fill = (key: keyof ResidentDraft) => (value: string) => {
    setDraft((current) => ({ ...current, [key]: value }));
    setError(null);
    setNote(null);
  };

  const loadRooms = useCallback(
    (needle: string) => {
      const q = needle.trim();
      const query = q.length > 0 ? `&q=${encodeURIComponent(q)}` : "";
      void staffRequest(`/admin/rooms?${pageQuery(0)}${query}`).then((reply) => {
        const next = reply.ok ? readPage(reply.data, readRoom) : null;
        if (!next) {
          setRoomsError(replyError(reply) ?? "Rooms didn't load");
          return;
        }
        setRooms(next.items.filter((room) => room.status === "active" || room.id === draft.roomId));
        setRoomsError(null);
      });
    },
    [draft.roomId, staffRequest],
  );

  const loadAccount = useCallback(
    (residentId: string) => {
      setError(null);
      void staffRequest(`/admin/residents/${encodeURIComponent(residentId)}`).then((reply) => {
        const next = reply.ok ? readResident(reply.data) : null;
        if (!next) {
          setError(replyError(reply) ?? "This resident didn't load");
          return;
        }
        setAccount(next);
        setDraft(fromAccount(next));
        setRoomQuery(next.roomLabel);
        setError(null);
      });
    },
    [staffRequest],
  );

  useEffect(() => {
    if (id) {
      loadAccount(id);
    }
  }, [id, loadAccount]);

  useEffect(() => {
    const timer = setTimeout(() => loadRooms(roomQuery), 300);
    return () => clearTimeout(timer);
  }, [loadRooms, roomQuery]);

  const chosen = rooms.find((room) => room.id === draft.roomId) ?? null;
  const roomChoices = chosen
    ? [chosen, ...rooms.filter((room) => room.id !== chosen.id)].slice(0, 8)
    : rooms.slice(0, 8);

  const write = async (nextStatus: ResidentDraft["status"]) => {
    if (cue.held) {
      return;
    }
    const next = { ...draft, status: nextStatus, temporaryPassword: account ? "" : draft.temporaryPassword };
    const body = account ? residentPatch(account, next) : residentCreate(next);
    if (typeof body === "string") {
      setError(body);
      return;
    }
    if (account && Object.keys(body).length === 0) {
      return;
    }
    cue.markBusy("save");
    const reply = account
      ? await staffRequest(`/admin/residents/${encodeURIComponent(account.id)}`, body, "PATCH")
      : await staffRequest("/admin/residents", body);
    if (!reply.ok) {
      setError(replyError(reply) ?? "The resident didn't save");
      cue.markFailure();
      return;
    }
    if (account) {
      const updated = readResident(reply.data);
      if (!updated) {
        setError("The resident didn't save");
        cue.markFailure();
        return;
      }
      setAccount(updated);
      setDraft(fromAccount(updated));
    } else {
      const created = readCreatedResident(reply.data);
      if (!created) {
        setError("The resident didn't save");
        cue.markFailure();
        return;
      }
      setAccount(created.account);
      setDraft(fromAccount(created.account));
      setPass(created.pass);
      setNote("Shown once");
    }
    setError(null);
    cue.markSuccess("save");
  };

  const save = () => {
    if (account && draft.status === "suspended" && account.status !== "suspended") {
      Alert.alert("Suspend account", "Sign-in stops until you reinstate this account", [
        { text: "Back", style: "cancel" },
        { text: "Suspend", style: "destructive", onPress: () => void write("suspended") },
      ]);
      return;
    }
    void write(draft.status);
  };

  const reissue = () => {
    if (!account || cue.held) {
      return;
    }
    Alert.alert(REISSUE_CONFIRM.title, REISSUE_CONFIRM.message, [
      { text: "Back", style: "cancel" },
      {
        text: REISSUE_CONFIRM.action,
        style: "destructive",
        onPress: () => {
          void (async () => {
            cue.markBusy("reissue");
            const reply = await staffRequest(
              `/admin/residents/${encodeURIComponent(account.id)}/hall-pass/reissue`,
              undefined,
              "POST",
            );
            const issued = reply.ok ? readPass(reply.data) : null;
            if (!issued) {
              setError(replyError(reply) ?? "The hall pass didn't reissue");
              cue.markFailure();
              return;
            }
            setPass(issued);
            setNote("Shown once, and the previous QR no longer works");
            setError(null);
            cue.markSuccess("reissue");
          })();
        },
      },
    ]);
  };

  const offboard = () => {
    if (!account || cue.held) {
      return;
    }
    Alert.alert(OFFBOARD_CONFIRM.title, OFFBOARD_CONFIRM.message, [
      { text: "Back", style: "cancel" },
      {
        text: OFFBOARD_CONFIRM.action,
        style: "destructive",
        onPress: () => {
          void (async () => {
            cue.markBusy("offboard");
            const reply = await staffRequest(
              `/admin/residents/${encodeURIComponent(account.id)}/offboard`,
              undefined,
              "POST",
            );
            if (!reply.ok) {
              setError(replyError(reply) ?? "She could not leave");
              cue.markFailure();
              return;
            }
            setError(null);
            cue.markSuccess("offboard");
            router.back();
          })();
        },
      },
    ]);
  };

  const resetPassword = () => {
    if (!account || cue.held) {
      return;
    }
    const body = passwordBody(reset);
    if (typeof body === "string") {
      setError(body);
      return;
    }
    Alert.alert(RESET_CONFIRM.title, RESET_CONFIRM.message, [
      { text: "Back", style: "cancel" },
      {
        text: RESET_CONFIRM.action,
        style: "destructive",
        onPress: () => {
          void (async () => {
            cue.markBusy("reset");
            const reply = await staffRequest(`/admin/users/${encodeURIComponent(account.id)}/password`, body, "POST");
            setReset("");
            if (!reply.ok) {
              setError(replyError(reply) ?? "The password didn't reset");
              cue.markFailure();
              return;
            }
            setNote("Password set, and sessions have ended");
            setError(null);
            cue.markSuccess("reset");
          })();
        },
      },
    ]);
  };

  const showAccountSkeleton =
    useDelayedLoading(Boolean(id) && account === null && error === null) && error === null;

  if (id && !account) {
    return (
      <OfficeFrame title="Resident">
        {error ? (
          <ListError message={error} onRetry={() => loadAccount(id)} />
        ) : showAccountSkeleton ? (
          <SkeletonRows count={4} kind="row" />
        ) : null}
      </OfficeFrame>
    );
  }

  return (
    <OfficeFrame title={account?.fullName ?? "New resident"}>
      <TextField
        label="Name"
        value={draft.fullName}
        onChangeText={fill("fullName")}
        autoCapitalize="sentences"
        maxLength={120}
        editable={!account}
      />
      <TextField
        label="Enrolment number"
        value={draft.enrolmentNumber}
        onChangeText={fill("enrolmentNumber")}
        maxLength={40}
        editable={!account}
      />
      <TextField
        label="Course"
        value={draft.course}
        onChangeText={fill("course")}
        autoCapitalize="sentences"
        maxLength={120}
        editable={!account}
      />
      <TextField label="Phone" value={draft.phone} onChangeText={fill("phone")} keyboardType="default" maxLength={16} />
      <TextField label="Guardian" value={draft.guardianName} onChangeText={fill("guardianName")} autoCapitalize="sentences" maxLength={120} />
      <TextField label="Guardian phone" value={draft.guardianPhone} onChangeText={fill("guardianPhone")} maxLength={16} />
      <SearchField value={roomQuery} placeholder="Room" onChange={setRoomQuery} />
      {roomsError ? <ListError message={roomsError} onRetry={() => loadRooms(roomQuery)} /> : null}
      <View>
        {roomChoices.map((room, index, all) => (
          <DenseRow
            key={room.id}
            title={room.label}
            detail={room.status === "active" ? "Active" : "Inactive"}
            time={room.id === draft.roomId ? "Chosen" : "Choose"}
            first={index === 0}
            last={index === all.length - 1}
            onPress={() => fill("roomId")(room.id)}
          />
        ))}
      </View>
      {account ? (
        <Text style={[text.body, { color: colors.inkSoft }]}>
          {account.presence === "outside" ? "Outside" : "Inside"}
        </Text>
      ) : null}
      {account && id ? <ResidentIdentity residentId={id} /> : null}
      {account && showSuspend ? (
        <ChoiceLine
          label="Account"
          value={draft.status}
          options={[
            { value: "active", label: "Active" },
            { value: "suspended", label: "Suspended" },
          ]}
          onChange={(value) => fill("status")(value === "suspended" ? "suspended" : "active")}
        />
      ) : null}
      {account ? null : (
        <View style={styles.password}>
          <TextField label="Temporary password" value={draft.temporaryPassword} onChangeText={fill("temporaryPassword")} secureTextEntry maxLength={200} />
          {draft.temporaryPassword.length > 0 && PASSWORD_RULES.some((rule) => !rule.test(draft.temporaryPassword)) ? (
            <View>
              {PASSWORD_RULES.filter((rule) => !rule.test(draft.temporaryPassword)).map((rule) => (
                <Text key={rule.label} style={[text.error, { color: colors.inkSoft }]}>
                  {rule.label}
                </Text>
              ))}
            </View>
          ) : null}
        </View>
      )}
      <HallButton
        label={account ? "Save resident" : "Add resident"}
        busy={cue.busy("save")}
        succeeded={cue.succeeded("save")}
        disabled={cue.held}
        onPress={save}
      />
      {account ? (
        <View style={styles.password}>
          <HallButton
            kind="secondary"
            label="Reissue hall pass"
            busy={cue.busy("reissue")}
            succeeded={cue.succeeded("reissue")}
            disabled={cue.held}
            onPress={reissue}
          />
          {showReset ? (
            <>
              <TextField label="New temporary password" value={reset} onChangeText={(value) => { setReset(value); setError(null); }} secureTextEntry maxLength={200} />
              <HallButton
                kind="danger"
                label="Reset password"
                busy={cue.busy("reset")}
                succeeded={cue.succeeded("reset")}
                disabled={cue.held}
                onPress={resetPassword}
              />
            </>
          ) : null}
          {showOffboard ? (
            <HallButton
              kind="danger"
              label="Offboard resident"
              busy={cue.busy("offboard")}
              succeeded={cue.succeeded("offboard")}
              disabled={cue.held}
              onPress={offboard}
            />
          ) : null}
        </View>
      ) : null}
      {pass ? (
        <View style={styles.pass}>
          <Text selectable style={[text.mono, { color: colors.ink }]}>
            {pass.qrPayload}
          </Text>
          <Text style={[text.error, { color: colors.inkSoft }]}>{`${pass.fullName} · ${pass.roomLabel}`}</Text>
        </View>
      ) : null}
      {note ? <Text style={[text.body, { color: colors.inkSoft }]}>{note}</Text> : null}
      <OfficeError message={error} />
    </OfficeFrame>
  );
}

const styles = StyleSheet.create({
  password: { gap: 12 },
  pass: { gap: 8 },
  preview: { width: 120, height: 160 },
});
