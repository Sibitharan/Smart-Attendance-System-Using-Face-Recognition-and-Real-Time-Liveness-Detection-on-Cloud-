import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey")
    AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")