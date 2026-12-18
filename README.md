# Smart Attendance System Using Face Recognition and Real-Time Liveness Detection on Cloud

A cloud-based attendance management system that uses face recognition and multiple liveness verification techniques to identify students and record attendance.

The project combines a Python-based attendance processing system, a Flask backend API, an HTML/CSS/JavaScript frontend, and AWS services.

> **Deployment status:** This repository contains the project source code and deployment instructions. AWS resources such as EC2 instances, S3 buckets, DynamoDB tables, and Rekognition collections may need to be created or reconfigured before running the complete system. The deployment guide does not imply that these resources are currently active.

---

## 1. Project Overview

The Smart Attendance System automates student attendance using face recognition and liveness detection.

The system includes:

1. **Face Detection:** Detects student faces using OpenCV Haar Cascade.
2. **Movement-Based Liveness Detection:** Uses head movement verification to check whether a person is physically present.
3. **Deep Learning Anti-Spoof Detection:** Uses a MiniFASNetV2 CNN model with temporal analysis to identify tested spoof attempts.
4. **Face Recognition:** Uses Amazon Rekognition to match captured faces with registered student faces.
5. **Attendance Management:** Stores attendance records in Amazon DynamoDB.
6. **Notifications:** Uses Amazon SNS and Amazon SES for attendance notifications.
7. **Dashboard:** Allows staff and students to view attendance records and reports.

During my testing, the anti-spoof detection system blocked the tested spoof attempts. Detection performance can vary depending on image quality, lighting, camera conditions, and spoof presentation methods; further testing and calibration may be required.

---

## 2. System Architecture

```text
             Webcam Capture
                    |
                    v
        Face Detection (OpenCV)
                    |
                    v
      Head Movement Liveness Check
                    |
                    v
       MiniFASNetV2 Anti-Spoof Model
                    |
                    v
          Upload Image to S3
                    |
                    v
       AWS Rekognition Face Search
                    |
                    v
        Retrieve Student Information
                    |
                    v
       Store Attendance in DynamoDB
                    |
                    v
        SMS and Email Notifications
                    |
                    v
          Flask Backend API
                    |
                    v
        Frontend Attendance Dashboard
```

Attendance is blocked when liveness verification fails, a spoof attempt is detected, or the face cannot be matched with a registered student.

---

## 3. Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Face Detection | OpenCV Haar Cascade |
| Anti-Spoof Detection | MiniFASNetV2, PyTorch |
| Face Recognition | Amazon Rekognition |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | Amazon DynamoDB |
| Image Storage | Amazon S3 |
| SMS Notifications | Amazon SNS |
| Email Notifications | Amazon SES |
| Cloud Platform | AWS |

---

# BACKEND DEPLOYMENT GUIDE

## 4. Backend Responsibilities

The backend performs the following operations:

- Captures student faces using a webcam.
- Detects faces using OpenCV.
- Performs head movement-based liveness verification.
- Runs MiniFASNetV2 deep learning anti-spoof detection.
- Uploads verified face images to Amazon S3.
- Searches for matching faces using Amazon Rekognition.
- Retrieves student information.
- Stores attendance records in DynamoDB.
- Sends attendance notifications through SNS and SES.
- Supports attendance reports and absence alerts where configured.

**Important:** The webcam must be connected to the computer running the attendance capture program. Running the capture program on a remote EC2 server does not automatically provide access to your local computer's webcam.

## 5. System Requirements

### Local Development Environment

- Windows or Ubuntu
- Python version compatible with the installed project dependencies
- Webcam
- Git
- Internet connection

### AWS Requirements

- AWS account
- Amazon S3 bucket
- Amazon Rekognition collection
- DynamoDB tables
- SNS configuration
- SES verified email identity
- IAM permissions for the required AWS services

For a separate EC2-hosted Flask API, configure an appropriate EC2 instance and security group.

## 6. Clone the Repository

```bash
git clone https://github.com/Sibitharan/Smart-Attendance-System-Using-Face-Recognition-and-Real-Time-Liveness-Detection-on-Cloud-.git
```

