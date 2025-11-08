# Rift Rewind Architecture

## Overview

Rift Rewind is built on a **serverless, event-driven, agentic architecture** using AWS services. The system transforms raw League of Legends match data into personalized, AI-generated recaps through a pipeline of specialized agents.

## Design Principles

1. **Serverless-First**: No servers to manage, automatic scaling
2. **Cost-Optimized**: Pay-per-use, aggressive caching, small AI models
3. **Fault-Tolerant**: Retries, exponential backoff, graceful degradation
4. **Observable**: Comprehensive logging, tracing, and monitoring
5. **Secure**: Least-privilege IAM, secrets management, input validation

## High-Level Architecture

```
┌─────────────┐
│   User      │
│  (Browser)  │
└──────┬──────┘
       │
       ↓
┌─────────────────────────────────────────┐
│         CloudFront (CDN)                │
│  Static Frontend (React + TypeScript)  │
└──────┬──────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────┐
│       API Gateway (REST API)            │
│  - Rate Limiting                        │
│  - Request Validation                   │
│  - CORS                                 │
└──────┬──────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────┐
│    Lambda: Recap Handler                │
│  - Parse request                        │
│  - Start Step Functions execution       │
└──────┬──────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────┐
│    Step Functions: Orchestrator         │
│  ┌─────────────────────────────────┐   │
│  │  1. Data Agent                  │   │
│  │     ↓                           │   │
│  │  2. Metrics Agent               │   │
│  │     ↓                           │   │
│  │  3. Persona Agent (Bedrock)     │   │
│  │     ↓                           │   │
│  │  4. Safety Agent (Bedrock)      │   │
│  │     ↓                           │   │
│  │  5. Sharepack Agent (Polly)     │   │
│  └─────────────────────────────────┘   │
└──────┬──────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────┐
│    Artifacts in S3                      │
│  - PNG cards                            │
│  - JSON data                            │
│  - MP3 audio                            │
└─────────────────────────────────────────┘
```

## Component Details

### 1. Frontend Layer

**Technology**: Next.js 14 + React 18 + TypeScript + Tailwind CSS

**Hosting**: S3 + CloudFront

**Responsibilities**:

- User interface for solo and friends recaps
- Form validation and submission
- Polling for job status
- Displaying results (cards, quips, tips, audio)

**Key Files**:

- `HomePage.tsx`: Solo recap form
- `FriendsPage.tsx`: Friends recap form
- `RecapPage.tsx`: Results display with status polling

### 2. API Layer

**Technology**: API Gateway (REST) + Lambda (Python 3.11)

**Endpoints**:

| Method | Path                     | Handler            | Purpose             |
| ------ | ------------------------ | ------------------ | ------------------- |
| GET    | `/api/recap`             | `recap_handler`    | Start solo recap    |
| POST   | `/api/recap/friends`     | `recap_handler`    | Start friends recap |
| GET    | `/api/status/{jobId}`    | `status_handler`   | Check job status    |
| GET    | `/api/card/{jobId}.png`  | `artifact_handler` | Get recap card      |
| GET    | `/api/quip/{jobId}.json` | `artifact_handler` | Get quip/tip JSON   |
| GET    | `/api/tts/{jobId}.mp3`   | `artifact_handler` | Get TTS audio       |

**Features**:

- Request validation (Pydantic models)
- Rate limiting (100 req/s per user)
- CORS enabled
- X-Ray tracing

### 3. Agent Layer

Six specialized Lambda functions, each with a single responsibility:

#### 3.1 Data Agent

**Purpose**: Fetch and normalize match data from Riot API

**Flow**:

1. Resolve summoner name → PUUID
2. Fetch match history (last N matches, ranked only)
3. For each match:
   - Check DynamoDB cache
   - If miss: Fetch from Riot API
   - Normalize to standard schema
   - Cache in DynamoDB (TTL: 48h)
4. Store raw JSON in S3
5. Return normalized participant array

**Key Optimizations**:

