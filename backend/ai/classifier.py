"""
classifier.py
-------------
Red neuronal (MLPClassifier de scikit-learn) que clasifica
una tarea en una categoría temática según su nombre e instrucciones.

Categorías:
  - programacion     → código, algoritmos, software
  - matematicas      → cálculo, algebra, estadística
  - redaccion        → ensayos, reportes, escritura
  - investigacion    → búsqueda de fuentes, análisis
  - diseno           → interfaces, gráficos, UX
  - general          → cualquier otra cosa

El clasificador se entrena con datos sintéticos predefinidos.
En producción se podría reentrenar con feedback del usuario.
"""

import os
import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder
from config import Config


# ── Datos de entrenamiento sintéticos ─────────────────────────────────────────
# (texto_de_la_tarea, categoria)
TRAINING_DATA = [
    # Programación
    ("implementar algoritmo de ordenamiento en python", "programacion"),
    ("desarrollar una aplicación web con flask", "programacion"),
    ("crear una clase en java con herencia y polimorfismo", "programacion"),
    ("programar un árbol binario de búsqueda", "programacion"),
    ("debugging de código en c++", "programacion"),
    ("diseñar una API REST con autenticación", "programacion"),
    ("implementar red neuronal desde cero", "programacion"),
    ("código para manejo de archivos y excepciones", "programacion"),

    # Matemáticas
    ("resolver integrales definidas por partes", "matematicas"),
    ("demostrar el teorema de pitágoras", "matematicas"),
    ("calcular la transformada de laplace", "matematicas"),
    ("ejercicios de probabilidad y estadística", "matematicas"),
    ("álgebra lineal matrices y determinantes", "matematicas"),
    ("problemas de cálculo diferencial", "matematicas"),
    ("series de taylor y convergencia", "matematicas"),

    # Redacción
    ("escribir ensayo sobre la globalización", "redaccion"),
    ("reporte de lectura sobre novela", "redaccion"),
    ("redactar carta formal de presentación", "redaccion"),
    ("resumen ejecutivo del proyecto", "redaccion"),
    ("análisis literario del texto", "redaccion"),
    ("elaborar informe técnico escrito", "redaccion"),

    # Investigación
    ("investigar sobre inteligencia artificial en medicina", "investigacion"),
    ("buscar fuentes sobre cambio climático", "investigacion"),
    ("comparar metodologías de investigación científica", "investigacion"),
    ("revisar literatura sobre aprendizaje automático", "investigacion"),
    ("investigación de mercado para startup", "investigacion"),
    ("análisis comparativo de tecnologías", "investigacion"),

    # Diseño
    ("diseñar interfaz de usuario para aplicación móvil", "diseno"),
    ("crear prototipo en figma", "diseno"),
    ("mockup de sitio web responsivo", "diseno"),
    ("diseño de logotipo e identidad visual", "diseno"),
    ("wireframes para experiencia de usuario", "diseno"),

    # General
    ("presentación oral del proyecto final", "general"),
    ("exposición en clase sobre tema libre", "general"),
    ("participación en foro de discusión", "general"),
    ("trabajo en equipo colaborativo", "general"),
    ("revisar material del módulo anterior", "general"),
]


# ── Modelo ─────────────────────────────────────────────────────────────────────

class TaskClassifier:
    def __init__(self):
        self.pipeline = None
        self.label_encoder = LabelEncoder()
        self._load_or_train()

    def _build_pipeline(self) -> Pipeline:
        """
        Pipeline: TF-IDF vectorizer → MLPClassifier
        TF-IDF convierte el texto en vectores numéricos.
        MLP (red neuronal) aprende a clasificarlos.
        """
        return Pipeline([
            ("tfidf", TfidfVectorizer(
                max_features=500,
                ngram_range=(1, 2),   # unigramas y bigramas
                sublinear_tf=True,
            )),
            ("mlp", MLPClassifier(
                hidden_layer_sizes=(64, 32),  # 2 capas ocultas
                activation="relu",
                max_iter=500,
                random_state=42,
                early_stopping=True,
                validation_fraction=0.15,
            )),
        ])

    def _load_or_train(self):
        """Carga el modelo guardado, o entrena uno nuevo si no existe."""
        if os.path.exists(Config.MODEL_PATH):
            saved = joblib.load(Config.MODEL_PATH)
            self.pipeline = saved["pipeline"]
            self.label_encoder = saved["label_encoder"]
        else:
            self._train()

    def _train(self):
        """Entrena el modelo con los datos sintéticos."""
        texts, labels = zip(*TRAINING_DATA)

        encoded_labels = self.label_encoder.fit_transform(labels)
        self.pipeline = self._build_pipeline()
        self.pipeline.fit(list(texts), encoded_labels)

        # Guardar el modelo entrenado para no reentrenar en cada inicio
        os.makedirs(os.path.dirname(Config.MODEL_PATH), exist_ok=True)
        joblib.dump(
            {"pipeline": self.pipeline, "label_encoder": self.label_encoder},
            Config.MODEL_PATH,
        )

    def predict(self, task_name: str, task_description: str = "") -> dict:
        """
        Clasifica una tarea y devuelve la categoría con su confianza.
        Retorna: {"category": str, "confidence": float, "all_scores": dict}
        """
        text = f"{task_name} {task_description}".strip()
        proba = self.pipeline.predict_proba([text])[0]
        classes = self.label_encoder.classes_

        best_idx = int(np.argmax(proba))
        return {
            "category": classes[best_idx],
            "confidence": round(float(proba[best_idx]), 3),
            "all_scores": {
                cls: round(float(p), 3)
                for cls, p in zip(classes, proba)
            },
        }

    def retrain(self, new_examples: list[tuple[str, str]]):
        """
        Permite reentrenar el modelo con nuevos ejemplos (feedback del usuario).
        new_examples: lista de (texto, categoria)
        """
        combined = list(TRAINING_DATA) + new_examples
        texts, labels = zip(*combined)
        encoded = self.label_encoder.fit_transform(labels)
        self.pipeline = self._build_pipeline()
        self.pipeline.fit(list(texts), encoded)
        joblib.dump(
            {"pipeline": self.pipeline, "label_encoder": self.label_encoder},
            Config.MODEL_PATH,
        )


# Instancia global (singleton) para no recargar en cada request
_classifier_instance = None

def get_classifier() -> TaskClassifier:
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = TaskClassifier()
    return _classifier_instance