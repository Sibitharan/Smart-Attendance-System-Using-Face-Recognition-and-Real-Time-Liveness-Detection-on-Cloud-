from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3
from boto3.dynamodb.conditions import Key

app = Flask(__name__)
CORS(app)

dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')

authentication_table = dynamodb.Table('Authentication')
attendance_table = dynamodb.Table('FaceAttendanceLogs')

# ================= STUDENT LOGIN =================
@app.route('/student/login', methods=['POST'])
def student_login():
    data = request.json
    roll_no = data.get('username')
    password = data.get('password')

    response = authentication_table.get_item(Key={'RollNo': roll_no})

    if 'Item' in response and response['Item']['Password'] == password:
        return jsonify({"status": "success"})
    else:
        return jsonify({"status": "failed"}), 401


# ================= STUDENT REPORT =================
@app.route('/student/report/<roll_no>', methods=['GET'])
def student_report(roll_no):
    response = attendance_table.query(
        KeyConditionExpression=Key('RollNo').eq(roll_no)
    )
    return jsonify(response['Items'])


# ================= ADMIN SUMMARY =================
@app.route('/admin/summary', methods=['GET'])
def admin_summary():
    response = attendance_table.scan()
    items = response['Items']

    total = len(items)
    present = len([i for i in items if i['status'] == 'Present'])
    absent = total - present

    return jsonify({
        "total_records": total,
        "present": present,
        "absent": absent
    })


@app.route("/")
def home():
    return "AWS Management Running Successfully 🚀"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)