- DynamoDB caching by `{matchId}_{puuid}`
- Rate limiting with exponential backoff
- Batch processing
- Deduplication across friends

**Dependencies**: `requests`, `boto3`

#### 3.2 Metrics Agent

**Purpose**: Compute gameplay statistics and identify patterns

**Metrics Computed**:

- **Carry Index**: `z(dmgShare) + z(kp) + z(objPresence) - z(deathsPerMin)`
- **Anchor Index**: `z(deathsPerMin) + z(unassistedDeaths) + z(negGoldDiff10) - z(visionPerMin)`
- **Clutch Score**: Late-game KDA weighted by wins
- **Tempo**: CS@10, CS/min, gold/XP diffs
- **Vision**: Vision score/min, control wards, wardless deaths
- **Objective Impact**: Dragon/Baron presence

**Roastable Patterns**:

- High death games (8+ deaths)
- Vision vacation (low vision score)
- Slow start (negative early gold diff)
- Flash fails (flash → death within 8s)

**Output**: `MetricsRollup` per player

**Dependencies**: `numpy`

#### 3.3 Persona Agent

**Purpose**: Generate champion-voiced quips and coaching tips

**Process**:

1. Select persona configuration (tonebook)
2. Build prompt with player metrics
3. Call Amazon Bedrock (Claude 3 Haiku)
4. Parse JSON response `{"quip": "...", "tip": "..."}`
5. Validate length (18-32 words each)

**Personas**:

- **Gangplank**: Sardonic pirate, nautical metaphors
- **Ahri**: Charming mentor, teasing wisdom
- **Thresh**: Ominous poetry, vision metaphors
- **Garen**: Noble coach, straight talk

**Prompt Template**:

```
You are {persona}. Generate:
1) Witty quip about {roastable_pattern}
2) Actionable tip from metrics

Constraints: 18-32 words each, PG-13, gameplay-focused

Output JSON only.
```

**Cost**: ~$0.001 per generation (Haiku, 120 tokens)

**Dependencies**: `boto3 (bedrock-runtime)`

#### 3.4 Safety Agent

**Purpose**: Content moderation ensuring PG-13, constructive feedback

**Checks**:

1. **Rule-based**: Banned words/patterns (regex)
2. **Length**: 15-40 words (with tolerance)
3. **AI-based**: Bedrock re-check if rule fails

**Banned Content**:

- Profanity, slurs
- Personal attacks
- Toxic phrases ("uninstall", "kys", etc.)

**Fallback**:

- If both checks fail: generic safe text

**Dependencies**: `boto3 (bedrock-runtime)`, `re`

#### 3.5 Sharepack Agent

**Purpose**: Generate visual and audio artifacts

**Responsibilities**:

**A) PNG Card Generation**:

- Canvas: 1080x1350 (portrait) or 1920x1080 (landscape)
- Layout:
  - Header: Title, player name, date range
  - Stats: CI/AI bars, win rate, champion
  - Quip: Large, highlighted box
  - Tip: Smaller, below quip
  - Badges: Roastable patterns as icons
  - Footer: Branding
- Technology: Pillow (PIL)
- Upload to S3

**B) TTS Audio Generation**:

- Concatenate quip + tip
- Call Amazon Polly with persona-matched voice
- Voice mapping:
  - Gangplank → Matthew (deep)
  - Ahri → Joanna (smooth)
  - Thresh → Brian (British)
  - Garen → Matthew (commanding)
- Output: MP3, ~10-20 seconds
- Upload to S3

**C) Metadata JSON**:

- Complete metrics + outputs
- Store in S3 for analytics

**Dependencies**: `Pillow`, `boto3 (polly, s3)`

### 4. Orchestration Layer

**Technology**: AWS Step Functions (State Machine)

**Workflow**:

