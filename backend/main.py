from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine, Base
from routers import lakes, predict

# Creates tables if they don't exist yet (fine for MVP; skip once you seed manually each time)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Himalayan Shield AI - Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your frontend's deployed URL before final submission
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(lakes.router)
app.include_router(predict.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "Himalayan Shield AI Backend"}
