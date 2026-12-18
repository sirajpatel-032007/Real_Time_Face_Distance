import os
import queue
import shutil
import subprocess
import threading
import time
import cv2
from collections import deque

FACE_WIDTH_CM = 14.0       # average real width of a human face
CALIB_DISTANCE_CM = 50.0   # distance you sit at during the first scan
CLOSE_DISTANCE_CM = 40.0   # closer than this gives the red alert
FAR_DISTANCE_CM = 80.0     # farther than this gives the yellow alert
SCAN_SECONDS = 3.0         # how long the face scan takes
SPEAK_EVERY_SECONDS = 6.0  # repeat the voice this often while the alert stays on

# ---------- voice (runs in its own thread so the video never freezes) ----------
# On Windows the built-in Windows voice is used through PowerShell. It starts a
# fresh speech engine every time, so it keeps working for every alert.
USE_POWERSHELL = shutil.which("powershell") is not None
speech_queue = queue.Queue()

def speak_now(text):
    if USE_POWERSHELL:
        command = ("Add-Type -AssemblyName System.Speech; "
                   "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                   f"$s.Speak('{text}')")
        subprocess.run(["powershell", "-NoProfile", "-Command", command],
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        try:                      # Mac / Linux: pyttsx3 with a fresh engine each time
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception:
            pass

def speech_worker():
    while True:
        speak_now(speech_queue.get())

threading.Thread(target=speech_worker, daemon=True).start()

def speak(text):
    # drop any old waiting message, so the newest alert is always the one spoken
    while not speech_queue.empty():
        try:
            speech_queue.get_nowait()
        except queue.Empty:
            break
    speech_queue.put(text)

# ---------- setup ----------
cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
history = deque(maxlen=10)  # smooths the number so it does not jump

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Cannot open the webcam.")

state = "scanning"         # "scanning" first, then "tracking"
focal_length = None
scan_start = None
scan_widths = []
scanned_msg_until = 0
last_spoken = 0
last_zone = None           # "close", "far" or "ok"

print("Sit 50 cm from the camera and keep still. 'r' = scan again, 'q' = quit.")

while True:
    ok, frame = cap.read()
    if not ok:
        break
    now = time.time()

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5,
                                     minSize=(40, 40))
    # use the biggest face (the closest person)
    face = max(faces, key=lambda f: f[2] * f[3]) if len(faces) > 0 else None

    if state == "scanning":
        if face is None:
            scan_start = None
            scan_widths = []
            cv2.putText(frame, "Looking for your face... sit 50 cm away",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 255, 255), 2)
        else:
            x, y, w, h = face
            if scan_start is None:
                scan_start = now
            scan_widths.append(w)
            progress = min((now - scan_start) / SCAN_SECONDS, 1.0)

            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 0), 2)
            # scan line moving up and down over the face
            pos = abs(((now * 1.5) % 2) - 1)
            line_y = y + int(h * pos)
            cv2.line(frame, (x, line_y), (x + w, line_y), (255, 255, 0), 2)
            # progress bar under the face
            cv2.rectangle(frame, (x, y + h + 10), (x + w, y + h + 25),
                          (255, 255, 255), 1)
            cv2.rectangle(frame, (x, y + h + 10),
                          (x + int(w * progress), y + h + 25),
                          (255, 255, 0), -1)
            cv2.putText(frame, f"Scanning face... {int(progress * 100)}%",
                        (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                        (255, 255, 0), 2)

            if progress >= 1.0:
                avg_w = sum(scan_widths) / len(scan_widths)
                # focal = (pixel width * known distance) / real width
                focal_length = (avg_w * CALIB_DISTANCE_CM) / FACE_WIDTH_CM
                history.clear()
                state = "tracking"
                last_zone = None
                scanned_msg_until = now + 1.5
                print(f"Face scanned. Focal length = {focal_length:.1f}")

    else:  # tracking
        if now < scanned_msg_until:
            cv2.putText(frame, "Face scanned!", (20, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
        if face is not None:
            x, y, w, h = face
            distance = (FACE_WIDTH_CM * focal_length) / w
            history.append(distance)
            avg = sum(history) / len(history)

            if avg < CLOSE_DISTANCE_CM:
                zone = "close"
                color = (0, 0, 255)                       # red
                banner = "ALERT: You are very close to the screen!"
                voice = "You are very close to the screen. Please move back."
                text_color = (255, 255, 255)
            elif avg > FAR_DISTANCE_CM:
                zone = "far"
                color = (0, 255, 255)                     # yellow
                banner = "ALERT: You are very far from the screen!"
                voice = "You are very far from the screen. Please move closer."
                text_color = (0, 0, 0)
            else:
                zone = "ok"
                color, banner, voice = (0, 255, 0), None, None

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(frame, f"Distance: {avg:.0f} cm", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            if banner:
                cv2.rectangle(frame, (0, 0), (frame.shape[1], 60), color, -1)
                cv2.putText(frame, banner, (15, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, text_color, 2)
                # speak at once when the zone changes, then repeat every few seconds
                if zone != last_zone or now - last_spoken > SPEAK_EVERY_SECONDS:
                    speak(voice)
                    last_spoken = now
            last_zone = zone

    cv2.imshow("Face Distance Scanner", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord("r"):
        state = "scanning"
        scan_start = None
        scan_widths = []
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()