from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database.connection import create_tables
from app.utils.logger import setup_logging
from app.routes import webhook, api


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await create_tables()
    yield


app = FastAPI(title="Neeta Academy Instagram Bot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook.router)
app.include_router(api.router)


@app.get("/")
async def root():
    return {"status": "ok", "service": "Neeta Academy Instagram DM Bot"}
