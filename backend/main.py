from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.endpoints import router as api_router
from cron.scheduler import start_scheduler
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield

app = FastAPI(title="QuickCart API", lifespan=lifespan)

# Configure CORS for Vercel domain and local Next.js dev
origins = [
    "http://localhost:3000",
    "https://quickcart.vercel.app",
    "*" # For ease of development during phase 1
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "QuickCart API is running"}
