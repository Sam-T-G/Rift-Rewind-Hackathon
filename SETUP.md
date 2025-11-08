# Detailed Setup Guide

This guide provides step-by-step instructions for deploying Rift Rewind to AWS.

## Prerequisites Checklist

- [ ] AWS Account with Administrator access
- [ ] AWS CLI installed and configured (`aws configure`)
- [ ] Node.js 18+ installed (`node --version`)
- [ ] Python 3.11+ installed (`python --version`)
- [ ] AWS CDK installed (`npm install -g aws-cdk`)
- [ ] Riot Games Developer API Key
- [ ] Git installed

## Step 1: Environment Preparation

### 1.1 Install AWS CLI

```bash
# macOS
brew install awscli

# Windows
choco install awscli

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
```

### 1.2 Configure AWS Credentials

```bash
aws configure
# AWS Access Key ID: YOUR_ACCESS_KEY
# AWS Secret Access Key: YOUR_SECRET_KEY
# Default region: us-east-1
# Default output format: json
```

### 1.3 Install CDK

```bash
npm install -g aws-cdk
cdk --version
```

## Step 2: Clone and Setup Repository

```bash
# Clone repository
git clone https://github.com/yourusername/Rift-Rewind-Hackathon.git
cd Rift-Rewind-Hackathon

# Create Python virtual environment for infrastructure
cd infrastructure
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ..

# Create Python virtual environment for backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..

# Install frontend dependencies
cd frontend
npm install
cd ..
```

## Step 3: Configure Secrets

### 3.1 Store Riot API Key

Get your API key from https://developer.riotgames.com/

```bash
aws secretsmanager create-secret \
    --name rift-rewind/riot-api-key \
    --secret-string "RGAPI-your-api-key-here" \
    --description "Riot Games API Key for Rift Rewind" \
    --tags Key=rift-rewind-hackathon,Value=2025 Key=project,Value=rift-rewind \
    --region us-east-1
```

Verify secret was created:

```bash
aws secretsmanager describe-secret --secret-id rift-rewind/riot-api-key
```

## Step 4: Deploy Infrastructure

### 4.1 Bootstrap CDK (First Time Only)

```bash
cd infrastructure
cdk bootstrap aws://YOUR_ACCOUNT_ID/us-east-1
```

Replace `YOUR_ACCOUNT_ID` with your AWS account ID.

### 4.2 Review Infrastructure

```bash
# Synthesize CloudFormation templates
cdk synth

# Review what will be deployed
cdk diff
```

### 4.3 Deploy All Stacks

```bash
# Deploy all stacks
cdk deploy --all --require-approval never

# Or deploy individually
cdk deploy rift-rewind-storage
cdk deploy rift-rewind-ai
cdk deploy rift-rewind-api
cdk deploy rift-rewind-frontend
cdk deploy rift-rewind-monitoring
```

Deployment takes approximately 10-15 minutes.

### 4.4 Capture Outputs

Save the following outputs from the deployment:

```bash
# API Gateway URL
aws cloudformation describe-stacks \
    --stack-name rift-rewind-api \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
    --output text

# CloudFront Distribution URL
aws cloudformation describe-stacks \
    --stack-name rift-rewind-frontend \
    --query 'Stacks[0].Outputs[?OutputKey==`DistributionUrl`].OutputValue' \
    --output text
```

## Step 5: Configure and Deploy Frontend

### 5.1 Set Environment Variables

```bash
cd frontend

# Create .env file
cat > .env << EOF
NEXT_PUBLIC_API_BASE_URL=https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/v1
EOF
```

Replace `YOUR_API_ID` with the API Gateway ID from Step 4.4.

### 5.2 Build Frontend

```bash
npm run build
```

### 5.3 Deploy to S3

Frontend deployment happens automatically via CDK, but you can manually update:

```bash
# Get bucket name
BUCKET_NAME=$(aws cloudformation describe-stacks \
    --stack-name rift-rewind-frontend \
    --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' \
    --output text)

# Sync build files
aws s3 sync dist/ s3://$BUCKET_NAME/ --delete

# Invalidate CloudFront cache
DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
    --stack-name rift-rewind-frontend \
    --query 'Stacks[0].Outputs[?OutputKey==`DistributionId`].OutputValue' \
    --output text)

aws cloudfront create-invalidation \
    --distribution-id $DISTRIBUTION_ID \
    --paths "/*"
```

## Step 6: Verify Deployment

### 6.1 Test API Gateway

```bash
# Health check (if implemented)
curl https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/v1/health

# Test recap endpoint
curl "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/v1/api/recap?region=NA1&summoner=TestPlayer&n=5&persona=gangplank"
```

### 6.2 Test Frontend

Open CloudFront URL in browser:
```
https://YOUR_DISTRIBUTION_ID.cloudfront.net
```

### 6.3 Check Lambda Functions

