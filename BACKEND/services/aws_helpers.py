import boto3
import boto3
import os
from dotenv import load_dotenv
from botocore.exceptions import ClientError
import datetime

load_dotenv()

# ================= AWS CLIENTS =================
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
s3 = boto3.client("s3", region_name="ap-south-1")
rekognition = boto3.client("rekognition", region_name="ap-south-1")
sns = boto3.client("sns", region_name="ap-south-1")
ses = boto3.client("ses", region_name="ap-south-1")

# ================= RESOURCES =================
BUCKET_NAME = "sibitharan-attendance-bucket"
COLLECTION_ID = "students"
ATTENDANCE_TABLE = "FaceAttendanceLogs"
STUDENTS_TABLE = "Students"

attendance_table = dynamodb.Table(ATTENDANCE_TABLE)
students_table = dynamodb.Table(STUDENTS_TABLE)

# ================= REKOGNITION CONFIG =================
FACE_MATCH_THRESHOLD = float(
    os.getenv("REKOGNITION_FACE_MATCH_THRESHOLD", "99")
)

if not 0 <= FACE_MATCH_THRESHOLD <= 100:
    raise ValueError("Rekognition threshold must be between 0 and 100")

# ================= UPLOAD =================
def upload_to_s3(file_path, s3_key):
    s3.upload_file(file_path, BUCKET_NAME, s3_key)
    print(f"✅ Uploaded to s3://{BUCKET_NAME}/{s3_key}")

# ================= FACE SEARCH =================
def search_face(s3_key):
    try:
        res = rekognition.search_faces_by_image(
            CollectionId=COLLECTION_ID,
            Image={
                "S3Object": {
                    "Bucket": BUCKET_NAME,
                    "Name": s3_key
                }
            },
            FaceMatchThreshold=FACE_MATCH_THRESHOLD,
            MaxFaces=1
        )

        matches = res.get("FaceMatches", [])

        if matches:
            match = matches[0]

            similarity = match["Similarity"]
            roll_no = match["Face"]["ExternalImageId"]

            print(f"Face Match: {similarity:.2f}%")
            print(f"Matched Student: {roll_no}")

            return roll_no

        print("No matching face found.")
        return None

    except rekognition.exceptions.InvalidParameterException as e:
        print("Rekognition error:", e)
        return None

    except Exception as e:
        print("Face search failed:", e)
        return None

# ================= STUDENT DETAILS =================
def get_student_contacts(roll_no):
    try:
        res = students_table.get_item(Key={"RollNo": roll_no})
        return res.get("Item")
    except Exception as e:
        print("❌ DynamoDB error:", e)
        return None

# ================= SMS =================
def send_sms(phone, message):
    try:
        sns.publish(PhoneNumber=phone, Message=message)
        print(f"📩 SMS sent to {phone}")
    except Exception as e:
        print("❌ SMS failed:", e)

# ================= EMAIL =================
def send_email(to_email, student_name, timestamp):
    try:
        ses.send_email(
            Source="sibitharanwolf@gmail.com",  # VERIFIED EMAIL
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": "Attendance Confirmation"},
                "Body": {
                    "Text": {
                        "Data": f"""
Attendance Confirmation

Student Name: {student_name}
Date & Time: {timestamp}
Status: Present
"""
                    }
                }
            }
        )
        print(f"📧 Email sent to {to_email}")
    except ClientError as e:
        print("❌ Email failed:", e)

# ================= LOG ATTENDANCE =================
def log_attendance(roll_no, name, timestamp):
    attendance_table.put_item(
        Item={
            "RollNo": roll_no,
            "StudentName": name,
            "Timestamp": timestamp
        }
    )

# ================= MONTHLY SUMMARY =================
def calculate_monthly_percentage(roll_no):
    res = attendance_table.scan(
        FilterExpression="RollNo = :r",
        ExpressionAttributeValues={":r": roll_no}
    )
    present_days = len(res["Items"])
    total_days = 26  # assume working days
    return int((present_days / total_days) * 100)

# ================= LOW ATTENDANCE ALERT =================
def send_low_attendance_alert(student, percentage):
    if percentage < 75:
        msg = f"⚠️ Attendance Alert: {student['StudentName']} has {percentage}% attendance"
        send_sms(student["ParentPhone"], msg)