```json
{
	"StartAt": "FetchMatchData",
	"States": {
		"FetchMatchData": {
			"Type": "Task",
			"Resource": "arn:aws:lambda:...:function:data-agent",
			"Next": "ComputeMetrics"
		},
		"ComputeMetrics": {
			"Type": "Task",
			"Resource": "arn:aws:lambda:...:function:metrics-agent",
			"Next": "GeneratePersonaContent"
		},
		"GeneratePersonaContent": {
			"Type": "Task",
			"Resource": "arn:aws:lambda:...:function:persona-agent",
			"Next": "SafetyCheck"
		},
		"SafetyCheck": {
			"Type": "Task",
			"Resource": "arn:aws:lambda:...:function:safety-agent",
			"Next": "GenerateSharepack"
		},
		"GenerateSharepack": {
			"Type": "Task",
			"Resource": "arn:aws:lambda:...:function:sharepack-agent",
			"End": true
		}
	}
}
```

**Features**:

- Automatic retries on transient failures
- X-Ray tracing
- CloudWatch logging
- Timeout: 10 minutes
- Error handling with dead-letter queue

### 5. Storage Layer

#### DynamoDB Tables

**Match Cache Table**:

- Partition Key: `matchId_puuid` (STRING)
- GSI: `puuid` (partition), `timestamp` (sort)
- Attributes: `data` (JSON), `ttl` (NUMBER)
- TTL: 48 hours
- Billing: Pay-per-request

**Job Table** (optional):

- Partition Key: `jobId` (STRING)
- Attributes: `status`, `executionArn`, `ttl`
- TTL: 7 days

#### S3 Buckets

**Artifacts Bucket**:

- Structure:
  ```
  cards/
    {jobId}_{player}_portrait.png
    {jobId}_{player}_landscape.png
  quips/
    {jobId}_{player}.json
  audio/
    {jobId}_{player}.mp3
  metrics/
    {jobId}_complete.json
  raw/
    {jobId}_matches.json
  ```
- Lifecycle: Delete after 7 days
- Versioning: Disabled
- Encryption: S3-managed

**Raw Data Bucket**:

- Archive match JSON for analytics
- Lifecycle: Transition to Glacier after 30 days
- Retention: Indefinite

#### CloudFront Distribution

- Origin: Artifacts S3 bucket
- Caching: Optimized policy (1 year TTL)
- Compression: Enabled
- HTTPS: Required
- Price class: 100 (North America, Europe)

### 6. AI/ML Layer

#### Amazon Bedrock

**Model**: Claude 3 Haiku (`anthropic.claude-3-haiku-20240307-v1:0`)

**Why Haiku**:

- Low cost ($0.00025/1K input, $0.00125/1K output)
- Fast inference (<3s)
- Sufficient for short text generation
- 200K context (overkill for our use)

**Usage**:

- Persona generation: ~500 input + 120 output tokens
- Safety check: ~200 input + 100 output tokens
- Total: ~$0.002 per recap

**Alternatives Considered**:

- GPT-3.5: More expensive, requires OpenAI API
- Claude 3 Sonnet: 5x cost, unnecessary for short text
- Local models: Complex deployment, slower

#### Amazon Polly

**Engine**: Neural TTS

**Voices Used**:

- Matthew (US English, male, authoritative)
- Joanna (US English, female, smooth)
- Brian (British English, male, formal)

**Cost**: $16 per 1M characters

**Output Format**: MP3, 24kbps

### 7. Monitoring Layer

#### CloudWatch

**Metrics**:

- Lambda invocations, duration, errors, throttles
- API Gateway requests, latency, 4XX/5XX errors
- Step Functions executions, successes, failures
- DynamoDB read/write capacity, throttles

**Logs**:

- Structured JSON with Lambda Powertools
- Log groups per Lambda function
- Retention: 7 days (cost optimization)

**Alarms**:

- High error rate (>5 errors in 10 minutes)
- High latency (p99 > 30 seconds)
- Step Functions failures

**Dashboard**:

- Custom CloudWatch dashboard
- Real-time metrics
- Cost tracking widget

#### AWS X-Ray

- Distributed tracing across all services
- Service map visualization
- Performance bottleneck identification
- Trace sampling: 100% (low volume)

#### AWS Budgets