```bash
# List all Lambda functions
aws lambda list-functions --query 'Functions[?contains(FunctionName, `rift-rewind`)].FunctionName'

# Test data agent directly
aws lambda invoke \
    --function-name rift-rewind-data-agent \
    --payload '{"jobId":"test-123","region":"NA1","summoners":["Faker"],"n_matches":1}' \
    response.json

cat response.json
```

## Step 7: Configure Monitoring

### 7.1 Set Up CloudWatch Dashboard

Dashboard is automatically created by monitoring stack. View at:
AWS Console → CloudWatch → Dashboards → RiftRewind-Metrics

### 7.2 Configure Alarm Notifications

```bash
# Get SNS topic ARN
TOPIC_ARN=$(aws cloudformation describe-stacks \
    --stack-name rift-rewind-monitoring \
    --query 'Stacks[0].Outputs[?OutputKey==`AlarmTopicArn`].OutputValue' \
    --output text)

# Subscribe email to topic
aws sns subscribe \
    --topic-arn $TOPIC_ARN \
    --protocol email \
    --notification-endpoint your-email@example.com

# Confirm subscription via email
```

### 7.3 Verify Budget Alerts

```bash
aws budgets describe-budgets --account-id YOUR_ACCOUNT_ID
```

## Step 8: Test End-to-End

### 8.1 Generate Solo Recap

1. Navigate to CloudFront URL
2. Enter summoner name (e.g., "Faker" in KR region)
3. Select 5 matches, Gangplank persona
4. Click "Generate Recap"
5. Monitor CloudWatch logs:

```bash
# Watch Step Functions execution
aws stepfunctions list-executions \
    --state-machine-arn YOUR_STATE_MACHINE_ARN \
    --max-results 1

# Watch Lambda logs
aws logs tail /aws/lambda/rift-rewind-data-agent --follow
```

6. Wait for completion (20-30 seconds)
7. View recap card, quip, tip

### 8.2 Generate Friends Recap

1. Click "Friends Recap"
2. Enter 2-3 summoner names
3. Generate and verify multiple recaps

## Troubleshooting

### CDK Deployment Fails

```bash
# Check CloudFormation events
aws cloudformation describe-stack-events \
    --stack-name rift-rewind-STACK_NAME \
    --max-items 20

# Common fixes:
# - Verify IAM permissions
# - Check resource limits (Lambda concurrency, DynamoDB throughput)
# - Ensure unique resource names
```

### Lambda Function Errors

```bash
# View recent errors
aws logs filter-log-events \
    --log-group-name /aws/lambda/rift-rewind-FUNCTION_NAME \
    --filter-pattern "ERROR" \
    --max-items 10

# Common issues:
# - Missing Riot API key in Secrets Manager
# - Insufficient Lambda timeout or memory
# - Missing IAM permissions
```

### Frontend Not Loading

```bash
# Check CloudFront distribution status
aws cloudfront get-distribution --id YOUR_DISTRIBUTION_ID

# Verify S3 bucket contents
aws s3 ls s3://YOUR_BUCKET_NAME/

# Check browser console for errors
# Verify CORS configuration in API Gateway
```

### Riot API Rate Limits

```bash
# Monitor rate limit errors in logs
aws logs filter-log-events \
    --log-group-name /aws/lambda/rift-rewind-data-agent \
    --filter-pattern "429" \
    --max-items 20

# Solutions:
# - Verify DynamoDB caching is working
# - Reduce concurrent requests
# - Implement exponential backoff (already in code)
```

## Cleanup

To avoid ongoing charges, destroy all resources:

```bash
cd infrastructure

# Destroy all stacks (in reverse order)
cdk destroy rift-rewind-monitoring
cdk destroy rift-rewind-frontend
cdk destroy rift-rewind-api
cdk destroy rift-rewind-ai
cdk destroy rift-rewind-storage

# Delete Secrets Manager secret
aws secretsmanager delete-secret \
    --secret-id rift-rewind/riot-api-key \
    --force-delete-without-recovery

# Delete CloudWatch log groups (optional)
aws logs describe-log-groups \
    --log-group-name-prefix /aws/lambda/rift-rewind \
    --query 'logGroups[].logGroupName' \
    --output text | \
    xargs -I {} aws logs delete-log-group --log-group-name {}
```

## Next Steps

- Review CloudWatch metrics and optimize Lambda memory/timeout
- Implement custom domain with Route 53 and ACM
- Add authentication with Cognito
- Set up CI/CD pipeline with GitHub Actions
- Add integration tests
- Configure custom error pages

## Support

For issues:
1. Check CloudWatch logs
2. Review X-Ray traces
3. Verify IAM permissions
4. Check Riot API status: https://status.riotgames.com/
5. Open GitHub issue with logs

---

Deployment complete! Your Rift Rewind instance should now be live.

