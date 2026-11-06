# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 1.x     | Yes       |
| < 1.0   | No        |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security problems.

Email the maintainer(s) listed on the GitHub repository profile, or use
**GitHub Security Advisories** (Security → Report a vulnerability) if enabled.

Include:

- FeastPick version (`GET /api/health`)
- Description and impact
- Steps to reproduce
- Any suggested fix

We aim to acknowledge reports within a few days.

## Deployment notes

FeastPick is designed for **trusted groups** (family, friends). Identity is a
first name stored in the browser. For internet-facing installs you should add:

- TLS termination
- Regular backups of the SQLite volume

Event PIN shipped in 1.3.0. It is optional. When set, the board hides dishes until the PIN is entered. The PIN is hashed (scrypt) and is not returned by the API. A short-lived gate token is kept in the browser session only. Wrong PIN attempts are limited. This is a family gate, not a full account system.

Do not treat an open board link as secret authentication if the threat
model includes hostile actors.
