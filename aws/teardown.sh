#!/bin/bash
# Tears down all AWS resources created by setup.sh
# Usage: bash aws/teardown.sh

set -e

STACK_NAME="prescription-voice-assistant-stack"
REGION="${AWS_REGION:-us-east-1}"

echo "WARNING: This will delete all AWS resources for Prescription Voice Assistant."
echo "Stack: ${STACK_NAME}"
echo ""
read -p "Are you sure? (y/N): " confirm
if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
    echo "Cancelled."
    exit 0
fi

# Empty the S3 bucket first (required before deletion)
S3_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name "${STACK_NAME}" \
    --region "${REGION}" \
    --query "Stacks[0].Outputs[?OutputKey=='S3BucketName'].OutputValue" \
    --output text 2>/dev/null)

if [ -n "$S3_BUCKET" ] && [ "$S3_BUCKET" != "None" ]; then
    echo "Emptying S3 bucket: ${S3_BUCKET}..."
    aws s3 rm "s3://${S3_BUCKET}" --recursive 2>/dev/null || true
fi

echo "Deleting CloudFormation stack..."
aws cloudformation delete-stack --stack-name "${STACK_NAME}" --region "${REGION}"
echo "Stack deletion initiated. It may take a few minutes."
echo "Check status: aws cloudformation describe-stacks --stack-name ${STACK_NAME}"