- Monthly budget: $50
- Alert threshold: 80% ($40)
- Notification: SNS → Email

## Data Flow: Solo Recap

```
1. User submits form
   - Summoner: "PlayerOne"
   - Region: NA1
   - Matches: 10
   - Persona: gangplank

2. API Gateway receives GET request
   → Validates parameters
   → Invokes recap_handler Lambda

3. Recap Handler
   → Generates jobId: "job_abc123"
   → Starts Step Functions execution
   → Returns 202 Accepted with jobId

4. Step Functions: Data Agent
   → Resolves "PlayerOne" → puuid "abc-123-xyz"
   → Fetches 10 recent ranked match IDs
   → For each match:
      - Check DynamoDB cache
      - Fetch details from Riot API (if cache miss)
      - Normalize to NormalizedParticipant schema
      - Cache in DynamoDB
   → Returns array of 10 normalized matches

5. Step Functions: Metrics Agent
   → Computes z-scores for performance metrics
   → Calculates Carry Index: +0.73 (above average)
   → Calculates Anchor Index: -0.42 (below average, good)
   → Identifies roastables: "high_death_games" (4 occurrences)
   → Returns MetricsRollup

6. Step Functions: Persona Agent
   → Builds prompt with metrics + roastables
   → Calls Bedrock (Claude Haiku)
   → Receives:
      {
        "quip": "Ye died more than me ship's got barnacles, matey.",
        "tip": "Focus on warding before objective fights; 4 games with 8+ deaths."
      }
   → Returns PersonaOutput

7. Step Functions: Safety Agent
   → Checks quip for banned words: None found
   → Validates length: quip 11 words, tip 12 words (OK)
   → Returns sanitized PersonaOutput (unchanged)

8. Step Functions: Sharepack Agent
   → Generates PNG card (1080x1350):
      - Dark gaming aesthetic
      - Player name header
      - Stats visualization
      - Quip in large text
      - Tip below
   → Uploads to S3: cards/job_abc123_playerone_portrait.png
   → Generates TTS with Polly (Matthew voice)
   → Uploads to S3: audio/job_abc123_playerone.mp3
   → Returns SharepackOutput with S3 keys

9. Step Functions completes
   → Status: SUCCEEDED

10. User polls /api/status/job_abc123
    → Status Handler queries Step Functions
    → Returns status=succeeded with artifact URLs

11. User clicks "View Recap"
    → Fetches S3 presigned URLs via artifact_handler
    → Displays card image
    → Plays audio
```

**Total Time**: 20-30 seconds

**Costs Per Recap**:

- Lambda: ~$0.0001 (5 invocations × 512MB × 5s avg)
- Bedrock: ~$0.002 (2 calls × 500 tokens)
- Polly: ~$0.0002 (100 characters × $16/1M)
- DynamoDB: ~$0.0001 (10 writes + 10 reads)
- S3/CloudFront: ~$0.0001 (3 PUTs + data transfer)
- **Total**: ~$0.0025 per recap

## Scaling Considerations

### Current Capacity

- **Riot API**: 20 req/s, 100 req/2min (development key)
- **Lambda**: 1000 concurrent executions (default)
- **DynamoDB**: Unlimited (on-demand)
- **Bedrock**: 100 req/s (default quota)
- **Step Functions**: 25,000 concurrent executions

### Bottlenecks

1. **Riot API Rate Limits**: Primary bottleneck

   - Mitigation: DynamoDB caching (95% hit rate expected)
   - Production key: 10x higher limits

2. **Bedrock Throttling**: At high concurrency

   - Mitigation: Request quota increase
   - Alternative: Queue requests with SQS

3. **Lambda Cold Starts**: First invocation latency
   - Mitigation: Provisioned concurrency (if needed)
   - Impact: <1s additional latency

### Scaling Strategy

**10 recaps/minute**: Current architecture, no changes

**100 recaps/minute**:

- Request Bedrock quota increase
- Enable Lambda provisioned concurrency
- Production Riot API key

