# Face Recognition Attendance System

## Complete Deployment Guide (Backend + Frontend)

This document provides the **complete deployment and execution guide** for the **Face Recognition Attendance System**.
The system consists of two main components:

1. **Backend (Core AI Processing System)** – Runs on AWS EC2 and performs face recognition, liveness detection, attendance marking, and notification services.
2. **Frontend (Dashboard System)** – Hosted on Amazon S3 and used for viewing attendance records and exporting data.

---

# BACKEND DEPLOYMENT GUIDE

## Face Recognition Attendance System – AWS EC2 Backend

The backend is responsible for all **AI processing, face recognition, attendance marking, and notification services**, while the frontend is used only for **viewing attendance data and exporting records**.

The backend runs on an **AWS EC2 Ubuntu server** and integrates with multiple AWS services including **Amazon S3, Amazon Rekognition, Amazon DynamoDB, Amazon SNS, and Amazon SES**.

---

# 1. Backend Responsibilities

The backend performs the following tasks:

• Captures student face using webcam
• Detects face using OpenCV Haarcascade
• Performs liveness detection using head movement
• Runs deep learning anti-spoof detection using a CNN model with temporal analysis
• Uploads captured image to Amazon S3
• Sends image to AWS Rekognition for face matching
• Retrieves student information using the matched ID
• Stores attendance records in DynamoDB
• Sends SMS notification to student and parent
• Sends email notification to student
• Generates absence alerts for missing attendance

If any of the following conditions occur, **attendance is automatically blocked**:

• Liveness detection fails
• Face is not recognized
• Spoof attack is detected

---

# 2. Backend System Architecture

Camera Capture
↓

Face Detection (OpenCV Haarcascade)
↓

Liveness Detection (Head Movement)

↓

Anti-Spoof Detection (CNN Deep Learning Model)

↓

Image Upload to Amazon S3

↓

Face Matching using AWS Rekognition

↓

Retrieve Student Data

↓

Store Attendance in DynamoDB

↓

Send SMS and Email Notifications

↓

Frontend Dashboard displays attendance records

---

# 3. System Requirements

Backend Server Environment:

AWS EC2 Instance
Operating System: Ubuntu 20.04 / 22.04

Minimum Hardware:

CPU : 2 vCPUs
RAM : 4 GB
Storage : 20 GB

Software Requirements:

Python 3.10
OpenCV
TensorFlow / Keras
AWS CLI
Flask API

---

# 4. Connect to EC2 Server

Connect to the EC2 instance using SSH.

```bash
ssh -i "For EC2.pem" ubuntu@3.111.38.83 
```

Explanation:

attendance-key.pem → EC2 private key
ubuntu → default Ubuntu username
EC2_PUBLIC_IP → public IP address of the EC2 instance

---

# 5. Update System Packages

```bash
sudo apt update
sudo apt upgrade -y
```

Explanation:

Updates the Ubuntu system packages and installs security updates.

---

# 6. Install Required Software

```bash
sudo apt install python3 python3-pip python3-venv git -y
```

Explanation:

python3 → Python runtime
pip3 → Python package manager
venv → virtual environment support
git → used to clone the project repository

---
Navigate to backend directory.

```bash
cd Face_Recognition_Attendance_AWS/BACKEND
```

Explanation:

opens the backend folder.

---

# 8. Create Python Virtual Environment

```bash
python3 -m venv venv
```

Activate the environment.

```bash
source venv/bin/activate
```

Explanation:

A virtual environment isolates project dependencies from the system Python installation.

---

# 9. Install Backend Dependencies

Install required Python libraries.

```bash
pip install -r requirements.txt 
```

Explanation:

opencv-python → webcam access and face detection
numpy → numerical computation
boto3 → AWS SDK for interacting with AWS services
flask → backend API framework
tensorflow/keras → CNN model for anti-spoof detection

---

# 10. Configure AWS Credentials

```bash
aws configure
```

Enter the following details:

AWS Access Key ID
AWS Secret Access Key
Default Region: ap-south-1
Output Format: json

all keys in .env file

Explanation:

This configuration allows the backend application to securely interact with AWS services such as:

Amazon S3
Amazon Rekognition
Amazon DynamoDB
Amazon SNS
Amazon SES

---

# 11. Register Student Faces

Student images must be registered in AWS Rekognition before attendance marking.

Run the command:

```bash
python3 register_students.py
```

Explanation:

This script performs the following:

• Uploads student images to S3
• Indexes faces in the Rekognition collection
• Associates each face with a student ID

---

# 12. Start Attendance Capture System

Attendance capture can be started using two methods.

Method 1 – Using batch file

```
run_attendance.bat
```

Method 2 – Running Python script

```bash
python3 mark_attendance2.py
```

Explanation:

This program starts the **real-time face recognition attendance system**.

---

# 13. Face Capture and Verification Process

When the program runs, the following sequence occurs:

1. Webcam opens using OpenCV
2. Haarcascade detects face region
3. Head movement liveness detection verifies real presence
4. CNN anti-spoof model checks for fake faces or photos
5. If verification succeeds, the face image is captured
6. Captured image is uploaded to Amazon S3

If verification fails:

• Liveness failure → Attendance blocked
• Spoof detection → Attendance blocked
• Face not recognized → Attendance blocked

---

# 14. Face Recognition using AWS Rekognition

The captured image is sent to AWS Rekognition.

Rekognition compares the face with the registered face collection.

If a match is found:

• Student ID is returned
• Student details are retrieved from database

---

# 15. Store Attendance in DynamoDB

Attendance records are stored in the **FaceAttendanceLogs DynamoDB table**.

Stored fields include:

Roll Number
Student Name
Timestamp