Navigate to the project directory:

```bash
cd Smart-Attendance-System-Using-Face-Recognition-and-Real-Time-Liveness-Detection-on-Cloud-
```

## 7. Navigate to the Backend

```bash
cd BACKEND
```

## 8. Create and Activate a Virtual Environment

Create the environment:

```bash
python -m venv venv
```

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

For Ubuntu:

```bash
source venv/bin/activate
```

## 9. Install Dependencies

```bash
pip install -r ../requirements.txt
```

The project dependencies include libraries for:

- OpenCV face detection and webcam access
- NumPy numerical processing
- PyTorch deep learning inference
- Flask backend APIs
- Boto3 AWS service integration
- Other supporting Python modules

The MiniFASNetV2 model checkpoint is located at:

```text
BACKEND/services/models/2.7_80x80_MiniFASNetV2.pth
```

## 10. Configure AWS Credentials

Configure the AWS credentials using the method supported by your application.

For local development, create a `.env` file in the required backend configuration location and provide the environment variables expected by the project.

Example placeholders:

```env
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=ap-south-1
```

Add other application-specific settings required by the project, such as S3 bucket, DynamoDB table, Rekognition collection, and notification configuration.

**Security:** Never commit `.env`, AWS access keys, secret keys, or private SSH keys to GitHub.

For EC2 deployments, prefer an IAM instance role with only the required permissions instead of storing long-term access keys on the server.

## 11. Register Student Faces

Before attendance marking, student faces must be registered in the configured Rekognition collection.

Run:

```bash
python services/register_students.py
```

The registration process uses the configured student image source, uploads images to S3 where required, and indexes faces in Amazon Rekognition with the corresponding student identifiers.

Ensure the required student data and AWS resources are configured before running this script.

## 12. Start the Attendance Capture System

### Method 1 – Using the Batch File (Windows)

Run:

```text
services/run_attendance.bat
```

Ensure the Python virtual environment and configured paths are correct in the batch file.

### Method 2 – Using Python

From the `BACKEND` directory:

```bash
python -m services.mark_attendance2
```

The attendance program starts a 10-minute attendance session and allows students to complete the verification process one after another.

## 13. Face Capture and Verification

The attendance verification process follows these stages:

1. Open the webcam.
2. Detect the face using OpenCV Haar Cascade.
3. Verify head movement.
4. Capture multiple face frames.
5. Run MiniFASNetV2 anti-spoof detection with temporal analysis.
6. Upload the verified image to Amazon S3.
7. Search for the registered face using Amazon Rekognition.
8. Retrieve the matching student information.
9. Record attendance in DynamoDB.
10. Trigger the configured notifications.

If verification fails or the student cannot be recognized, attendance is not marked.

## 14. Face Recognition Using Amazon Rekognition

Amazon Rekognition compares the captured face against the configured face collection.

When a matching face is found, the corresponding student identifier is returned.

The application uses the matched identifier to retrieve student details and continue the attendance process.

## 15. Attendance Storage

Attendance records are stored in the configured DynamoDB attendance table.

The project uses the `FaceAttendanceLogs` table for attendance logs.

Example record:

```text
RollNo: 2322KA50
Name: Sibitharan
Timestamp: Example attendance timestamp
```

The actual table structure and attributes must match the application configuration.

## 16. Notification System

The project integrates:

**Amazon SNS**
- Student attendance SMS.
- Parent attendance SMS.

**Amazon SES**
- Student email notifications.
- Configured attendance-related alerts.

Notification delivery requires valid recipient details, correct IAM permissions, and the necessary AWS service configuration.

## 17. Absence Alerts

The project includes low-attendance and absence alert functionality where configured.

The relevant attendance-checking process must be executed and scheduled appropriately for automatic alerts.

---

# FRONTEND DEPLOYMENT GUIDE

## 18. Frontend Overview

The frontend is a static dashboard built using:

- HTML
- CSS
- JavaScript

It provides staff and student interfaces for viewing attendance information and reports.

