from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import sys
# from fingerprints import process_audio, compare_fingerprints
# from fingerprintsv2 import compare_fingerprints_robust, compare_fingerprints_v2, process_audio_v2

from sqllite import create_database, store_fingerprints, match_fingerprints
# from chromavector import chromavectordb
 #convert_fingerprint, 
from service import searchaudioservice, saveaudioservice

app = FastAPI()
# Allow all origins (or restrict to specific ones)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#create_database()

UPLOAD_FOLDER = "audio_files"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.post("/saveaudio")
async def saveaudio(file1: UploadFile):
    return saveaudioservice(file1)

@app.post("/searchaudio")
async def searchaudio(file1: UploadFile):
    return searchaudioservice(file1)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",  # <filename>:<FastAPI instance>
        host="127.0.0.1",
        port=8005,
        reload=True
    )