from fastapi import FastAPI
from pydantic import BaseModel, Field
from sermon_processor import process_transcript

app = FastAPI(title="PulpitRelay API")


class TranscriptRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=10000)


@app.get("/")
def home():
    return {"message": "PulpitRelay is running"}


@app.post("/sermon/process")
def process_sermon(request: TranscriptRequest):
    return process_transcript(request.transcript)