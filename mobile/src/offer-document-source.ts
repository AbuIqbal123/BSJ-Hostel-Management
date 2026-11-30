import { ActionSheetIOS, Alert, Platform } from "react-native";

type DocumentSourceHandlers = {
  takePhoto: () => void;
  choosePhoto: () => void;
  chooseFile: () => void;
};

/** One Upload document control: camera, library, or a file. */
export function offerDocumentSource(handlers: DocumentSourceHandlers): void {
  const options = ["Take a photo", "Choose a photo", "Choose a file", "Cancel"] as const;
  if (Platform.OS === "ios") {
    ActionSheetIOS.showActionSheetWithOptions(
      {
        options: [...options],
        cancelButtonIndex: 3,
      },
      (index) => {
        if (index === 0) {
          handlers.takePhoto();
        } else if (index === 1) {
          handlers.choosePhoto();
        } else if (index === 2) {
          handlers.chooseFile();
        }
      },
    );
    return;
  }
  // Android shows at most three Alert buttons; Cancel is the system dismiss.
  Alert.alert(
    "Upload document",
    undefined,
    [
      { text: "Take a photo", onPress: handlers.takePhoto },
      { text: "Choose a photo", onPress: handlers.choosePhoto },
      { text: "Choose a file", onPress: handlers.chooseFile },
    ],
    { cancelable: true },
  );
}
