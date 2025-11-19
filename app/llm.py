import os
import time
from typing import List, Optional
import json
import httpx
from pydantic import BaseModel
from .schemas import (
    GoalCreate,
    GoalPlan,
    DailyTask,
    Milestone,
    PlanResponse,
    DailyCheckInput,
    DailyCheckResponse,
    Adjustment,
    ReflectionInput,
    ReflectionResponse,
    EmotionScore,
)


class BaseLLM(BaseModel):
    def generate_plan(self, goal: GoalCreate) -> GoalPlan:
        raise NotImplementedError

    def daily_feedback(self, payload: DailyCheckInput) -> DailyCheckResponse:
        raise NotImplementedError

    def analyze_reflection(self, payload: ReflectionInput) -> ReflectionResponse:
        raise NotImplementedError


class MockLLM(BaseLLM):
    def generate_plan(self, goal: GoalCreate) -> GoalPlan:
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        base_tasks = [
            DailyTask(task=f"Pesquisa sobre {goal.title}", estimated_minutes=30, difficulty=2),
            DailyTask(task="Planejamento do dia", estimated_minutes=15, difficulty=1),
            DailyTask(task="Revisão de progresso", estimated_minutes=10, difficulty=1),
        ]
        milestones = [
            Milestone(name="Definir metas mensuráveis", tasks=base_tasks[:1]),
            Milestone(name="Executar tarefas consistentes", tasks=base_tasks[1:2]),
            Milestone(name="Avaliar resultados e ajustar", tasks=base_tasks[2:]),
        ]
        plan = GoalPlan(
            goal_id="",
            title=goal.title,
            category=goal.category,
            description=goal.description,
            created_at=now,
            milestones=milestones,
            daily_tasks=base_tasks,
            metrics=["consistencia", "aprendizado", "resultado"],
        )
        return plan

    def daily_feedback(self, payload: DailyCheckInput) -> DailyCheckResponse:
        energy = payload.energy if payload.energy is not None else 3
        alert = energy <= 2 or (payload.blockers is not None and len(payload.blockers) > 2)
        adjustments: List[Adjustment] = []
        if energy <= 2:
            adjustments.append(Adjustment(action="reduzir_carga", detail="Reduzir tempo das tarefas para 15 min"))
            adjustments.append(Adjustment(action="foco_unico", detail="Selecionar 1 tarefa essencial"))
        else:
            adjustments.append(Adjustment(action="aumentar_desafio", detail="Adicionar uma tarefa de maior impacto"))
        if payload.blockers:
            adjustments.append(Adjustment(action="remover_barreiras", detail="Mapear e quebrar bloqueios em subtarefas"))
        motivation = "Você está avançando. Mantenha a consistência." if energy >= 3 else "Tudo bem desacelerar hoje. Foque no essencial."
        suggested = ["tarefa_essencial", "reflexao_rapida"] if energy <= 2 else ["tarefa_de_impacto", "aprimoramento"]
        return DailyCheckResponse(motivation=motivation, adjustments=adjustments, overload_alert=alert, suggested_focus=suggested)

    def analyze_reflection(self, payload: ReflectionInput) -> ReflectionResponse:
        text = payload.text.lower()
        emotions: List[EmotionScore] = []
        pos = 0.5
        neg = 0.5
        if any(w in text for w in ["grato", "feliz", "animado", "orgulhoso"]):
            pos = 0.8
        if any(w in text for w in ["ansioso", "cansado", "triste", "frustrado"]):
            neg = 0.8
        emotions.append(EmotionScore(label="positividade", score=pos))
        emotions.append(EmotionScore(label="tensao", score=neg))
        summary = "Reflexão processada"
        recommendation = "Escolha uma ação pequena e concreta para amanhã"
        return ReflectionResponse(emotions=emotions, summary=summary, recommendation=recommendation)


class OllamaLLM(BaseLLM):
    base_url: str = "http://localhost:11434"
    model: str = "llama3"

    def _generate_json(self, prompt: str) -> Optional[dict]:
        try:
            with httpx.Client(timeout=60) as client:
                resp = client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": self.model, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                data = resp.json()
                text = data.get("response", "").strip()
                start = text.find("{")
                end = text.rfind("}")
                if start != -1 and end != -1:
                    return json.loads(text[start : end + 1])
        except Exception:
            return None
        return None

    def generate_plan(self, goal: GoalCreate) -> GoalPlan:
        prompt = (
            "Gere um plano JSON com campos: milestones, daily_tasks, metrics; "
            f"titulo: {goal.title}, categoria: {goal.category}, descricao: {goal.description}. "
            "Responda apenas com JSON."
        )
        data = self._generate_json(prompt)
        if not data:
            return MockLLM().generate_plan(goal)
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        milestones = [Milestone(**m) for m in data.get("milestones", [])]
        tasks = [DailyTask(**t) for t in data.get("daily_tasks", [])]
        metrics = data.get("metrics")
        return GoalPlan(goal_id="", title=goal.title, category=goal.category, description=goal.description, created_at=now, milestones=milestones, daily_tasks=tasks, metrics=metrics)

    def daily_feedback(self, payload: DailyCheckInput) -> DailyCheckResponse:
        prompt = (
            "Analise um check-in e retorne JSON com motivation, adjustments[], overload_alert, suggested_focus[]. "
            f"energy: {payload.energy}, blockers: {payload.blockers}, notas: {payload.progress_notes}. "
            "Responda apenas com JSON."
        )
        data = self._generate_json(prompt)
        if not data:
            return MockLLM().daily_feedback(payload)
        adjustments = [Adjustment(**a) for a in data.get("adjustments", [])]
        return DailyCheckResponse(motivation=data.get("motivation", ""), adjustments=adjustments, overload_alert=bool(data.get("overload_alert", False)), suggested_focus=data.get("suggested_focus"))

    def analyze_reflection(self, payload: ReflectionInput) -> ReflectionResponse:
        prompt = (
            "Analise o texto e retorne JSON com emotions[{label,score}], summary, recommendation. "
            f"texto: {payload.text}. Responda apenas com JSON."
        )
        data = self._generate_json(prompt)
        if not data:
            return MockLLM().analyze_reflection(payload)
        emotions = [EmotionScore(**e) for e in data.get("emotions", [])]
        return ReflectionResponse(emotions=emotions, summary=data.get("summary", ""), recommendation=data.get("recommendation", ""))

class LLMClient(BaseModel):
    provider: str = "mock"
    backend: BaseLLM = MockLLM()

    def __init__(self, **data):
        super().__init__(**data)
        provider = os.getenv("LLM_PROVIDER", self.provider)
        self.provider = provider
        if provider == "ollama":
            model = os.getenv("LLM_MODEL", "llama3")
            self.backend = OllamaLLM(model=model)
        else:
            self.backend = MockLLM()

    def plan(self, goal: GoalCreate) -> GoalPlan:
        return self.backend.generate_plan(goal)

    def feedback(self, payload: DailyCheckInput) -> DailyCheckResponse:
        return self.backend.daily_feedback(payload)

    def reflection(self, payload: ReflectionInput) -> ReflectionResponse:
        return self.backend.analyze_reflection(payload)