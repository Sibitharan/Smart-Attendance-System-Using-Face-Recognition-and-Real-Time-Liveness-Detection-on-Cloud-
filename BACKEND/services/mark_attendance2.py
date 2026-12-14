import cv2
import time
import uuid
import datetime
import numpy as np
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

# ================= VOICE ENGINE (SAFE VERSION) =================
engine = pyttsx3.init()
engine.setProperty("rate", 160)

voice_lock = threading.Lock()

def speak(text):
    print("🔊", text)

    def run_voice():
        with voice_lock:
            engine.say(text)
            engine.runAndWait()

    threading.Thread(target=run_voice, daemon=True).start()


# ================= FACE DETECTOR =================
haar_face = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

prev_face_area = None


# ================= LIVENESS =================
def detect_liveness(frame):
    global prev_face_area

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = haar_face.detectMultiScale(gray, 1.2, 5, minSize=(120, 120))

    if len(faces) == 0:
        prev_face_area = None
        return False

    (x, y, w, h) = faces[0]
    area = w * h

    if prev_face_area is None:
        prev_face_area = area
        return False

    movement = abs(area - prev_face_area)
    prev_face_area = area

    return movement > 80


# ================= MAIN FUNCTION =================
def capture_and_mark():

    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        print("❌ Camera error")
        return

    speak("Please look at the camera and move your head")

    start = time.time()
    timeout = 12

    liveness_verified = False

    while True:
        ret, frame = cam.read()
        if not ret:
            continue

        frame = cv2.resize(frame, (800, 800))
        cv2.imshow("Liveness", frame)

        if detect_liveness(frame):
            speak("Liveness verified")
            liveness_verified = True
            break

        if time.time() - start > timeout:
            speak("Liveness failed")
            cam.release()
            cv2.destroyAllWindows()
            return

        if cv2.waitKey(1) & 0xFF == ord("q"):
            cam.release()
            cv2.destroyAllWindows()
            return

    if not liveness_verified:
        return

    # ================= FACE DETECT =================
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = haar_face.detectMultiScale(gray, 1.2, 5, minSize=(120, 120))

    if len(faces) == 0:
        speak("No face detected")
        cam.release()
        cv2.destroyAllWindows()
        return

    (x, y, w, h) = faces[0]

    # ================= ANTI SPOOF =================
    real, avg, var = deep_anti_spoof_temporal(frame, (x, y, w, h))

    if not real:
        speak("Spoof detected. Attendance blocked")
        cam.release()
        cv2.destroyAllWindows()
        return

    speak("Real face confirmed")

    # ================= CAPTURE IMAGE =================
    img_name = f"capture_{uuid.uuid4()}.jpg"
    cv2.imwrite(img_name, frame)

    s3_key = f"attendance/{img_name}"
    upload_to_s3(img_name, s3_key)

    roll_no = search_face(s3_key)

    if roll_no:
        student = get_student_contacts(roll_no)
        ts = datetime.datetime.now().isoformat()

        # 1️⃣ Log attendance
        log_attendance(roll_no, student["StudentName"], ts)

        # 2️⃣ SMS
        msg = f"Attendance marked for {student['StudentName']} at {ts}"
        send_sms(student["StudentPhone"], msg)
        send_sms(student["ParentPhone"], msg)

        # 3️⃣ Email
        send_email(student["StudentEmail"], student["StudentName"], ts)

        # 4️⃣ Monthly Attendance Alert
        percentage = calculate_monthly_percentage(roll_no)
        send_low_attendance_alert(student, percentage)

        speak("Attendance marked successfully")
        print(f"✅ Attendance marked for {roll_no}")

    else:
        speak("Face not recognized")

    cam.release()
    cv2.destroyAllWindows()


# ================= AUTO SESSION =================
if __name__ == "__main__":

    session_start = time.time()
    session_duration = 600  # 10 minutes

    print("Attendance session started...")

    while time.time() - session_start < session_duration:
        capture_and_mark()
        time.sleep(3)

    print("Attendance session ended automatically.")