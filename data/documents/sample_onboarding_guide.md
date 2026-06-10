# Company Onboarding Guide

## Welcome to Acme Corp

This guide helps new employees get started with our engineering practices and tools.

## Development Environment

All engineers use the following stack:
- **Backend**: FastAPI with Python 3.11+
- **Frontend**: React with TypeScript
- **Database**: PostgreSQL (production), SQLite (local)
- **Version Control**: GitHub with trunk-based development

## Code Review Policy

1. All PRs require at least one approval
2. CI must pass before merge
3. No direct pushes to main branch
4. Feature branches should be short-lived (< 3 days)

## Security Policies

- Never commit secrets or API keys
- Use environment variables for configuration
- All production access requires MFA
- Security reviews required for auth-related changes

## Deployment Process

1. Merge to develop branch triggers staging deployment
2. QA approval required for production
3. Production deployments happen on Tuesdays and Thursdays
4. Rollback procedure documented in runbooks/deployment.md

## Team Structure

- **Engineering**: Product development
- **Platform**: Infrastructure and DevOps
- **Data**: Analytics and ML pipelines
- **Security**: AppSec and compliance

## Getting Help

- Slack: #engineering-help
- Documentation: Internal wiki
- Office hours: Wednesdays 2-3 PM
