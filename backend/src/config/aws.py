import os
import boto3
from dotenv import load_dotenv

load_dotenv(".env.local")
load_dotenv(".env")

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "prescription-images-bucket")
DYNAMODB_TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME", "prescriptions")
OCR_MODE = os.getenv("OCR_MODE", "groq")  # "groq" (Groq Vision) or "textract" (AWS)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


def get_s3_client():
    return boto3.client("s3", region_name=AWS_REGION)


def get_dynamodb_resource():
    return boto3.resource("dynamodb", region_name=AWS_REGION)


def get_textract_client():
    return boto3.client("textract", region_name=AWS_REGION)


def get_dynamodb_table():
    dynamodb = get_dynamodb_resource()
    return dynamodb.Table(DYNAMODB_TABLE_NAME)
