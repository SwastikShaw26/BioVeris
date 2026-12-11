# Security Policy

## Supported Versions
Please tell the team the version of BioVeris you are using, and you may get information about security fixes.

| Version | Supported |
|---------|-----------|
| main    | :warning:   |
| develop | :warning:   |

## Reporting a Vulnerability
Security issues should be reported privately to the project maintainers at [security-email@example.com].

We appreciate your responsible disclosure and will:
1. Acknowledge your report within 48 hours
2. Investigate the issue
3. Provide a timeline for a fix
4. Credit you in the release notes (unless you prefer to remain anonymous)

## Security Best Practices
- Do not store API keys or credentials in source code
- Use environment variables for all secrets
- Rotate credentials if exposure is suspected
- Keep Docker images and base packages updated
- Run `safety check` on dependencies regularly

## Preferred Reporting Method
- Email: security@bioveris.example (placeholder)
- GitHub Security Advisory (if public)

## Timeline
- Initial response: 48 hours
- Severity assessment and fix planning: 7 days
- Patch release: 30 days (depending on severity)