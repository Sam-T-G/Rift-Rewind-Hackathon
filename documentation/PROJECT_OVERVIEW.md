# Rift Rewind - Project Overview

## Executive Summary

Rift Rewind is an AI-powered League of Legends recap application that transforms raw match data into personalized, shareable stories. Built entirely on AWS serverless infrastructure, it uses Amazon Bedrock for natural language generation and implements an agentic architecture with specialized Lambda functions orchestrated by Step Functions.

## Problem Statement

League of Legends players want to:
- Understand their performance beyond basic stats
- Get actionable coaching advice
- Share their highlights with friends
- Have fun with their gameplay data

Existing tools (op.gg, u.gg) provide statistics but lack:
- Personality and narrative
- AI-powered insights
- Shareable visual content
- Coaching recommendations

## Solution

Rift Rewind generates:
1. **Persona-Voiced Quips**: Champion-narrated roasts/praise (Gangplank, Ahri, Thresh, Garen)
2. **Coaching Tips**: Actionable advice based on gameplay metrics
3. **Recap Cards**: Beautiful PNG cards (1080x1350) for social sharing
4. **TTS Audio**: Voice-acted summaries via Amazon Polly

## Key Differentiators

1. **Generative AI First**: Uses Bedrock for creative content, not just analytics
2. **Agentic Architecture**: Six specialized agents with clear responsibilities
3. **AWS-Native**: 100% AWS services, showcasing Bedrock capabilities
4. **Cost-Optimized**: $0.0025 per recap using small models and aggressive caching
5. **Shareable**: Social-first design with visual cards and audio clips

## Technical Highlights

### AWS Services (10 total)
- Amazon Bedrock (Claude 3 Haiku)
- AWS Lambda (Python 3.11)
- AWS Step Functions
- Amazon DynamoDB
- Amazon S3
- Amazon CloudFront
- Amazon API Gateway
- Amazon Polly
- AWS Secrets Manager
- Amazon CloudWatch

### Agent System
1. **Data Agent**: Riot API integration with intelligent caching
2. **Metrics Agent**: Statistical analysis and pattern detection
3. **Persona Agent**: LLM-powered content generation
4. **Safety Agent**: Content moderation with AI and rules
5. **Sharepack Agent**: Visual and audio artifact creation
6. **Orchestrator**: Step Functions workflow coordination

### Data Models
- Strongly typed with Pydantic
- JSON schemas for all inter-agent communication
- Normalized participant data from Riot API
- Metrics rollup with z-score calculations

## Metrics Computed

### Performance Indices
- **Carry Index**: Aggregate performance metric (higher = better)
- **Anchor Index**: Liability metric (higher = feeding)
- **Clutch Score**: Late-game performance
- **Tempo**: Early game metrics (CS@10, gold diff)
- **Vision**: Vision score, control wards
- **Objective Impact**: Dragon/Baron presence

### Roastable Patterns
- High death games
- Vision vacation
- Slow start
- Flash fails
- Wardless deaths at objectives

## User Flows

### Solo Recap
1. Enter summoner name + region
2. Select matches (1-20) and persona
3. Wait 20-30 seconds
4. View card, quip, tip, audio
5. Download and share

### Friends Recap
1. Enter 2-5 summoner names
2. Select parameters
3. Generate comparative recaps
4. Each friend gets personalized card
5. View synergy metrics

## Success Metrics

### Technical
- End-to-end latency: <30 seconds
- Cost per recap: <$0.01
- Cache hit rate: >90%
- Error rate: <1%
- Uptime: >99.5%

### User Experience
- Card generation success: 100%
- Content safety: 100% (no toxic content)
- Persona personality: Subjective, validated by tone
- Actionable tips: Grounded in actual metrics

### Business
- Cost efficiency: $6/month for 1000 recaps
- Scalability: Support 100 concurrent users
- Observability: Full CloudWatch + X-Ray coverage

## Challenges Overcome

1. **Riot API Rate Limits**: Solved with DynamoDB caching and deduplication
2. **Cost Optimization**: Small models (Haiku), short outputs, aggressive TTLs
3. **Content Safety**: Dual approach (rules + AI) for PG-13 enforcement
4. **Card Generation**: PIL rendering in Lambda with custom fonts
5. **Agent Orchestration**: Step Functions for reliable, traceable workflows

## Future Roadmap

### Phase 2 (Post-Hackathon)
- Additional personas (Lux, Yasuo, Jhin)
- More chaos badges
- Patch meta analysis
- Multi-language support

### Phase 3 (Production)
- VOD clip upload for micro-analysis
- Custom ML models (SageMaker)
- Real-time match analysis
- Social features (leaderboards, sharing)

## Hackathon Compliance

### Requirements Met
- Uses AWS AI services (Bedrock, Polly)
- Processes League API match data
- Generates personalized insights
- Creates shareable content
- Open source (MIT License)
- Video demo (3 minutes)
- Methodology writeup (this doc)

### AWS Integration
- All resources tagged: `rift-rewind-hackathon: "2025"`
- Infrastructure as Code (CDK)
- Best practices (least privilege IAM, encryption, monitoring)
- Cost tracking with Budgets

## Team

- Developer: Sam
- Role: Full-stack + infrastructure
- Technologies: Python, TypeScript, React, AWS CDK

## Repository

- GitHub: [Rift-Rewind-Hackathon](https://github.com/yourusername/Rift-Rewind-Hackathon)
- License: MIT
- Documentation: README, SETUP, ARCHITECTURE

## Demo

- Video: [YouTube Link]
- Live URL: [CloudFront Distribution]
- API Docs: [Swagger/Postman Collection]

## Conclusion

Rift Rewind demonstrates how AWS AI services can transform game data into engaging, personalized narratives. By combining Bedrock's language understanding with serverless architecture, we've built a cost-effective, scalable solution that brings personality to player statistics.

The agentic design pattern proves effective for complex workflows, and the AWS-native approach ensures reliability and observability at scale.

---

Built for Rift Rewind Hackathon 2025

