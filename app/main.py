import os
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .schemas import (
    GoalCreate,
    PlanResponse,
    GoalPlan,
    DailyCheckInput,
    DailyCheckResponse,
    ReflectionInput,
    ReflectionResponse,
)
from .llm import LLMClient


app = FastAPI(title="AI Life Coach", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


store_plans: dict[str, GoalPlan] = {}
store_daily: dict[str, list[DailyCheckResponse]] = {}
client = LLMClient()


@app.post("/goals", response_model=PlanResponse)
def create_goal(payload: GoalCreate):
    plan = client.plan(payload)
    goal_id = str(uuid4())
    plan.goal_id = goal_id
    store_plans[goal_id] = plan
    return PlanResponse(goal_id=goal_id, plan=plan)


@app.get("/plan/{goal_id}", response_model=PlanResponse)
def get_plan(goal_id: str):
    plan = store_plans.get(goal_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plano não encontrado")
    return PlanResponse(goal_id=goal_id, plan=plan)


@app.post("/daily-check", response_model=DailyCheckResponse)
def daily_check(payload: DailyCheckInput):
    if payload.goal_id not in store_plans:
        raise HTTPException(status_code=404, detail="Meta não encontrada")
    result = client.feedback(payload)
    store_daily.setdefault(payload.goal_id, []).append(result)
    return result


@app.post("/reflection", response_model=ReflectionResponse)
def reflection(payload: ReflectionInput):
    result = client.reflection(payload)
    return result


@app.get("/")
def root():
    return {"name": "AI Life Coach", "version": app.version, "provider": os.getenv("LLM_PROVIDER", "mock")}