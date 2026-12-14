import boto3
import os
import cv2

COLLECTION_ID = "students"
BUCKET_NAME = "sibitharan-attendance-bucket"

# ✅ FIXED PATH
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "..", "dataset")
DATASET_PATH = os.path.abspath(DATASET_PATH)

rekognition = boto3.client("rekognition", region_name="ap-south-1")
s3 = boto3.client("s3", region_name="ap-south-1")

if not os.path.exists(DATASET_PATH):
    print("❌ Dataset folder not found at:", DATASET_PATH)
    exit()

for folder in os.listdir(DATASET_PATH):

    person_path = os.path.join(DATASET_PATH, folder)

    if not os.path.isdir(person_path):
        continue

    roll_no = folder
    print(f"📤 Registering Roll No: {roll_no}")

    for img_file in os.listdir(person_path):
        img_path = os.path.join(person_path, img_file)
        print("🖼️ Checking image:", img_path)

        image = cv2.imread(img_path)
        if image is None:
            print("❌ Cannot read image:", img_file)
            continue

        image = cv2.resize(image, (800, 800))
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        cv2.imwrite("temp.jpg", image)

        s3_key = f"faces/{roll_no}/{img_file}"
        s3.upload_file("temp.jpg", BUCKET_NAME, s3_key)

        with open("temp.jpg", "rb") as f:
            image_bytes = f.read()

        try:
            rekognition.index_faces(
                CollectionId=COLLECTION_ID,
                Image={"Bytes": image_bytes},
                ExternalImageId=roll_no,
                DetectionAttributes=[],
                MaxFaces=1,
                QualityFilter="HIGH"
            )
            print(f"🟢 Face indexed for Roll No: {roll_no}")

        except rekognition.exceptions.InvalidImageFormatException:
            print(f"❌ Invalid image for {roll_no}")

        except rekognition.exceptions.InvalidParameterException:
            print(f"❌ No face detected for {roll_no}")

print("✅ All students indexed using Roll No!")
