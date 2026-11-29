import { Image, StyleSheet, Text, View } from "react-native";

import { HallButton } from "@/components/hall-button";
import { offerDocumentSource } from "@/offer-document-source";
import {
  pickCameraPhoto,
  pickLibraryPhoto,
  pickUploadFile,
  type PickOutcome,
} from "@/pick-upload";
import { useHallColors } from "@/theme/colors";
import { text } from "@/theme/text";

type DocumentUploadControlProps = {
  /** Primary label when nothing is chosen yet. */
  label?: string;
  fileName?: string | null;
  previewUri?: string | null;
  disabled?: boolean;
  cameraDenied: string;
  libraryDenied: string;
  onPicked: (picked: PickOutcome) => void;
};

/**
 * One Upload document button. The sheet asks camera, library, or file.
 */
export function DocumentUploadControl({
  label = "Upload document",
  fileName = null,
  previewUri = null,
  disabled = false,
  cameraDenied,
  libraryDenied,
  onPicked,
}: DocumentUploadControlProps) {
  const colors = useHallColors();
  const open = () => {
    offerDocumentSource({
      takePhoto: () => {
        void pickCameraPhoto(cameraDenied).then(onPicked);
      },
      choosePhoto: () => {
        void pickLibraryPhoto(libraryDenied).then(onPicked);
      },
      chooseFile: () => {
        void pickUploadFile().then(onPicked);
      },
    });
  };

  return (
    <View style={styles.wrap}>
      <HallButton
        kind="secondary"
        label={fileName ? "Replace document" : label}
        disabled={disabled}
        onPress={open}
      />
      {previewUri ? (
        <Image
          key={previewUri}
          source={{ uri: previewUri }}
          style={styles.preview}
          accessibilityIgnoresInvertColors
        />
      ) : null}
      {fileName ? (
        <Text style={[text.field, { color: colors.inkSoft }]}>{fileName}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    gap: 12,
  },
  preview: {
    width: "100%",
    height: 160,
    borderRadius: 12,
    resizeMode: "cover",
  },
});
