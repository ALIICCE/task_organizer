"""
recommender.py
--------------
Genera recomendaciones de recursos de estudio basándose en:
  1. La categoría detectada por el clasificador (MLPClassifier)
  2. Las palabras clave extraídas del nombre e instrucciones de la tarea
  3. Reglas IF-THEN que mapean categoría → tipos de recursos

Tipos de recursos recomendados:
  - videos      (YouTube, tutoriales)
  - articulos   (Wikipedia, artículos académicos)
  - documentacion (docs oficiales, referencias técnicas)
  - ejercicios  (plataformas de práctica)
  - herramientas (IDEs, apps útiles)
"""

from html.parser import HTMLParser


# ── Base de recursos por categoría ────────────────────────────────────────────
# Cada entrada: {"tipo": str, "titulo": str, "url": str, "descripcion": str}

RESOURCE_CATALOG: dict[str, list[dict]] = {
    "programacion": [
        {
            "tipo": "documentacion",
            "titulo": "Python Docs (Oficial)",
            "url": "https://docs.python.org/3/",
            "descripcion": "Documentación oficial de Python, tutoriales y referencia de la API estándar.",
        },
        {
            "tipo": "video",
            "titulo": "freeCodeCamp – Cursos de programación",
            "url": "https://www.youtube.com/@freecodecamp",
            "descripcion": "Canal de YouTube con cursos completos y gratuitos sobre Python, JS, algoritmos y más.",
        },
        {
            "tipo": "ejercicios",
            "titulo": "LeetCode – Práctica de algoritmos",
            "url": "https://leetcode.com/",
            "descripcion": "Plataforma para practicar problemas de algoritmos y estructuras de datos.",
        },
        {
            "tipo": "ejercicios",
            "titulo": "HackerRank",
            "url": "https://www.hackerrank.com/",
            "descripcion": "Retos de programación organizados por tema y dificultad.",
        },
        {
            "tipo": "herramienta",
            "titulo": "Replit – IDE en línea",
            "url": "https://replit.com/",
            "descripcion": "Escribe y ejecuta código directamente en el navegador, sin instalar nada.",
        },
    ],

    "matematicas": [
        {
            "tipo": "video",
            "titulo": "Khan Academy – Matemáticas",
            "url": "https://es.khanacademy.org/math",
            "descripcion": "Explicaciones en video y ejercicios interactivos de todos los niveles de matemáticas.",
        },
        {
            "tipo": "herramienta",
            "titulo": "Wolfram Alpha – Calculadora simbólica",
            "url": "https://www.wolframalpha.com/",
            "descripcion": "Resuelve integrales, derivadas, sistemas de ecuaciones y más, con pasos detallados.",
        },
        {
            "tipo": "articulo",
            "titulo": "3Blue1Brown – Esencia de las Matemáticas",
            "url": "https://www.youtube.com/@3blue1brown",
            "descripcion": "Visualizaciones intuitivas de álgebra lineal, cálculo y probabilidad.",
        },
        {
            "tipo": "ejercicios",
            "titulo": "Brilliant.org",
            "url": "https://brilliant.org/",
            "descripcion": "Cursos interactivos de matemáticas, lógica y ciencias de la computación.",
        },
    ],

    "redaccion": [
        {
            "tipo": "herramienta",
            "titulo": "Grammarly",
            "url": "https://www.grammarly.com/",
            "descripcion": "Corrector gramatical y de estilo para textos en inglés.",
        },
        {
            "tipo": "articulo",
            "titulo": "RAE – Diccionario y dudas del español",
            "url": "https://www.rae.es/",
            "descripcion": "Diccionario oficial de la Real Academia Española y resolución de dudas ortográficas.",
        },
        {
            "tipo": "video",
            "titulo": "Cómo escribir un ensayo académico",
            "url": "https://www.youtube.com/results?search_query=como+escribir+ensayo+academico",
            "descripcion": "Videos tutoriales sobre estructura, argumentación y redacción académica.",
        },
        {
            "tipo": "herramienta",
            "titulo": "Zotero – Gestor de referencias",
            "url": "https://www.zotero.org/",
            "descripcion": "Organiza tus fuentes bibliográficas y genera citas automáticamente.",
        },
    ],

    "investigacion": [
        {
            "tipo": "articulo",
            "titulo": "Google Scholar",
            "url": "https://scholar.google.com/",
            "descripcion": "Buscador de artículos académicos, tesis y libros científicos.",
        },
        {
            "tipo": "articulo",
            "titulo": "Semantic Scholar – IA para búsqueda científica",
            "url": "https://www.semanticscholar.org/",
            "descripcion": "Búsqueda de papers académicos con resúmenes y métricas de impacto.",
        },
        {
            "tipo": "articulo",
            "titulo": "Wikipedia",
            "url": "https://es.wikipedia.org/",
            "descripcion": "Punto de partida para entender conceptos y encontrar fuentes primarias.",
        },
        {
            "tipo": "herramienta",
            "titulo": "ResearchRabbit – Mapas de literatura",
            "url": "https://www.researchrabbit.ai/",
            "descripcion": "Descubre papers relacionados y visualiza redes de citación.",
        },
    ],

    "diseno": [
        {
            "tipo": "herramienta",
            "titulo": "Figma",
            "url": "https://www.figma.com/",
            "descripcion": "Diseño de interfaces colaborativo en línea, con prototipos interactivos.",
        },
        {
            "tipo": "video",
            "titulo": "Figma Tutorial Completo",
            "url": "https://www.youtube.com/results?search_query=figma+tutorial+completo+espanol",
            "descripcion": "Aprende Figma desde cero con tutoriales en español.",
        },
        {
            "tipo": "articulo",
            "titulo": "Material Design Guidelines",
            "url": "https://m3.material.io/",
            "descripcion": "Guías de diseño de Google para crear interfaces consistentes y accesibles.",
        },
        {
            "tipo": "herramienta",
            "titulo": "Coolors – Paletas de color",
            "url": "https://coolors.co/",
            "descripcion": "Generador de paletas de color para diseño visual.",
        },
    ],

    "general": [
        {
            "tipo": "video",
            "titulo": "YouTube Educativo",
            "url": "https://www.youtube.com/",
            "descripcion": "Busca el tema de tu tarea directamente en YouTube para encontrar explicaciones en video.",
        },
        {
            "tipo": "articulo",
            "titulo": "Wikipedia",
            "url": "https://es.wikipedia.org/",
            "descripcion": "Enciclopedia libre para obtener contexto general sobre cualquier tema.",
        },
        {
            "tipo": "herramienta",
            "titulo": "Notion – Organización de notas",
            "url": "https://www.notion.so/",
            "descripcion": "Toma notas, organiza tu investigación y colabora con compañeros.",
        },
    ],
}

