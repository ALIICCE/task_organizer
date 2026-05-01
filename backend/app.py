"""
app.py
------
Aplicación Flask principal del Task Organizer.

Rutas:
  GET  /              → Redirect a dashboard o login
  GET  /login         → Formulario de login
  POST /login         → Autenticación contra Moodle
  GET  /logout        → Cerrar sesión
  GET  /dashboard     → Tareas organizadas del estudiante
  GET  /task/<id>     → Detalle de tarea + recomendaciones
  POST /task/<id>/done → Marcar tarea como completada
"""

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
from config import Config
from moodle.client import MoodleClient, MoodleAuthError, MoodleAPIError
from ai.prioritizer import sort_tasks_greedy
from ai.classifier import get_classifier
from ai.recommender import recommend_resources, strip_html
from utils.pdf_reader import extract_text_from_bytes, extract_keywords
import re

app = Flask(__name__)
app.config.from_object(Config)


# ── Helpers ───────────────────────────────────────────────────────────────────

def login_required(f):
    """Decorador: redirige a /login si el usuario no tiene sesión."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "moodle_token" not in session:
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def get_client() -> MoodleClient:
    """Devuelve un cliente Moodle usando el token de la sesión actual."""
    return MoodleClient(session["moodle_token"])


# ── Rutas ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "moodle_token" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Por favor ingresa usuario y contraseña.", "error")
            return render_template("login.html")

        try:
            token = MoodleClient.get_token(username, password)
            session["moodle_token"] = token

            # Guardar info básica del usuario en sesión
            client = MoodleClient(token)
            user_info = client.get_current_user()
            session["user_id"]   = user_info["userid"]
            session["user_name"] = user_info["fullname"]

            return redirect(url_for("dashboard"))

        except MoodleAuthError as e:
            flash(f"Error de autenticación: {e}", "error")
        except MoodleAPIError as e:
            flash(f"Error al conectar con Moodle: {e}", "error")
        except Exception as e:
            flash(f"Error inesperado: {e}", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    client = get_client()
    user_id = session["user_id"]

    try:
        courses = client.get_enrolled_courses(user_id)
        course_ids = [c["id"] for c in courses]
        raw_tasks = client.get_assignments_for_courses(course_ids)

        # Filtrar tareas ya completadas (guardadas en sesión)
        completed = session.get("completed_tasks", [])
        tasks = [t for t in raw_tasks if t["id"] not in completed]

        # Ordenar con el sistema IA
        sorted_tasks = sort_tasks_greedy(tasks)

        return render_template(
            "dashboard.html",
            tasks=sorted_tasks,
            courses=courses,
            completed_count=len(completed),
            user_name=session["user_name"],
        )

    except MoodleAPIError as e:
        flash(f"Error al obtener tareas: {e}", "error")
        return render_template("dashboard.html", tasks=[], courses=[])


@app.route("/task/<int:task_id>")
@login_required
def task_detail(task_id: int):
    client = get_client()

    try:
        # Obtener todas las tareas y buscar la que nos interesa
        courses = client.get_enrolled_courses(session["user_id"])
        course_ids = [c["id"] for c in courses]
        all_tasks = client.get_assignments_for_courses(course_ids)
        task = next((t for t in all_tasks if t["id"] == task_id), None)

        if not task:
            flash("Tarea no encontrada.", "error")
            return redirect(url_for("dashboard"))

        # Texto de la tarea: instrucciones HTML + PDFs adjuntos
        description_text = strip_html(task.get("intro", ""))
        pdf_text = ""

        for attachment in task.get("introattachments", []):
            if attachment.get("filename", "").endswith(".pdf"):
                try:
                    pdf_bytes = client.download_file(attachment["fileurl"])
                    pdf_text += " " + extract_text_from_bytes(pdf_bytes)
                except Exception:
                    pass  # Si falla la descarga, continuamos sin ese PDF

        full_text = f"{task.get('name', '')} {description_text} {pdf_text}"
        keywords  = extract_keywords(full_text, max_words=10)

        # Clasificar con MLPClassifier
        classifier = get_classifier()
        classification = classifier.predict(task.get("name", ""), description_text)

        # Recomendar recursos basados en la categoría
        resources = recommend_resources(classification["category"], keywords)

        # Calcular prioridad si aún no tiene
        if "priority_score" not in task:
            from ai.prioritizer import calculate_priority
            task = calculate_priority(task)

        return render_template(
            "task_detail.html",
            task=task,
            resources=resources,
            classification=classification,
            keywords=keywords,
            description_text=description_text,
            pdf_text=pdf_text[:500] if pdf_text else None,
        )

    except MoodleAPIError as e:
        flash(f"Error al obtener la tarea: {e}", "error")
        return redirect(url_for("dashboard"))


@app.route("/task/<int:task_id>/done", methods=["POST"])
@login_required
def mark_done(task_id: int):
    completed = session.get("completed_tasks", [])
    if task_id not in completed:
        completed.append(task_id)
    session["completed_tasks"] = completed
    flash("✅ Tarea marcada como completada.", "success")
    return redirect(url_for("dashboard"))


# ── Arranque ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=Config.DEBUG, port=5000)
