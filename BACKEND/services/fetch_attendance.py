import boto3
import argparse
from prettytable import PrettyTable

# ================= DYNAMODB =================
TABLE_NAME = "FaceAttendanceLogs"
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
attendance_table = dynamodb.Table(TABLE_NAME)

def fetch_attendance(rollno=None, date_filter=None, start=None, end=None):
    """
    Fetch attendance logs from DynamoDB.
    Filters:
    - rollno
    - exact date
    - date range
    """
    response = attendance_table.scan()
    items = response.get("Items", [])

    logs = []
    for item in items:
        roll_no = item.get("RollNo", "Unknown")
        name = item.get("StudentName", "Unknown")
        timestamp = item.get("Timestamp", "Unknown")

        # Apply filters
        if rollno and rollno != roll_no:
            continue
        if date_filter and not timestamp.startswith(date_filter):
            continue
        if start and end and not (start <= timestamp[:10] <= end):
            continue

        logs.append((roll_no, name, timestamp))

    # Display table
    table = PrettyTable(["Roll No", "Student Name", "Timestamp"])
    for log in logs:
        table.add_row(log)

    if logs:
        print("\n📋 Attendance Logs:")
        print(table)
    else:
        print("⚠️ No attendance logs found.")

    return logs

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch attendance logs")
    parser.add_argument("--rollno", type=str, help="Filter by Roll Number")
    parser.add_argument("--date", type=str, help="Filter by date (YYYY-MM-DD)")
    parser.add_argument("--start", type=str, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, help="End date (YYYY-MM-DD)")
    args = parser.parse_args()

    fetch_attendance(
        rollno=args.rollno,
        date_filter=args.date,
        start=args.start,
        end=args.end
    )
