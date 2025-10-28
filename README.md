# Smart Focus Timer - Pomodoro Timer with Face Detection

A simple and beginner-friendly productivity application that combines the Pomodoro Technique with face detection. Built with PyQt5 and OpenCV.

## Features

- **Pomodoro Timer**: Classic 25-minute work sessions with 5-minute breaks
- **Automatic Presence Detection**: Pauses timer when you're away from desk
- **Face Detection**: Uses OpenCV to detect if you're at your computer
- **Eye Tracking**: Detects if you're actively looking at the screen
- **Progress Bar**: Visual indicator showing session progress
- **Customizable Timer Settings**: Adjust work and break durations
- **Sound Notification**: Pleasant beep sound when work session completes
- **Compact Mode**: Minimize to a small window showing webcam and timer (like Zoom minimized view)
- **Visual Feedback**: Real-time camera feed with face detection overlay

## How It Works

1. **Face Detected** → Timer runs normally
2. **Face NOT Detected (during work)** → Timer pauses automatically
3. **Face NOT Detected (during break)** → Timer continues (breaks are flexible)
4. **Eyes Detected** → Shows "FOCUSED" status for active attention tracking

## Requirements

- Python 3.8+
- Webcam
- Dependencies listed in `requirements.txt`

## Installation

1. Install the required packages:
```bash
pip install -r requirements.txt
```

## Usage

Run the application:
```bash
python smart_focus_timer.py
```

### Controls

- **Start**: Begin the Pomodoro timer
- **Pause**: Manually pause/resume the timer
- **Reset**: Reset timer to initial state
- **Compact Mode**: Toggle between normal and compact view

### Timer Settings

You can customize the duration of work and break sessions:
- **Work Duration**: Adjust from 1-60 minutes (default: 25 minutes)
- **Break Duration**: Adjust from 1-30 minutes (default: 5 minutes)
- Settings can only be changed when the timer is stopped

### Compact Mode

Click the "Compact Mode" button to minimize the window to a smaller view:
- Shows webcam feed and timer countdown
- Hides settings and presence detection details
- Perfect for keeping visible while working on other tasks
- Like Zoom's minimized camera view
- Click "Normal Mode" to return to full interface

## Project Structure

- `smart_focus_timer.py` - Main application file
  - `FaceDetector` class - Handles face and eye detection using Haar Cascades
  - `PomodoroTimer` class - Manages timer logic
  - `CameraThread` class - Handles camera capture in separate thread
  - `SmartFocusTimerGUI` class - Main PyQt GUI

## Technical Details

**Face Detection:**
- Uses OpenCV Haar Cascade Classifiers
- Detects faces with high accuracy
- Tracks eye position for attention detection
- No external dependencies (no MediaPipe/TensorFlow needed)

**Timer Logic:**
- Standard Pomodoro: 25min work, 5min break (customizable)
- Auto-pause only during work sessions
- Visual progress bar shows session completion

## Customization Ideas

- Add sound notifications for session completion
- Add longer breaks after 4 sessions (long break)
- Implement different focus modes (deep work, light work, etc.)
- Add keyboard shortcuts for controls
- Add session counter to track completed work sessions

## Troubleshooting

**Camera not working:**
- Make sure your webcam is connected and not used by another application
- Try changing the camera index in `cv2.VideoCapture(0)` to `1` or `2`

**Face not detected:**
- Ensure good lighting conditions
- Face the camera directly
- Adjust `scaleFactor` and `minNeighbors` in FaceDetector if needed
- Make sure face is at least 60x60 pixels in frame

**Performance issues:**
- Close other applications using the webcam
- Reduce camera resolution if needed
- Increase update interval if computer is slow

## Why This Project?

This application is perfect for:
- Students who need focused study time
- Anyone using the Pomodoro Technique
- Demonstrating computer vision + GUI integration
- Learning about real-time face detection
- Beginner-friendly introduction to PyQt5 and OpenCV

## Educational Value

**Key Concepts Demonstrated:**
- Human-Computer Interaction (HCI)
- Computer Vision (face/eye detection)
- Real-time video processing
- Multi-threaded GUI applications
- User feedback and visual indicators
- Simple and clean application design

## License

This is an educational project for Human Machine Interface course.
