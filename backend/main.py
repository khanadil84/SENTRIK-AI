from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router
from app.api.v1.websocket import ws_router

app = FastAPI(
    title="SENTRIK AI",
    description="Autonomous Fleet Intelligence and Recovery Platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "name": "SENTRIK AI",
        "status": "operational",
        "message": "Autonomous Fleet Intelligence Platform",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


app.include_router(router)
app.include_router(ws_router)

