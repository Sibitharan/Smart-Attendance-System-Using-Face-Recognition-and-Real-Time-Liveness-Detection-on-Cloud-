

import cv2
import time
import uuid
import datetime
import os
import pyttsx3
import threading

from .aws_helpers import (
    upload_to_s3,
    search_face,
    log_attendance,
    get_student_contacts,
    send_sms,
    send_email,
    calculate_monthly_percentage,
    send_low_attendance_alert
)

from .anti_spoof_dl import deep_anti_spoof_temporal


# ================= CONFIGURATION =================

CAMERA_INDEX = 0
FRAME_WIDTH = 800

LIVENESS_TIMEOUT = 12
SAMPLE_TIMEOUT = 6
REQUIRED_SAMPLES = 6
SAMPLE_INTERVAL = 0.25

SESSION_DURATION = 600       # 10 minutes
RETRY_INTERVAL = 3            # Wait before next student capture

haar_face = cv2.CascadeClassifier(
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

if haar_face.empty():
    raise RuntimeError("Haar face detector failed to load")


# ================= VOICE ENGINE =================

engine = pyttsx3.init()
engine.setProperty("rate", 160)

voice_lock = threading.Lock()


def speak(text):
    print("VOICE:", text)

    def run_voice():
        with voice_lock:
            engine.say(text)
            engine.runAndWait()

    threading.Thread(
        target=run_voice,
        daemon=True
    ).start()


# ================= FRAME PROCESSING =================

def resize_frame(frame):
    """Resize while preserving original aspect ratio."""

    if frame is None:
        return None

    height, width = frame.shape[:2]

    if width <= FRAME_WIDTH:
        return frame

    ratio = FRAME_WIDTH / float(width)
    new_height = int(height * ratio)

    return cv2.resize(
        frame,
        (FRAME_WIDTH, new_height),
        interpolation=cv2.INTER_AREA
    )


def detect_faces(frame):
    """Return detected face boxes."""

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = haar_face.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(120, 120)
    )

    return faces


def get_largest_face(faces):
    """Select the largest detected face."""

    if len(faces) == 0:
        return None

    return max(
        faces,
        key=lambda face: face[2] * face[3]
    )


# ================= HEAD MOVEMENT CHECK =================

def detect_liveness(frame, previous_box):
    """
    Preliminary movement challenge.

    Checks face centre displacement or face-size change.
    This is not a standalone anti-spoof guarantee.
    """

    faces = detect_faces(frame)
    face = get_largest_face(faces)

    if face is None:
        return False, None

    x, y, w, h = map(int, face)
    current_box = (x, y, w, h)

    if previous_box is None:
        return False, current_box

    px, py, pw, ph = previous_box

    previous_center_x = px + pw / 2.0
    previous_center_y = py + ph / 2.0

    current_center_x = x + w / 2.0
    current_center_y = y + h / 2.0

    center_movement = (
        (current_center_x - previous_center_x) ** 2
        +
        (current_center_y - previous_center_y) ** 2
    ) ** 0.5

    reference_width = max(pw, 1)

    position_changed = (
        center_movement > reference_width * 0.12
    )

    previous_area = pw * ph
    current_area = w * h

    area_change = abs(
        current_area - previous_area
    ) / max(previous_area, 1)

    size_changed = area_change > 0.20

    return (
        position_changed or size_changed,
        current_box
    )


# ================= TEMPORAL FRAME CAPTURE =================

