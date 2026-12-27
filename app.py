from fastapi import FastAPI
from pydantic import BaseModel, Field
from sermon_processor import process_transcript
from fastapi import UploadFile, File, HTTPException
from io import BytesIO
from transcribe import transcribe_audio
from sermon_processor import process_transcript, resolve_reference

app = FastAPI(title="PulpitRelay API")
current_projection = None


class TranscriptRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=10000)


@app.get("/")
def home():
    return {"message": "PulpitRelay is running"}


@app.post("/sermon/process")
def process_sermon(request: TranscriptRequest):
    return process_transcript(request.transcript)

@app.post("/sermon/transcribe")
def transcribe_sermon(audio: UploadFile = File(...)):
    data = audio.file.read(10 * 1024 * 1024 + 1)

    if not data or len(data) > 10 * 1024 * 1024:
        raise HTTPException(400, "Upload audio under 10 MB")

    transcript = transcribe_audio(BytesIO(data))
    return process_transcript(transcript)

class ProjectionRequest(BaseModel):
    book: str
    chapter: int = Field(ge=1)
    verse: int | None = Field(default=None, ge=1)
    end_verse: int | None = Field(default=None, ge=1)
    approved: bool = False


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

    current_projection = resolved
    return resolved

@app.get("/projection/current")
def get_current_projection():
    return {"projection": current_projection}

@app.post("/projection/clear")
def clear_projection():
    global current_projection
    current_projection = None
    return {"projection": None}