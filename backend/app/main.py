from zoneinfo import ZoneInfoNotFoundError

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers.api import router

app = FastAPI(title="Jyotish API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.exception_handler(ZoneInfoNotFoundError)
def bad_timezone(_req: Request, exc: ZoneInfoNotFoundError):
    return JSONResponse(status_code=422, content={"detail": f"Unknown timezone: {exc}"})


@app.get("/health")
def health():
    return {"status": "ok"}
