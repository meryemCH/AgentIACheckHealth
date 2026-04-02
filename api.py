from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from main import run_agent
from tools.config import SYSTEM_PROMPT

load_dotenv()

app = FastAPI()

conversation = [{"role": "system", "content": SYSTEM_PROMPT}]


class Question(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(question: Question):
    try:
        reponse = run_agent(question.message, conversation)
        return {"reponse": reponse}
    except Exception as e:
        return JSONResponse(status_code=500, content={"erreur": str(e)})
