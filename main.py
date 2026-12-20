import threading
import time
import cv2
from ultralytics import YOLO
from voice import listen, speak
from webcam_stream import WebcamStream

model = YOLO("yolov8n.pt")

last_spoken_time = 0
cooldown = 3

dangerous_objects = [
    "person",
    "chair",
    "table",
    "car",
    "bicycle",
    "motorcycle",
]

def estimate_distance(box_width):
    if box_width > 250:
        return "very close"
    elif box_width > 150:
        return "near"
    else:
        return "far"

# --- 1. Choix du mode par commande vocale ---
speak(
    "System ready. Say mode one for obstacle navigation, or mode two to find a"
    " target."
)
mode = ""
target_object = None

while mode == "":
    cmd = listen()
    if "one" in cmd or "1" in cmd or "un" in cmd:
        mode = "1"
        speak("Mode one selected. Starting obstacle navigation.")
    elif (
        "two" in cmd
        or "2" in cmd
        or "to" in cmd
        or "too" in cmd
        or "deux" in cmd
    ):
        mode = "2"
        speak("Mode two selected. What object are you looking for?")
        while target_object is None:
            obj = listen()
            if obj != "":
                target_object = obj
                speak(f"Searching for {target_object}.")
            else:
                speak("Please repeat the object name.")
    else:
        speak("Please say mode one or mode two.")

# --- 2. Démarrage de la caméra du Redmi en Wi-Fi ---
ip_redmi = "192.168.1" + ".15:8080/video"
cap = WebcamStream(src="http://" + ip_redmi).start()

while True:
    frame = cap.read()
    if frame is None:
        continue

    frame = cv2.resize(frame, (640, 480))
    frame_width = frame.shape[1]

    left_blocked = False
    center_blocked = False
    right_blocked = False
    target_message = None

    results = model(frame, stream=True, verbose=False)

    for r in results:
        for box in r.boxes:
            cls = int(box.cls[0])
            label = model.names[cls]

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            box_width = x2 - x1
            center_x = (x1 + x2) // 2
            distance = estimate_distance(box_width)

            if center_x < frame_width / 3:
                zone = "left"
                left_blocked = True
            elif center_x > frame_width * 2 / 3:
                zone = "right"
                right_blocked = True
            else:
                zone = "center"
                center_blocked = True

            # Si Mode 2 : on repère la cible demandée par l'utilisateur
            if mode == "2" and (
                target_object in label.lower() or label.lower() in target_object
            ):
                target_message = f"{label} found on the {zone}, {distance}"
                color = (0, 0, 255)  # Rouge pour la cible trouvée
            else:
                color = (0, 255, 0)  # Vert pour les autres objets

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                frame,
                f"{label} {zone} {distance}",
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

    # --- 3. Décision du message vocal ---
    navigation_message = None

    if mode == "2" and target_message:
        navigation_message = target_message
    elif center_blocked:
        if not left_blocked:
            navigation_message = "Obstacle ahead. Safe path on the left"
        elif not right_blocked:
            navigation_message = "Obstacle ahead. Safe path on the right"
        else:
            navigation_message = "Multiple obstacles ahead. Stop"

    current_time = time.time()

    if navigation_message and current_time - last_spoken_time > cooldown:
        threading.Thread(target=speak, args=(navigation_message,)).start()
        last_spoken_time = current_time

    cv2.imshow("Blind Assistance System", frame)

    # Appuie sur Echap (ESC) pour quitter
    if cv2.waitKey(1) == 27:
        break

cap.stop()
cv2.destroyAllWindows()
