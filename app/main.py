"""FeastPick API: family feast planning with voting."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.db import (
    CATEGORY_ICONS,
    DEFAULT_THEME,
    TAG_META,
    THEMES,
    db,
    event_bundle,
    init_db,
    locked_bundle,
    new_id,
    normalize_theme,
    seed_demo,
    slugify,
    tags_to_json,
    _normalize_tags,
)
from app.ideas import ideas_for
from app.security import (
    allow_unlock,
    allow_write,
    check_pin,
    clean_text,
    hash_pin,
    issue_gate,
    validate_pin,
    verify_gate,
)

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"


def _read_version() -> str:
    import os

    env = (os.environ.get("FEASTPICK_VERSION") or "").strip()
    if env:
        return env
    vf = ROOT / "VERSION"
    if vf.is_file():
        return vf.read_text(encoding="utf-8").strip() or "0.0.0"
    return "0.0.0"


APP_VERSION = _read_version()
app = FastAPI(title="FeastPick", version=APP_VERSION, docs_url="/docs", redoc_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _guard(conn, eid: str, request: Request) -> None:
    row = conn.execute("SELECT pin_hash FROM events WHERE id=?", (eid,)).fetchone()
    pin = (row["pin_hash"] if row else "") or ""
    if pin and not verify_gate(request.headers.get("x-feast-gate"), eid):
        raise HTTPException(401, "PIN required")
    if not allow_write(_ip(request)):
        raise HTTPException(429, "Too many changes. Wait a minute and try again.")


@app.on_event("startup")
def startup() -> None:
    init_db()
    seed_demo()


# ── models ──────────────────────────────────────────────────────────

class CreateEvent(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    event_date: str = Field(min_length=8, max_length=32)
    max_votes: int = Field(default=2, ge=1, le=10)
    theme: str = Field(default=DEFAULT_THEME, max_length=32)
    categories: list[dict[str, str]] = Field(default_factory=list)
    pin: str = Field(default="", max_length=12)
    # categories: [{name, description, icon}]


class PatchEvent(BaseModel):
    title: str | None = None
    event_date: str | None = None
    max_votes: int | None = Field(default=None, ge=1, le=10)


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    icon: str = Field(default="🍽️", max_length=8)


class CategoryPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=8)


class OptionIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    added_by: str = Field(min_length=1, max_length=60)
    tags: list[str] = Field(default_factory=list)


class OptionPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    tags: list[str] | None = None


def _clean_icon(icon: str | None) -> str:
    i = (icon or "").strip() or "🍽️"
    # keep single emoji-ish token, max 8 chars
    return i[:8]


class VoteIn(BaseModel):
    voter: str = Field(min_length=1, max_length=60)
    vote: bool = True


class BringIn(BaseModel):
    person: str = Field(min_length=1, max_length=60)
    bring: bool = True


# ── health & pages ──────────────────────────────────────────────────

@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {
        "category_icons": list(CATEGORY_ICONS),
        "tags": [
            {"id": k, "label": v["label"], "icon": v["icon"]}
            for k, v in TAG_META.items()
        ],
        "themes": list(THEMES.values()),
        "default_theme": DEFAULT_THEME,
    }


@app.get("/api/ideas")
def ideas(category: str = "") -> dict[str, Any]:
    name = clean_text(category, 80)
    return {"category": name, "ideas": ideas_for(name, limit=6)}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "feastpick", "version": APP_VERSION}


@app.get("/")
def home_page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/new")
def new_page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/e/{slug}")
def event_page(slug: str) -> FileResponse:
    return FileResponse(STATIC / "index.html")


# ── events API ──────────────────────────────────────────────────────

@app.post("/api/events")
def create_event(body: CreateEvent, request: Request) -> dict[str, Any]:
    title = clean_text(body.title, 120)
    if not title:
        raise HTTPException(400, "title required")
    if not allow_write(_ip(request)):
        raise HTTPException(429, "Too many changes. Wait a minute and try again.")
    try:
        pin = validate_pin(body.pin)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    eid = new_id()
    slug = slugify(title)
    now = time.time()
    cats = body.categories or [
        {"name": "Drinks", "description": "Beverages for the table", "icon": "🥂"},
        {"name": "Mains", "description": "Main courses", "icon": "🍽️"},
        {"name": "Desserts", "description": "Sweet finishes", "icon": "🍰"},
    ]
    if len(cats) > 20:
        raise HTTPException(400, "Too many categories")
    theme = normalize_theme(body.theme)
    date = clean_text(body.event_date, 32)
    with db() as conn:
        conn.execute(
            "INSERT INTO events (id, slug, title, event_date, max_votes, created_at, theme, pin_hash) VALUES (?,?,?,?,?,?,?,?)",
            (eid, slug, title, date, body.max_votes, now, theme, hash_pin(pin) if pin else ""),
        )
        for i, c in enumerate(cats):
            name = clean_text(c.get("name") or "", 80)
            if not name:
                continue
            conn.execute(
                "INSERT INTO categories (id, event_id, name, description, icon, sort_order) VALUES (?,?,?,?,?,?)",
                (
                    new_id(),
                    eid,
                    name,
                    clean_text(c.get("description") or "", 500, allow_newlines=True),
                    _clean_icon(c.get("icon")),
                    i,
                ),
            )
        bundle = event_bundle(conn, eid)
    if pin and bundle:
        bundle["gate_token"] = issue_gate(eid)
    return bundle  # type: ignore


@app.get("/api/events/{event_id}")
def get_event(event_id: str, request: Request) -> dict[str, Any]:
    with db() as conn:
        bundle = event_bundle(conn, event_id)
    if not bundle:
        raise HTTPException(404, "Event not found")
    if bundle.get("pin_required") and not verify_gate(request.headers.get("x-feast-gate"), bundle["id"]):
        return locked_bundle(bundle)
    return bundle


class UnlockIn(BaseModel):
    pin: str = Field(min_length=1, max_length=12)


@app.post("/api/events/{event_id}/unlock")
def unlock_event(event_id: str, body: UnlockIn, request: Request) -> dict[str, Any]:
    if not allow_unlock(_ip(request), event_id):
        raise HTTPException(429, "Too many PIN attempts. Wait and try again.")
    with db() as conn:
        row = conn.execute(
            "SELECT id, pin_hash FROM events WHERE id=? OR slug=?",
            (event_id, event_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Event not found")
        stored = (row["pin_hash"] or "")
        if not stored:
            bundle = event_bundle(conn, row["id"])
            return bundle  # type: ignore
        if not check_pin(body.pin, stored):
            raise HTTPException(401, "Wrong PIN")
        bundle = event_bundle(conn, row["id"])
    if not bundle:
        raise HTTPException(404, "Event not found")
    bundle["gate_token"] = issue_gate(bundle["id"])
    return bundle


@app.patch("/api/events/{event_id}")
def patch_event(event_id: str, body: PatchEvent, request: Request) -> dict[str, Any]:
    with db() as conn:
        ev = conn.execute("SELECT id FROM events WHERE id=? OR slug=?", (event_id, event_id)).fetchone()
        if not ev:
            raise HTTPException(404, "Event not found")
        eid = ev["id"]
        _guard(conn, eid, request)
        if body.title is not None:
            conn.execute("UPDATE events SET title=? WHERE id=?", (body.title.strip(), eid))
        if body.event_date is not None:
            conn.execute("UPDATE events SET event_date=? WHERE id=?", (body.event_date, eid))
        if body.max_votes is not None:
            conn.execute("UPDATE events SET max_votes=? WHERE id=?", (body.max_votes, eid))
        return event_bundle(conn, eid)  # type: ignore


@app.post("/api/events/{event_id}/categories")
def add_category(event_id: str, body: CategoryIn, request: Request) -> dict[str, Any]:
    with db() as conn:
        ev = conn.execute("SELECT id FROM events WHERE id=? OR slug=?", (event_id, event_id)).fetchone()
        if not ev:
            raise HTTPException(404, "Event not found")
        eid = ev["id"]
        _guard(conn, eid, request)
        mx = conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) AS m FROM categories WHERE event_id=?",
            (eid,),
        ).fetchone()["m"]
        cid = new_id()
        conn.execute(
            "INSERT INTO categories (id, event_id, name, description, icon, sort_order) VALUES (?,?,?,?,?,?)",
            (cid, eid, body.name.strip(), body.description.strip(), _clean_icon(body.icon), mx + 1),
        )
        return event_bundle(conn, eid)  # type: ignore


@app.patch("/api/categories/{category_id}")
def patch_category(category_id: str, body: CategoryPatch, request: Request) -> dict[str, Any]:
    with db() as conn:
        cat = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
        if not cat:
            raise HTTPException(404, "Category not found")
        _guard(conn, cat["event_id"], request)
        if body.name is not None:
            conn.execute("UPDATE categories SET name=? WHERE id=?", (body.name.strip(), category_id))
        if body.description is not None:
            conn.execute(
                "UPDATE categories SET description=? WHERE id=?",
                (body.description.strip(), category_id),
            )
        if body.icon is not None:
            conn.execute(
                "UPDATE categories SET icon=? WHERE id=?",
                (_clean_icon(body.icon), category_id),
            )
        return event_bundle(conn, cat["event_id"])  # type: ignore


@app.delete("/api/categories/{category_id}")
def delete_category(category_id: str, request: Request) -> dict[str, Any]:
    with db() as conn:
        cat = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
        if not cat:
            raise HTTPException(404, "Category not found")
        eid = cat["event_id"]
        _guard(conn, eid, request)
        conn.execute("DELETE FROM categories WHERE id=?", (category_id,))
        return event_bundle(conn, eid)  # type: ignore


@app.post("/api/categories/{category_id}/options")
def add_option(category_id: str, body: OptionIn, request: Request) -> dict[str, Any]:
    with db() as conn:
        cat = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
        if not cat:
            raise HTTPException(404, "Category not found")
        _guard(conn, cat["event_id"], request)
        name = clean_text(body.name, 120)
        who = clean_text(body.added_by, 60)
        if not name or not who:
            raise HTTPException(400, "name and author required")
        oid = new_id()
        conn.execute(
            "INSERT INTO options (id, category_id, name, added_by, brought_by, created_at, tags) VALUES (?,?,?,?,?,?,?)",
            (
                oid,
                category_id,
                name,
                who,
                None,
                time.time(),
                tags_to_json(body.tags),
            ),
        )
        return event_bundle(conn, cat["event_id"])  # type: ignore


@app.patch("/api/options/{option_id}")
def patch_option(option_id: str, body: OptionPatch, request: Request) -> dict[str, Any]:
    with db() as conn:
        opt = conn.execute(
            "SELECT o.*, c.event_id FROM options o JOIN categories c ON o.category_id=c.id WHERE o.id=?",
            (option_id,),
        ).fetchone()
        if not opt:
            raise HTTPException(404, "Option not found")
        _guard(conn, opt["event_id"], request)
        if body.name is not None:
            conn.execute("UPDATE options SET name=? WHERE id=?", (body.name.strip(), option_id))
        if body.tags is not None:
            conn.execute("UPDATE options SET tags=? WHERE id=?", (tags_to_json(body.tags), option_id))
        return event_bundle(conn, opt["event_id"])  # type: ignore


@app.delete("/api/options/{option_id}")
def delete_option(option_id: str, request: Request) -> dict[str, Any]:
    with db() as conn:
        opt = conn.execute(
            "SELECT o.*, c.event_id FROM options o JOIN categories c ON o.category_id=c.id WHERE o.id=?",
            (option_id,),
        ).fetchone()
        if not opt:
            raise HTTPException(404, "Option not found")
        eid = opt["event_id"]
        _guard(conn, eid, request)
        conn.execute("DELETE FROM options WHERE id=?", (option_id,))
        return event_bundle(conn, eid)  # type: ignore


@app.post("/api/options/{option_id}/vote")
def vote_option(option_id: str, body: VoteIn, request: Request) -> dict[str, Any]:
    voter = clean_text(body.voter, 60)
    if not voter:
        raise HTTPException(400, "voter required")
    with db() as conn:
        opt = conn.execute(
            "SELECT o.*, c.event_id, c.id AS cat_id FROM options o JOIN categories c ON o.category_id=c.id WHERE o.id=?",
            (option_id,),
        ).fetchone()
        if not opt:
            raise HTTPException(404, "Option not found")
        eid = opt["event_id"]
        _guard(conn, eid, request)
        cat_id = opt["cat_id"]
        ev = conn.execute("SELECT max_votes FROM events WHERE id=?", (eid,)).fetchone()
        max_votes = ev["max_votes"] if ev else 2

        existing = conn.execute(
            "SELECT 1 FROM votes WHERE option_id=? AND voter=? COLLATE NOCASE",
            (option_id, voter),
        ).fetchone()

        if body.vote:
            if existing:
                return event_bundle(conn, eid)  # type: ignore
            # count votes by this person in this category
            used = conn.execute(
                """
                SELECT COUNT(*) AS n FROM votes v
                JOIN options o ON v.option_id = o.id
                WHERE o.category_id = ? AND v.voter = ? COLLATE NOCASE
                """,
                (cat_id, voter),
            ).fetchone()["n"]
            if used >= max_votes:
                raise HTTPException(
                    409,
                    detail=f"You already used your {max_votes} vote(s) in this category",
                )
            conn.execute("INSERT INTO votes (option_id, voter) VALUES (?,?)", (option_id, voter))
        else:
            conn.execute(
                "DELETE FROM votes WHERE option_id=? AND voter=? COLLATE NOCASE",
                (option_id, voter),
            )
        return event_bundle(conn, eid)  # type: ignore


@app.post("/api/options/{option_id}/bring")
def bring_option(option_id: str, body: BringIn, request: Request) -> dict[str, Any]:
    person = clean_text(body.person, 60)
    if not person:
        raise HTTPException(400, "name required")
    with db() as conn:
        opt = conn.execute(
            "SELECT o.*, c.event_id FROM options o JOIN categories c ON o.category_id=c.id WHERE o.id=?",
            (option_id,),
        ).fetchone()
        if not opt:
            raise HTTPException(404, "Option not found")
        _guard(conn, opt["event_id"], request)
        if body.bring:
            if opt["brought_by"] and opt["brought_by"].lower() != person.lower():
                raise HTTPException(409, detail=f"Already brought by {opt['brought_by']}")
            conn.execute("UPDATE options SET brought_by=? WHERE id=?", (person, option_id))
        else:
            # only the bringer can unbring
            if opt["brought_by"] and opt["brought_by"].lower() != person.lower():
                raise HTTPException(403, detail="Only the bringer can release this")
            conn.execute("UPDATE options SET brought_by=NULL WHERE id=?", (option_id,))
        return event_bundle(conn, opt["event_id"])  # type: ignore


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
