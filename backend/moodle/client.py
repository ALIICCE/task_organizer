"""
cliente.py
----------
Maneja toda la comunicación con la API REST de Moodle.
Moodle expone sus funciones mediante Web Services en:
  GET/POST {MOODLE_URL}/webservice/rest/server.php
    ?wstoken=TOKEN
    &wsfunction=NOMBRE_FUNCION
    &moodlewsrestformat=json
"""

import requests
from config import Config


class MoodleClient:
    def __init__(self, token: str):
        """
        token: token personal del estudiante, obtenido al hacer login.
        """
        self.base_url = Config.MOODLE_URL
        self.token = token
        self.endpoint = f"{self.base_url}/webservice/rest/server.php"

    def _call(self, function: str, **params) -> dict | list:
        """Hace una llamada a la API de Moodle y devuelve JSON."""
        payload = {
            "wstoken": self.token,
            "wsfunction": function,
            "moodlewsrestformat": "json",
            **params,
        }
        response = requests.post(self.endpoint, data=payload, timeout=15)
        response.raise_for_status()
        data = response.json()

        # Moodle devuelve {"exception": ...} cuando hay error
        if isinstance(data, dict) and "exception" in data:
            raise MoodleAPIError(data.get("message", "Error desconocido de Moodle"))

        return data

    # ── Autenticación ──────────────────────────────────────────────────────────

    @staticmethod
    def get_token(username: str, password: str) -> str:
        """
        Obtiene el token de un usuario usando sus credenciales.
        Moodle devuelve un token único por usuario+servicio.
        """
        url = f"{Config.MOODLE_URL}/login/token.php"
        payload = {
            "username": username,
            "password": password,
            "service": Config.MOODLE_SERVICE_NAME,
        }
        response = requests.post(url, data=payload, timeout=15)
        response.raise_for_status()
        data = response.json()

        if "token" not in data:
            raise MoodleAuthError(data.get("error", "Credenciales incorrectas"))

        return data["token"]

    # ── Información del usuario ────────────────────────────────────────────────

    def get_current_user(self) -> dict:
        """Devuelve información del usuario dueño del token."""
        return self._call("core_webservice_get_site_info")

    # ── Cursos ─────────────────────────────────────────────────────────────────

    def get_enrolled_courses(self, user_id: int) -> list[dict]:
        """
        Devuelve todos los cursos en los que está inscrito el usuario.
        Cada curso incluye: id, fullname, shortname, enddate, etc.
        """
        return self._call("core_enrol_get_users_courses", userid=user_id)

    # ── Tareas ─────────────────────────────────────────────────────────────────

    def get_assignments_for_courses(self, course_ids: list[int]) -> list[dict]:
        """
        Devuelve todas las tareas (assignments) de los cursos indicados.
        Incluye: id, name, duedate, intro (instrucciones en HTML), introattachments.
        """
        # La API de Moodle espera los course IDs como courseids[0], courseids[1]...
        params = {f"courseids[{i}]": cid for i, cid in enumerate(course_ids)}
        result = self._call("mod_assign_get_assignments", **params)
        # result tiene forma: {"courses": [{"assignments": [...], ...}]}
        assignments = []
        for course in result.get("courses", []):
            for assignment in course.get("assignments", []):
                assignment["coursename"] = course.get("fullname", "")
                assignments.append(assignment)
        return assignments

    def get_assignment_details(self, assignment_id: int) -> dict:
        """
        Devuelve detalles de una tarea específica, incluyendo
        los archivos adjuntos (PDFs, docs, etc.).
        """
        result = self._call(
            "mod_assign_get_assignments",
            **{"courseids[0]": 0},  # 0 = todos los cursos
        )
        for course in result.get("courses", []):
            for a in course.get("assignments", []):
                if a["id"] == assignment_id:
                    return a
        raise MoodleAPIError(f"No se encontró la tarea con id={assignment_id}")

    def download_file(self, file_url: str) -> bytes:
        """
        Descarga un archivo adjunto de Moodle.
        Los archivos de Moodle requieren el token en la URL.
        """
        url_with_token = f"{file_url}?token={self.token}"
        response = requests.get(url_with_token, timeout=30)
        response.raise_for_status()
        return response.content


# ── Excepciones ────────────────────────────────────────────────────────────────

class MoodleAPIError(Exception):
    """Error general de la API de Moodle."""
    pass

class MoodleAuthError(Exception):
    """Credenciales incorrectas o servicio no habilitado."""
    pass