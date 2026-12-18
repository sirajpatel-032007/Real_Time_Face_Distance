# Real-Time Face Distance Scanner

A Python project that uses a webcam to estimate, in real time, how far your face is from the camera. It shows the distance in centimetres and raises an alert when you come too close.

## Features
- Real-time face detection from the webcam
- Distance estimate in cm, shown on the video
- One-key calibration for your own camera
- Smoothed readings, so the number does not jump
- Red alert banner and beep when you are closer than the set distance

## How it works
The project uses the **similar triangles** idea: a face looks smaller as it moves away.

```text
focal_length = (pixel_width x known_distance) / real_width    (calibration, once)
distance     = (real_width x focal_length) / pixel_width      (every frame)
```

1. OpenCV reads frames from the webcam.
2. A Haar cascade detects the face, and the largest face is used.
3. The face width in pixels is converted to a distance with the formula above.
4. The last 10 readings are averaged to smooth the result.
5. If the distance is below the limit, an alert is shown and a beep plays (Windows only).

## Requirements
- Python 3.8 or newer
- A webcam

## Installation
```bash
git clone https://github.com/sirajpatel-032007/Real_Time_Face_Distance.git
cd Real_Time_Face_Distance
pip install -r requirements.txt
```

## Usage
```bash
python face_distance.py
```

1. Sit **50 cm** from the camera (measure with a ruler).
2. Press `c` to calibrate.
3. Move closer and farther to see the distance change.
4. Press `q` to quit.

## Settings
Edit these values at the top of `face_distance.py`:

| Setting | Default | Meaning |
|---|---|---|
| `FACE_WIDTH_CM` | 14.0 | Average real face width |
| `CALIB_DISTANCE_CM` | 50.0 | Distance used while calibrating |
| `ALERT_DISTANCE_CM` | 40.0 | Alert starts below this distance |

## Limitations
- Distances are **estimates**. Face sizes differ between people, so errors of several centimetres are possible.
- Recalibrate if you change the camera.
- The Haar cascade works best when you face the camera in good light.
- The beep uses `winsound`, so it works only on Windows. The visual alert works everywhere.

## Future improvements
- Use MediaPipe or YOLO for more reliable face detection
- Use the distance between the eyes for better accuracy
- Plot distance over time and save readings to a CSV file
- Add a "sit back from the screen" eye-care reminder

## Built with
Python, OpenCV

## Author
Siraj Patel