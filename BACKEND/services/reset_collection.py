import boto3

COLLECTION_ID = "students"

rekognition = boto3.client("rekognition", region_name="ap-south-1")

# Delete collection if exists
try:
    rekognition.delete_collection(CollectionId=COLLECTION_ID)
    print("🗑️ Collection deleted")
except rekognition.exceptions.ResourceNotFoundException:
    print("ℹ️ Collection not found, skipping delete")

# Create collection
rekognition.create_collection(CollectionId=COLLECTION_ID)
print("🆕 New collection created:", COLLECTION_ID)
