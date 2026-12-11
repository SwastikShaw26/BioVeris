# BioVeris — Agent Instructions

## Project Overview
BioVeris is an AI-assisted biological simulation platform that uses published scientific models, reproducible numerical simulations, citation-backed AI explanations, and monitored execution. The platform simulates biological systems and provides explainable results verified against scientific references.

## Architecture
- **Frontend**: React + TypeScript + Tailwind CSS — UI/UX, dashboard, simulation configuration, parameter controls, graphs/visualization, history/report interface
- **Backend**: FastAPI (Python) — REST API, job queue management, authentication, simulation orchestration
- **Simulation Engine**: SBML + Tellurium/libRoadRunner — biological model definitions and numerical execution
- **Job Processing**: Redis + Celery — asynchronous simulation task queue
- **Database**: PostgreSQL — persistent storage of simulations, models, results, citations
- **Monitoring**: Prometheus + Grafana — observability, performance tracking, failure detection
- **Deployment**: Docker — containerized services for consistent reproducibility
- **AI Explanation**: OpenAI/Anthropic-backed citation-based explanations of simulation results

## Module Ownership
- **Technical Lead (Swastik)**: System architecture, simulation engine, backend and APIs, database, job queues and workers, infrastructure, monitoring, reproducibility, failure recovery, security, deployment and final integration
- **Frontend Developer (Teammate 1)**: UI/UX, landing page and dashboard, simulation configuration interface, parameter controls, graphs and results visualization, history and report interface, responsive design
- **Research & AI Developer (Teammate 2)**: Published biological model research, scientific literature collection, model and dataset licence verification, AI explanation prompts, citation-based explanations, competitor research, scientific documentation and presentation

## Coding Conventions
- Python: Black formatting, isort imports, type hints, docstrings
- TypeScript/React: ESLint + Prettier, functional components, hooks, component folders
- SBML models: Validated against Level 3 Version 1 Core profile
- Git commits: Conventional Commits format (feat:, fix:, docs:, style:, refactor:, test:, chore:)

## Scientific Integrity Rules
- Never fabricate scientific claims, citations, or licences
- AI explanations must reference verified simulation results and scientific sources
- Biological models must cite original published work
- No clinical validation claims or patient-specific predictions
- Model versioning must be tracked; reproducibility requires exact model provenance
- Third-party scientific resources must be verified for licence and attribution

## Security Requirements
- Never commit .env files or hardcode credentials
- API keys and secrets must come from environment variables only
- .env.example contains placeholders only — never real secrets
- PostgreSQL connection strings must not be checked in
- Redis must not expose credentials in logs
- CORS must be restricted to known origins in production
- Input validation on all API endpoints
- Rate limiting on external-facing endpoints

## Testing Expectations
- Python: Pytest with property-based testing where applicable
- Frontend: Component unit tests + integration test patterns
- Simulation reproducibility: Run same model twice, verify identical outputs
- Property tests for SBML decode/encode round-trip
- CI pipeline must pass before merge

## Git and Pull Request Workflow
- Work on the `develop` branch; feature branches branch from develop
- PRs must have at least one reviewer approval
- PR description must include: summary of changes, motivation, testing approach
- Squash and merge into main for releases
- Tags released as `v<major>.<minor>.<patch>`

## Restrictions
- Unauthorized changes to configuration, .env, or licence files are prohibited
- Do not install dependencies without approval
- Do not download biological models from external sources without verification
- Do not use paid services (API keys, cloud) without team approval
- Do not overwrite valid existing work without confirmation

## Inspection Before Modification
- Always inspect existing work before modifying files
- Check `docs/` and `.github/` for relevant prior art
- Review `CHANGELOG.md` for recent changes
- Verify git status and branch before starting work
- Consult AGENTS.md for scope and conventions

## Priority Weights (Pending Verification)
- Design: 25%
- Build: 30%
- Operate: 30%
- Innovation, Value and Demo: 15%

## Failure Recovery
- Workers should retry failed simulations with exponential backoff
- Failed jobs must be persisted in the database for replay
- Monitoring alerts on worker heartbeat loss
- Deterministic replay of simulation jobs given same inputs and model version