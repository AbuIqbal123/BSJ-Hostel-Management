import { File } from "expo-file-system";

export type MultipartFile = {
  uri: string;
  name: string;
  type: string;
};

export type FileBytesReader = (uri: string) => Promise<Uint8Array>;

function readFileBytes(uri: string): Promise<Uint8Array> {
  return new File(uri).bytes();
}

/**
 * Expo SDK 57 replaces `fetch` with `expo/fetch`, which serializes FormData
 * parts via `bytes()` or `Blob` and rejects legacy `{ uri, name, type }` objects.
 */
export function multipartFilePart(
  file: MultipartFile,
  readBytes: FileBytesReader = readFileBytes,
): Blob {
  return {
    name: file.name,
    type: file.type,
    bytes: () => readBytes(file.uri),
  } as unknown as Blob;
}
