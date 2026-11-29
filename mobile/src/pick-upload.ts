import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";

import type { SourceFile } from "@/prepare-upload";
import { UNSUPPORTED_FILE } from "@/upload-file";

export type PickOutcome =
  | { status: "picked"; source: SourceFile }
  | { status: "cancelled" }
  | { status: "refused"; message: string };

function fromImage(
  asset: ImagePicker.ImagePickerAsset | undefined,
): PickOutcome {
  if (!asset) {
    return { status: "cancelled" };
  }
  if (asset.type && asset.type !== "image") {
    return { status: "refused", message: UNSUPPORTED_FILE };
  }
  return {
    status: "picked",
    source: {
      uri: asset.uri,
      name: asset.fileName ?? "photo.jpg",
      mime: asset.mimeType ?? null,
      width: asset.width,
      height: asset.height,
    },
  };
}

export async function pickCameraPhoto(denied: string): Promise<PickOutcome> {
  const permission = await ImagePicker.requestCameraPermissionsAsync();
  if (!permission.granted) {
    return { status: "refused", message: denied };
  }
  const result = await ImagePicker.launchCameraAsync({ mediaTypes: ["images"], exif: false });
  return fromImage(result.canceled ? undefined : result.assets[0]);
}

export async function pickLibraryPhoto(denied: string): Promise<PickOutcome> {
  const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!permission.granted) {
    return { status: "refused", message: denied };
  }
  const result = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], exif: false });
  return fromImage(result.canceled ? undefined : result.assets[0]);
}

/** Files the hall accepts: JPEG, PNG, or PDF. */
export async function pickUploadFile(): Promise<PickOutcome> {
  const result = await DocumentPicker.getDocumentAsync({
    type: ["image/jpeg", "image/png", "application/pdf"],
    copyToCacheDirectory: true,
    multiple: false,
  });
  const asset = result.canceled ? null : result.assets[0];
  if (!asset) {
    return { status: "cancelled" };
  }
  return {
    status: "picked",
    source: {
      uri: asset.uri,
      name: asset.name,
      mime: asset.mimeType ?? null,
      width: null,
      height: null,
    },
  };
}

