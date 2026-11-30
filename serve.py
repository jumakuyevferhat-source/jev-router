"""
Karar katmanini HTTP uzerinden acar.

Calistir:  .venv/Scripts/python.exe -m uvicorn serve:app --port 8000
Test:      curl -X POST localhost:8000/route -H "Content-Type: application/json" \
             -d '{"message":"iade istiyorum"}'
"""
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from pydantic import BaseModel, Field

from jev_router import JevRouter

router: JevRouter | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global router
    router = JevRouter()          # tek istemci, tum istekler icin yeniden kullanilir
    yield
    router.close()


app = FastAPI(title="Jev karar katmani", lifespan=lifespan)


class RouteRequest(BaseModel):
    message: str = Field(min_length=1)


class SkillRequest(BaseModel):
    message: str = Field(min_length=1)
    skills: dict[str, str]
    min_confidence: float = 0.6


@app.get("/health")
def health() -> dict:
    return {"ok": True, "model": router.config.model}


@app.post("/route")
def route(req: RouteRequest) -> dict:
    return router.route(req.message).to_dict()


@app.post("/skill")
def skill(req: SkillRequest) -> dict:
    secilen, guven = router.pick_skill(req.message, req.skills, req.min_confidence)
    return {"skill": secilen, "confidence": guven}
