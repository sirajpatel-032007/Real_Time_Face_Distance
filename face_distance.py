import time
import cv2
from collections import deque

try:
    import winsound          # beep sound, available on Windows only
except ImportError:
    winsound = None

FACE_WIDTH_CM = 14.0       # average real width of a human face
CALIB_DISTANCE_CM = 50.0   # distance you stand at while calibrating
ALERT_DISTANCE_CM = 40.0   # closer than this gives the alert
focal_length = None        # set by pressing 'c'
last_beep = 0              # time of the last beep

cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
history = deque(maxlen=10)  # smooths the number so it does not jump

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Cannot open the webcam.")

print("Sit 50 cm from the camera and press 'c' to calibrate. Press 'q' to quit.")

while True:
    ok, frame = cap.read()
    if not ok:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5,
                                     minSize=(80, 80))

    if len(faces) > 0:
        # use the biggest face (the closest person)
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

        if focal_length is not None:
            distance = (FACE_WIDTH_CM * focal_length) / w
            history.append(distance)
            avg = sum(history) / len(history)
            too_close = avg < ALERT_DISTANCE_CM
            color = (0, 0, 255) if too_close else (0, 255, 0)

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(frame, f"Distance: {avg:.0f} cm", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            if too_close:
                # red banner across the top of the video
                cv2.rectangle(frame, (0, 0), (frame.shape[1], 60),
                              (0, 0, 255), -1)
                cv2.putText(frame, "ALERT: You are very close to the camera!",
                            (15, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                            (255, 255, 255), 2)
                # beep at most once every 2 seconds
                if winsound and time.time() - last_beep > 2:
                    winsound.Beep(1000, 300)
                    last_beep = time.time()
        else:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Press 'c' to calibrate", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    cv2.imshow("Face Distance Scanner", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord("c") and len(faces) > 0:
        # focal = (pixel width * known distance) / real width
        focal_length = (w * CALIB_DISTANCE_CM) / FACE_WIDTH_CM
        history.clear()
        print(f"Calibrated. Focal length = {focal_length:.1f}")
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()