RESOURCE_ICONS = {
    "video": "🎥",
    "articulo": "📄",
    "documentacion": "📚",
    "ejercicios": "🏋️",
    "herramienta": "🛠️",
}


# ── Lógica de recomendación ────────────────────────────────────────────────────

def recommend_resources(category: str, keywords: list[str] | None = None) -> list[dict]:
    """
    Regla principal:
      IF categoría == X THEN recomendar recursos del catálogo X

    Adicionalmente, si hay palabras clave específicas, se agrega
    un recurso de búsqueda dinámica como primer resultado.

    Retorna lista de recursos con icono incluido.
    """
    # IF-THEN: mapeo directo de categoría a recursos base
    base_resources = RESOURCE_CATALOG.get(category, RESOURCE_CATALOG["general"])

    resources = []

    # Recurso dinámico basado en palabras clave (si existen)
    if keywords:
        search_query = "+".join(keywords[:5])
        resources.append({
            "tipo": "busqueda",
            "titulo": f'Búsqueda específica: "{" ".join(keywords[:3])}"',
            "url": f"https://www.google.com/search?q={search_query}+tutorial+explicacion",
            "descripcion": "Búsqueda personalizada basada en las palabras clave de tu tarea.",
            "icono": "🔍",
        })

    # Agregar recursos del catálogo con su ícono
    for r in base_resources:
        resource = r.copy()
        resource["icono"] = RESOURCE_ICONS.get(r["tipo"], "🔗")
        resources.append(resource)

    return resources


class _HTMLStripper(HTMLParser):
    """Extrae texto plano de HTML."""
    def __init__(self):
        super().__init__()
        self.reset()
        self.fed = []

    def handle_data(self, d):
        self.fed.append(d)

    def get_data(self):
        return " ".join(self.fed)


def strip_html(html: str) -> str:
    s = _HTMLStripper()
    s.feed(html)
    return s.get_data()