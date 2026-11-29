"""Clasificador real de Hugging Face. No hay respuestas simuladas ni reglas por estrellas."""
import threading
MODEL="lxyuan/distilbert-base-multilingual-cased-sentiments-student"
_classifier=None
_lock=threading.Lock()

def classify(texts):
    global _classifier
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("Instala requirements-ia.txt para activar DistilBERT.") from exc
    with _lock:
        if _classifier is None:
            try:
                _classifier=pipeline("text-classification",model=MODEL,device=-1)
            except Exception as exc:
                raise RuntimeError("No se pudo descargar o cargar DistilBERT. Comprueba la conexión y la instalación de IA.") from exc
        try:
            results=_classifier(texts,truncation=True,max_length=512,batch_size=8)
        except Exception as exc:
            raise RuntimeError("No se pudieron procesar las reseñas con DistilBERT.") from exc
    out=[]
    for result in results:
        label=result["label"].lower()
        if label not in {"positive","negative","neutral"}:
            raise RuntimeError("El clasificador devolvió una etiqueta no reconocida.")
        out.append({"label":label,"score":float(result["score"])})
    return out
