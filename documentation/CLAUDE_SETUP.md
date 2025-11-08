# Claude Model Setup Guide

## Step-by-Step: Enable Claude for Rift Rewind

### Step 1: Enable Claude Model Access

1. **Go to AWS Bedrock Console:**
   - Direct link: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess
   - Or navigate: AWS Console → Amazon Bedrock → Model access (left sidebar)

2. **Find Anthropic Claude:**
   - Scroll to find "Anthropic Claude" in the model list
   - You should see: "Claude 3 Haiku", "Claude 3 Sonnet", "Claude 3 Opus"

3. **Request Access:**
   - Click **"Request model access"** or **"Enable"** button
   - Fill out the use case form:
     - **Use Case**: Select "Other" or "Content Generation"
     - **Description**: "Generating personalized gaming recap content with champion personas for League of Legends players"
     - **Expected Volume**: Select "Development/Testing" or appropriate tier
     - **Data Handling**: Confirm you won't send PII or sensitive data
   - Click **"Submit"**

4. **Wait for Approval:**
   - Usually **instant** for development accounts
   - May take up to **15 minutes** if form was just submitted
   - Check email for approval notification
   - Status will change to "Access granted" in the console

### Step 2: Verify Claude Access

Test in Bedrock Playground:

1. Go to: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/playgrounds/text
2. Select **"Claude 3 Haiku"** from the model dropdown
3. Type a test prompt: "Hello, Claude!"
4. Click **"Run"**
5. If you get a response, Claude is ready!

### Step 3: Verify IAM Permissions

The CDK stack should already have correct permissions, but verify:

**Required Permissions:**
```json
{
  "Effect": "Allow",
  "Action": [
    "bedrock:InvokeModel",
    "bedrock:InvokeModelWithResponseStream"
  ],
  "Resource": "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
}
```

**Check Lambda Role:**
1. Go to: AWS Console → Lambda → rift-rewind-ai-PersonaAgentFunction
2. Click "Configuration" → "Permissions"
3. Click on the Execution role
4. Verify it has `bedrock:InvokeModel` permission

The CDK stack (`infrastructure/stacks/ai_stack.py`) already configures this automatically.

### Step 4: Deploy Updated Configuration

The code is already configured to use Claude. Just redeploy:

```bash
cd infrastructure
source venv/bin/activate
cdk deploy rift-rewind-ai
```

This will:
- Set `BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0` in Lambda environment
- Use Claude as the primary model
- Keep Titan as fallback (but won't use it if Claude works)

### Step 5: Test the System

1. Generate a recap from the frontend
2. Check CloudWatch logs for Persona Agent:
   - Should see: "Calling Bedrock Claude"
   - Should NOT see Marketplace errors
   - Should see successful JSON parsing

### Troubleshooting

#### Still Getting AccessDeniedException?

1. **Check Model Access Status:**
   ```bash
   aws bedrock list-foundation-models --region us-east-1 \
     --query 'modelSummaries[?contains(modelId, `claude`)].{ModelId:modelId,ModelName:modelName}'
   ```

2. **Verify Lambda Environment Variable:**
   - AWS Console → Lambda → PersonaAgentFunction → Configuration → Environment variables
   - Should see: `BEDROCK_MODEL_ID = anthropic.claude-3-haiku-20240307-v1:0`

3. **Check CloudWatch Logs:**
   - Look for "Calling Bedrock Claude" message
   - If you see "Calling Bedrock Titan", the environment variable isn't set correctly

4. **Wait 15 Minutes:**
   - If you just enabled Claude, wait 15 minutes for propagation

#### Getting "ResourceNotFoundException"?

This means Claude access isn't enabled yet. Go back to Step 1.

#### Getting JSON Parsing Errors?

This is a different issue - Claude is working but returning unexpected format. Check CloudWatch logs for the actual response content.

### Expected Behavior After Setup

✅ **Success Indicators:**
- CloudWatch logs show "Calling Bedrock Claude"
- No Marketplace errors
- Successful JSON parsing with 5 quips and 5 tips
- Recap generation completes successfully

❌ **Failure Indicators:**
- "ResourceNotFoundException" → Claude not enabled
- "AccessDeniedException" → IAM permissions issue (shouldn't happen with CDK)
- "Marketplace" errors → Still using Titan (check environment variable)

### Cost Information

- **Claude 3 Haiku**: ~$0.25 per 1M input tokens, ~$1.25 per 1M output tokens
- With 2000 token limit per generation, each recap costs approximately **$0.002-0.003**
- Very cost-effective for hackathon use

### Next Steps

Once Claude is enabled and working:
1. ✅ System automatically uses Claude (no code changes needed)
2. ✅ Better persona accuracy and creativity
3. ✅ No Marketplace subscription required
4. ✅ Ready for demo!

