"""
pdf_reader.py
-------------
Extrae texto limpio de archivos PDF usando PyMuPDF (fitz).
Se usa para leer las instrucciones adjuntas en las tareas de Moodle
y pasarlas al clasificador/recomendador de IA.
"""

import io
import re
import fitz  # PyMuPDF


def extract_text_from_bytes(pdf_bytes: bytes) -> str:
    """
    Recibe los bytes de un PDF y devuelve su texto limpio.
    """
    text_parts = []

    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text())

    raw_text = "\n".join(text_parts)
    return _clean_text(raw_text)


def extract_text_from_path(path: str) -> str:
    """
    Alternativa para leer desde disco (útil en tests locales).
    """
    with open(path, "rb") as f:
        return extract_text_from_bytes(f.read())


def _clean_text(text: str) -> str:
    """
    Limpia el texto extraído:
    - Elimina líneas vacías múltiples
    - Quita espacios extra
    - Normaliza saltos de línea
    """
    # Colapsar múltiples líneas vacías en una sola
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Quitar espacios al inicio/fin de cada línea
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)
    return text.strip()


def extract_keywords(text: str, max_words: int = 50) -> list[str]:
    """
    Extrae palabras clave simples del texto para pasarlas al clasificador.
    Filtra stopwords básicas en español e inglés.
    """
    stopwords = {
        "de", "la", "el", "en", "y", "a", "los", "las", "un", "una",
        "por", "con", "del", "al", "es", "se", "que", "su", "para",
        "the", "a", "an", "and", "or", "to", "of", "in", "for", "is",
        "it", "this", "that", "with", "on", "are", "be", "as", "at",
    }
    words = re.findall(r"\b[a-záéíóúüñA-ZÁÉÍÓÚÜÑA-Za-z]{4,}\b", text.lower())
    keywords = [w for w in words if w not in stopwords]

    # Contar frecuencia y devolver los más comunes
    from collections import Counter
    counter = Counter(keywords)
    return [word for word, _ in counter.most_common(max_words)]