**1000 recaps/minute**:

- SQS queue for request buffering
- Step Functions Express workflows (cheaper, faster)
- ElastiCache for hot match data
- Multi-region deployment

## Security

### Authentication & Authorization

- **API Gateway**: Open (hackathon MVP)
- **Future**: Amazon Cognito for user auth

### Data Protection

- **In Transit**: TLS 1.2+ enforced
- **At Rest**: S3/DynamoDB encryption enabled
- **Secrets**: AWS Secrets Manager for Riot API key

### IAM

- Least privilege roles per Lambda
- Specific resource ARNs (no wildcards)
- Service-linked roles for AWS services

### Input Validation

- Pydantic models enforce types
- API Gateway request validators
- SQL injection impossible (no SQL)
- XSS prevention (React escaping)

## Disaster Recovery

### Backup

- **DynamoDB**: Point-in-time recovery enabled
- **S3**: Versioning disabled (artifacts are ephemeral)
- **Secrets**: Automatic rotation not needed (static API key)

### Recovery

- **RTO**: <1 hour (re-deploy CDK)
- **RPO**: 1 minute (DynamoDB PITR)

### Failure Modes

| Failure             | Impact                 | Mitigation                                        |
| ------------------- | ---------------------- | ------------------------------------------------- |
| Single Lambda error | 1 recap fails          | Automatic retry by Step Functions                 |
| Riot API down       | All recaps fail        | Graceful error message, cache serves partial data |
| Bedrock throttling  | Recaps slow down       | Exponential backoff, SQS queue                    |
| S3 outage           | Artifacts inaccessible | Multi-region replication (future)                 |
| Region failure      | Complete outage        | Multi-region deployment (future)                  |

## Cost Breakdown

### Monthly Costs (1000 recaps/month)

| Service        | Usage                         | Cost      |
| -------------- | ----------------------------- | --------- |
| Lambda         | 5000 invocations × 512MB × 5s | $0.42     |
| Bedrock        | 2000 calls × 500 tokens       | $2.00     |
| Polly          | 100K characters               | $1.60     |
| DynamoDB       | 10K writes + 10K reads        | $1.25     |
| S3             | 3000 objects × 5MB avg        | $0.35     |
| CloudFront     | 5GB transfer                  | $0.43     |
| Step Functions | 1000 executions               | $0.03     |
| API Gateway    | 3000 requests                 | $0.01     |
| **Total**      |                               | **$6.09** |

### Cost at Scale

| Volume | Monthly Cost | Per Recap |
| ------ | ------------ | --------- |
| 1K     | $6           | $0.006    |
| 10K    | $30          | $0.003    |
| 100K   | $250         | $0.0025   |

**Optimization Opportunities**:

- Reduce Polly usage (optional audio)
- Shorter S3 lifecycle (1 day instead of 7)
- Bedrock batching (multiple players per call)

## Performance

### Latency

- **API Response**: <200ms (start execution)
- **Total Processing**: 20-30s average
  - Data Agent: 5-10s (Riot API calls)
  - Metrics Agent: 2-3s (computation)
  - Persona Agent: 3-5s (Bedrock)
  - Safety Agent: 2-3s (Bedrock)
  - Sharepack Agent: 5-8s (image rendering + Polly)

### Optimization Targets

- Reduce to <15s total
- Parallelizable: Persona + Safety → Single Bedrock call
- Sharepack: Pre-generate card templates

## Future Enhancements

### Technical

- GraphQL API (more flexible queries)
- WebSocket (real-time status updates)
- Caching layer (ElastiCache) for hot data
- ML models (SageMaker) for advanced analytics
- Video generation (MediaConvert) for highlight reels

### Features

- Multi-language support (Bedrock multilingual)
- Voice cloning (custom Polly voices)
- Advanced visualizations (D3.js charts)
- Social sharing (Open Graph meta tags)
- Leaderboards (global/regional rankings)

---

This architecture balances cost, performance, and developer experience for a hackathon MVP while remaining scalable to production workloads.