def capture_anti_spoof_samples(cam):
    """
    Capture six webcam frames with face consistency checks.

    Each sample contains:
        (frame, face_box)
    """

    samples = []

    print("Capturing frames for anti-spoof analysis...")

    start_time = time.monotonic()
    next_sample_time = start_time

    reference_box = None
    max_size_change = 0.30

    while (
        len(samples) < REQUIRED_SAMPLES
        and time.monotonic() - start_time < SAMPLE_TIMEOUT
    ):

        ret, raw_frame = cam.read()

        if not ret or raw_frame is None:
            continue

        frame = resize_frame(raw_frame)

        if time.monotonic() < next_sample_time:
            continue

        faces = detect_faces(frame)
        face = get_largest_face(faces)

        if face is None:
            print("No face detected. Waiting...")
            continue

        x, y, w, h = map(int, face)

        if w <= 0 or h <= 0:
            continue

        current_box = (x, y, w, h)

        if reference_box is None:
            reference_box = current_box

        else:
            _, _, ref_w, ref_h = reference_box

            width_change = abs(w - ref_w) / max(ref_w, 1)
            height_change = abs(h - ref_h) / max(ref_h, 1)

            if (
                width_change > max_size_change
                or height_change > max_size_change
            ):
                print("Face size changed significantly. Skipping frame.")
                continue

        samples.append(
            (frame.copy(), current_box)
        )

        next_sample_time = (
            time.monotonic() + SAMPLE_INTERVAL
        )

        print(
            f"Captured frame "
            f"{len(samples)}/{REQUIRED_SAMPLES} "
            f"| Face box: {current_box}"
        )

        display_frame = frame.copy()

        cv2.rectangle(
            display_frame,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        cv2.imshow(
            "Anti-spoof capture",
            display_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("Capture cancelled")
            return None

    if len(samples) < REQUIRED_SAMPLES:
        print(
            f"Insufficient consistent frames: "
            f"{len(samples)}/{REQUIRED_SAMPLES}"
        )
        return None

    print("Six consistent frames captured successfully.")

    return samples


# ================= SINGLE STUDENT ATTENDANCE =================

def capture_and_mark(seen_roll_nos):

    cam = cv2.VideoCapture(CAMERA_INDEX)

    if not cam.isOpened():
        print("Camera error")
        cam.release()
        return

    try:

        # ================= HEAD MOVEMENT CHALLENGE =================

        speak(
            "Please look at the camera "
            "and move your head slowly"
        )

        print("Starting head movement verification...")

        start_time = time.monotonic()

        previous_box = None
        liveness_verified = False

        while (
            time.monotonic() - start_time
            < LIVENESS_TIMEOUT
        ):

            ret, raw_frame = cam.read()

            if not ret or raw_frame is None:
                continue

            frame = resize_frame(raw_frame)

            verified, current_box = detect_liveness(
                frame,
                previous_box
            )

            if current_box is not None:
                previous_box = current_box

            cv2.imshow("Liveness", frame)

            if verified:
                liveness_verified = True

                print("Head movement detected.")

                speak("Liveness movement detected")
                break

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("Capture cancelled")
                return

        if not liveness_verified:
            speak("Liveness verification failed")
            return

        # ================= CAPTURE SIX FRAMES =================

        samples = capture_anti_spoof_samples(cam)

        if samples is None:
            speak("Unable to capture enough frames")
            return

        frame = samples[-1][0].copy()

        # ================= DEEP ANTI-SPOOF =================

        print("Running MiniFASNetV2 anti-spoof analysis...")

        real, avg, variance = deep_anti_spoof_temporal(
            samples
        )

        print(f"Average real probability: {avg:.4f}")
        print(f"Probability variance: {variance:.6f}")

        if not real:
            speak("Spoof detected. Attendance blocked")
            return

        speak("Real face confirmed")

        # ================= SAVE IMAGE =================

        img_name = f"capture_{uuid.uuid4().hex}.jpg"

        saved = cv2.imwrite(
            img_name,
            frame
        )

        if not saved:
            print("Failed to save attendance image")
            return

        s3_key = f"attendance/{img_name}"

        # ================= AWS UPLOAD =================

        upload_to_s3(
            img_name,
            s3_key
        )

        # ================= FACE RECOGNITION =================

        roll_no = search_face(s3_key)

        if not roll_no:
            speak("Face not recognized")
            return

        # ================= DUPLICATE PREVENTION =================

        if roll_no in seen_roll_nos:
            print(
                f"Attendance already marked in this session: {roll_no}"
            )
            speak("Attendance already marked")
            return

        student = get_student_contacts(roll_no)

        if not student:
            speak("Student details not found")
            return

        timestamp = datetime.datetime.now().isoformat()

        # ================= ATTENDANCE LOG =================

        log_attendance(
            roll_no,
            student["StudentName"],
            timestamp
        )

        # Remember this student for the current session.
        seen_roll_nos.add(roll_no)

        # ================= NOTIFICATIONS =================

        message = (
            f"Attendance marked for "
            f"{student['StudentName']} at {timestamp}"
        )

        send_sms(
            student["StudentPhone"],
            message
        )

        send_sms(
            student["ParentPhone"],
            message
        )

        send_email(
            student["StudentEmail"],
            student["StudentName"],
            timestamp
        )

        # ================= MONTHLY ATTENDANCE =================

        percentage = calculate_monthly_percentage(
            roll_no
        )

        send_low_attendance_alert(
            student,
            percentage
        )

        speak("Attendance marked successfully")

        print(
            f"Attendance marked successfully for {roll_no}"
        )

    except Exception as error:

        print(
            f"Attendance processing error: {error}"
        )

        speak("Attendance processing failed")

    finally:

        cam.release()
        cv2.destroyAllWindows()


# ================= AUTOMATIC 10-MINUTE SESSION =================

def run_attendance_session():

    session_start = time.monotonic()
    session_end = session_start + SESSION_DURATION

    seen_roll_nos = set()

    print("\n===================================")
    print("ATTENDANCE SESSION STARTED")
    print("Session Duration: 10 Minutes")
    print("Waiting for students...")
    print("===================================\n")

    speak("Attendance session started")

    try:

        while time.monotonic() < session_end:

            remaining = int(
                session_end - time.monotonic()
            )

            print(
                f"\nSession time remaining: "
                f"{remaining // 60} min {remaining % 60} sec"
            )

            print("Ready for next student...")

            capture_and_mark(seen_roll_nos)

            # Wait before attempting the next student.
            remaining_time = session_end - time.monotonic()

            if remaining_time <= 0:
                break

            time.sleep(
                min(RETRY_INTERVAL, remaining_time)
            )

    except KeyboardInterrupt:

        print("\nAttendance session stopped manually.")

    finally:

        cv2.destroyAllWindows()

        print("\n===================================")
        print("ATTENDANCE SESSION COMPLETED")
        print(
            f"Unique students marked: {len(seen_roll_nos)}"
        )
        print("===================================\n")

        speak("Attendance session completed")


# ================= PROGRAM ENTRY POINT =================

if __name__ == "__main__":

    run_attendance_session()
