"""
prioritizer.py
--------------
Sistema experto basado en reglas IF-THEN para calcular la prioridad
de cada tarea, y algoritmo Greedy para ordenarlas.

Criterios considerados:
  1. Urgencia: días restantes hasta la fecha de entrega (mayor peso)
  2. Dificultad estimada: basada en palabras clave de la tarea
  3. Importancia: peso de la tarea (calificación máxima posible)
"""

from datetime import datetime, timezone


# ── Constantes del sistema experto ────────────────────────────────────────────

URGENCY_RULES = [
    # (días_restantes_max, puntos_urgencia, etiqueta)
    (0,  100, "VENCIDA"),
    (1,   90, "Crítica"),
    (3,   75, "Muy alta"),
    (7,   55, "Alta"),
    (14,  35, "Media"),
    (21,  20, "Baja"),
    (30,  10, "Muy baja"),
]
DEFAULT_URGENCY = 5  # si no tiene fecha de entrega

DIFFICULTY_KEYWORDS = {
    "alta": [
        "investigación", "análisis", "diseño", "implementar", "desarrollar",
        "demostrar", "comparar", "evaluar", "research", "implement", "design",
        "analysis", "develop",
    ],
    "media": [
        "resumen", "explicar", "describir", "ejercicio", "práctica",
        "summary", "explain", "describe", "exercise", "practice",
    ],
    "baja": [
        "leer", "revisar", "observar", "read", "review", "watch",
    ],
}

DIFFICULTY_POINTS = {"alta": 30, "media": 15, "baja": 5, "desconocida": 10}


# ── Lógica principal ───────────────────────────────────────────────────────────

def calculate_priority(task: dict) -> dict:
    """
    Recibe un diccionario de tarea (proveniente de Moodle) y
    devuelve el mismo diccionario enriquecido con:
      - priority_score: puntuación total (mayor = más prioritaria)
      - urgency_label: etiqueta legible de urgencia
      - difficulty: nivel de dificultad estimada
      - days_remaining: días hasta la entrega
    """
    task = task.copy()

    # ── Regla 1: Urgencia ──────────────────────────────────
    days_remaining = _days_until_due(task.get("duedate", 0))
    urgency_points, urgency_label = _apply_urgency_rules(days_remaining)

    # ── Regla 2: Dificultad estimada ───────────────────────
    description = task.get("intro", "") + " " + task.get("name", "")
    difficulty = _estimate_difficulty(description)
    difficulty_points = DIFFICULTY_POINTS[difficulty]

    # ── Regla 3: Importancia (peso de la calificación) ─────
    max_grade = task.get("grade", 100) or 100
    importance_points = min(max_grade / 10, 20)  # max 20 puntos

    # ── Score final: fecha tiene mayor peso, luego dificultad ──
    priority_score = (
        urgency_points * 0.90 +
        importance_points * 0.10
    )

    task["priority_score"]  = round(priority_score, 2)
    task["urgency_label"]   = urgency_label
    task["difficulty"]      = difficulty
    task["days_remaining"]  = days_remaining

    return task


def sort_tasks_greedy(tasks: list[dict]) -> list[dict]:
    """
    Ordena las tareas usando un algoritmo Greedy:
    siempre elige la de mayor priority_score primero.
    Desempate por días restantes ascendente (menos días = más urgente).
    """
    scored = [
        t if "priority_score" in t else calculate_priority(t)
        for t in tasks
    ]

    def sort_key(t):
        days = t.get("days_remaining")
        days_tiebreak = days if days is not None else 9999
        return (-t["priority_score"], days_tiebreak)

    return sorted(scored, key=sort_key)


# ── Funciones auxiliares ───────────────────────────────────────────────────────

def _days_until_due(duedate_timestamp: int) -> int | None:
    """
    Convierte el timestamp Unix de Moodle a días restantes.
    Retorna None si no hay fecha de entrega (duedate == 0).
    """
    if not duedate_timestamp:
        return None
    due = datetime.fromtimestamp(duedate_timestamp, tz=timezone.utc)
    now = datetime.now(tz=timezone.utc)
    delta = (due - now).days
    return delta


def _apply_urgency_rules(days: int | None) -> tuple[float, str]:
    """Aplica las reglas IF-THEN de urgencia y devuelve (puntos, etiqueta)."""
    if days is None:
        return DEFAULT_URGENCY, "Sin fecha"

    # IF días <= X THEN urgencia = Y  (reglas IF-THEN en orden)
    for max_days, points, label in URGENCY_RULES:
        if days <= max_days:
            return points, label

    # Más de 30 días: puntaje inversamente proporcional
    # Así 31 días > 40 días > 60 días en prioridad
    points = max(1, 10 - (days - 30) * 0.1)
    return points, "Muy baja"


def _estimate_difficulty(text: str) -> str:
    """
    Estima la dificultad de la tarea basándose en palabras clave.
    IF texto contiene palabras de dificultad alta THEN dificultad = alta
    """
    text_lower = text.lower()

    for level in ("alta", "media", "baja"):
        for keyword in DIFFICULTY_KEYWORDS[level]:
            if keyword in text_lower:
                return level

    return "desconocida"