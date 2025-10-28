"""
Smart Focus Timer - Pomodoro Timer with Face Detection
A PyQt + OpenCV application that tracks your focus using face detection
Automatically pauses when you're away and resumes when you return
"""

import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QPushButton, QProgressBar,
                             QGroupBox, QGridLayout, QSpinBox, QMenu, QAction)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt5.QtGui import QImage, QPixmap, QFont, QCursor
import winsound


class FaceDetector:
    """Handles face detection using OpenCV Haar Cascades"""

    def __init__(self):
        # Load the pre-trained face detection cascade
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        # For better detection, also load eye cascade
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )

    def detect_face(self, frame):
        """Detect if a face is present in the frame"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60),
            flags=cv2.CASCADE_SCALE_IMAGE
        )

        face_detected = len(faces) > 0
        looking_at_screen = False

        # Draw rectangles around detected faces
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Check for eyes in face region (indicates looking at screen)
            roi_gray = gray[y:y + h, x:x + w]

            # More strict eye detection parameters
            eyes = self.eye_cascade.detectMultiScale(
                roi_gray,
                scaleFactor=1.05,  # More sensitive to scale
                minNeighbors=5,    # Increased from 3 to 5 (more strict)
                minSize=(20, 20)   # Minimum eye size
            )

            # Require exactly 2 eyes detected (or more, but we focus on best 2)
            # Filter eyes to only those in upper half of face (where eyes should be)
            valid_eyes = []
            face_upper_half = h // 2

            for (ex, ey, ew, eh) in eyes:
                # Eyes should be in upper half of face
                if ey < face_upper_half:
                    # Eyes should have reasonable aspect ratio (not too tall/wide)
                    aspect_ratio = ew / eh
                    if 0.8 < aspect_ratio < 2.5:
                        valid_eyes.append((ex, ey, ew, eh))

            # Only consider "focused" if we detect at least 2 valid eyes
            if len(valid_eyes) >= 2:
                looking_at_screen = True
                # Draw eye indicators (only first 2)
                for (ex, ey, ew, eh) in valid_eyes[:2]:
                    cv2.circle(frame, (x + ex + ew // 2, y + ey + eh // 2), 5, (255, 0, 0), -1)
                    # Draw small rectangle around eyes for debugging
                    cv2.rectangle(frame, (x + ex, y + ey), (x + ex + ew, y + ey + eh), (255, 0, 0), 1)

            # Add status text
            status = "FOCUSED" if looking_at_screen else "PRESENT"
            color = (0, 255, 0) if looking_at_screen else (0, 165, 255)
            cv2.putText(frame, status, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX,
                       0.6, color, 2)

        return face_detected, looking_at_screen, frame


class PomodoroTimer:
    """Handles Pomodoro timer logic"""

    def __init__(self, work_duration=25, break_duration=5):
        self.work_duration = work_duration * 60  # Convert to seconds
        self.break_duration = break_duration * 60
        self.time_remaining = self.work_duration
        self.is_work_session = True
        self.is_running = False
        self.is_paused = False
        self.sessions_completed = 0

    def set_durations(self, work_minutes, break_minutes):
        """Update work and break durations (only when timer is not running)"""
        if not self.is_running:
            self.work_duration = work_minutes * 60
            self.break_duration = break_minutes * 60
            if self.is_work_session:
                self.time_remaining = self.work_duration
            else:
                self.time_remaining = self.break_duration
            return True
        return False


    def start(self):
        """Start the timer"""
        self.is_running = True
        self.is_paused = False

    def pause(self):
        """Pause the timer"""
        self.is_paused = True

    def resume(self):
        """Resume the timer"""
        self.is_paused = False

    def stop(self):
        """Stop the timer"""
        self.is_running = False
        self.is_paused = False

    def reset(self):
        """Reset the timer to work session"""
        self.is_work_session = True
        self.time_remaining = self.work_duration
        self.is_running = False
        self.is_paused = False

    def tick(self, user_present=True):
        """Decrease timer by 1 second"""
        if not self.is_running:
            return

        # During work sessions: only count down when user is present
        # During break sessions: always count down (user can walk away)
        should_tick = False
        if self.is_work_session:
            # Work session - require presence and not paused
            should_tick = user_present and not self.is_paused
        else:
            # Break session - always run (unless manually paused)
            should_tick = not self.is_paused

        if should_tick:
            self.time_remaining -= 1

            # Check if timer completed
            if self.time_remaining <= 0:
                self.complete_session()

    def complete_session(self):
        """Complete current session and switch to next"""
        was_work_session = self.is_work_session

        if self.is_work_session:
            self.sessions_completed += 1

        # Switch session type
        self.is_work_session = not self.is_work_session

        if self.is_work_session:
            self.time_remaining = self.work_duration
        else:
            self.time_remaining = self.break_duration

        # Play sound notification when work session completes
        if was_work_session:
            try:
                # Play a pleasant beep sound (frequency, duration in ms)
                winsound.Beep(800, 300)  # 800Hz for 300ms
                winsound.Beep(1000, 300)  # 1000Hz for 300ms
            except:
                pass  # Silently fail if sound doesn't work

    def get_time_display(self):
        """Get formatted time string"""
        minutes = self.time_remaining // 60
        seconds = self.time_remaining % 60
        return f"{minutes:02d}:{seconds:02d}"

    def get_progress_percentage(self):
        """Get progress as percentage"""
        if self.is_work_session:
            total = self.work_duration
        else:
            total = self.break_duration

        return int((1 - self.time_remaining / total) * 100)


class CameraThread(QThread):
    """Thread for handling camera capture and face detection"""
    frame_ready = pyqtSignal(np.ndarray)
    face_status = pyqtSignal(bool, bool)  # face_detected, looking_at_screen

    def __init__(self):
        super().__init__()
        self.running = False
        self.face_detector = FaceDetector()

    def run(self):
        """Main camera loop"""
        cap = cv2.VideoCapture(0)
        self.running = True

        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue

            frame = cv2.flip(frame, 1)  # Mirror the frame

            # Detect face
            face_detected, looking_at_screen, frame = self.face_detector.detect_face(frame)

            # Emit signals
            self.face_status.emit(face_detected, looking_at_screen)
            self.frame_ready.emit(frame)

        cap.release()

    def stop(self):
        """Stop the camera thread"""
        self.running = False
        self.wait()


class SmartFocusTimerGUI(QMainWindow):
    """Main GUI for Smart Focus Timer application"""

    def __init__(self):
        super().__init__()
        self.timer = PomodoroTimer(work_duration=25, break_duration=5)
        self.user_present = False
        self.looking_at_screen = False
        self.compact_mode = False

        # For dragging compact window
        self.dragging = False
        self.drag_position = None

        self.init_ui()
        self.init_camera()

        # Timer for updating display
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(1000)  # Update every second

    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Smart Focus Timer - Pomodoro with Face Detection")
        self.setGeometry(100, 100, 1400, 800)

        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout()
        main_widget.setLayout(main_layout)

        # Left side - Timer and controls
        left_layout = QVBoxLayout()

        # Timer display
        timer_group = QGroupBox("Pomodoro Timer")
        timer_layout = QVBoxLayout()

        # Session type label
        self.session_label = QLabel("WORK SESSION")
        self.session_label.setAlignment(Qt.AlignCenter)
        self.session_label.setFont(QFont("Arial", 18, QFont.Bold))
        self.session_label.setStyleSheet("color: #2ecc71; padding: 10px;")
        timer_layout.addWidget(self.session_label)

        # Time display
        self.time_label = QLabel("25:00")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setFont(QFont("Arial", 72, QFont.Bold))
        self.time_label.setStyleSheet("color: #3498db; padding: 20px;")
        timer_layout.addWidget(self.time_label)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #3498db;
                border-radius: 5px;
                text-align: center;
                height: 30px;
                font-size: 14px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
            }
        """)
        timer_layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Ready to start")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Arial", 14))
        self.status_label.setStyleSheet("padding: 10px;")
        timer_layout.addWidget(self.status_label)

        timer_group.setLayout(timer_layout)
        left_layout.addWidget(timer_group)

        # Control buttons
        button_layout = QHBoxLayout()

        self.start_btn = QPushButton("▶ Start")
        self.start_btn.setFont(QFont("Arial", 14))
        self.start_btn.clicked.connect(self.start_timer)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                padding: 15px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover { background-color: #27ae60; }
        """)
        button_layout.addWidget(self.start_btn)

        self.pause_btn = QPushButton("⏸ Pause")
        self.pause_btn.setFont(QFont("Arial", 14))
        self.pause_btn.clicked.connect(self.pause_timer)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                padding: 15px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover { background-color: #e67e22; }
            QPushButton:disabled { background-color: #bdc3c7; }
        """)
        button_layout.addWidget(self.pause_btn)

        self.reset_btn = QPushButton("⟲ Reset")
        self.reset_btn.setFont(QFont("Arial", 14))
        self.reset_btn.clicked.connect(self.reset_timer)
        self.reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 15px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover { background-color: #c0392b; }
        """)
        button_layout.addWidget(self.reset_btn)

        left_layout.addLayout(button_layout)

        # Compact mode toggle button
        compact_button_layout = QHBoxLayout()
        self.compact_btn = QPushButton("📐 Compact Mode")
        self.compact_btn.setFont(QFont("Arial", 12))
        self.compact_btn.clicked.connect(self.toggle_compact_mode)
        self.compact_btn.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                padding: 10px;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover { background-color: #8e44ad; }
        """)
        compact_button_layout.addWidget(self.compact_btn)
        left_layout.addLayout(compact_button_layout)

        # Timer Settings
        settings_group = QGroupBox("Timer Settings")
        settings_layout = QGridLayout()

        # Work duration slider
        settings_layout.addWidget(QLabel("Work Duration:"), 0, 0)
        self.work_spinbox = QSpinBox()
        self.work_spinbox.setMinimum(1)
        self.work_spinbox.setMaximum(60)
        self.work_spinbox.setValue(25)
        self.work_spinbox.setSuffix(" min")
        self.work_spinbox.valueChanged.connect(self.update_timer_settings)
        settings_layout.addWidget(self.work_spinbox, 0, 1)

        # Break duration slider
        settings_layout.addWidget(QLabel("Break Duration:"), 1, 0)
        self.break_spinbox = QSpinBox()
        self.break_spinbox.setMinimum(1)
        self.break_spinbox.setMaximum(30)
        self.break_spinbox.setValue(5)
        self.break_spinbox.setSuffix(" min")
        self.break_spinbox.valueChanged.connect(self.update_timer_settings)
        settings_layout.addWidget(self.break_spinbox, 1, 1)

        # Info label
        self.settings_info = QLabel("⚠️ Can only change when timer is stopped")
        self.settings_info.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        self.settings_info.setAlignment(Qt.AlignCenter)
        self.settings_info.setVisible(False)
        settings_layout.addWidget(self.settings_info, 2, 0, 1, 2)

        settings_group.setLayout(settings_layout)
        left_layout.addWidget(settings_group)

        # Store references for compact mode
        self.timer_group = timer_group
        self.settings_group = settings_group

        main_layout.addLayout(left_layout, 2)

        # Right side - Camera feed and presence detection
        right_layout = QVBoxLayout()

        # Camera feed
        self.camera_title_label = QLabel("Camera Feed - Face Detection")
        self.camera_title_label.setAlignment(Qt.AlignCenter)
        self.camera_title_label.setFont(QFont("Arial", 12, QFont.Bold))
        right_layout.addWidget(self.camera_title_label)

        self.camera_label = QLabel()
        self.camera_label.setFixedSize(640, 480)
        self.camera_label.setStyleSheet("border: 3px solid #3498db; background-color: #2c3e50;")
        self.camera_label.mouseDoubleClickEvent = self.camera_double_click
        right_layout.addWidget(self.camera_label)

        # Presence indicator
        presence_group = QGroupBox("Presence Detection")
        presence_layout = QVBoxLayout()

        self.presence_indicator = QLabel("● AWAY")
        self.presence_indicator.setAlignment(Qt.AlignCenter)
        self.presence_indicator.setFont(QFont("Arial", 20, QFont.Bold))
        self.presence_indicator.setStyleSheet("""
            padding: 20px;
            background-color: #e74c3c;
            color: white;
            border-radius: 10px;
        """)
        presence_layout.addWidget(self.presence_indicator)

        self.attention_indicator = QLabel("Looking: Unknown")
        self.attention_indicator.setAlignment(Qt.AlignCenter)
        self.attention_indicator.setFont(QFont("Arial", 14))
        presence_layout.addWidget(self.attention_indicator)

        info_label = QLabel(
            "✓ Face detected = Timer runs\n"
            "✗ No face = Timer pauses (work sessions only)\n"
            "👁 Eyes detected = Actively focused"
        )
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setStyleSheet("padding: 10px; color: #7f8c8d;")
        presence_layout.addWidget(info_label)

        presence_group.setLayout(presence_layout)
        right_layout.addWidget(presence_group)

        # Store reference for compact mode
        self.presence_group = presence_group

        main_layout.addLayout(right_layout, 1)

        # Create close button for compact mode (hidden by default)
        self.compact_close_btn = QPushButton("×")
        self.compact_close_btn.setVisible(False)
        self.compact_close_btn.setFixedSize(30, 30)
        self.compact_close_btn.clicked.connect(self.toggle_compact_mode)
        self.compact_close_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(231, 76, 60, 0.8);
                color: white;
                border: none;
                border-radius: 15px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(192, 57, 43, 1.0);
            }
        """)
        self.compact_close_btn.setParent(self)  # Make it a child of main window

    def init_camera(self):
        """Initialize camera thread"""
        self.camera_thread = CameraThread()
        self.camera_thread.frame_ready.connect(self.update_camera_feed)
        self.camera_thread.face_status.connect(self.update_face_status)
        self.camera_thread.start()

    def update_camera_feed(self, frame):
        """Update camera feed display"""
        # In compact mode, overlay timer text on camera feed
        if self.compact_mode:
            # Draw timer text directly on frame
            time_text = self.timer.get_time_display()

            # Get frame dimensions
            h, w = frame.shape[:2]

            # Add semi-transparent black background for text
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (w, 50), (0, 0, 0), -1)
            frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

            # Draw the timer text
            font_scale = 1.2
            thickness = 3
            cv2.putText(frame, time_text, (w//2 - 60, 35),
                       cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        self.camera_label.setPixmap(pixmap.scaled(
            self.camera_label.width(),
            self.camera_label.height(),
            Qt.KeepAspectRatio
        ))

    def update_face_status(self, face_detected, looking_at_screen):
        """Update face detection status"""
        self.user_present = face_detected
        self.looking_at_screen = looking_at_screen

        if face_detected:
            self.presence_indicator.setText("● PRESENT")
            self.presence_indicator.setStyleSheet("""
                padding: 20px;
                background-color: #2ecc71;
                color: white;
                border-radius: 10px;
            """)

            if looking_at_screen:
                self.attention_indicator.setText("👁 Looking: FOCUSED")
                self.attention_indicator.setStyleSheet("color: #2ecc71; font-weight: bold;")
            else:
                self.attention_indicator.setText("👁 Looking: PRESENT")
                self.attention_indicator.setStyleSheet("color: #f39c12;")
        else:
            self.presence_indicator.setText("● AWAY")
            self.presence_indicator.setStyleSheet("""
                padding: 20px;
                background-color: #e74c3c;
                color: white;
                border-radius: 10px;
            """)
            self.attention_indicator.setText("👁 Looking: NOT DETECTED")
            self.attention_indicator.setStyleSheet("color: #e74c3c;")

    def start_timer(self):
        """Start the timer"""
        self.timer.start()
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.update_status()

    def pause_timer(self):
        """Pause/Resume the timer"""
        if self.timer.is_paused:
            self.timer.resume()
            self.pause_btn.setText("⏸ Pause")
        else:
            self.timer.pause()
            self.pause_btn.setText("▶ Resume")
        self.update_status()

    def reset_timer(self):
        """Reset the timer"""
        self.timer.reset()
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("⏸ Pause")
        self.settings_info.setVisible(False)
        self.update_display()
        self.update_status()

    def update_timer_settings(self):
        """Update timer durations from spinboxes"""
        work_min = self.work_spinbox.value()
        break_min = self.break_spinbox.value()

        success = self.timer.set_durations(work_min, break_min)
        if success:
            self.settings_info.setVisible(False)
            self.update_display()
        else:
            # Show warning if timer is running
            self.settings_info.setVisible(True)

    def camera_double_click(self, _event):
        """Double-click on camera to exit compact mode"""
        if self.compact_mode:
            self.toggle_compact_mode()

    def mousePressEvent(self, event):
        """Handle mouse press for dragging in compact mode"""
        if self.compact_mode and event.button() == Qt.LeftButton:
            self.dragging = True
            # Calculate offset from window top-left
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            self.setCursor(QCursor(Qt.ClosedHandCursor))  # Visual feedback
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event):
        """Handle mouse move for dragging in compact mode"""
        if self.compact_mode and self.dragging and event.buttons() == Qt.LeftButton:
            # Move window maintaining the offset
            self.move(event.globalPos() - self.drag_position)
            event.accept()
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        """Handle mouse release after dragging"""
        if self.compact_mode and event.button() == Qt.LeftButton:
            self.dragging = False
            self.setCursor(QCursor(Qt.OpenHandCursor))  # Back to open hand
            event.accept()
        else:
            event.ignore()

    def mouseDoubleClickEvent(self, event):
        """Handle double-click to exit compact mode"""
        if self.compact_mode:
            self.toggle_compact_mode()
            event.accept()
        else:
            event.ignore()

    def contextMenuEvent(self, event):
        """Handle right-click context menu in compact mode"""
        if self.compact_mode:
            menu = QMenu(self)

            # Exit compact mode action
            exit_compact_action = QAction("Exit Compact Mode", self)
            exit_compact_action.triggered.connect(self.toggle_compact_mode)
            menu.addAction(exit_compact_action)

            # Close application action
            close_action = QAction("Close Application", self)
            close_action.triggered.connect(self.close)
            menu.addAction(close_action)

            menu.exec_(event.globalPos())
            event.accept()
        else:
            event.ignore()

    def enterEvent(self, event):
        """Show cursor as draggable when entering compact window"""
        if self.compact_mode:
            self.setCursor(QCursor(Qt.OpenHandCursor))
        super().enterEvent(event)

    def toggle_compact_mode(self):
        """Toggle between normal and compact mode"""
        self.compact_mode = not self.compact_mode

        if self.compact_mode:
            # Switch to compact mode - Microsoft Teams style
            self.compact_btn.setText("📐 Normal Mode")

            # Hide ALL UI elements except camera feed
            self.timer_group.setVisible(False)
            self.settings_group.setVisible(False)
            self.presence_group.setVisible(False)
            self.camera_title_label.setVisible(False)
            self.start_btn.setVisible(False)
            self.pause_btn.setVisible(False)
            self.reset_btn.setVisible(False)
            self.compact_btn.setVisible(False)

            # Proper window flags for floating compact mode
            self.setWindowFlags(
                Qt.Window |                    # Independent window
                Qt.FramelessWindowHint |       # No title bar/borders
                Qt.WindowStaysOnTopHint |      # Always visible on top
                Qt.Tool                        # Doesn't appear in taskbar
            )

            # Portrait size - Bigger for better visibility (280x350)
            self.setFixedSize(280, 350)

            # Add margin to camera label to center it and make border symmetrical
            self.camera_label.setFixedSize(264, 264)  # Slightly smaller for even margins

            # Get the central widget and add margins for symmetrical border
            central_widget = self.centralWidget()
            if central_widget:
                central_widget.layout().setContentsMargins(6, 6, 6, 6)  # Even margins all around

            # Rounded corners and border styling - black border for blending
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #2c3e50;
                    border: 3px solid #000000;
                    border-radius: 12px;
                }
            """)
            self.camera_label.setStyleSheet("""
                QLabel {
                    border: none;
                    background-color: black;
                    border-radius: 8px;
                }
            """)

            # Show and position the close button in top-right corner
            self.compact_close_btn.setVisible(True)
            self.compact_close_btn.move(self.width() - 35, 5)  # Top-right corner
            self.compact_close_btn.raise_()  # Bring to front

            # Show cursor as draggable
            self.setCursor(QCursor(Qt.OpenHandCursor))

            # Show the window with new flags
            self.show()
        else:
            # Switch back to normal mode
            self.compact_btn.setText("📐 Compact Mode")

            # Hide the close button
            self.compact_close_btn.setVisible(False)

            # Show all UI elements again
            self.timer_group.setVisible(True)
            self.settings_group.setVisible(True)
            self.presence_group.setVisible(True)
            self.camera_title_label.setVisible(True)
            self.start_btn.setVisible(True)
            self.pause_btn.setVisible(True)
            self.reset_btn.setVisible(True)
            self.compact_btn.setVisible(True)

            # Restore normal margins
            central_widget = self.centralWidget()
            if central_widget and central_widget.layout():
                central_widget.layout().setContentsMargins(0, 0, 0, 0)

            # Remove fixed size
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)

            # Restore normal window flags
            self.setWindowFlags(Qt.Window)

            # Restore styling
            self.setStyleSheet("")
            self.camera_label.setStyleSheet("border: 3px solid #3498db; background-color: #2c3e50;")

            # Resize window to normal size
            self.setGeometry(100, 100, 1400, 800)
            self.camera_label.setFixedSize(640, 480)

            # Reset cursor
            self.setCursor(QCursor(Qt.ArrowCursor))

            # Show the window with new flags
            self.show()

    def update_display(self):
        """Update all display elements"""
        # Tick the timer
        self.timer.tick(self.user_present)

        # Update time display
        self.time_label.setText(self.timer.get_time_display())

        # Update progress bar
        self.progress_bar.setValue(self.timer.get_progress_percentage())

        # Update session type
        if self.timer.is_work_session:
            self.session_label.setText("WORK SESSION")
            self.session_label.setStyleSheet("color: #2ecc71; padding: 10px; font-weight: bold;")
            self.time_label.setStyleSheet("color: #3498db; padding: 20px;")
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border: 2px solid #3498db;
                    border-radius: 5px;
                    text-align: center;
                    height: 30px;
                    font-size: 14px;
                }
                QProgressBar::chunk {
                    background-color: #3498db;
                }
            """)
        else:
            self.session_label.setText("BREAK TIME")
            self.session_label.setStyleSheet("color: #f39c12; padding: 10px; font-weight: bold;")
            self.time_label.setStyleSheet("color: #f39c12; padding: 20px;")
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    border: 2px solid #f39c12;
                    border-radius: 5px;
                    text-align: center;
                    height: 30px;
                    font-size: 14px;
                }
                QProgressBar::chunk {
                    background-color: #f39c12;
                }
            """)

        # Update status
        self.update_status()

    def update_status(self):
        """Update status label"""
        if not self.timer.is_running:
            self.status_label.setText("Ready to start")
        elif self.timer.is_paused:
            self.status_label.setText("⏸ Paused (manual)")
        elif not self.user_present and self.timer.is_work_session:
            self.status_label.setText("⏸ Paused - You're away!")
        elif self.timer.is_work_session:
            if self.looking_at_screen:
                self.status_label.setText("✓ Working - Focused!")
            else:
                self.status_label.setText("✓ Working - Present")
        else:
            self.status_label.setText("☕ Break time - Relax!")

    def closeEvent(self, event):
        """Handle window close event"""
        self.camera_thread.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = SmartFocusTimerGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
