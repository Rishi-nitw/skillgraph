#!/usr/bin/env bash
set -euo pipefail

STACK_NAME="${STACK_NAME:-skillgraph}"
AWS_REGION="${AWS_REGION:-us-east-1}"

command -v aws >/dev/null 2>&1 || { echo "Error: aws CLI is required."; exit 1; }
command -v sam >/dev/null 2>&1 || { echo "Error: AWS SAM CLI is required."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "Error: npm is required."; exit 1; }

if [[ -z "${APP_SECRET_KEY:-}" ]]; then
  echo "Error: APP_SECRET_KEY env var must be set (strong random string)."
  exit 1
fi

echo "==> 1. Building frontend (same-origin VITE_API_URL='')..."
(cd frontend && VITE_API_URL="" npm run build)

echo "==> 2. Building SAM application..."
sam build -t infrastructure/template.yaml

echo "==> 3. Deploying SAM stack '${STACK_NAME}' in ${AWS_REGION}..."
sam deploy \
  --stack-name "${STACK_NAME}" \
  --region "${AWS_REGION}" \
  --capabilities CAPABILITY_IAM \
  --resolve-s3 \
  --no-confirm-changeset \
  --parameter-overrides "AppSecretKey=${APP_SECRET_KEY}"

FRONTEND_BUCKET=$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text)
CF_DIST_ID=$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" \
  --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" --output text)
FRONTEND_URL=$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendUrl'].OutputValue" --output text)

echo "==> 4. Uploading frontend/dist to s3://${FRONTEND_BUCKET}/ ..."
aws s3 sync frontend/dist "s3://${FRONTEND_BUCKET}/" --delete --region "${AWS_REGION}"

echo "==> 5. Invalidating CloudFront cache (${CF_DIST_ID})..."
aws cloudfront create-invalidation --distribution-id "${CF_DIST_ID}" --paths "/*" >/dev/null

echo "Deployment complete!"
echo "Frontend URL: ${FRONTEND_URL}"
