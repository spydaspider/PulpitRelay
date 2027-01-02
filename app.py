from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel, Field
from io import BytesIO
from typing import Literal
from threading import Lock
from openai import OpenAIError

from bible_parser import BOOK_ALIASES
from bible_lookup import get_bible_versions, DEFAULT_VERSION, load_bible
from transcribe import transcribe_audio
from sermon_processor import process_transcript, resolve_reference
from navigation import extract_navigation_command, navigate_reference
from sermon_database import (
    save_sermon, list_sermons, get_sermon,
    save_notes, get_notes, update_notes, list_approved_sermons
)
from sermon_notes import generate_notes
from auth import router as auth_router, require_user, require_operator


app = FastAPI(title="PulpitRelay API")
app.include_router(auth_router)

current_projection = None
current_version = DEFAULT_VERSION
projection_lock = Lock()


class TranscriptRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=10000)
    auto_navigate: bool = False


class ProjectionRequest(BaseModel):
    book: str
    chapter: int = Field(ge=1)
    verse: int | None = Field(default=None, ge=1)
    end_verse: int | None = Field(default=None, ge=1)
    approved: bool = False


class NavigationRequest(BaseModel):
    command: Literal[
        "next", "previous",
        "next_verse", "previous_verse",
        "next_chapter", "previous_chapter"
    ]

class ScriptureReference(BaseModel):
    book: str
    chapter: int = Field(ge=1)
    verse: int | None = Field(default=None, ge=1)
    end_verse: int | None = Field(default=None, ge=1)


class VersionRequest(BaseModel):
    version: str = Field(min_length=1, max_length=20)
    references: list[ScriptureReference] = Field(default_factory=list, max_length=2000)


class SaveSermonRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    transcript: str = Field(min_length=1, max_length=200000)
    scripture_references: list[ScriptureReference] = Field(
        default_factory=list
    )


@app.get("/")
def home():
    return {"message": "PulpitRelay is running"}


@app.post("/sermon/process", dependencies=[Depends(require_operator)])
def process_sermon(request: TranscriptRequest):
    global current_projection

    with projection_lock:
        result = process_transcript(request.transcript, current_version)
        result["current_version"] = current_version
        command = extract_navigation_command(request.transcript)

        if command is None:
            return result

        result["navigation_command"] = command

        if current_projection is None:
            result["navigation_error"] = "No passage is currently live"
            return result

        reference = navigate_reference(current_projection, command)
        resolved = (
            resolve_reference(reference, current_version) if reference else None
        )

        if not resolved:
            result["navigation_error"] = "No passage available in that direction"
            return result

        result["sermon_references"].append(reference)
        result["projection_queue"].append(resolved)

        if request.auto_navigate:
            current_projection = resolved
            result["navigation_applied"] = True
        else:
            result["navigation_applied"] = False

        return result


@app.post("/sermon/transcribe", dependencies=[Depends(require_operator)])
def transcribe_sermon(audio: UploadFile = File(...)):
    data = audio.file.read(10 * 1024 * 1024 + 1)

    if not data or len(data) > 10 * 1024 * 1024:
        raise HTTPException(400, "Upload audio under 10 MB")

    transcript = transcribe_audio(BytesIO(data))

    with projection_lock:
        result = process_transcript(transcript, current_version)
        result["current_version"] = current_version
        return result


@app.post("/projection/approve", dependencies=[Depends(require_operator)])
def approve_projection(request: ProjectionRequest):
    global current_projection

    if not request.approved:
        raise HTTPException(400, "Please approve the projection first")

    if request.end_verse is not None and request.verse is None:
        raise HTTPException(400, "A verse range requires a starting verse")

    reference = request.model_dump(exclude={"approved"})
    book = BOOK_ALIASES.get(reference["book"].strip().lower())
    if not book:
        raise HTTPException(400, "Unknown Bible book")
    reference["book"] = book

    with projection_lock:
        resolved = resolve_reference(reference, current_version)
        if resolved is None:
            raise HTTPException(404, "Bible reference not found")
        current_projection = resolved
        return resolved


@app.post("/projection/navigate", dependencies=[Depends(require_operator)])
def navigate_projection(request: NavigationRequest):
    global current_projection

    with projection_lock:
        if current_projection is None:
            raise HTTPException(400, "No passage is currently live")

        reference = navigate_reference(
            current_projection,
            request.command
        )

        resolved = resolve_reference(reference, current_version) if reference else None

        if not resolved:
            raise HTTPException(404, "No passage available in that direction")

        current_projection = resolved

        return {"projection": current_projection, "current_version": current_version}


@app.get("/projection/current", dependencies=[Depends(require_operator)])
def get_current_projection():
    with projection_lock:
        return {"projection": current_projection, "current_version": current_version}


@app.post("/projection/clear", dependencies=[Depends(require_operator)])
def clear_projection():
    global current_projection

    with projection_lock:
        current_projection = None

        return {"projection": None, "current_version": current_version}

