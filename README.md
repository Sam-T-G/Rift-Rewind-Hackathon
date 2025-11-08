# Rift Rewind

**Your Season, Your Story — AI-Powered League of Legends Recaps**

Rift Rewind is an AI-powered application that generates personalized, shareable recaps of League of Legends matches using AWS AI services and the Riot Games API. Get champion-voiced quips, actionable coaching tips, and beautiful recap cards for solo play or with friends.

## Hackathon

Built for the **Rift Rewind Hackathon 2025** powered by AWS and Riot Games.

- Deadline: November 10, 2025
- Leverages: Amazon Bedrock, AWS Lambda, Step Functions, DynamoDB, S3, Polly
- Repository: [GitHub](https://github.com/yourusername/Rift-Rewind-Hackathon)

## Features

- **Persona-Voiced Narration**: Get your recap narrated by Gangplank, Ahri, Thresh, or Garen
- **AI-Powered Coaching**: Actionable tips based on your gameplay metrics
- **Deep Analytics**: Carry Index, Anchor Index, Tempo, Vision, and more
- **Shareable Cards**: Beautiful PNG cards optimized for social media (1080x1350, 1920x1080)
- **TTS Audio**: Voice-acted recap summaries using Amazon Polly
- **Friends Mode**: Compare performance and synergy with your squad

## Architecture

### AWS Services Used

- **Amazon Bedrock**: LLM for persona generation and content moderation (Claude 3 Haiku)
- **AWS Lambda**: Serverless compute for all backend logic
- **AWS Step Functions**: Agent orchestration workflow
- **Amazon API Gateway**: RESTful API endpoints
- **Amazon DynamoDB**: Match data caching with TTL
- **Amazon S3**: Artifact storage (cards, audio, JSON)
- **Amazon CloudFront**: CDN for fast artifact delivery
- **Amazon Polly**: Text-to-speech for audio recaps
- **AWS Secrets Manager**: Riot API key storage
- **Amazon CloudWatch**: Logging, monitoring, and alarms
- **AWS X-Ray**: Distributed tracing
- **AWS Budgets**: Cost tracking and alerts

### Agent System

Six specialized Lambda functions orchestrated by Step Functions:

1. **Data Agent**: Fetches match data from Riot API, normalizes, caches in DynamoDB
2. **Metrics Agent**: Computes carry/anchor indices, tempo, vision, roastable patterns
3. **Persona Agent**: Generates champion-voiced quips and tips via Bedrock
4. **Safety Agent**: Content moderation ensuring PG-13, constructive feedback
5. **Sharepack Agent**: Renders PNG cards, generates TTS audio via Polly
6. **Orchestrator**: Step Functions state machine coordinating all agents

### Data Flow

```
User Request
    ↓
API Gateway
    ↓
Recap Handler Lambda → Step Functions Start
    ↓
Data Agent (Riot API → DynamoDB cache)
    ↓
Metrics Agent (Compute statistics)
    ↓
Persona Agent (Bedrock: Generate content)
    ↓
Safety Agent (Bedrock: Content moderation)
    ↓
Sharepack Agent (Pillow: PNG, Polly: MP3)
    ↓
S3 → CloudFront
    ↓
User receives artifacts
```

## Project Structure

```
Rift-Rewind-Hackathon/
├── infrastructure/          # AWS CDK infrastructure code
│   ├── app.py              # CDK app entry point
│   ├── cdk.json            # CDK configuration
│   ├── requirements.txt    # CDK dependencies
│   └── stacks/             # Individual CDK stacks
│       ├── storage_stack.py      # DynamoDB, S3, CloudFront
│       ├── ai_stack.py           # Bedrock, Polly, Step Functions
│       ├── api_stack.py          # API Gateway, Lambda handlers
│       ├── frontend_stack.py     # Frontend hosting
│       └── monitoring_stack.py   # CloudWatch, Budgets
│
├── backend/                # Backend Lambda functions and agents
│   ├── agents/             # Agent Lambda implementations
│   │   ├── data_agent.py
│   │   ├── metrics_agent.py
│   │   ├── persona_agent.py
│   │   ├── safety_agent.py
│   │   └── sharepack_agent.py
│   ├── lambdas/            # API handler Lambdas
│   │   ├── recap_handler.py
│   │   ├── status_handler.py
│   │   └── artifact_handler.py
│   ├── models/             # Pydantic data models
│   │   ├── request_models.py
│   │   ├── match_models.py
│   │   ├── metrics_models.py
│   │   └── output_models.py
│   ├── utils/              # Utility functions
│   │   ├── riot_api.py
│   │   └── prompts.py
│   └── requirements.txt    # Python dependencies
│
├── frontend/               # React + TypeScript frontend
│   ├── app/              # Next.js app router pages
│   │   ├── page.tsx      # Home page
│   │   ├── friends/      # Friends recap page
│   │   ├── recap/        # Recap results page
│   │   ├── layout.tsx    # Root layout
│   │   └── globals.css   # Tailwind CSS
│   ├── components/       # Reusable components
│   ├── lib/              # Utility functions
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   └── postcss.config.js
│
├── config/                 # Configuration files
│   └── config.example.json
│
├── documentation/          # Project documentation
│   ├── DEMO_READINESS.md   # Deployment readiness assessment
│   ├── PROJECT_STATUS.md   # Current project status
│   ├── PROJECT_OVERVIEW.md  # Hackathon submission summary
│   ├── LLM Notes/          # Private LLM notes (gitignored)
│   └── LLM_Progress/       # LLM progress tracking
│
├── tests/                  # Unit and integration tests
│   ├── unit/
│   └── integration/
│
├── .cursorrules            # Cursor AI rules (gitignored)
├── .gitignore
├── LICENSE                 # MIT License
└── README.md              # This file
```

## Setup Instructions

### Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured
- Node.js 18+ and npm
- Python 3.11+
- Riot Games API Key ([Get one here](https://developer.riotgames.com/))

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/Rift-Rewind-Hackathon.git
cd Rift-Rewind-Hackathon
```

### 2. Store Riot API Key in AWS Secrets Manager

```bash
aws secretsmanager create-secret \
    --name rift-rewind/riot-api-key \
    --secret-string "YOUR_RIOT_API_KEY" \
    --region us-east-1
```

### 3. Deploy Infrastructure with CDK

```bash
cd infrastructure

# Install CDK dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy all stacks
cdk deploy --all --require-approval never

# Note the API Gateway URL from outputs
```

### 4. Build and Deploy Frontend

```bash
cd frontend

# Install dependencies
npm install

# Set API endpoint (from CDK output)
echo "NEXT_PUBLIC_API_BASE_URL=https://your-api-id.execute-api.us-east-1.amazonaws.com/v1" > .env

# Build
npm run build

# Frontend is automatically deployed via CDK BucketDeployment
```

### 5. Test the Application

```bash
# Get the CloudFront URL from CDK outputs
# Visit https://your-distribution.cloudfront.net
```

## Usage

### Solo Recap

1. Navigate to the homepage
2. Enter your summoner name and select region
3. Choose number of matches (1-20) and narrator persona
4. Click "Generate Recap"
5. Wait 20-30 seconds for processing
6. View your personalized recap card, quip, tip, and optional audio

### Friends Recap

1. Click "Friends Recap" from homepage
2. Enter 2-5 summoner names
3. Select region, matches, and persona
4. Generate to compare performance and synergy
5. Each friend gets their own recap card

## API Endpoints

### GET /api/recap

Generate solo recap.

**Query Parameters:**

- `region` (required): Riot region code (e.g., NA1, EUW1)
- `summoner` (required): Summoner name
- `n` (optional): Number of matches (default: 10, max: 20)
- `persona` (optional): Narrator persona (default: gangplank)

**Response:**

```json
{
	"jobId": "job_abc123",
	"status": "processing",
	"statusUrl": "/api/status/job_abc123"
}
```

### POST /api/recap/friends

Generate friends recap.

**Body:**

```json
{
	"region": "NA1",
	"summoners": ["PlayerOne", "PlayerTwo"],
	"n_matches": 10,
	"persona": "gangplank"
}
```

### GET /api/status/{jobId}

Check recap generation status.

**Response (in-progress):**

```json
{
	"jobId": "job_abc123",
	"status": "running"
}
```

**Response (completed):**

```json
{
	"jobId": "job_abc123",
	"status": "succeeded",
	"artifacts": {
		"card": "/api/card/job_abc123.png",
		"quip": "/api/quip/job_abc123.json",
		"tts": "/api/tts/job_abc123.mp3"
	}
}
```

### GET /api/card/{jobId}.png

Download PNG recap card (redirects to S3 presigned URL).

### GET /api/quip/{jobId}.json

Download quip/tip JSON (redirects to S3 presigned URL).

### GET /api/tts/{jobId}.mp3

Download TTS audio (redirects to S3 presigned URL).

## Metrics Computed

### Carry Index

`z(dmgShare) + z(kp) + z(objPresence) - z(deathsPerMin)`

Measures overall carry performance. Higher is better.

### Anchor Index

`z(deathsPerMin) + z(unassistedDeaths) + z(negGoldDiff10) - z(visionPerMin)`

Measures liability/feeding. Higher means more of an anchor.

### Clutch Score

`(kills + assists - deaths)` weighted by win/loss in late game

### Tempo Metrics

- CS@10 average
- CS per minute
- Gold diff @10
- XP diff @10

### Vision Metrics

- Vision score per minute
- Control wards average
- Wardless deaths

### Objective Metrics

- Dragon presence
- Baron presence

## Cost Optimization

- **DynamoDB**: On-demand pricing, match caching reduces Riot API calls
- **Bedrock**: Small model (Claude 3 Haiku), <120 token outputs
- **Lambda**: Optimized memory allocation, short timeouts
- **S3**: 7-day lifecycle policy for artifacts
- **Budget Alert**: Set at $50/month with 80% threshold warning

Estimated cost: $0.50-2.00 per 100 recaps depending on usage patterns.

## Development

### Running Locally

Backend:

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Frontend:

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000
```

### Testing

```bash
# Backend tests
cd backend
pytest tests/

# Frontend tests
cd frontend
npm test
```

### Linting

```bash
# Backend
cd backend
pylint **/*.py

# Frontend
cd frontend
npm run lint
```

## Monitoring and Debugging

### CloudWatch Logs

All Lambda functions log to CloudWatch with structured JSON logs:

```bash
aws logs tail /aws/lambda/rift-rewind-data-agent --follow
```

### X-Ray Tracing

View distributed traces in AWS X-Ray console to debug performance issues.

### Metrics Dashboard

Custom CloudWatch dashboard available at:
AWS Console → CloudWatch → Dashboards → RiftRewind-Metrics

### Cost Tracking

View cost breakdown:
AWS Console → Billing → Cost Explorer

Budget alerts configured to notify at 80% of $50 monthly limit.

## Troubleshooting

### "Summoner not found" Error

- Verify summoner name spelling
- Check correct region selected
- Ensure summoner has recent ranked matches

### "Rate limit exceeded" Error

- Riot API has strict rate limits
- Wait 2 minutes and retry
- DynamoDB caching should prevent most rate limit issues

### Recap Generation Times Out

- Check CloudWatch logs for specific agent failures
- Common issues: Riot API downtime, Bedrock throttling
- Retry after a few minutes

### Card Generation Fails

- Ensure Lambda has sufficient memory (1024 MB for sharepack agent)
- Check Pillow dependency is in Lambda layer
- Verify S3 bucket permissions

## Contributing

This is a hackathon project. After the hackathon, contributions are welcome:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is open source under the MIT License. See [LICENSE](LICENSE) file for details.

## Acknowledgments

- **AWS**: For hosting the hackathon and providing AI/ML services
- **Riot Games**: For the League of Legends API and game data
- **Hackathon Participants**: For inspiration and competition
- **Open Source Community**: For the amazing tools and libraries

## Contact

- **Developer**: Sam (GitHub: @yourusername)
- **Hackathon**: Rift Rewind 2025
- **Demo Video**: [YouTube Link]
- **Live Demo**: [CloudFront URL]

## Roadmap

### Post-MVP Features

- Additional personas (Lux, Yasuo, Jhin)
- More chaos badges (Ghost Farmer, Shopping Spree)
- Patch meta drift analysis
- Hidden gem champion suggestions
- Duo synergy heatmaps
- Multi-language support
- VOD clip upload for micro-mechanics grading

---

**Built with AWS AI Services | Powered by Riot Games API**
