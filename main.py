"""
API-Wrapper fuers Cloud-Deployment-Mini-Projekt.

Warum das noetig ist: generate.py/eval.py sind CLI-Skripte, die einmal laufen
und beenden. Eine echte Deployment-Entscheidung (IaaS vs. PaaS vs. gehosteter
Vector-Dienst) ergibt erst Sinn, wenn etwas dauerhaft laeuft und Requests
entgegennimmt -- deshalb ein duenner FastAPI-Layer um die bestehende Pipeline,
ohne deren Logik zu aendern.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from generate import answer

app = FastAPI(title="Risikobericht-RAG")


class Query(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(query: Query):
    result = answer(query.question)
    return {
        "query": result["query"],
        "answer": result["answer"],
        "sources": [h["title"] for h in result["retrieved"]],
    }
