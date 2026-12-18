from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import BRIEF_HOUR, BRIEF_MINUTE, TIMEZONE
from app import memory, agent, brief

scheduler = BackgroundScheduler(timezone=TIMEZONE)


@asynccontextmanager
async def lifespan(app: FastAPI):
    memory.init_db()
    scheduler.add_job(
        brief.generate_and_send_morning_brief,
        CronTrigger(hour=BRIEF_HOUR, minute=BRIEF_MINUTE, timezone=TIMEZONE),
        id="morning_brief_job",
        replace_existing=True,
    )
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Teamie Executive Assistant API", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "brief_schedule": f"{BRIEF_HOUR:02d}:{BRIEF_MINUTE:02d} {TIMEZONE}"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    try:
        return agent.run_chat(req.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memories")
def list_memories():
    return {"memories": memory.get_memories(limit=50)}


@app.delete("/api/memories/{memory_id}")
def remove_memory(memory_id: int):
    memory.delete_memory(memory_id)
    return {"status": "deleted", "id": memory_id}


@app.post("/api/brief/run")
def run_brief_now(send_email: bool = True):
    try:
        return brief.generate_and_send_morning_brief(send_email_copy=send_email)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/brief/latest")
def latest_brief():
    return {"latest_brief": memory.get_latest_brief()}
