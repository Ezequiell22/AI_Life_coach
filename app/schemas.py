from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class GoalCategory(str, Enum):
    saude = "saude"
    carreira = "carreira"
    financas = "financas"
    estudos = "estudos"
    outros = "outros"


class DailyTask(BaseModel):
    task: str
    frequency: str = Field(default="daily")
    estimated_minutes: int = Field(default=30, ge=1)
    difficulty: int = Field(default=2, ge=1, le=5)


class Milestone(BaseModel):
    name: str
    target_date: Optional[str] = None
    tasks: List[DailyTask] = []


class GoalCreate(BaseModel):
    title: str
    category: GoalCategory
    description: Optional[str] = None
    deadline: Optional[str] = None


class GoalPlan(BaseModel):
    goal_id: str
    title: str
    category: GoalCategory
    description: Optional[str] = None
    created_at: str
    milestones: List[Milestone] = []
    daily_tasks: List[DailyTask] = []
    metrics: Optional[List[str]] = None


class PlanResponse(BaseModel):
    goal_id: str
    plan: GoalPlan


class DailyCheckInput(BaseModel):
    goal_id: str
    energy: Optional[int] = Field(default=None, ge=1, le=5)
    progress_notes: Optional[str] = None
    completed_tasks: Optional[List[str]] = None
    blockers: Optional[List[str]] = None


class Adjustment(BaseModel):
    action: str
    detail: str


class DailyCheckResponse(BaseModel):
    motivation: str
    adjustments: List[Adjustment] = []
    overload_alert: bool = False
    suggested_focus: Optional[List[str]] = None


class ReflectionInput(BaseModel):
    text: str


class EmotionScore(BaseModel):
    label: str
    score: float


class ReflectionResponse(BaseModel):
    emotions: List[EmotionScore]
    summary: str
    recommendation: str