The frontend is designed to communicate with the Flask backend API.

## 19. Frontend Project Structure

```text
frontend/
│
├── index.html
├── admin-login.html
├── admin.html
├── attendance-records.html
├── student-login.html
├── student.html
│
├── css/
│   └── style.css
│
└── js/
    └── script.js
```

## 20. Configure the Backend API URL

Before deploying the frontend, configure the correct backend API endpoint in the frontend JavaScript configuration.

Example:

```javascript
const API_BASE_URL = "http://YOUR_BACKEND_PUBLIC_IP:5000";
```

Replace the placeholder with the actual backend endpoint.

Do not use an old EC2 public IP unless the instance is still active and the address is correct.

For production deployment, configure HTTPS and appropriate CORS settings.

## 21. Install and Configure AWS CLI

Install AWS CLI using the official AWS installation instructions.

Configure credentials:

```bash
aws configure
```

Enter the appropriate AWS access key, secret key, region, and output format.

Use an IAM identity with only the permissions required for frontend deployment.

## 22. Navigate to the Frontend Directory

From the repository root:

```bash
cd frontend
```

## 23. Create an S3 Bucket

Example command:

```bash
aws s3 mb s3://YOUR-FRONTEND-BUCKET-NAME --region ap-south-1
```

Use a globally unique bucket name.

If an existing bucket is being reused, do not create another one unnecessarily.

## 24. Upload Frontend Files

From the frontend directory:

```bash
aws s3 sync . s3://YOUR-FRONTEND-BUCKET-NAME
```

This uploads the frontend files while preserving the folder structure.

## 25. Enable Static Website Hosting

```bash
aws s3 website s3://YOUR-FRONTEND-BUCKET-NAME --index-document index.html
```

Configure the required bucket permissions and public access settings if using the S3 website endpoint.

**Security note:** Public website hosting makes website objects publicly readable. Never upload private student information, attendance exports, credentials, or confidential files into a public frontend bucket.

For production systems, consider CloudFront with HTTPS and an appropriate access-control configuration.

## 26. Access the Frontend Website

The S3 website endpoint follows this format:

```text
http://YOUR-FRONTEND-BUCKET-NAME.s3-website.ap-south-1.amazonaws.com
```

Replace the placeholder with the actual bucket name.

The website will be accessible after successful deployment and configuration.

---

# FINAL SYSTEM WORKFLOW

## 27. How the Complete System Works

1. Staff and students access the frontend dashboard.
2. The frontend sends requests to the Flask backend API.
3. The attendance capture program verifies students using face detection and liveness checks.
4. MiniFASNetV2 performs deep learning-based anti-spoof verification.
5. Amazon Rekognition identifies registered students.
6. Attendance records are stored in DynamoDB.
7. Configured SMS and email notifications are triggered.
8. Staff and students view attendance information through the dashboard.

## 28. AWS Services Used

| AWS Service | Purpose |
|---|---|
| Amazon EC2 | Hosting the Flask backend API, when deployed |
| Amazon S3 | Storing attendance images and hosting frontend files |
| Amazon Rekognition | Face recognition and matching |
| Amazon DynamoDB | Student and attendance data |
| Amazon SNS | SMS notifications |
| Amazon SES | Email notifications |
| AWS IAM | Access control and permissions |

## 29. Important Deployment Notes

- AWS resources must be active and correctly configured before running cloud-dependent features.
- IAM permissions must allow only the required operations.
- The Rekognition collection must contain registered student faces.
- DynamoDB table names and keys must match the application code.
- SNS and SES require valid configurations and recipient details.
- The webcam must be accessible to the machine running the attendance capture program.
- Keep all credentials and private student datasets outside the public GitHub repository.

---

## 30. Project Repository

GitHub:

https://github.com/Sibitharan/Smart-Attendance-System-Using-Face-Recognition-and-Real-Time-Liveness-Detection-on-Cloud-

**Project:** Smart Attendance System Using Face Recognition and Real-Time Liveness Detection on Cloud

**Domain:** Artificial Intelligence and Cloud Computing