from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from io import BytesIO
from typing import Literal
from threading import Lock
from sermon_database import save_sermon
from bible_parser import BOOK_ALIASES
from transcribe import transcribe_audio
from sermon_processor import process_transcript, resolve_reference
from navigation import extract_navigation_command, navigate_reference
from sermon_database import save_sermon, list_sermons, get_sermon
from sermon_notes import generate_notes
from sermon_database import get_sermon, save_notes, get_notes
from openai import OpenAIError
from sermon_database import update_notes
from sermon_database import list_approved_sermons


app = FastAPI(title="PulpitRelay API")

current_projection = None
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


class SaveSermonRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    transcript: str = Field(min_length=1, max_length=200000)
    scripture_references: list[ScriptureReference] = Field(
        default_factory=list
    )


@app.get("/")
def home():
    return {"message": "PulpitRelay is running"}


@app.post("/sermon/process")
def process_sermon(request: TranscriptRequest):
    global current_projection

    result = process_transcript(request.transcript)

    command = extract_navigation_command(request.transcript)

    if command is None:
        return result

    result["navigation_command"] = command

    with projection_lock:
        if current_projection is None:
            result["navigation_error"] = "No passage is currently live"
            return result

        reference = navigate_reference(current_projection, command)
        resolved = resolve_reference(reference) if reference else None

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


@app.post("/sermon/transcribe")
def transcribe_sermon(audio: UploadFile = File(...)):
    data = audio.file.read(10 * 1024 * 1024 + 1)

    if not data or len(data) > 10 * 1024 * 1024:
        raise HTTPException(400, "Upload audio under 10 MB")

    transcript = transcribe_audio(BytesIO(data))

    return process_transcript(transcript)


@app.post("/projection/approve")
def approve_projection(request: ProjectionRequest):
    global current_projection

    if not request.approved:
        raise HTTPException(400, "Please approve the projection first")

    if request.end_verse is not None and request.verse is None:
        raise HTTPException(400, "A verse range requires a starting verse")

    reference = request.model_dump(exclude={"approved"})
    resolved = resolve_reference(reference)

    if resolved is None:
        raise HTTPException(404, "Bible reference not found")

    with projection_lock:
        current_projection = resolved

    return resolved


@app.post("/projection/navigate")
def navigate_projection(request: NavigationRequest):
    global current_projection

    with projection_lock:
        if current_projection is None:
            raise HTTPException(400, "No passage is currently live")

        reference = navigate_reference(
            current_projection,
            request.command
        )

        resolved = resolve_reference(reference) if reference else None

        if not resolved:
            raise HTTPException(404, "No passage available in that direction")

        current_projection = resolved

        return {"projection": current_projection}


@app.get("/projection/current")
def get_current_projection():
    with projection_lock:
        return {"projection": current_projection}


@app.post("/projection/clear")
def clear_projection():
    global current_projection

    with projection_lock:
        current_projection = None

    return {"projection": None}

@app.post("/sermon/save", status_code=201)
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

@app.get("/sermon/saved")
def saved_sermons():
    return list_sermons()


@app.get("/sermon/saved/{sermon_id}")
def read_sermon(sermon_id: int):
    sermon = get_sermon(sermon_id)

    if sermon is None:
        raise HTTPException(404, "Sermon not found")

    return sermon

@app.post("/sermon/saved/{sermon_id}/notes/generate")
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


@app.get("/sermon/saved/{sermon_id}/notes")
def read_sermon_notes(sermon_id: int):
    notes = get_notes(sermon_id)

    if notes is None:
        raise HTTPException(404, "Notes not generated yet")

    return notes

@app.get("/sermon/library")
def sermon_library():
    return list_approved_sermons()

class UpdateNotesRequest(BaseModel):
    summary: str = Field(min_length=1, max_length=5000)
    key_points: list[str] = Field(max_length=20)
    reviewed: bool = False


@app.put("/sermon/saved/{sermon_id}/notes")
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