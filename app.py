from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from io import BytesIO
from typing import Literal
from threading import Lock

from transcribe import transcribe_audio
from sermon_processor import process_transcript, resolve_reference
from navigation import extract_navigation_command, navigate_reference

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