# Contributing to BioVeris

Thank you for wanting to contribute! Please read this guide before getting started.

## Development Workflow

1. **Fork the repository** and clone your fork
2. **Create a branch** from `develop`: `git checkout -b feature/foo develop`
3. **Make your changes** following the conventions in AGENTS.md
4. **Test your changes** — ensure existing tests pass and new functionality is covered
5. **Commit using conventional commits**: `git commit -m "feat: add new feature"`
6. **Push to your fork** and open a Pull Request against the `develop` branch

## Pull Request Requirements
- PR description must include a summary of changes and motivation
- Must not break existing tests
- Must follow the coding conventions in AGENTS.md
- Must include appropriate documentation updates
- Labels will be assigned by maintainers: `good first issue`, `question`, `work-in-progress`

## Code Review
- All PRs require at least one maintainer approval
- Maintainers will check for scientific integrity, security, and code quality
- Address feedback promptly; keep PRs focused in scope

## Setting Up Local Development
1. Install Python 3.11+ and Node.js 20+
2. Install dependencies: `make install` or see `backend/requirements.txt` and `frontend/package.json`
3. Set up environment: `cp .env.example .env` and fill in values
4. Start services: `docker compose up -d` (PostgreSQL, Redis)
5. Run migrations: `cd backend && alembic upgrade head`
6. Start development servers: `cd backend && uvicorn app.main:app --reload` and `cd frontend && npm run dev`

## Report Issues
- Use the GitHub Issue template for bug reports and feature requests
- Include reproduction steps for bugs
- Label issues appropriately

## Thank You
Your contribution helps keep BioVeris free and open source!