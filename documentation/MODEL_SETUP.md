# Bedrock Model Setup Guide

## Current Issue: Titan Requires Marketplace Subscription

Amazon Titan Text Express requires an **AWS Marketplace subscription**, which is different from just enabling model access.

## Quick Solutions

### Option 1: Enable Claude (RECOMMENDED - Best Quality)

Claude only requires model access approval (no Marketplace subscription):

1. Go to: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess
2. Find "Anthropic Claude"
3. Click "Request model access"
4. Fill out form (usually instant approval)
5. Update Lambda environment variable:
   ```
   BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
   ```
6. Redeploy: `cdk deploy rift-rewind-ai`

**Benefits:**
- ✅ Better persona accuracy
- ✅ More creative content
- ✅ No Marketplace subscription needed
- ✅ Already configured in code

### Option 2: Subscribe to Titan in Marketplace

If you prefer Titan:

1. Go to AWS Marketplace: https://aws.amazon.com/marketplace
2. Search for "Amazon Titan Text"
3. Subscribe to the model (may require payment setup)
4. Wait for subscription activation
5. Model should then work

**Note:** Titan produces lower-quality persona content compared to Claude.

### Option 3: Use Different Amazon Model

Some Amazon models don't require Marketplace. Check available models:

```bash
aws bedrock list-foundation-models --region us-east-1 \
  --query 'modelSummaries[?contains(modelId, `amazon`)].modelId'
```

Then update `BEDROCK_MODEL_ID` in the Lambda environment.

## Current Configuration

- **Default Model**: `amazon.titan-text-express-v1` (requires Marketplace)
- **Fallback Model**: Same (Titan)
- **Claude Model ID**: `anthropic.claude-3-haiku-20240307-v1:0` (ready to use once enabled)

## Recommendation

**Enable Claude** - it's the best option:
- Better quality persona content
- No Marketplace subscription
- Already configured in code
- Just needs model access approval (5 minutes)

Once Claude is enabled, update the Lambda environment variable and redeploy.

