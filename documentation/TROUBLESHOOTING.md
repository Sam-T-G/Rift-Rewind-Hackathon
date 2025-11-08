# Troubleshooting Guide

## Common Issues and Solutions

### Issue: "Failed to start recap generation" or "Backend not configured"

**Symptoms:**
- Error message appears when clicking "Generate Recap"
- Error mentions API connection or backend configuration

**Root Cause:**
The frontend is trying to connect to a backend API that hasn't been deployed yet. The application requires AWS infrastructure to be deployed before it can generate recaps.

**Solution:**

You have two options:

#### Option 1: Deploy Backend to AWS (Full Functionality)

This is required for full end-to-end testing. Follow these steps:

1. **Install Prerequisites:**
   ```bash
   # Install AWS CLI
   brew install awscli  # macOS
   # Or download from: https://aws.amazon.com/cli/
   
   # Install AWS CDK
   npm install -g aws-cdk
   cdk --version
   ```

2. **Configure AWS Credentials:**
   ```bash
   aws configure
   # Enter your AWS Access Key ID
   # Enter your AWS Secret Access Key
   # Default region: us-east-1
   # Default output format: json
   ```

3. **Get Riot API Key:**
   - Visit https://developer.riotgames.com/
   - Create an account and generate an API key
   - Store it in AWS Secrets Manager:
     ```bash
     aws secretsmanager create-secret \
         --name rift-rewind/riot-api-key \
         --secret-string "RGAPI-your-api-key-here" \
         --description "Riot Games API Key for Rift Rewind" \
         --region us-east-1
     ```

4. **Deploy Infrastructure:**
   ```bash
   cd infrastructure
   python3 -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   
   # Bootstrap CDK (first time only)
   cdk bootstrap
   
   # Deploy all stacks
   cdk deploy --all
   ```

5. **Get API Endpoint:**
   After deployment, get the API Gateway URL:
   ```bash
   aws cloudformation describe-stacks \
       --stack-name rift-rewind-api \
       --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
       --output text
   ```

6. **Configure Frontend:**
   ```bash
   cd frontend
   echo "NEXT_PUBLIC_API_BASE_URL=https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/v1" > .env.local
   ```

7. **Restart Frontend:**
   ```bash
   # Stop current dev server (Ctrl+C)
   # Restart it
   npm run dev
   ```

#### Option 2: Local Frontend Testing Only

If you just want to test the UI without deploying:

1. The frontend will show error messages when you try to generate recaps
2. You can still test:
   - Form validation
   - UI rendering
   - Navigation
   - Responsive design
   - Persona selection

**Note:** Recap generation will not work without the backend deployed.

### Issue: "Cannot connect to API" or Network Errors

**Possible Causes:**
1. Backend not deployed
2. Incorrect `NEXT_PUBLIC_API_BASE_URL` value
3. CORS issues (should be handled by API Gateway configuration)
4. API Gateway not properly configured

**Solutions:**
1. Verify backend deployment: `aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE`
2. Check `.env.local` file exists and has correct URL
3. Verify API Gateway is deployed and accessible
4. Check CloudWatch logs for Lambda errors

### Issue: Frontend Dev Server Won't Start

**Symptoms:**
- Port 3000 already in use
- Next.js errors on startup

**Solutions:**
```bash
# Kill process on port 3000
lsof -ti:3000 | xargs kill -9

# Or find and kill manually
ps aux | grep "next dev"
kill <PID>

# Restart dev server
cd frontend
npm run dev
```

### Issue: CDK Deployment Fails

**Common Errors:**

1. **"CDK not bootstrapped"**
   ```bash
   cdk bootstrap
   ```

2. **"Insufficient permissions"**
   - Ensure AWS credentials have AdministratorAccess or required IAM permissions
   - Check IAM user/role permissions

3. **"Secret not found"**
   - Ensure Riot API key is stored in Secrets Manager:
     ```bash
     aws secretsmanager describe-secret --secret-id rift-rewind/riot-api-key
     ```

4. **"Region mismatch"**
   - Ensure all resources are in the same region (default: us-east-1)
   - Check `cdk.json` and stack configurations

### Issue: API Returns 500 Errors

**Check CloudWatch Logs:**
```bash
# Check Lambda logs
aws logs tail /aws/lambda/rift-rewind-recap-handler --follow

# Check Step Functions execution
aws stepfunctions list-executions --state-machine-arn <ARN>
```

**Common Causes:**
1. Riot API key invalid or expired
2. Lambda timeout (increase timeout in CDK)
3. Missing dependencies in Lambda layer
4. DynamoDB permissions issue

### Issue: Environment Variables Not Loading

**For Next.js:**
- Environment variables must start with `NEXT_PUBLIC_` to be available in browser
- File must be named `.env.local` (not `.env`)
- Restart dev server after changing `.env.local`

**Verify:**
```bash
cd frontend
cat .env.local
# Should show: NEXT_PUBLIC_API_BASE_URL=https://...
```

### Getting Help

1. Check CloudWatch logs for detailed error messages
2. Review `SETUP.md` for deployment instructions
3. Check `ARCHITECTURE.md` for system design details
4. Verify all prerequisites are installed and configured

---

**Current Status:**
- Frontend: Running locally (UI only)
- Backend: Requires AWS deployment
- Full Stack: Not yet deployed

