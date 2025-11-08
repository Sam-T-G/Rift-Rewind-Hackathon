# AWS Bedrock Anthropic Claude Setup Guide

## Issue
You're seeing this error:
```
ResourceNotFoundException: Model use case details have not been submitted for this account. 
Fill out the Anthropic use case details form before using the model.
```

## Solution: Enable Anthropic Claude Access

### Step 1: Navigate to AWS Bedrock Console
1. Go to: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess
2. Or navigate manually:
   - AWS Console → Amazon Bedrock → Model access (left sidebar)

### Step 2: Request Access to Anthropic Claude
1. Find **"Anthropic Claude"** in the model list
2. Click **"Request model access"** or **"Enable"**
3. Fill out the use case form:
   - **Use Case**: Select "Other" or "Content Generation"
   - **Description**: "Generating personalized gaming recap content with champion personas"
   - **Expected Volume**: Select appropriate tier (Development/Testing is fine)
   - **Data Handling**: Confirm you won't send PII or sensitive data

### Step 3: Wait for Approval
- Approval is usually **instant** for development accounts
- May take up to **15 minutes** if form was just submitted
- Check email for approval notification

### Step 4: Verify Access
1. In Bedrock console, go to **"Playgrounds"** → **"Text"**
2. Select **"Claude 3 Haiku"** from model dropdown
3. Try generating a test prompt
4. If it works, your Lambda functions will now have access

## Temporary Workaround: Amazon Titan (Active Now)

**Good News**: The system now automatically falls back to **Amazon Titan** if Claude isn't available!

- ✅ **No approval needed** - Titan works immediately
- ⚠️ **Lower quality** - Less creative, less persona-accurate than Claude
- 🔄 **Auto-switches** - Once Claude is enabled, it will automatically use Claude instead

The fallback is already active - you can test the system right now, but content quality will improve significantly once Claude is enabled.

## Alternative: Use Different Model (Manual Override)

If you want to manually specify a model, set Lambda environment variable:

```bash
# For Titan (no approval needed)
BEDROCK_MODEL_ID=amazon.titan-text-express-v1

# For Claude (requires approval)
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
```

Then redeploy:
```bash
cd infrastructure
source venv/bin/activate
cdk deploy rift-rewind-ai
```

## Verification

After enabling Claude access, test with:
```bash
# Check if model is accessible
aws bedrock list-foundation-models --region us-east-1 \
  --query 'modelSummaries[?contains(modelId, `claude`)].modelId'
```

You should see:
- `anthropic.claude-3-haiku-20240307-v1:0`
- `anthropic.claude-3-sonnet-20240229-v1:0`
- `anthropic.claude-3-opus-20240229-v1:0`

## Troubleshooting

### Still Getting ResourceNotFoundException After 15 Minutes?
1. Check AWS account region (must be us-east-1, us-west-2, or ap-southeast-1)
2. Verify IAM permissions for Bedrock access
3. Check CloudWatch logs for detailed error messages
4. Try accessing Bedrock Playground directly in console

### IAM Permissions Required
Your Lambda execution role needs:
```json
{
  "Effect": "Allow",
  "Action": [
    "bedrock:InvokeModel",
    "bedrock:InvokeModelWithResponseStream"
  ],
  "Resource": [
    "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0",
    "arn:aws:bedrock:us-east-1::foundation-model/amazon.titan-text-express-v1"
  ]
}
```

The CDK stack should already configure this, but verify in IAM console if issues persist.

## Cost Considerations

- **Claude 3 Haiku**: ~$0.25 per 1M input tokens, ~$1.25 per 1M output tokens
- **Amazon Titan**: ~$0.80 per 1M input tokens, ~$0.80 per 1M output tokens
- With 2000 token limit per generation, each recap costs approximately **$0.002-0.003**
- Very cost-effective for hackathon use

## Quality Comparison

| Model | Persona Accuracy | Creativity | Speed | Cost |
|-------|-----------------|------------|-------|------|
| Claude 3 Haiku | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Fast | Low |
| Amazon Titan | ⭐⭐⭐ | ⭐⭐⭐ | Fast | Low |

**Recommendation**: Enable Claude for best results, but Titan works for testing.

## Next Steps

1. **For Testing Now**: System will automatically use Titan - just generate a recap!
2. **For Best Quality**: Enable Claude access (5 minutes), then regenerate recaps
3. **No Redeploy Needed**: Once Claude is enabled, Lambda automatically switches to it
