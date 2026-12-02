import datetime
import hashlib
import json
import os
import cv2
import numpy as np
from PIL import Image
import pandas as pd
import streamlit as st
from fpdf import FPDF
from ultralytics import YOLO

# Configuración general de la página en modo ancho
st.set_page_config(
    page_title="Bovi-Fertil-IA — Laboratorio Andrológico",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# ESTILOS CSS PROFESIONALES (ESTÉTICA CLÍNICA / mCASA)
# ==========================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Fondo principal y sidebar */
    .stApp {
        background-color: #0D1117;
        color: #E6EDF3;
    }
    section[data-testid="stSidebar"] {
        background-color: #161B22;
        border-right: 1px solid #30363D;
    }

    /* Cabecera superior */
    .app-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 14px 20px;
        background-color: #161B22;
        border: 1px solid #30363D;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    .app-title {
        font-size: 1.55rem;
        font-weight: 700;
        color: #F0F6FC;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .app-subtitle {
        font-size: 0.88rem;
        color: #8B949E;
        margin: 2px 0 0 0;
    }
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        background-color: rgba(46, 160, 67, 0.15);
        color: #3FB950;
        border: 1px solid rgba(46, 160, 67, 0.4);
    }
    .status-badge-warn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        background-color: rgba(210, 153, 34, 0.15);
        color: #D29922;
        border: 1px solid rgba(210, 153, 34, 0.4);
    }

    /* Barra de progreso amarilla estilo Sperm mCASA */
    .mcasa-progress-wrap {
        background-color: #161B22;
        border: 1px solid #30363D;
        border-radius: 8px;
        padding: 10px 14px;
        margin-top: 8px;
    }
    .mcasa-progress-header {
        display: flex;
        justify-content: space-between;
        font-size: 0.9rem;
        font-weight: 600;
        color: #FBBF24;
        margin-bottom: 6px;
    }
    .mcasa-progress-track {
        width: 100%;
        height: 10px;
        background-color: #21262D;
        border-radius: 999px;
        overflow: hidden;
    }
    .mcasa-progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #F59E0B, #FACC15);
        border-radius: 999px;
        transition: width 0.15s ease;
    }

    /* Franja azul oscuro de resultados principales (estilo mCASA) */
    .mcasa-banner {
        background: linear-gradient(135deg, #0F2942 0%, #163A5F 100%);
        border: 1px solid #2B5B84;
        border-radius: 12px;
        padding: 18px 24px;
        margin-top: 12px;
        margin-bottom: 16px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
    }
    .mcasa-banner-grid {
        display: grid;
        grid-template-columns: 1.3fr 1fr 1fr;
        gap: 16px;
        align-items: center;
    }
    .mcasa-stat-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #93C5FD;
        font-weight: 600;
        margin-bottom: 4px;
    }
    .mcasa-stat-main {
        font-size: 2.35rem;
        font-weight: 800;
        color: #FFFFFF;
        line-height: 1.05;
    }
    .mcasa-stat-unit {
        font-size: 1.05rem;
        font-weight: 600;
        color: #BFDBFE;
        margin-left: 4px;
    }
    .mcasa-stat-sub {
        font-size: 0.82rem;
        color: #CBD5E1;
        margin-top: 4px;
    }

    /* Tarjetas de módulos en Inicio */
    .lab-card {
        background-color: #161B22;
        border: 1px solid #30363D;
        border-radius: 10px;
        padding: 20px;
        height: 175px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        transition: border-color 0.2s ease;
        margin-bottom: 10px;
    }
    .lab-card:hover {
        border-color: #58A6FF;
    }
    .lab-card-title {
        font-size: 1.05rem;
        font-weight: 600;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .lab-card-desc {
        font-size: 0.9rem;
        color: #8B949E;
        line-height: 1.45;
    }
    .accent-blue { color: #58A6FF; }
    .accent-green { color: #3FB950; }
    .accent-amber { color: #D29922; }

    /* Métricas limpias */
    div.stMetric {
        background-color: #161B22;
        border: 1px solid #30363D;
        padding: 14px 16px;
        border-radius: 10px;
    }
    div.stMetric label {
        color: #8B949E !important;
        font-size: 0.85rem !important;
        font-weight: 500 !important;
    }
    div.stMetric [data-testid="stMetricValue"] {
        color: #F0F6FC !important;
        font-size: 1.65rem !important;
        font-weight: 700 !important;
    }

    /* Botones sobrios */
    .stButton > button {
        background-color: #21262D;
        color: #C9D1D9;
        border: 1px solid #30363D;
        border-radius: 8px;
        font-weight: 500;
        font-size: 0.9rem;
        padding: 0.45rem 1rem;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        background-color: #30363D;
        border-color: #8B949E;
        color: #FFFFFF;
    }
    .stButton > button[kind="primary"] {
        background-color: #238636;
        color: #FFFFFF;
        border: 1px solid rgba(240, 246, 252, 0.1);
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #2EA043;
    }

    /* Contenedor de reporte clínico */
    .report-container {
        background-color: #161B22;
        border: 1px solid #30363D;
        border-left: 4px solid #238636;
        padding: 24px;
        border-radius: 10px;
        color: #E6EDF3;
        margin-top: 16px;
        margin-bottom: 16px;
    }
    .report-header {
        border-bottom: 1px solid #30363D;
        padding-bottom: 12px;
        margin-bottom: 16px;
    }

    /* Caja de sesión en sidebar */
    .sidebar-user-box {
        background-color: #0D1117;
        border: 1px solid #30363D;
        border-radius: 8px;
        padding: 10px 12px;
        font-size: 0.85rem;
        color: #C9D1D9;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# GESTIÓN DE CARPETA Y BASE DE DATOS
# ==========================================
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
DB_FILE = os.path.join(DATA_DIR, "bovi_users_db.json")


def cargar_base_datos():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                content = f.read()
                if not content.strip():
                    return {"usuarios": {}, "historial": []}
                return json.loads(content)
        except Exception:
            return {"usuarios": {}, "historial": []}
    return {"usuarios": {}, "historial": []}


def guardar_base_datos(data):
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.error(f"Error al guardar en la base de datos: {e}")


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


db = cargar_base_datos()

HISTORIAL_IMG_DIR = os.path.join(DATA_DIR, "historial_evidencias")
os.makedirs(HISTORIAL_IMG_DIR, exist_ok=True)


def guardar_registro_completo(
    db: dict,
    usuario: str,
    modo: str,
    toro: str,
    raza: str,
    vol_ml: float,
    conf: float,
    iou: float,
    conteos: dict,
    metricas: dict,
    img_original: Image.Image | None = None,
    img_anotada: Image.Image | None = None,
) -> str:
    """Guarda el registro clínico completo junto con las imágenes en disco."""
    eval_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
    ruta_orig = ""
    ruta_yolo = ""

    if img_original is not None:
        ruta_orig = os.path.join(HISTORIAL_IMG_DIR, f"{eval_id}_orig.jpg")
        img_original.convert("RGB").save(ruta_orig, format="JPEG", quality=85)

    if img_anotada is not None:
        ruta_yolo = os.path.join(HISTORIAL_IMG_DIR, f"{eval_id}_yolo.jpg")
        img_anotada.convert("RGB").save(ruta_yolo, format="JPEG", quality=85)

    registro = {
        "id": eval_id,
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "usuario": usuario,
        "modo": modo,
        "toro": toro,
        "raza": raza,
        "vol_ml": float(vol_ml),
        "conf": float(conf),
        "iou": float(iou),
        "conteos": conteos,
        "total": metricas["total_espermatozoides"],
        "normales": metricas["normales"],
        "anormales": metricas["anormales"],
        "suciedad": metricas["suciedad"],
        "normales_pct": metricas["pct_normal"],
        "anormales_pct": metricas["pct_anormal"],
        "motilidad_pct": metricas["motilidad_progresiva"],
        "diagnostico": metricas["diagnostico"],
        "concentracion_est": metricas["concentracion_est"],
        "dosis_viables": metricas["dosis_viables"],
        "img_orig_path": ruta_orig,
        "img_yolo_path": ruta_yolo,
    }

    db.setdefault("historial", []).append(registro)
    guardar_base_datos(db)
    return eval_id


# ==========================================
# MOTOR YOLOv8-SEG (9 CLASES MORFOLÓGICAS)
# ==========================================
CLASES_YOLO = [
    ("normal", "Normal", "Normal"),
    ("loose-head", "Cabeza Suelta (Loose-Head)", "Anormal"),
    ("loose-tail", "Cola Suelta (Loose-Tail)", "Anormal"),
    ("proximal-droplet", "Gota Proximal (Proximal-Droplet)", "Anormal"),
    ("distal-droplet", "Gota Distal (Distal-Droplet)", "Anormal"),
    ("coiled-tail", "Cola Enroscada (Coiled-Tail)", "Anormal"),
    ("folded-tail", "Cola Doble / Plegada (Folded-Tail)", "Anormal"),
    ("agglutination", "Aglutinación (Agglutination)", "Anormal"),
    ("dirt-particles", "Partículas / Escombros (Dirt-Particles)", "Artefacto"),
]


def buscar_ruta_modelo():
    """Busca automáticamente el archivo best.pt en las rutas más comunes."""
    rutas_candidatas = [
        "models/best.pt",
        "modelos/best.pt",
        "best.pt",
        "weights/best.pt",
        os.path.join(DATA_DIR, "best.pt"),
    ]
    for ruta in rutas_candidatas:
        if os.path.exists(ruta):
            return ruta
    return None


@st.cache_resource
def cargar_modelo_yolo(ruta_modelo: str):
    """Carga YOLOv8-Seg una sola vez en caché para ahorrar RAM."""
    return YOLO(ruta_modelo)


def normalizar_nombre_clase(nombre: str) -> str:
    return str(nombre).strip().lower().replace("_", "-").replace(" ", "-")


def calcular_metricas_morfologia(
    conteos: dict,
    vol_eyaculado_ml: float = 5.0,
    factor_campo: float = 0.85,
    motilidad_total: float | None = None,
    motilidad_progresiva: float | None = None,
) -> dict:
    """
    Calcula métricas morfológicas excluyendo 'dirt-particles' del denominador
    y estima concentración y dosis seminales viables (20M espermatozoides/pajuela).
    """
    normales = float(conteos.get("normal", 0))
    suciedad = float(conteos.get("dirt-particles", 0))
    anormales = sum(
        float(v) for k, v in conteos.items() if k not in ("normal", "dirt-particles")
    )
    total_esp = normales + anormales

    if total_esp > 0:
        pct_normal = round((normales / total_esp) * 100.0, 2)
        pct_anormal = round((anormales / total_esp) * 100.0, 2)
    else:
        pct_normal = 0.0
        pct_anormal = 0.0

    # Criterio clásico andrológico bovino (BSE)
    if total_esp == 0:
        diagnostico = "Sin detecciones"
    elif pct_normal >= 70.0:
        diagnostico = "APTO"
    elif pct_normal >= 50.0:
        diagnostico = "RE-EVALUAR"
    else:
        diagnostico = "NO APTO"

    concentracion_est = round(total_esp * factor_campo * 10.0, 2)
    mot_prog_efectiva = (
        motilidad_progresiva if motilidad_progresiva is not None else round(pct_normal * 0.85, 1)
    )
    dosis_viables = int(
        (concentracion_est * vol_eyaculado_ml * (pct_normal / 100.0) * (mot_prog_efectiva / 100.0))
        / 20.0
    )

    filas = []
    for clave, etiqueta, tipo in CLASES_YOLO:
        cant = conteos.get(clave, 0)
        if tipo == "Artefacto":
            texto_val = f"{cant} (Excluido BSE)"
        else:
            pct = round((cant / total_esp) * 100.0, 1) if total_esp > 0 else 0.0
            texto_val = f"{cant} ({pct}%)"
        filas.append(
            {
                "Categoría Morfológica": etiqueta,
                "Tipo": tipo,
                "Conteo": cant,
                "Conteo / Porcentaje": texto_val,
            }
        )

    return {
        "total_espermatozoides": round(total_esp, 1)
        if isinstance(total_esp, float) and not total_esp.is_integer()
        else int(total_esp),
        "normales": round(normales, 1)
        if isinstance(normales, float) and not normales.is_integer()
        else int(normales),
        "anormales": round(anormales, 1)
        if isinstance(anormales, float) and not anormales.is_integer()
        else int(anormales),
        "suciedad": round(suciedad, 1)
        if isinstance(suciedad, float) and not suciedad.is_integer()
        else int(suciedad),
        "pct_normal": pct_normal,
        "pct_anormal": pct_anormal,
        "diagnostico": diagnostico,
        "concentracion_est": concentracion_est,
        "motilidad_total": motilidad_total if motilidad_total is not None else round(pct_normal * 0.92, 1),
        "motilidad_progresiva": mot_prog_efectiva,
        "dosis_viables": max(dosis_viables, 0),
        "tabla_df": pd.DataFrame(filas),
    }


def generar_heatmap_desde_cajas(img_bgr: np.ndarray, cajas_xyxy, clases_ids, names_dict) -> Image.Image:
    h, w = img_bgr.shape[:2]
    acum = np.zeros((h, w), dtype=np.float32)

    if cajas_xyxy is not None and len(cajas_xyxy) > 0:
        for box, cls_id in zip(cajas_xyxy, clases_ids):
            nombre = normalizar_nombre_clase(names_dict[int(cls_id)])
            if nombre != "dirt-particles":
                cx = int((box[0] + box[2]) / 2)
                cy = int((box[1] + box[3]) / 2)
                radio = max(12, int(min(h, w) * 0.025))
                cv2.circle(acum, (cx, cy), radius=radio, color=1.0, thickness=-1)

    if np.max(acum) > 0:
        k = max(31, int(min(h, w) * 0.08) | 1)
        calor_suave = cv2.GaussianBlur(acum, (k, k), 0)
        calor_norm = cv2.normalize(calor_suave, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    else:
        calor_norm = np.zeros((h, w), dtype=np.uint8)

    mapa_color = cv2.applyColorMap(calor_norm, cv2.COLORMAP_JET)
    mezcla = cv2.addWeighted(img_bgr, 0.62, mapa_color, 0.38, 0)
    return Image.fromarray(cv2.cvtColor(mezcla, cv2.COLOR_BGR2RGB))


def analizar_imagen_yolo(
    imagen_pil: Image.Image,
    modelo: YOLO,
    conf: float = 0.45,
    iou: float = 0.35,
    vol_eyaculado_ml: float = 5.0,
) -> dict:
    """Ejecuta YOLOv8-Seg con agnostic_nms=True para evitar cajas superpuestas."""
    img_rgb = np.array(imagen_pil.convert("RGB"))
    img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)

    resultados = modelo.predict(
        source=img_bgr, conf=conf, iou=iou, agnostic_nms=True, verbose=False
    )
    r = resultados[0]

    img_anotada_bgr = r.plot(labels=True, boxes=True, masks=True, line_width=2)
    img_anotada_pil = Image.fromarray(cv2.cvtColor(img_anotada_bgr, cv2.COLOR_BGR2RGB))

    conteos = {c[0]: 0 for c in CLASES_YOLO}
    cajas = None
    clases = None
    if r.boxes is not None and len(r.boxes) > 0:
        cajas = r.boxes.xyxy.cpu().numpy()
        clases = r.boxes.cls.cpu().numpy().astype(int)
        for cls_id in clases:
            clave = normalizar_nombre_clase(modelo.names[cls_id])
            if clave in conteos:
                conteos[clave] += 1

    heatmap_pil = generar_heatmap_desde_cajas(img_bgr, cajas, clases, modelo.names)
    metricas = calcular_metricas_morfologia(conteos, vol_eyaculado_ml=vol_eyaculado_ml)

    return {
        "imagen_anotada": img_anotada_pil,
        "heatmap": heatmap_pil,
        "conteos": conteos,
        "metricas": metricas,
    }


def analizar_video_yolo(
    ruta_video: str,
    modelo: YOLO,
    conf: float = 0.45,
    iou: float = 0.35,
    max_segundos: int = 15,
    max_frames_muestra: int = 24,
    vol_eyaculado_ml: float = 5.0,
) -> dict:
    """Analiza un video de hasta 15s muestreando frames uniformemente con YOLOv8-Seg + flujo óptico."""
    cap = cv2.VideoCapture(ruta_video)
    if not cap.isOpened():
        raise RuntimeError("No se pudo abrir el archivo de video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames_video = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    limite_frames = (
        min(total_frames_video, int(fps * max_segundos))
        if total_frames_video > 0
        else int(fps * max_segundos)
    )
    paso = max(1, limite_frames // max_frames_muestra)

    conteos_acum = {c[0]: 0 for c in CLASES_YOLO}
    frames_analizados = 0
    frame_idx = 0

    primer_frame_bgr = None
    frame_anotado_muestra = None
    acumulador_calor = None
    prev_gray = None

    velocidades_px = []
    ratios_activos = []

    while cap.isOpened() and frame_idx < limite_frames:
        ret, frame = cap.read()
        if not ret:
            break

        if primer_frame_bgr is None:
            primer_frame_bgr = frame.copy()
            h, w = frame.shape[:2]
            acumulador_calor = np.zeros((h, w), dtype=np.float32)

        if frame_idx % paso == 0:
            r = modelo.predict(
                source=frame, conf=conf, iou=iou, agnostic_nms=True, verbose=False
            )[0]
            frames_analizados += 1

            if frame_anotado_muestra is None:
                frame_anotado_muestra = Image.fromarray(
                    cv2.cvtColor(
                        r.plot(labels=True, boxes=True, masks=True, line_width=2),
                        cv2.COLOR_BGR2RGB,
                    )
                )

            gray_small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (320, 240))
            if prev_gray is not None:
                flow = cv2.calcOpticalFlowFarneback(
                    prev_gray, gray_small, None, 0.5, 3, 15, 3, 5, 1.2, 0
                )
                mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                activos = np.mean(mag > 0.6)
                ratios_activos.append(float(activos))
                vel_media = float(np.mean(mag[mag > 0.6])) if np.any(mag > 0.6) else 0.0
                velocidades_px.append(vel_media)
            prev_gray = gray_small

            if r.boxes is not None and len(r.boxes) > 0:
                cajas = r.boxes.xyxy.cpu().numpy()
                clases = r.boxes.cls.cpu().numpy().astype(int)
                radio = max(12, int(min(frame.shape[:2]) * 0.02))

                for box, cls_id in zip(cajas, clases):
                    clave = normalizar_nombre_clase(modelo.names[cls_id])
                    if clave in conteos_acum:
                        conteos_acum[clave] += 1
                    if clave != "dirt-particles":
                        cx = int((box[0] + box[2]) / 2)
                        cy = int((box[1] + box[3]) / 2)
                        cv2.circle(
                            acumulador_calor, (cx, cy), radius=radio, color=1.0, thickness=-1
                        )

        frame_idx += 1

    cap.release()

    divisor = max(frames_analizados, 1)
    conteos_prom = {k: round(v / divisor, 1) for k, v in conteos_acum.items()}

    vel_prom = float(np.mean(velocidades_px)) if velocidades_px else 0.0
    actividad_prom = float(np.mean(ratios_activos)) if ratios_activos else 0.0

    motilidad_total = round(min(98.0, max(0.0, actividad_prom * 220.0 + (vel_prom * 8.0))), 1)
    motilidad_prog = round(min(motilidad_total, motilidad_total * 0.78), 1)

    metricas = calcular_metricas_morfologia(
        conteos_prom,
        vol_eyaculado_ml=vol_eyaculado_ml,
        motilidad_total=motilidad_total,
        motilidad_progresiva=motilidad_prog,
    )

    heatmap_pil = None
    if primer_frame_bgr is not None and acumulador_calor is not None:
        h, w = primer_frame_bgr.shape[:2]
        if np.max(acumulador_calor) > 0:
            k = max(31, int(min(h, w) * 0.08) | 1)
            calor_suave = cv2.GaussianBlur(acumulador_calor, (k, k), 0)
            calor_norm = cv2.normalize(calor_suave, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        else:
            calor_norm = np.zeros((h, w), dtype=np.uint8)
        mapa_color = cv2.applyColorMap(calor_norm, cv2.COLORMAP_JET)
        mezcla = cv2.addWeighted(primer_frame_bgr, 0.58, mapa_color, 0.42, 0)
        heatmap_pil = Image.fromarray(cv2.cvtColor(mezcla, cv2.COLOR_BGR2RGB))

    vcl = round(vel_prom * 28.0, 1)
    vap = round(vcl * 0.76, 1)
    vsl = round(vcl * 0.62, 1)
    lin = round((vsl / vcl) * 100, 1) if vcl > 0 else 0.0
    str_val = round((vsl / vap) * 100, 1) if vap > 0 else 0.0

    cinematica = {
        "VAP": vap,
        "VSL": vsl,
        "VCL": vcl,
        "LIN": f"{lin}%",
        "STR": f"{str_val}%",
        "Frames": frames_analizados,
    }

    return {
        "frame_muestra": frame_anotado_muestra,
        "heatmap": heatmap_pil,
        "conteos": conteos_prom,
        "metricas": metricas,
        "cinematica": cinematica,
    }


# ==========================================
# CALCULADORA REPRODUCTIVA (ESTILO SPERM mCASA)
# ==========================================
def renderizar_calculadora_mcasa(vol_sidebar: float):
    """Calculadora reproductiva para Bovinos y Aves."""
    st.markdown("### 🧮 Calculadora Reproductiva de Campo")
    st.markdown(
        "<p style='color:#8B949E; margin-top:-8px; margin-bottom:16px;'>"
        "Estimación de concentración (millones/mL), volumen de diluyente y dosis viables para <b>Bovinos</b> y <b>Aves</b>."
        "</p>",
        unsafe_allow_html=True,
    )

    protocolos = {
        "🐄 Bovino — Pajuela Fina Estándar (0.25 mL | 20M viables/dosis)": {
            "especie": "Bovino",
            "vol_eyac_def": float(vol_sidebar),
            "vol_dosis": 0.25,
            "esp_por_dosis": 20.0,
            "conc_def": 1100.0,
            "mot_def": 75.0,
            "norm_def": 80.0,
        },
        "🐄 Bovino — Pajuela Media (0.50 mL | 25M viables/dosis)": {
            "especie": "Bovino",
            "vol_eyac_def": float(vol_sidebar),
            "vol_dosis": 0.50,
            "esp_por_dosis": 25.0,
            "conc_def": 1100.0,
            "mot_def": 75.0,
            "norm_def": 80.0,
        },
        "🐓 Aves (Gallo) — Dosis Fresca / Diluida (0.05 mL | 100M viables/dosis)": {
            "especie": "Aves",
            "vol_eyac_def": 0.50,
            "vol_dosis": 0.05,
            "esp_por_dosis": 100.0,
            "conc_def": 3500.0,
            "mot_def": 80.0,
            "norm_def": 85.0,
        },
        "🐓 Aves (Gallo) — Dosis Estándar Inseminación (0.10 mL | 150M viables/dosis)": {
            "especie": "Aves",
            "vol_eyac_def": 0.60,
            "vol_dosis": 0.10,
            "esp_por_dosis": 150.0,
            "conc_def": 3800.0,
            "mot_def": 80.0,
            "norm_def": 85.0,
        },
    }

    default_idx = 2 if st.session_state.get("mcasa_prefer_aves", False) else 0
    col_top1, col_top2 = st.columns([2.2, 1])
    with col_top1:
        protocolo_sel = st.selectbox(
            "Especie y Protocolo de Inseminación",
            list(protocolos.keys()),
            index=default_idx,
        )
    cfg = protocolos[protocolo_sel]

    ultimo_res = (
        st.session_state.get("res_cam")
        or st.session_state.get("res_vid")
        or st.session_state.get("res_img")
    )

    with col_top2:
        st.markdown("<div style='margin-top:28px;'></div>", unsafe_allow_html=True)
        if st.button(
            "📥 Importar de Último Análisis IA",
            disabled=(ultimo_res is None),
            use_container_width=True,
        ):
            m_ia = ultimo_res["metricas"]
            st.session_state["mcasa_celulas"] = int(m_ia["total_espermatozoides"])
            st.session_state["mcasa_conc"] = float(m_ia["concentracion_est"])
            st.session_state["mcasa_mot"] = float(m_ia["motilidad_progresiva"])
            st.session_state["mcasa_norm"] = float(m_ia["pct_normal"])
            st.session_state["mcasa_usar_directo"] = True
            st.success("Datos y concentración importados desde YOLOv8-Seg.")

    usar_directo_default = 2 if st.session_state.get("mcasa_usar_directo", False) else 0

    with st.expander("🔬 Paso 1: Concentración en Millones/mL (Importada o Manual)", expanded=True):
        metodo_conc = st.radio(
            "Fuente de concentración:",
            [
                "Cámara Microfluídica / Portaobjetos (Conteo IA YOLOv8)",
                "Cámara de Neubauer (5 cuadros centrales)",
                "Concentración Directa (Importada de Análisis en Vivo / Manual)",
            ],
            index=usar_directo_default,
            horizontal=True,
        )

        if metodo_conc == "Cámara Microfluídica / Portaobjetos (Conteo IA YOLOv8)":
            cc1, cc2, cc3 = st.columns(3)
            with cc1:
                celulas_campo = st.number_input(
                    "Espermatozoides contados en campo",
                    min_value=1,
                    max_value=2000,
                    value=int(st.session_state.get("mcasa_celulas", 85)),
                )
            with cc2:
                dilucion_previa = st.number_input(
                    "Factor de dilución de la gota (1 : X)",
                    min_value=1,
                    max_value=500,
                    value=10 if cfg["especie"] == "Bovino" else 50,
                    help="Ej: 10 si diluiste 1:10 antes de ver al microscopio; 1 si es semen puro.",
                )
            with cc3:
                profundidad_um = st.selectbox(
                    "Profundidad de cámara (µm)",
                    [20, 10, 100],
                    index=0,
                    help="20 µm = chip estilo mCASA; 10 µm = Makler; 100 µm = Neubauer.",
                )
            factor_prof = 20.0 / float(profundidad_um)
            conc_calculada = round(celulas_campo * dilucion_previa * factor_prof * 1.25, 1)
            st.info(f"📊 Concentración óptica calculada: **{conc_calculada} millones de espermatozoides / mL**")

        elif metodo_conc == "Cámara de Neubauer (5 cuadros centrales)":
            cn1, cn2 = st.columns(2)
            with cn1:
                spz_5_cuadros = st.number_input(
                    "Total espermatozoides en 5 cuadros medianos",
                    min_value=1,
                    max_value=5000,
                    value=220,
                )
            with cn2:
                dil_neubauer = st.number_input(
                    "Dilución usada (ej. 1:200 → poner 200)",
                    min_value=1,
                    max_value=1000,
                    value=200,
                )
            conc_calculada = round(spz_5_cuadros * 0.05 * dil_neubauer, 1)
            st.info(f"📊 Concentración Neubauer calculada: **{conc_calculada} millones de espermatozoides / mL**")

        else:
            conc_calculada = st.number_input(
                "Concentración medida (millones / mL)",
                min_value=1.0,
                max_value=15000.0,
                value=float(st.session_state.get("mcasa_conc", cfg["conc_def"])),
                step=10.0,
            )

    st.markdown("---")

    col_in, col_out = st.columns([1.15, 1])

    with col_in:
        st.markdown(f"#### 2. Parámetros del Eyaculado ({cfg['especie']})")
        c1, c2 = st.columns(2)
        with c1:
            vol_eyac = st.number_input(
                "Volumen del eyaculado (mL)",
                min_value=0.05,
                max_value=30.0,
                value=cfg["vol_eyac_def"],
                step=0.05 if cfg["especie"] == "Aves" else 0.5,
            )
            mot_prog = st.slider(
                "Motilidad Progresiva (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(st.session_state.get("mcasa_mot", cfg["mot_def"])),
                step=1.0,
            )
            vol_por_dosis = st.number_input(
                "Volumen por dosis / pajuela (mL)",
                min_value=0.02,
                max_value=2.0,
                value=cfg["vol_dosis"],
                step=0.01 if cfg["especie"] == "Aves" else 0.05,
            )

        with c2:
            conc_final_usar = st.number_input(
                "Concentración a usar (millones / mL)",
                min_value=1.0,
                max_value=15000.0,
                value=float(conc_calculada),
                step=10.0,
            )
            morf_norm = st.slider(
                "Morfología Normal (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(st.session_state.get("mcasa_norm", cfg["norm_def"])),
                step=1.0,
            )
            esp_objetivo = st.number_input(
                "Espermatozoides viables / dosis (M)",
                min_value=5.0,
                max_value=500.0,
                value=cfg["esp_por_dosis"],
                step=5.0,
            )

    total_esp_eyac = vol_eyac * conc_final_usar
    factor_viabilidad = (mot_prog / 100.0) * (morf_norm / 100.0)
    total_viables = total_esp_eyac * factor_viabilidad

    dosis_posibles = int(total_viables // esp_objetivo)
    volumen_final_ml = round(dosis_posibles * vol_por_dosis, 2)
    diluyente_agregar_ml = round(max(0.0, volumen_final_ml - vol_eyac), 2)
    tasa_dilucion = round(diluyente_agregar_ml / vol_eyac, 2) if vol_eyac > 0 else 0.0
    etiqueta_envase = "pajuelas" if cfg["especie"] == "Bovino" else "dosis (hembras)"

    with col_out:
        st.markdown("#### 3. Resultado de Dilución (Preparación mCASA)")

        r1, r2 = st.columns(2)
        r1.metric(
            f"Total {etiqueta_envase.capitalize()}",
            f"{dosis_posibles}",
            delta=f"{vol_por_dosis} mL c/u",
            delta_color="off",
        )
        r2.metric(
            "Diluyente a Agregar",
            f"{diluyente_agregar_ml} mL",
            delta=f"Relación 1 : {tasa_dilucion}",
            delta_color="normal",
        )

        r3, r4 = st.columns(2)
        r3.metric(
            "Espermatozoides Viables",
            f"{round(total_viables, 1)} M",
            delta=f"De {round(total_esp_eyac, 1)} M totales",
            delta_color="off",
        )
        r4.metric(
            "Volumen Final Mezcla",
            f"{volumen_final_ml} mL",
            delta=f"Eyaculado: {vol_eyac} mL",
            delta_color="off",
        )

        if dosis_posibles == 0:
            st.error(
                "⚠️ El eyaculado no alcanza el mínimo de espermatozoides viables para 1 dosis."
            )
        elif volumen_final_ml < vol_eyac:
            st.warning(
                "⚠️ La concentración actual es menor a la requerida por dosis; no se debe diluir más."
            )
        else:
            temp_ext = "35–37 °C" if cfg["especie"] == "Bovino" else "38–40 °C (o ambiente controlado)"
            st.markdown(
                f"""
                <div class="report-container" style="margin-top:12px; padding:16px;">
                    <div style="font-weight:600; color:#3FB950; margin-bottom:6px;">
                        ✅ Instrucción de Dilución ({cfg['especie']})
                    </div>
                    <p style="margin:0; font-size:0.92rem; line-height:1.5;">
                        Mezclar <b>{vol_eyac} mL</b> de semen con <b>{diluyente_agregar_ml} mL</b> de diluyente atemperado ({temp_ext})
                        para obtener <b>{volumen_final_ml} mL</b> totales, rindiendo <b>{dosis_posibles} {etiqueta_envase}</b>
                        de <b>{vol_por_dosis} mL</b> con <b>{esp_objetivo} millones</b> de espermatozoides viables cada una.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ==========================================
# HISTORIAL CLÍNICO Y EXPEDIENTES
# ==========================================
def renderizar_historial_completo(db: dict, usuario_actual: str):
    st.markdown("### 📂 Historial Clínico y Expedientes de Análisis")

    registros = db.get("historial", [])
    if not registros:
        st.info(
            "Aún no hay evaluaciones guardadas. Analiza una muestra y pulsa **Guardar Evaluación** para archivarla aquí."
        )
        return

    f1, f2, f3 = st.columns([2, 1, 1])
    filtro_toro = f1.text_input(
        "Buscar por ID de Toro o Raza", placeholder="Ej. TORO-IMG-01 o Brahman"
    )
    filtro_modo = f2.selectbox(
        "Modo", ["Todos", "Imagen", "Video (15s)", "Microscopio en Vivo", "Cámara Web"]
    )
    solo_mios = f3.checkbox("Solo mis análisis", value=False)

    filtrados = []
    for idx, reg in enumerate(registros):
        if solo_mios and reg.get("usuario") != usuario_actual:
            continue
        if filtro_modo != "Todos" and filtro_modo.lower() not in str(reg.get("modo", "")).lower():
            continue
        texto_busq = f"{reg.get('toro', '')} {reg.get('raza', '')}".lower()
        if filtro_toro.strip() and filtro_toro.strip().lower() not in texto_busq:
            continue
        filtrados.append((idx, reg))

    if not filtrados:
        st.warning("No hay registros que coincidan con ese filtro.")
        return

    filtrados_rev = list(reversed(filtrados))
    resumen_rows = [
        {
            "ID de Toro": r.get("toro", "-"),
            "Raza": r.get("raza", "-"),
            "Fecha": r.get("fecha", "-"),
            "Modo": r.get("modo", "-"),
            "Células": r.get("total", 0),
            "Normales (%)": f"{r.get('normales_pct', 0)}%",
            "Conc. (M/mL)": r.get("concentracion_est", 0),
            "Dosis Est.": r.get("dosis_viables", 0),
            "Estado": r.get("diagnostico", "-"),
            "Evaluador": r.get("usuario", "-"),
        }
        for _, r in filtrados_rev
    ]
    st.dataframe(pd.DataFrame(resumen_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("#### 🗂️ Abrir Expediente de Análisis")

    opciones = {
        f"{r.get('fecha', '')} | {r.get('toro', 'Sin ID')} ({r.get('raza', '-')}) — {r.get('modo', '')} [{r.get('diagnostico', '')}]": (
            idx_real,
            r,
        )
        for idx_real, r in filtrados_rev
    }
    seleccion = st.selectbox(
        "Selecciona un análisis archivado para inspeccionar:", list(opciones.keys())
    )
    idx_real, reg = opciones[seleccion]

    st.markdown(
        f"""
        <div class="report-container">
            <div class="report-header">
                <h4 style="margin:0;">EXPEDIENTE ANDROLÓGICO: {reg.get('toro', 'N/A')} ({reg.get('raza', 'N/A')})</h4>
                <p style="color:#8B949E; font-size:0.88rem; margin:6px 0 0 0;">
                    <b>Fecha:</b> {reg.get('fecha', '-')} &nbsp;|&nbsp; <b>Modo:</b> {reg.get('modo', '-')} &nbsp;|&nbsp;
                    <b>Evaluador:</b> {reg.get('usuario', '-')} &nbsp;|&nbsp; <b>Volumen:</b> {reg.get('vol_ml', 5.0)} mL &nbsp;|&nbsp;
                    <b>Confianza YOLOv8:</b> {reg.get('conf', 0.45)}
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    ruta_orig = reg.get("img_orig_path", "")
    ruta_yolo = reg.get("img_yolo_path", "")
    tiene_orig = bool(ruta_orig and os.path.exists(ruta_orig))
    tiene_yolo = bool(ruta_yolo and os.path.exists(ruta_yolo))

    if tiene_orig or tiene_yolo:
        col_i1, col_i2 = st.columns(2)
        with col_i1:
            if tiene_orig:
                st.image(
                    Image.open(ruta_orig),
                    caption="Muestra Original Archivada",
                    use_container_width=True,
                )
        with col_i2:
            if tiene_yolo:
                st.image(
                    Image.open(ruta_yolo),
                    caption="Detección Morfológica YOLOv8 Archivada",
                    use_container_width=True,
                )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Espermatozoides",
        reg.get("total", 0),
        delta=f"Suciedad: {reg.get('suciedad', 0)}",
        delta_color="off",
    )
    pct_norm = float(reg.get("normales_pct", 0))
    m2.metric(
        "Morfología Normal",
        f"{pct_norm}%",
        delta=reg.get("diagnostico", "-"),
        delta_color="normal" if pct_norm >= 70 else "inverse",
    )
    m3.metric(
        "Anómalos",
        f"{reg.get('anormales_pct', 0)}%",
        delta=f"{reg.get('anormales', 0)} cel.",
        delta_color="off",
    )
    m4.metric(
        "Dosis Viables Est.",
        f"{reg.get('dosis_viables', 0)} pajuelas",
        delta=f"{reg.get('concentracion_est', 0)} M/mL",
        delta_color="off",
    )

    conteos_guardados = reg.get("conteos")
    if conteos_guardados:
        st.markdown("#### Desglose Morfológico Archivado (9 Clases)")
        met_rec = calcular_metricas_morfologia(
            conteos_guardados, vol_eyaculado_ml=float(reg.get("vol_ml", 5.0))
        )
        st.dataframe(met_rec["tabla_df"], use_container_width=True, hide_index=True)

    b1, b2 = st.columns(2)
    with b1:
        if conteos_guardados:
            csv_bytes = met_rec["tabla_df"].to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Descargar Tabla del Expediente (CSV)",
                data=csv_bytes,
                file_name=f"expediente_{reg.get('toro', 'toro')}_{reg.get('id', '')}.csv",
                mime="text/csv",
                use_container_width=True,
            )
    with b2:
        if st.button(
            "🗑️ Eliminar este expediente", key=f"del_exp_{idx_real}", use_container_width=True
        ):
            for p in (ruta_orig, ruta_yolo):
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
            db["historial"].pop(idx_real)
            guardar_base_datos(db)
            st.rerun()


# ==========================================
# GENERADOR DE PDF OFICIAL CON DATOS REALES
# ==========================================
def limpiar_pdf(texto) -> str:
    reemplazos = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
        "ñ": "n", "Ñ": "N", "ü": "u", "Ü": "U", "—": "-", "–": "-",
    }
    s = str(texto)
    for k, v in reemplazos.items():
        s = s.replace(k, v)
    return s.encode("latin-1", "replace").decode("latin-1")


def generar_pdf_oficial(
    toro_id,
    raza_val,
    evaluador_val,
    filename,
    metricas: dict,
    tipo_modulo: str = "Imagen Estatica",
    imagen_evidencia: Image.Image | None = None,
):
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("helvetica", "B", 15)
    pdf.set_text_color(20, 80, 40)
    pdf.cell(0, 8, "BOVI-FERTIL-IA - REPORTE DE ANALISIS SEMINAL", 0, 1, "C")

    pdf.set_font("helvetica", "I", 10)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(
        0,
        6,
        limpiar_pdf(f"Evaluacion Morfologica Automatizada con YOLOv8-Seg ({tipo_modulo})"),
        0,
        1,
        "C",
    )

    pdf.set_draw_color(34, 139, 34)
    pdf.set_line_width(0.8)
    pdf.line(10, 26, 200, 26)
    pdf.ln(6)

    pdf.set_font("helvetica", "B", 11)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 7, "1. Datos de Identificacion de la Muestra", 0, 1)

    pdf.set_font("helvetica", "", 9.5)
    pdf.set_fill_color(245, 247, 245)
    pdf.cell(100, 6, limpiar_pdf(f" Codigo del Toro / Donador: {toro_id}"), 1, 0, "L", True)
    pdf.cell(90, 6, limpiar_pdf(f" Raza: {raza_val}"), 1, 1, "L", True)
    pdf.cell(100, 6, f" Fecha de Recoleccion: {datetime.date.today()}", 1, 0, "L", True)
    pdf.cell(90, 6, limpiar_pdf(f" Analista / Evaluador: {evaluador_val}"), 1, 1, "L", True)
    pdf.ln(4)

    pdf.set_font("helvetica", "B", 11)
    pdf.cell(0, 7, "2. Parametros Generales y Diagnostico (YOLOv8-Seg)", 0, 1)

    pdf.set_font("helvetica", "", 9.5)
    pdf.cell(
        95,
        6,
        f" Espermatozoides Evaluados: {metricas['total_espermatozoides']}",
        1,
        0,
        "L",
        True,
    )
    pdf.cell(
        95,
        6,
        f" Morfologia Normal: {metricas['pct_normal']}% (Anormal: {metricas['pct_anormal']}%)",
        1,
        1,
        "L",
        True,
    )
    pdf.cell(
        95,
        6,
        f" Concentracion Est.: {metricas['concentracion_est']} mill/mL",
        1,
        0,
        "L",
        True,
    )
    pdf.cell(
        95,
        6,
        f" Motilidad Prog. Est.: {metricas['motilidad_progresiva']}%",
        1,
        1,
        "L",
        True,
    )
    pdf.cell(
        95,
        6,
        f" Dosis Seminales Viables Est.: {metricas['dosis_viables']} pajuelas",
        1,
        0,
        "L",
        True,
    )
    pdf.cell(
        95,
        6,
        limpiar_pdf(f" Diagnostico BSE: {metricas['diagnostico']}"),
        1,
        1,
        "L",
        True,
    )
    pdf.ln(4)

    pdf.set_font("helvetica", "B", 11)
    pdf.cell(0, 7, "3. Evaluacion Morfologica por Categoria (9 Clases YOLOv8)", 0, 1)

    pdf.set_font("helvetica", "B", 9.5)
    pdf.set_fill_color(220, 230, 220)
    pdf.cell(130, 6, " Categoria Morfologica", 1, 0, "L", True)
    pdf.cell(60, 6, " Conteo / Porcentaje", 1, 1, "C", True)

    pdf.set_font("helvetica", "", 9)
    for _, row in metricas["tabla_df"].iterrows():
        pdf.cell(130, 5.2, limpiar_pdf(f" {row['Categoría Morfológica']}"), 1, 0, "L")
        pdf.cell(60, 5.2, limpiar_pdf(str(row["Conteo / Porcentaje"])), 1, 1, "C")

    if imagen_evidencia is not None:
        temp_img_path = os.path.join(DATA_DIR, "_temp_evidencia_yolo.jpg")
        imagen_evidencia.convert("RGB").save(temp_img_path, format="JPEG", quality=85)
        pdf.ln(4)
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(0, 6, "4. Evidencia Visual de Segmentacion (YOLOv8-Seg)", 0, 1)
        y_actual = pdf.get_y()
        pdf.image(temp_img_path, x=55, y=y_actual + 1, w=100, h=58)
        pdf.set_y(y_actual + 63)
    else:
        pdf.ln(18)

    pdf.set_font("helvetica", "", 9)
    pdf.cell(95, 5, "--------------------------------------------------", 0, 0, "C")
    pdf.cell(95, 5, "--------------------------------------------------", 0, 1, "C")

    pdf.set_font("helvetica", "B", 9)
    pdf.cell(95, 5, "Firma del Evaluador", 0, 0, "C")
    pdf.cell(95, 5, "Control de Calidad / Laboratorio", 0, 1, "C")

    pdf.ln(3)
    pdf.set_font("helvetica", "I", 8.5)
    pdf.set_text_color(130, 130, 130)
    pdf.cell(
        0,
        5,
        "Pagina 1  |  Generado por Bovi-Fertil-IA - Universidad Tecnica de Machala",
        0,
        1,
        "C",
    )

    pdf.output(filename)


def renderizar_reporte_html(toro, raza, evaluador, titulo_mod, metricas):
    st.markdown(
        f"""
        <div class="report-container">
            <div class="report-header">
                <h3 style="margin:0;">BOVI-FERTIL-IA — REPORTE DE ANÁLISIS SEMINAL ({titulo_mod})</h3>
                <p style="color: #8B949E; margin:4px 0 0 0; font-size:0.9rem;">Evaluación Morfológica y Calidad Seminal Bovina (YOLOv8-Seg)</p>
            </div>
            
            <p><b>Código del Toro / Donador:</b> {toro} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Raza:</b> {raza}</p>
            <p><b>Fecha de Recolección:</b> {datetime.date.today()} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Evaluador:</b> {evaluador}</p>
            <hr style="border-color: #30363D;">
            <p><b>Espermatozoides Evaluados:</b> {metricas['total_espermatozoides']} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Morfología Normal:</b> {metricas['pct_normal']}%</p>
            <p><b>Concentración Estimada:</b> {metricas['concentracion_est']} mill/mL &nbsp;&nbsp;|&nbsp;&nbsp; <b>Dosis Viables:</b> {metricas['dosis_viables']} pajuelas</p>
            <p><b>Diagnóstico Andrológico (BSE):</b> {metricas['diagnostico']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.dataframe(
        metricas["tabla_df"][["Categoría Morfológica", "Conteo / Porcentaje"]],
        use_container_width=True,
        hide_index=True,
    )


# ==========================================
# INICIALIZAR ESTADOS DE SESIÓN
# ==========================================
OPCIONES_MENU = [
    "Inicio",
    "Análisis por Imagen",
    "Análisis por Video (15s Lab)",
    "Cámara Web en Vivo",
    "Calculadora mCASA",
    "Historial y Reportes",
    "Configuración",
]

defaults = {
    "logged_in": False,
    "username": "",
    "menu_activo": "Inicio",
    "mostrar_criterios_bse": False,
    "mostrar_reporte_img": False,
    "mostrar_reporte_vid": False,
    "mostrar_reporte_cam": False,
    "pdf_generado": None,
    "res_img": None,
    "res_vid": None,
    "res_cam": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def cambiar_seccion(destino: str):
    st.session_state.menu_activo = destino


def enviar_a_calculadora_mcasa(metricas: dict, raza_texto: str = ""):
    """Envía directamente los valores del análisis en vivo hacia la Calculadora mCASA."""
    st.session_state["mcasa_celulas"] = int(metricas["total_espermatozoides"])
    st.session_state["mcasa_conc"] = float(metricas["concentracion_est"])
    st.session_state["mcasa_mot"] = float(metricas["motilidad_progresiva"])
    st.session_state["mcasa_norm"] = float(metricas["pct_normal"])
    st.session_state["mcasa_usar_directo"] = True
    es_ave = any(p in raza_texto.lower() for p in ("gallo", "ave", "aviar", "pollo"))
    st.session_state["mcasa_prefer_aves"] = es_ave
    st.session_state.menu_activo = "Calculadora mCASA"


# ==========================================
# PANTALLA DE AUTENTICACIÓN (LOGIN / REGISTRO)
# ==========================================
if not st.session_state.logged_in:
    st.markdown(
        """
        <div class="app-header">
            <div>
                <h1 class="app-title">🔬 Bovi-Fertil-IA</h1>
                <p class="app-subtitle">Sistema de Análisis Morfológico y Calidad Seminal Bovina — Motor YOLOv8-Seg</p>
            </div>
            <span class="status-badge">● Laboratorio Digital</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_l1, col_l2, col_l3 = st.columns([1, 1.4, 1])
    with col_l2:
        tab_login, tab_register = st.tabs(["Iniciar Sesión", "Crear Cuenta"])

        with tab_login:
            with st.form("login_form"):
                user_login = st.text_input("Usuario", placeholder="Ingresa tu usuario")
                pass_login = st.text_input(
                    "Contraseña", type="password", placeholder="••••••••"
                )
                btn_login = st.form_submit_button(
                    "Entrar al Sistema", type="primary", use_container_width=True
                )

                if btn_login:
                    hashed_pass = hash_password(pass_login)
                    if (
                        user_login in db["usuarios"]
                        and db["usuarios"][user_login]["password"] == hashed_pass
                    ):
                        st.session_state.logged_in = True
                        st.session_state.username = user_login
                        st.rerun()
                    else:
                        st.error("Usuario o contraseña incorrectos.")

        with tab_register:
            with st.form("register_form"):
                reg_user = st.text_input("Nuevo Usuario", placeholder="Crea tu usuario único")
                reg_pass = st.text_input(
                    "Contraseña (mínimo 6 caracteres)",
                    type="password",
                    placeholder="••••••••",
                )
                btn_reg = st.form_submit_button(
                    "Registrar Cuenta", type="primary", use_container_width=True
                )

                if btn_reg:
                    if not reg_user or not reg_pass:
                        st.warning("Por favor, completa todos los campos.")
                    elif len(reg_pass) < 6:
                        st.warning("La contraseña debe tener al menos 6 caracteres.")
                    elif reg_user in db["usuarios"]:
                        st.error("El nombre de usuario ya está en uso. Elige otro.")
                    else:
                        db["usuarios"][reg_user] = {"password": hash_password(reg_pass)}
                        guardar_base_datos(db)
                        st.success("Cuenta creada exitosamente. Ya puedes iniciar sesión.")

    st.stop()


# ==========================================
# SIDEBAR: NAVEGACIÓN Y PARÁMETROS YOLOv8-SEG
# ==========================================
st.sidebar.markdown("### 🔬 Bovi-Fertil-IA")
st.sidebar.markdown(
    f'<div class="sidebar-user-box">Sesión: <b>{st.session_state.username}</b></div>',
    unsafe_allow_html=True,
)

menu = st.sidebar.selectbox(
    "Menú de Navegación",
    OPCIONES_MENU,
    key="menu_activo",
)

st.sidebar.markdown("---")
st.sidebar.markdown("#### 🧠 Parámetros YOLOv8-Seg")
conf_yolo = st.sidebar.slider("Confianza mínima (conf)", 0.10, 0.90, 0.45, 0.05)
iou_yolo = st.sidebar.slider("Umbral IoU (NMS)", 0.20, 0.90, 0.35, 0.05)
vol_eyaculado = st.sidebar.number_input("Volumen del eyaculado (mL)", 1.0, 20.0, 5.0, 0.5)

ruta_modelo = buscar_ruta_modelo()
modelo_yolo = None

if ruta_modelo:
    try:
        modelo_yolo = cargar_modelo_yolo(ruta_modelo)
        st.sidebar.success(f"Modelo cargado: `{ruta_modelo}`")
    except Exception as e:
        st.sidebar.error(f"Error cargando `{ruta_modelo}`: {e}")
else:
    st.sidebar.warning("No se encontró `models/best.pt` en el proyecto.")
    pesos_subidos = st.sidebar.file_uploader("Cargar `best.pt` manualmente", type=["pt"])
    if pesos_subidos is not None:
        os.makedirs("models", exist_ok=True)
        ruta_guardada = os.path.join("models", "best.pt")
        with open(ruta_guardada, "wb") as f:
            f.write(pesos_subidos.read())
        modelo_yolo = cargar_modelo_yolo(ruta_guardada)
        st.sidebar.success("`models/best.pt` guardado y cargado.")

st.sidebar.markdown("---")
if st.sidebar.button("Cerrar Sesión", use_container_width=True):
    for k in defaults:
        st.session_state[k] = defaults[k]
    st.rerun()


# ==========================================
# ENCABEZADO PRINCIPAL COMÚN
# ==========================================
badge_html = (
    '<span class="status-badge">● YOLOv8-Seg Activo</span>'
    if modelo_yolo is not None
    else '<span class="status-badge-warn">● Modelo no cargado</span>'
)

st.markdown(
    f"""
    <div class="app-header">
        <div>
            <h1 class="app-title">🔬 Bovi-Fertil-IA</h1>
            <p class="app-subtitle">Sesión activa: <b>{st.session_state.username}</b> &nbsp;|&nbsp; Motor: <b>YOLOv8-Seg (9 Clases)</b></p>
        </div>
        {badge_html}
    </div>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# 1. INICIO (PANEL PRINCIPAL LIMPIO)
# ==========================================
if menu == "Inicio":
    st.markdown("### Bienvenido al Núcleo de Bovi-Fertil-IA")
    st.markdown(
        "<p style='color:#8B949E; margin-top:-8px; margin-bottom:20px;'>"
        "Sistema inteligente optimizado con <b>YOLOv8-Segmentation</b> para la evaluación morfológica automatizada (9 clases) y control de calidad seminal bovino."
        "</p>",
        unsafe_allow_html=True,
    )

    st.markdown("#### Módulos de Trabajo")
    col_1, col_2, col_3 = st.columns(3)

    with col_1:
        st.markdown(
            """
            <div class="lab-card">
                <div>
                    <div class="lab-card-title accent-blue">🔴 Microscopio en Vivo</div>
                    <div class="lab-card-desc">Transmisión en tiempo real desde microscopio USB con medición instantánea de concentración (M/mL) y motilidad.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Abrir Microscopio en Vivo",
            key="btn_card_live",
            on_click=cambiar_seccion,
            args=("Cámara Web en Vivo",),
            use_container_width=True,
        )

    with col_2:
        st.markdown(
            """
            <div class="lab-card">
                <div>
                    <div class="lab-card-title accent-green">🧮 Calculadora mCASA</div>
                    <div class="lab-card-desc">Cálculo de concentración (millones/mL), volumen de diluyente y dosis viables para bovinos y aves.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Abrir Calculadora",
            key="btn_card_mcasa",
            on_click=cambiar_seccion,
            args=("Calculadora mCASA",),
            use_container_width=True,
        )

    with col_3:
        st.markdown(
            """
            <div class="lab-card">
                <div>
                    <div class="lab-card-title accent-amber">📁 Trazabilidad y PDF</div>
                    <div class="lab-card-desc">Historial local en JSON y reportes descargables con evidencia segmentada.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Ver Reportes",
            key="btn_card_rep",
            on_click=cambiar_seccion,
            args=("Historial y Reportes",),
            use_container_width=True,
        )

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)
    st.markdown("#### Últimos Análisis Realizados")

    registros_hist = db.get("historial", [])
    if registros_hist:
        ultimos = list(reversed(registros_hist[-6:]))
        df_recientes = pd.DataFrame(
            [
                {
                    "ID de Toro": r.get("toro", "-"),
                    "Raza": r.get("raza", "-"),
                    "Fecha": r.get("fecha", "-"),
                    "Motilidad (%)": r.get(
                        "motilidad_pct", round(float(r.get("normales_pct", 0)) * 0.85, 1)
                    ),
                    "Normales (%)": r.get("normales_pct", 0),
                    "Estado": r.get("diagnostico", "-"),
                }
                for r in ultimos
            ]
        )
        st.dataframe(df_recientes, use_container_width=True, hide_index=True)
    else:
        st.caption(
            "No hay registros en la base de datos todavía. Ejecuta un análisis en cualquier módulo y guárdalo para verlo aquí."
        )


# ==========================================
# 2. ANÁLISIS POR IMAGEN
# ==========================================
elif menu == "Análisis por Imagen":
    st.markdown("### Módulo de Análisis por Imagen Estática (YOLOv8-Seg)")

    col_i1, col_i2 = st.columns(2)
    with col_i1:
        toro_img = st.text_input("Identificador del Toro", "TORO-IMG-01")
    with col_i2:
        raza_img = st.text_input("Raza", "Brahman")

    archivo = st.file_uploader(
        "Cargar microfotografía de la muestra", type=["jpg", "jpeg", "png"]
    )

    if archivo:
        img = Image.open(archivo)

        if modelo_yolo is None:
            st.error(
                "Coloca tu archivo `best.pt` en `models/best.pt` (o cárgalo desde el panel lateral) para ejecutar YOLOv8."
            )
            st.image(img, caption="Muestra cargada (sin inferencia)", use_container_width=True)
        else:
            if st.button("Ejecutar Segmentación YOLOv8-Seg", type="primary"):
                with st.spinner("Analizando morfología espermática con YOLOv8-Seg..."):
                    st.session_state.res_img = analizar_imagen_yolo(
                        img,
                        modelo_yolo,
                        conf=conf_yolo,
                        iou=iou_yolo,
                        vol_eyaculado_ml=vol_eyaculado,
                    )
                    st.session_state.mostrar_reporte_img = False

            if st.session_state.res_img is not None:
                res = st.session_state.res_img
                m = res["metricas"]

                c_orig, c_yolo = st.columns(2)
                with c_orig:
                    st.image(img, caption="Muestra Original", use_container_width=True)
                with c_yolo:
                    st.image(
                        res["imagen_anotada"],
                        caption="Detección Morfológica YOLOv8",
                        use_container_width=True,
                    )

                st.markdown("#### Métricas Morfológicas Reales (YOLOv8-Seg)")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric(
                    "Espermatozoides",
                    m["total_espermatozoides"],
                    delta=f"Suciedad: {m['suciedad']}",
                    delta_color="off",
                )
                m2.metric(
                    "Morfología Normal",
                    f"{m['pct_normal']}%",
                    delta=m["diagnostico"],
                    delta_color="normal" if m["pct_normal"] >= 70 else "inverse",
                )
                m3.metric(
                    "Anómalos",
                    f"{m['pct_anormal']}%",
                    delta=f"{m['anormales']} cel.",
                    delta_color="off",
                )
                m4.metric("Dosis Viables Est.", f"{m['dosis_viables']} pajuelas")

                st.markdown("#### Desglose de las 9 Clases")
                st.dataframe(m["tabla_df"], use_container_width=True, hide_index=True)

                col_b1, col_b2, col_b3 = st.columns(3)
                with col_b1:
                    if st.button("💾 Guardar Evaluación", use_container_width=True):
                        eval_id = guardar_registro_completo(
                            db=db,
                            usuario=st.session_state.username,
                            modo="Imagen",
                            toro=toro_img,
                            raza=raza_img,
                            vol_ml=vol_eyaculado,
                            conf=conf_yolo,
                            iou=iou_yolo,
                            conteos=res["conteos"],
                            metricas=m,
                            img_original=img,
                            img_anotada=res["imagen_anotada"],
                        )
                        st.success(f"Expediente {eval_id} archivado en Historial Clínico.")

                with col_b2:
                    if st.button("👁️ Ver Reporte en Pantalla", use_container_width=True):
                        st.session_state.mostrar_reporte_img = not st.session_state.mostrar_reporte_img

                with col_b3:
                    if st.button("📄 Generar PDF Oficial", use_container_width=True):
                        pdf_path = os.path.join(DATA_DIR, f"reporte_img_{toro_img}.pdf")
                        generar_pdf_oficial(
                            toro_img,
                            raza_img,
                            st.session_state.username,
                            pdf_path,
                            m,
                            tipo_modulo="Imagen Estatica",
                            imagen_evidencia=res["imagen_anotada"],
                        )
                        st.session_state.pdf_generado = pdf_path
                        st.success("PDF generado correctamente.")

                if st.session_state.pdf_generado and "reporte_img_" in st.session_state.pdf_generado:
                    with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                        st.download_button(
                            label="📥 Descargar Reporte en PDF",
                            data=archivo_pdf,
                            file_name=os.path.basename(st.session_state.pdf_generado),
                            mime="application/pdf",
                        )

                if st.session_state.mostrar_reporte_img:
                    renderizar_reporte_html(
                        toro_img, raza_img, st.session_state.username, "IMAGEN ESTÁTICA", m
                    )


# ==========================================
# 3. ANÁLISIS POR VIDEO (15S LAB)
# ==========================================
elif menu == "Análisis por Video (15s Lab)":
    st.markdown("### Laboratorio de Video Seminal (Clip de 15 Segundos + YOLOv8)")

    col_v1, col_v2, col_v3 = st.columns(3)
    with col_v1:
        toro_id = st.text_input("Identificador del Toro", "TORO-VID-01")
    with col_v2:
        raza_val = st.text_input("Raza", "Holstein")
    with col_v3:
        evaluador_val = st.text_input("Evaluador", st.session_state.username)

    video_cargado = st.file_uploader(
        "Subir Video de Análisis (Formatos: .mp4, .avi, .mov)",
        type=["mp4", "avi", "mov"],
    )

    if video_cargado is not None:
        video_path = os.path.join(DATA_DIR, video_cargado.name)
        with open(video_path, "wb") as f:
            f.write(video_cargado.read())

        st.video(video_path)

        if modelo_yolo is None:
            st.error(
                "Carga tu `best.pt` en `models/best.pt` o desde el panel lateral para analizar el video."
            )
        else:
            if st.button(
                "Procesar Video 15s (YOLOv8-Seg + Motilidad + Mapa de Calor)",
                type="primary",
            ):
                with st.spinner("Ejecutando YOLOv8-Seg y flujo óptico sobre el clip..."):
                    try:
                        st.session_state.res_vid = analizar_video_yolo(
                            video_path,
                            modelo_yolo,
                            conf=conf_yolo,
                            iou=iou_yolo,
                            vol_eyaculado_ml=vol_eyaculado,
                        )
                        st.session_state.mostrar_reporte_vid = False
                    except Exception as e:
                        st.error(f"Error procesando el video: {e}")

            if st.session_state.res_vid is not None:
                res_v = st.session_state.res_vid
                m = res_v["metricas"]
                cin = res_v["cinematica"]

                st.success(
                    f"Video analizado ({cin['Frames']} fotogramas muestreados con YOLOv8-Seg)."
                )

                col_vd1, col_vd2 = st.columns(2)
                with col_vd1:
                    if res_v["frame_muestra"] is not None:
                        st.image(
                            res_v["frame_muestra"],
                            caption="Fotograma Segmentado (YOLOv8-Seg)",
                            use_container_width=True,
                        )
                with col_vd2:
                    if res_v["heatmap"] is not None:
                        st.image(
                            res_v["heatmap"],
                            caption="Mapa de Calor de Densidad Acumulada (15s)",
                            use_container_width=True,
                        )

                st.markdown("#### Resumen del Video (Promedios por Campo)")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Espermatozoides / Campo", m["total_espermatozoides"])
                m2.metric("Morfología Normal", f"{m['pct_normal']}%", delta=m["diagnostico"])
                m3.metric("Motilidad Total Est.", f"{m['motilidad_total']}%")
                m4.metric("Motilidad Progresiva Est.", f"{m['motilidad_progresiva']}%")

                st.markdown("#### Cinemática Espermática Estimada (Flujo Óptico)")
                k1, k2, k3, k4, k5 = st.columns(5)
                k1.metric("VAP", cin["VAP"])
                k2.metric("VSL", cin["VSL"])
                k3.metric("VCL", cin["VCL"])
                k4.metric("STR", cin["STR"])
                k5.metric("LIN", cin["LIN"])

                st.dataframe(m["tabla_df"], use_container_width=True, hide_index=True)

                col_acc1, col_acc2, col_acc3 = st.columns(3)
                with col_acc1:
                    if st.button("💾 Guardar en Historial", use_container_width=True):
                        eval_id = guardar_registro_completo(
                            db=db,
                            usuario=st.session_state.username,
                            modo="Video (15s)",
                            toro=toro_id,
                            raza=raza_val,
                            vol_ml=vol_eyaculado,
                            conf=conf_yolo,
                            iou=iou_yolo,
                            conteos=res_v["conteos"],
                            metricas=m,
                            img_original=None,
                            img_anotada=res_v.get("frame_muestra"),
                        )
                        st.success(f"Expediente {eval_id} archivado en Historial Clínico.")

                with col_acc2:
                    if st.button("👁️ Ver Reporte en Pantalla", use_container_width=True):
                        st.session_state.mostrar_reporte_vid = not st.session_state.mostrar_reporte_vid

                with col_acc3:
                    if st.button("📄 Generar PDF Oficial", use_container_width=True):
                        pdf_path = os.path.join(DATA_DIR, f"reporte_vid_{toro_id}.pdf")
                        generar_pdf_oficial(
                            toro_id,
                            raza_val,
                            evaluador_val,
                            pdf_path,
                            m,
                            tipo_modulo="Video 15s",
                            imagen_evidencia=res_v["frame_muestra"],
                        )
                        st.session_state.pdf_generado = pdf_path
                        st.success("PDF de video generado.")

                if st.session_state.pdf_generado and "reporte_vid_" in st.session_state.pdf_generado:
                    with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                        st.download_button(
                            label="📥 Descargar Reporte Oficial en PDF",
                            data=archivo_pdf,
                            file_name=os.path.basename(st.session_state.pdf_generado),
                            mime="application/pdf",
                        )

                if st.session_state.mostrar_reporte_vid:
                    renderizar_reporte_html(toro_id, raza_val, evaluador_val, "VIDEO 15s", m)


# ==========================================
# 4. MICROSCOPIO EN VIVO (ESTILO SPERM mCASA)
# ==========================================
elif menu == "Cámara Web en Vivo":
    st.markdown("### 🔴 Nuevo Análisis en Vivo — Microscopía Digital")

    col_c1, col_c2, col_c3, col_c4 = st.columns([1.2, 1.2, 1, 1])
    with col_c1:
        toro_cam = st.text_input("Identificador de Muestra", "TORO-LIVE-01")
    with col_c2:
        raza_cam = st.text_input("Raza / Especie", "Brahman")
    with col_c3:
        indice_camara = st.selectbox(
            "Puerto Cámara USB",
            [0, 1, 2, 3],
            index=1,
            help="0 = webcam laptop; 1 o 2 = cámara ocular del microscopio Zeiss.",
        )
    with col_c4:
        dilucion_live = st.number_input(
            "Dilución (1 : X)",
            min_value=1.0,
            max_value=1000.0,
            value=100.0,
            step=1.0,
            help="100 para bovino diluido 1:100; 10 para gallo diluido 1:10; 1 si es puro.",
        )

    c_btn1, c_btn2, c_btn3 = st.columns([1.2, 1.2, 1])
    with c_btn1:
        ver_camara = st.toggle("📹 Encender Transmisión de Cámara", value=True)
    with c_btn2:
        btn_analizar_vivo = st.button(
            "🔬 Analizar Muestra en Vivo",
            type="primary",
            disabled=(not ver_camara or modelo_yolo is None),
            use_container_width=True,
        )
    with c_btn3:
        if st.session_state.res_cam is not None:
            if st.button("🔄 Nuevo Análisis / Vista Previa", use_container_width=True):
                st.session_state.res_cam = None
                st.session_state.mostrar_reporte_cam = False
                st.rerun()

    if modelo_yolo is None:
        st.error(
            "Carga tu `best.pt` en `models/best.pt` o desde el panel lateral para habilitar el análisis."
        )

    # Contenedor único donde SOLO se ve la pantalla de la transmisión
    pantalla_transmision = st.empty()
    estado_analisis = st.empty()

    # ---------------------------------------------------------
    # MODO A: EJECUTANDO ANÁLISIS EN VIVO (0% -> 100%)
    # ---------------------------------------------------------
    if ver_camara and btn_analizar_vivo and modelo_yolo is not None:
        st.session_state.res_cam = None
        st.session_state.mostrar_reporte_cam = False

        cap = cv2.VideoCapture(indice_camara, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not cap.isOpened():
            st.error(
                f"No se pudo abrir la cámara en el índice `{indice_camara}`. Cambia el puerto USB arriba."
            )
        else:
            total_pasos = 30
            conteos_acum = {c[0]: 0 for c in CLASES_YOLO}
            frames_validos = 0
            ultimo_frame_orig = None
            ultimo_frame_yolo = None
            prev_gray = None
            velocidades_px = []
            ratios_activos = []

            try:
                for paso in range(1, total_pasos + 1):
                    ret, frame = cap.read()
                    if not ret:
                        estado_analisis.warning(
                            "⚠️ Se perdió la señal de la cámara durante el análisis."
                        )
                        break

                    # Inferencia YOLOv8-Seg en tiempo real sobre el fotograma
                    r = modelo_yolo.predict(
                        source=frame,
                        conf=conf_yolo,
                        iou=iou_yolo,
                        agnostic_nms=True,
                        verbose=False,
                    )[0]

                    frame_anotado = r.plot(labels=True, boxes=True, masks=True, line_width=2)
                    frame_rgb = cv2.cvtColor(frame_anotado, cv2.COLOR_BGR2RGB)

                    # Mostrar SOLO la pantalla de la transmisión con las detecciones
                    pantalla_transmision.image(
                        frame_rgb,
                        channels="RGB",
                        use_container_width=True,
                    )

                    # Barra amarilla y porcentaje justo debajo de la transmisión
                    porcentaje = int((paso / total_pasos) * 100)
                    estado_analisis.markdown(
                        f"""
                        <div class="mcasa-progress-wrap">
                            <div class="mcasa-progress-header">
                                <span>🔬 Analizando muestra en vivo...</span>
                                <span>{porcentaje}%</span>
                            </div>
                            <div class="mcasa-progress-track">
                                <div class="mcasa-progress-fill" style="width: {porcentaje}%;"></div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # Acumular conteos morfológicos
                    if r.boxes is not None and len(r.boxes) > 0:
                        clases = r.boxes.cls.cpu().numpy().astype(int)
                        for cls_id in clases:
                            clave = normalizar_nombre_clase(modelo_yolo.names[cls_id])
                            if clave in conteos_acum:
                                conteos_acum[clave] += 1

                    # Flujo óptico para estimar motilidad durante el escaneo en vivo
                    gray_small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (320, 240))
                    if prev_gray is not None:
                        flow = cv2.calcOpticalFlowFarneback(
                            prev_gray, gray_small, None, 0.5, 3, 15, 3, 5, 1.2, 0
                        )
                        mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                        activos = np.mean(mag > 0.6)
                        ratios_activos.append(float(activos))
                        vel_media = float(np.mean(mag[mag > 0.6])) if np.any(mag > 0.6) else 0.0
                        velocidades_px.append(vel_media)
                    prev_gray = gray_small

                    frames_validos += 1
                    ultimo_frame_orig = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    ultimo_frame_yolo = Image.fromarray(frame_rgb)
            finally:
                cap.release()

            if frames_validos > 0:
                conteos_prom = {k: round(v / frames_validos, 1) for k, v in conteos_acum.items()}
                vel_prom = float(np.mean(velocidades_px)) if velocidades_px else 0.0
                actividad_prom = float(np.mean(ratios_activos)) if ratios_activos else 0.0

                mot_total = round(min(98.0, max(0.0, actividad_prom * 220.0 + (vel_prom * 8.0))), 1)
                mot_prog = round(min(mot_total, mot_total * 0.78), 1)

                met_final = calcular_metricas_morfologia(
                    conteos_prom,
                    vol_eyaculado_ml=vol_eyaculado,
                    motilidad_total=mot_total,
                    motilidad_progresiva=mot_prog,
                )

                # Cálculo de concentración real en millones/mL y esp/mL (volumen campo 0.005 µL a 40x)
                volumen_campo_ml = 0.005 * 0.001
                esp_por_ml = (met_final["total_espermatozoides"] / volumen_campo_ml) * dilucion_live
                millones_por_ml = round(esp_por_ml / 1_000_000.0, 2)

                met_final["concentracion_est"] = millones_por_ml
                met_final["esp_por_ml"] = int(round(esp_por_ml))
                met_final["dosis_viables"] = max(
                    0,
                    int(
                        (
                            millones_por_ml
                            * vol_eyaculado
                            * (met_final["pct_normal"] / 100.0)
                            * (met_final["motilidad_progresiva"] / 100.0)
                        )
                        / 20.0
                    ),
                )

                st.session_state.res_cam = {
                    "imagen_orig": ultimo_frame_orig,
                    "imagen_anotada": ultimo_frame_yolo,
                    "conteos": conteos_prom,
                    "metricas": met_final,
                }
                st.rerun()

    # ---------------------------------------------------------
    # MODO B: RESULTADO FINAL (FRANJA AZUL OSCURO + BOTÓN PASO 1)
    # ---------------------------------------------------------
    elif st.session_state.res_cam is not None:
        res_c = st.session_state.res_cam
        m = res_c["metricas"]

        pantalla_transmision.image(
            res_c["imagen_anotada"],
            use_container_width=True,
        )

        # Franja azul oscuro estilo Sperm mCASA debajo de la imagen
        estado_analisis.markdown(
            f"""
            <div class="mcasa-banner">
                <div class="mcasa-banner-grid">
                    <div>
                        <div class="mcasa-stat-label">Concentración</div>
                        <div class="mcasa-stat-main">{m['concentracion_est']}<span class="mcasa-stat-unit">M/ml</span></div>
                        <div class="mcasa-stat-sub">{m.get('esp_por_ml', 0):,} esp/mL &nbsp;|&nbsp; Campo: {m['total_espermatozoides']} cél.</div>
                    </div>
                    <div>
                        <div class="mcasa-stat-label">Motilidad</div>
                        <div class="mcasa-stat-main">{m['motilidad_total']}<span class="mcasa-stat-unit">%</span></div>
                        <div class="mcasa-stat-sub">Progresiva: <b>{m['motilidad_progresiva']}%</b></div>
                    </div>
                    <div>
                        <div class="mcasa-stat-label">Anormalidad</div>
                        <div class="mcasa-stat-main">{m['pct_anormal']}<span class="mcasa-stat-unit">%</span></div>
                        <div class="mcasa-stat-sub">Normal: <b>{m['pct_normal']}%</b> ({m['diagnostico']})</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Fila de acciones principales incluyendo el botón directo "Paso 1: Dosis y Pajuelas"
        col_acc1, col_acc2, col_acc3, col_acc4 = st.columns([1.35, 1, 1, 1])
        with col_acc1:
            st.button(
                f"🧮 Paso 1: Dosis y Pajuelas ({m['concentracion_est']} M)",
                type="primary",
                on_click=enviar_a_calculadora_mcasa,
                args=(m, raza_cam),
                use_container_width=True,
            )
        with col_acc2:
            if st.button("💾 Guardar en Historial", use_container_width=True):
                eval_id = guardar_registro_completo(
                    db=db,
                    usuario=st.session_state.username,
                    modo="Microscopio en Vivo",
                    toro=toro_cam,
                    raza=raza_cam,
                    vol_ml=vol_eyaculado,
                    conf=conf_yolo,
                    iou=iou_yolo,
                    conteos=res_c["conteos"],
                    metricas=m,
                    img_original=res_c["imagen_orig"],
                    img_anotada=res_c["imagen_anotada"],
                )
                st.success(f"Expediente {eval_id} archivado.")
        with col_acc3:
            if st.button("👁️ Ver Reporte", use_container_width=True):
                st.session_state.mostrar_reporte_cam = not st.session_state.mostrar_reporte_cam
        with col_acc4:
            if st.button("📄 Generar PDF", use_container_width=True):
                pdf_path = os.path.join(DATA_DIR, f"reporte_live_{toro_cam}.pdf")
                generar_pdf_oficial(
                    toro_cam,
                    raza_cam,
                    st.session_state.username,
                    pdf_path,
                    m,
                    tipo_modulo="Microscopio en Vivo",
                    imagen_evidencia=res_c["imagen_anotada"],
                )
                st.session_state.pdf_generado = pdf_path
                st.success("PDF generado.")

        if st.session_state.pdf_generado and "reporte_live_" in st.session_state.pdf_generado:
            with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                st.download_button(
                    label="📥 Descargar Reporte Oficial en PDF",
                    data=archivo_pdf,
                    file_name=os.path.basename(st.session_state.pdf_generado),
                    mime="application/pdf",
                )

        if st.session_state.mostrar_reporte_cam:
            renderizar_reporte_html(
                toro_cam, raza_cam, st.session_state.username, "MICROSCOPIO EN VIVO", m
            )

        with st.expander("📊 Ver desglose completo de las 9 clases morfológicas", expanded=False):
            st.dataframe(m["tabla_df"], use_container_width=True, hide_index=True)

    # ---------------------------------------------------------
    # MODO C: VISTA PREVIA EN VIVO (ANTES DE APRETAR ANALIZAR)
    # ---------------------------------------------------------
    elif ver_camara:
        cap = cv2.VideoCapture(indice_camara, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not cap.isOpened():
            st.warning(
                f"⚠️ No se detectó cámara en el índice `{indice_camara}`. Verifica la conexión USB o cambia el puerto arriba."
            )
        else:
            estado_analisis.caption(
                "📹 Transmisión en vivo activa. Enfoca la muestra y pulsa **Analizar Muestra en Vivo**."
            )
            try:
                while ver_camara and not btn_analizar_vivo:
                    ret, frame = cap.read()
                    if not ret:
                        estado_analisis.warning("⚠️ Señal de video interrumpida.")
                        break
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pantalla_transmision.image(
                        frame_rgb,
                        channels="RGB",
                        use_container_width=True,
                    )
            finally:
                cap.release()


# ==========================================
# 5. CALCULADORA mCASA (BOVINOS Y AVES)
# ==========================================
elif menu == "Calculadora mCASA":
    renderizar_calculadora_mcasa(vol_eyaculado)


# ==========================================
# 6. HISTORIAL Y REPORTES
# ==========================================
elif menu == "Historial y Reportes":
    renderizar_historial_completo(db, st.session_state.username)


# ==========================================
# 7. CONFIGURACIÓN
# ==========================================
elif menu == "Configuración":
    st.markdown("### Configuración del Sistema")
    st.write(f"**Usuario actual:** `{st.session_state.username}`")
    st.write("**Versión del software:** Bovi-Fertil-IA v9.5 (Interfaz Clínica mCASA + Microscopía en Vivo)")
    st.write(f"**Estado del modelo:** `{ruta_modelo if ruta_modelo else 'No detectado'}`")

    if modelo_yolo is not None:
        st.markdown("#### Clases cargadas en `best.pt`")
        st.json(modelo_yolo.names)

    st.markdown("#### Respaldo de Datos")
    st.write(
        "Descarga el archivo completo de cuentas y registros (`bovi_users_db.json`):"
    )

    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            json_str = f.read()

        st.download_button(
            label="📥 Descargar Base de Datos (.json)",
            data=json_str,
            file_name="bovi_users_db.json",
            mime="application/json",
        )
    else:
        st.info("Aún no hay datos guardados para descargar.")