Example record:

RollNo : 2322KA50
Name : Sibitharan
Timestamp : 2026-03-15 09:12:30

---

# 16. Notification System

After attendance is marked:

SMS notifications are sent to:

• Student mobile number
• Parent mobile number

Email notification is sent to:

• Student email address

Example SMS:

Attendance Marked
Name : Sibitharan
Roll No : 2322KA50
Date : 2026-03-15

---

# 17. Absence Alert System

The backend also checks daily attendance status.

If a student fails to mark attendance:

• Warning SMS is sent to parent
• Email alert is sent to the student

---

# 18. Backend AWS Services Used

Amazon S3
Stores captured face images.

AWS Rekognition
Performs face matching and identification.

Amazon DynamoDB
Stores student records and attendance logs.

Amazon SNS
Sends SMS notifications.

Amazon SES
Sends email notifications.

---

# FRONTEND DEPLOYMENT GUIDE

## Face Recognition Attendance System – AWS S3 Static Website Hosting

This document explains the **complete end-to-end process used to deploy the frontend of the Face Recognition Attendance System to Amazon S3**. The frontend is a static website consisting of HTML, CSS, and JavaScript files which communicate with the backend Flask API running on an AWS EC2 instance.

---

# 1. Prerequisites

Before deploying the frontend, the following requirements must be met:

* An AWS account
* AWS CLI installed on the local system
* AWS CLI configured with IAM credentials
* Frontend project files available on the local system

Install AWS CLI (if not installed):

```bash
pip install awscli
```

**Explanation:**
This command installs the AWS Command Line Interface which allows uploading files and managing AWS resources from the terminal.

---

# 2. Configure AWS CLI

Run the following command:

```bash
aws configure
```

Enter the following details when prompted:

```
AWS Access Key ID: <your-access-key>
AWS Secret Access Key: <your-secret-key>
Default region name: ap-south-1
Default output format: json
```

all keys are in .env file

**Explanation:**
This command connects the local system with the AWS account so that files can be uploaded directly to Amazon S3.

---

# 3. Navigate to the Frontend Project Directory

```bash
cd Face_Recognition_Attendance_AWS/frontend
```

**Explanation:**
This command moves the terminal to the folder containing all frontend files such as HTML, CSS, and JavaScript.

---

# 4. Create an Amazon S3 Bucket

Run the following command:

```bash
aws s3 mb s3://sibitharan-attendance-frontend --region ap-south-1
```

**Explanation:**
This command creates a new S3 bucket named **sibitharan-attendance-frontend** in the **Asia Pacific (Mumbai)** region.
This bucket will host the static website files.

---

# 5. Disable Public Access Block

Run the command:

```bash
aws s3api put-public-access-block \
--bucket sibitharan-attendance-frontend \
--public-access-block-configuration \
BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false
```

**Explanation:**
By default, S3 blocks public access. This command disables those restrictions so that the website files can be publicly accessible through a browser.

---

# 6. Upload Frontend Files to S3

Upload all frontend files using the following command:

```bash
aws s3 sync . s3://sibitharan-attendance-frontend
```

**Explanation:**
This command uploads all files in the current directory (HTML, CSS, JS) to the S3 bucket while maintaining the folder structure.

Uploaded files include:

```
index.html
admin-login.html
student-login.html
admin.html
attendance-records.html
student.html
css/style.css
js/script.js
```

---

# 7. Enable Static Website Hosting

Run the command:

```bash
aws s3 website s3://sibitharan-attendance-frontend\
--index-document index.html
```

**Explanation:**
This enables static website hosting for the bucket and specifies **index.html** as the main landing page.

---

# 8. Add Bucket Policy for Public Access

Create a policy file named `policy.json` with the following content:

```json
{
 "Version":"2012-10-17",
 "Statement":[
  {
   "Sid":"PublicReadGetObject",
   "Effect":"Allow",
   "Principal":"*",
   "Action":"s3:GetObject",
   "Resource":"arn:aws:s3:::sibitharan-attendance-frontend/*"
  }
 ]
}
```

Apply the policy:

```bash
aws s3api put-bucket-policy \
--bucket sibitharan-attendance-frontend \
--policy file://policy.json
```

**Explanation:**
This policy allows anyone on the internet to read files from the bucket, which is required for public website hosting.

---

# 9. Access the Deployed Website

After enabling static hosting, the frontend becomes accessible via the S3 website endpoint.

Example URL:

```
http://http://sibitharan-attendance-frontend.s3-website.ap-south-1.amazonaws.com/index.html
```

**Explanation:**
This URL is the public website address where the frontend of the attendance system is hosted.

---

# 10. Backend Integration

The frontend communicates with the backend API running on AWS EC2.

Backend server:

```
http://3.111.38.83:5000
```

Example API endpoints used:

```
POST /student/login
GET /admin/records
GET /student/report/<rollno>
```

These APIs retrieve attendance data stored in the **FaceAttendanceLogs DynamoDB table**.

---

# 11. System Architecture

Frontend Hosting

```
Amazon S3 Static Website
```

Backend API

```
Flask Application running on AWS EC2
```

Database

```
Amazon DynamoDB
Table Name: FaceAttendanceLogs
```

Image Storage

```
Amazon S3 (attendance images)
```

Face Recognition

```
AWS Rekognition
```

---

# 12. Final Result

The deployed system works as follows:

1. Users open the frontend website hosted on Amazon S3.
2. Login requests are sent to the backend Flask API on EC2.
3. Attendance data is retrieved from DynamoDB.
4. Results are displayed on the Admin and Student dashboards.

This architecture ensures a **scalable and cost-efficient cloud-based attendance management system**.