@app.get("/projection/versions", dependencies=[Depends(require_operator)])
def bible_versions():
    with projection_lock:
        return {
            "versions": get_bible_versions(),
            "current_version": current_version
        }


@app.post("/projection/version", dependencies=[Depends(require_operator)])
def change_bible_version(request: VersionRequest):
    global current_version, current_projection

    version = request.version.strip().upper()
    available = [item["code"] for item in get_bible_versions()]

    if version not in available:
        raise HTTPException(400, "Bible translation not available")

    # Load and validate before changing the active version.
    try:
        load_bible(version)
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(422, "Bible translation could not be loaded")

    with projection_lock:
        resolved = None
        if current_projection is not None:
            resolved = resolve_reference(current_projection, version)
            if resolved is None:
                raise HTTPException(404, "Passage unavailable in this translation")

        queue = []
        unresolved = []
        for item in request.references:
            reference = item.model_dump()
            passage = resolve_reference(reference, version)
            if passage:
                queue.append(passage)
            else:
                unresolved.append(reference)

        current_version = version
        current_projection = resolved

        return {
            "current_version": current_version,
            "projection": current_projection,
            "projection_queue": queue,
            "unresolved_references": unresolved
        }


@app.post("/sermon/save", status_code=201, dependencies=[Depends(require_operator)])
def create_sermon(request: SaveSermonRequest):
    if not request.title.strip() or not request.transcript.strip():
        raise HTTPException(400, "Title and transcript are required")

    references = []

    for item in request.scripture_references:
        reference = item.model_dump()

        book = BOOK_ALIASES.get(item.book.strip().lower())

        if not book:
            raise HTTPException(400, "Unknown Bible book")

        reference["book"] = book

        if item.end_verse is not None and item.verse is None:
            raise HTTPException(400, "A range requires a starting verse")

        if not resolve_reference(reference):
            raise HTTPException(400, "Invalid Bible reference")

        references.append(reference)

    sermon_id = save_sermon(
        request.title.strip(),
        request.transcript,
        references
    )

    return {
        "id": sermon_id,
        "message": "Sermon saved successfully"
    }

@app.get("/sermon/saved", dependencies=[Depends(require_operator)])
def saved_sermons():
    return list_sermons()


@app.get("/sermon/saved/{sermon_id}", dependencies=[Depends(require_operator)])
def read_sermon(sermon_id: int):
    sermon = get_sermon(sermon_id)

    if sermon is None:
        raise HTTPException(404, "Sermon not found")

    return sermon

@app.post("/sermon/saved/{sermon_id}/notes/generate", dependencies=[Depends(require_operator)])
def generate_sermon_notes(sermon_id: int):
    sermon = get_sermon(sermon_id)

    if sermon is None:
        raise HTTPException(404, "Sermon not found")

    existing = get_notes(sermon_id)
    if existing is not None:
        return existing

    try:
        notes = generate_notes(
            sermon["transcript"],
            sermon["scripture_references"]
        )
    except (OpenAIError, RuntimeError):
        raise HTTPException(502, "Could not generate sermon notes")

    save_notes(sermon_id, notes)
    return get_notes(sermon_id)


@app.get("/sermon/saved/{sermon_id}/notes", dependencies=[Depends(require_operator)])
def read_sermon_notes(sermon_id: int):
    notes = get_notes(sermon_id)

    if notes is None:
        raise HTTPException(404, "Notes not generated yet")

    return notes

@app.get("/sermon/library", dependencies=[Depends(require_user)])
def sermon_library():
    return list_approved_sermons()

class UpdateNotesRequest(BaseModel):
    summary: str = Field(min_length=1, max_length=5000)
    key_points: list[str] = Field(max_length=20)
    reviewed: bool = False


@app.put("/sermon/saved/{sermon_id}/notes", dependencies=[Depends(require_operator)])
def edit_sermon_notes(sermon_id: int, request: UpdateNotesRequest):
    summary = request.summary.strip()
    key_points = [point.strip() for point in request.key_points if point.strip()]

    if not summary or not key_points:
        raise HTTPException(400, "Summary and key points are required")

    updated = update_notes(
        sermon_id,
        summary,
        key_points,
        request.reviewed
    )

    if not updated:
        raise HTTPException(404, "Sermon notes not found")

    return get_notes(sermon_id)

@app.post('/projection/preview', dependencies=[Depends(require_operator)])
def preview_translation(request: VersionRequest):
    version = request.version.strip().upper()
    available = [item['code'] for item in get_bible_versions()]
    if version not in available:
        raise HTTPException(400, 'Bible translation not available')

    queue = []
    unresolved = []

    for item in request.references:
        reference = item.model_dump()
        passage = resolve_reference(reference, version)
        if passage:
            queue.append(passage)
        else:
            unresolved.append(reference)

    return {
        'version': version,
        'projection_queue': queue,
        'unresolved_references': unresolved
    }