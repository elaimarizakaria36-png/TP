import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.model import model, predict
from api.rag_router import router as rag_router
from api.schemas import PredictionRequest, PredictionResponse

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # TP7 : le pipeline RAG (embeddings + index + client LLM) est créé une seule fois, au démarrage.
    # Import différé : l'image Docker du TP6 ne contient que api/ et requirements-api.txt ;
    # sans les bibliothèques du RAG, /health et /predict continuent de fonctionner.
    try:
        from rag.generate import RagPipeline

        app.state.rag = RagPipeline()
    except Exception as err:  # bibliothèques absentes, modèle d'embedding introuvable...
        log.warning("RAG désactivé : %s: %s", type(err).__name__, err)
        app.state.rag = None
    yield


app = FastAPI(title="Sentiment API", lifespan=lifespan)
app.include_router(rag_router)


@app.get("/health")
def health():
    return {
        "status": "OK",
        "model": "tfidf-logreg (TP2, models/sentiment.joblib)",
        "rag": getattr(app.state, "rag", None) is not None,
    }


@app.post("/predict", response_model=PredictionResponse)
def predict_endpoint(request: PredictionRequest):
    result = predict(request.text)
    return {
        "text": request.text,
        "label": result["label"],
        "score": result["score"]
    }
