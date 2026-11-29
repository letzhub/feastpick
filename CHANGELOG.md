# Changelog

All notable changes to **FeastPick** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Edit dietary badges after an option is created
- Custom colours beyond preset themes
- CSV export of bring list

## [1.3.1] - 2026-11-29

### Fixed
- Notification popup no longer leaves an empty pill visible at the bottom of the page. It now slides fully off screen, is hidden from pointer events, and clears its text after use.

### Changed
- Dependencies updated to current PyPI: FastAPI 0.165.0, uvicorn 0.55.0, pydantic 2.14.4

## [1.3.0] - 2026-11-06

### Added
- Optional join PIN. Dishes stay hidden until the PIN is entered. The PIN is stored as a hash, not in plain text.
- Show / Hide on the PIN field so you can check it before saving.
- Dish idea library: "Need ideas?" on a category fills a suggestion you can edit before adding.
- Write rate limit and PIN attempt limit.
- Security headers on every response. API responses are not cached.

## [1.2.1] - 2026-11-06

### Changed
- Dependencies updated to current PyPI: FastAPI 0.162.0, uvicorn 0.54.0, pydantic 2.14.3
- Base image refreshed to the current `python:3.13-alpine`
- GitHub Actions updated: checkout v7, Buildx v4, login v4, metadata v6, build-push v7, gh-release v3

## [1.2.0] - 2026-09-27

### Added
- **Event colour themes** (classic, Christmas, Halloween, Easter, Thanksgiving, New Year, Valentine, Summer)
- Theme picker on create only (theme locked after create; board still applies it)
- **Print** board action with print-friendly layout: selections, votes, who chose, who brings what
- **Share** board action: copy link to clipboard + toast
- Random feast title generator on create, with Shuffle
- `ROADMAP.md` for planned work after local testing

### Changed
- Create form date defaults to **today** (local calendar)
- Board header: Share and Print on the right (no full-width link field)

## [1.1.0] - 2026-09-26

### Changed
- Default listen port is **8080** inside the container and on the host (same port; no more 3011)
- Image name fixed to `ghcr.io/letzhub/feastpick` (no `GHCR_OWNER` override)
- Base image: `python:3.13-alpine`
- Dependencies updated to current PyPI: FastAPI 0.141.1, uvicorn 0.54.0, pydantic 2.13.5
- Dockerfile build args default to release-oriented values (`VERSION=1.1.0`, `VCS_REF=local`)
- README simplified: single compose quick start

### Removed
- `GHCR_OWNER` env and dual “Option B” pull docs

## [1.0.0] - 2026-03-28

First public open-source release.

### Added
- Create shared feast boards with custom categories
- Category icons and short descriptions
- Propose menu options; vote (configurable max votes per category)
- "I'll bring this" claim on options
- Dietary / type badges on options: vegan, alcohol, fish, meat
- Live board refresh (client poll)
- Seeded Christmas Eve demo board (`/e/christmas-eve-demo`)
- SQLite persistence via Docker volume
- Docker Compose + GHCR image packaging
- MIT license

[Unreleased]: https://github.com/letzhub/feastpick/compare/v1.3.1...HEAD
[1.3.1]: https://github.com/letzhub/feastpick/releases/tag/v1.3.1
[1.3.0]: https://github.com/letzhub/feastpick/releases/tag/v1.3.0
[1.2.1]: https://github.com/letzhub/feastpick/releases/tag/v1.2.1
[1.2.0]: https://github.com/letzhub/feastpick/releases/tag/v1.2.0
[1.1.0]: https://github.com/letzhub/feastpick/releases/tag/v1.1.0
[1.0.0]: https://github.com/letzhub/feastpick/releases/tag/v1.0.0
