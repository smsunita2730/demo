from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import uuid, shutil, logging
from .orchestrator import analyse_diagram, answer_question

logging.basicConfig(level=logging.INFO)
logger=logging.getLogger(__name__)
app=FastAPI(title="Schematic Intelligence AI", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origin_regex=r"^http://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}):5173$",
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
BASE_DIR=Path(__file__).resolve().parents[1]
UPLOADS=BASE_DIR/"uploads"; UPLOADS.mkdir(exist_ok=True)
SESSIONS={}
MAX_BYTES=15*1024*1024

@app.get("/api/health")
def health(): return {"status":"ok","service":"Schematic Intelligence AI","version":"2.0.0"}

@app.post("/api/analyse")
async def analyse(file: UploadFile=File(...)):
    allowed={".png",".jpg",".jpeg",".bmp",".tif",".tiff"}
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in allowed: raise HTTPException(400,"Upload a PNG, JPG, BMP or TIFF image.")
    session_id=str(uuid.uuid4()); path=UPLOADS/f"{session_id}{suffix}"
    try:
        content=await file.read()
        if not content: raise HTTPException(400,"The uploaded file is empty.")
        if len(content)>MAX_BYTES: raise HTTPException(413,"Image is too large. Maximum size is 15 MB.")
        path.write_bytes(content)
        result=analyse_diagram(str(path))
        SESSIONS[session_id]={"path":str(path),"analysis":result}
        return {"session_id":session_id,**result}
    except HTTPException:
        path.unlink(missing_ok=True); raise
    except Exception as exc:
        logger.exception("Schematic analysis failed")
        path.unlink(missing_ok=True)
        raise HTTPException(500,f"Schematic analysis failed: {type(exc).__name__}: {exc}") from exc

class Ask(BaseModel):
    session_id:str
    question:str

@app.post("/api/ask")
def ask(body:Ask):
    session=SESSIONS.get(body.session_id)
    if not session: raise HTTPException(404,"Analysis session not found. Please upload the diagram again.")
    if not body.question.strip(): raise HTTPException(422,"Please enter a question about the diagram.")
    try: return answer_question(body.question,session["analysis"])
    except Exception as exc:
        logger.exception("Question answering failed")
        raise HTTPException(500,f"Question answering failed: {type(exc).__name__}: {exc}") from exc
