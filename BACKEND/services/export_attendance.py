import boto3
import csv
import datetime
import argparse

# ================= DYNAMODB =================
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
table = dynamodb.Table("FaceAttendanceLogs")

def export_to_csv(date=None, start_date=None, end_date=None, rollno=None):
    response = table.scan()
    items = response.get("Items", [])

    # Filter by exact date
    if date:
        items = [
            item for item in items
            if item.get("Timestamp", "").startswith(date)
        ]

    # Filter by date range
    elif start_date and end_date:
        items = [
            item for item in items
            if start_date <= item.get("Timestamp", "")[:10] <= end_date
        ]

    # Filter by Roll Number
    if rollno:
        items = [
            item for item in items
            if item.get("RollNo") == rollno
        ]

    # File naming
    filename_parts = []
    if rollno:
        filename_parts.append(rollno)
    if date:
        filename_parts.append(date)
    if start_date and end_date:
        filename_parts.append(f"{start_date}_to_{end_date}")
    if not filename_parts:
        filename_parts.append(datetime.date.today().isoformat())

    filename = f"attendance_{'_'.join(filename_parts)}.csv"

    # Write CSV
    with open(filename, "w", newline="") as csvfile:
        fieldnames = ["RollNo", "StudentName", "Timestamp"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for item in items:
            writer.writerow({
                "RollNo": item.get("RollNo", ""),
                "StudentName": item.get("StudentName", ""),
                "Timestamp": item.get("Timestamp", "")
            })

    print(f"✅ Attendance logs exported successfully to {filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export attendance to CSV")
    parser.add_argument("--date", help="Export logs for a specific date (YYYY-MM-DD)")
    parser.add_argument("--start", help="Start date for range (YYYY-MM-DD)")
    parser.add_argument("--end", help="End date for range (YYYY-MM-DD)")
    parser.add_argument("--rollno", help="Filter logs for a specific Roll Number")
    args = parser.parse_args()

    export_to_csv(
        date=args.date,
        start_date=args.start,
        end_date=args.end,
        rollno=args.rollno
    )
