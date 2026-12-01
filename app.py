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
    page_title="Bovi-Fertil-IA — Laboratorio Móvil", page_icon="🔬", layout="wide"
)

# Estilos CSS avanzados con alto contraste para el modo oscuro de Streamlit
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.8rem !important;
        color: #60A5FA !important;
        font-weight: 800 !important;
        margin-bottom: 0px;
    }
    .sub-title {
        font-size: 1.2rem !important;
        color: #94A3B8 !important;
        font-weight: 500 !important;
        margin-bottom: 20px;
    }
    p, .stMarkdown, .stAlert {
        font-size: 1.1rem !important;
    }
    div.stMetric {
        background-color: #1E293B;
        border: 1px solid #334155;
        padding: 15px 10px;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    div.stMetric:hover {
        border-color: #60A5FA;
        box-shadow: 0 10px 15px -3px rgba(96, 165, 250, 0.2);
    }
    div.stMetric label {
        color: #94A3B8 !important;
    }
    div.stMetric [data-testid="stMetricValue"] {
        color: #F8FAFC !important;
    }
    .report-container {
        background-color: #0F172A;
        border: 2px solid #3B82F6;
        padding: 30px;
        border-radius: 16px;
        box-shadow: 0 10px 25px -5px rgba(59, 130, 246, 0.3);
        color: #F8FAFC;
        margin-top: 20px;
        margin-bottom: 20px;
    }
    .report-header {
        text-align: center;
        border-bottom: 2px solid #334155;
        padding-bottom: 15px;
        margin-bottom: 20px;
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
        st.error(f"❌ Error al guardar en la base de datos: {e}")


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
        "diagnostico": metricas["diagnostico"],
        "concentracion_est": metricas["concentracion_est"],
        "dosis_viables": metricas["dosis_viables"],
        "img_orig_path": ruta_orig,
        "img_yolo_path": ruta_yolo,
    }

    db.setdefault("historial", []).append(registro)
    guardar_base_datos(db)
    return eval_id


def renderizar_historial_completo(db: dict, usuario_actual: str):
    """Muestra el listado general y permite abrir el expediente completo de cada análisis."""
    st.markdown("## 📂 Historial Clínico y Expedientes de Análisis")

    registros = db.get("historial", [])
    if not registros:
        st.info("Aún no hay evaluaciones guardadas. Analiza una muestra y pulsa **Guardar Evaluación** para archivarla aquí.")
        return

    # Filtros rápidos
    f1, f2, f3 = st.columns([2, 1, 1])
    filtro_toro = f1.text_input("🔍 Buscar por ID de Toro o Raza", placeholder="Ej. TORO-IMG-01 o Brahman")
    filtro_modo = f2.selectbox("Modo", ["Todos", "Imagen", "Video (15s)", "Cámara Web"])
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

    # Tabla resumen (más recientes primero)
    filtrados_rev = list(reversed(filtrados))
    resumen_rows = [
        {
            "Fecha": r.get("fecha", "-"),
            "Toro": r.get("toro", "-"),
            "Raza": r.get("raza", "-"),
            "Modo": r.get("modo", "-"),
            "Espermatozoides": r.get("total", 0),
            "Normal (%)": f"{r.get('normales_pct', 0)}%",
            "Dosis Est.": r.get("dosis_viables", 0),
            "Diagnóstico": r.get("diagnostico", "-"),
            "Evaluador": r.get("usuario", "-"),
        }
        for _, r in filtrados_rev
    ]
    st.dataframe(pd.DataFrame(resumen_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("### 🗂️ Abrir Expediente de Análisis")

    opciones = {
        f"{r.get('fecha', '')} | {r.get('toro', 'Sin ID')} ({r.get('raza', '-')}) — {r.get('modo', '')} [{r.get('diagnostico', '')}]": (idx_real, r)
        for idx_real, r in filtrados_rev
    }
    seleccion = st.selectbox("Selecciona un análisis archivado para abrir su expediente:", list(opciones.keys()))
    idx_real, reg = opciones[seleccion]

    # Encabezado del expediente
    st.markdown(
        f"""
        <div class="report-container">
            <div class="report-header">
                <h3>🧬 EXPEDIENTE ANDROLÓGICO: {reg.get('toro', 'N/A')} ({reg.get('raza', 'N/A')})</h3>
                <p><b>Fecha:</b> {reg.get('fecha', '-')} &nbsp;|&nbsp; <b>Modo:</b> {reg.get('modo', '-')} &nbsp;|&nbsp;
                <b>Evaluador:</b> {reg.get('usuario', '-')} &nbsp;|&nbsp; <b>Volumen:</b> {reg.get('vol_ml', 5.0)} mL &nbsp;|&nbsp;
                <b>Confianza YOLOv8:</b> {reg.get('conf', 0.30)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Evidencia visual guardada (Original vs Detección YOLOv8)
    ruta_orig = reg.get("img_orig_path", "")
    ruta_yolo = reg.get("img_yolo_path", "")
    tiene_orig = bool(ruta_orig and os.path.exists(ruta_orig))
    tiene_yolo = bool(ruta_yolo and os.path.exists(ruta_yolo))

    if tiene_orig or tiene_yolo:
        col_i1, col_i2 = st.columns(2)
        with col_i1:
            if tiene_orig:
                st.image(Image.open(ruta_orig), caption="Muestra Original Archivada", use_container_width=True)
        with col_i2:
            if tiene_yolo:
                st.image(Image.open(ruta_yolo), caption="Detección Morfológica YOLOv8 Archivada", use_container_width=True)
    else:
        st.caption("ℹ️ Este registro antiguo se guardó antes de activar el archivo fotográfico.")

    # Tarjetas de métricas del expediente
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Espermatozoides", reg.get("total", 0), delta=f"Suciedad: {reg.get('suciedad', 0)}", delta_color="off")
    pct_norm = float(reg.get("normales_pct", 0))
    m2.metric(
        "Morfología Normal",
        f"{pct_norm}%",
        delta=reg.get("diagnostico", "-"),
        delta_color="normal" if pct_norm >= 70 else "inverse",
    )
    m3.metric("Anómalos", f"{reg.get('anormales_pct', 0)}%", delta=f"{reg.get('anormales', 0)} cel.", delta_color="off")
    m4.metric("Dosis Viables Est.", f"{reg.get('dosis_viables', 0)} pajuelas", delta=f"{reg.get('concentracion_est', 0)} M/mL", delta_color="off")

    # Reconstrucción de la tabla de 9 clases si el registro tiene conteos
    conteos_guardados = reg.get("conteos")
    if conteos_guardados:
        st.markdown("### 📊 Desglose Morfológico Archivado (9 Clases)")
        met_rec = calcular_metricas_morfologia(conteos_guardados, vol_eyaculado_ml=float(reg.get("vol_ml", 5.0)))
        st.dataframe(met_rec["tabla_df"], use_container_width=True, hide_index=True)

    # Acciones sobre el expediente (Descargar CSV/Resumen o Eliminar)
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
        if st.button("🗑️ Eliminar este expediente", key=f"del_exp_{idx_real}", use_container_width=True):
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

CLAVES_VALIDAS = {c[0] for c in CLASES_YOLO}


def buscar_ruta_modelo():
    """Busca automáticamente el archivo best.pt en las rutas más comunes."""
    rutas_candidatas = [
        "models/best.pt",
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
        diagnostico = "Satisfactorio (Apto)"
    elif pct_normal >= 50.0:
        diagnostico = "Cuestionable / Revisar"
    else:
        diagnostico = "Insatisfactorio"

    # Estimación referencial de concentración y dosis (calibrable según microscopio)
    concentracion_est = round(total_esp * factor_campo * 10.0, 2)  # mill/mL estimados
    mot_prog_efectiva = (
        motilidad_progresiva if motilidad_progresiva is not None else round(pct_normal * 0.85, 1)
    )
    # 20 millones de espermatozoides viables por pajuela estándar (0.25 mL)
    dosis_viables = int(
        (concentracion_est * vol_eyaculado_ml * (pct_normal / 100.0) * (mot_prog_efectiva / 100.0))
        / 20.0
    )

    # Construir tabla de 9 clases
    filas = []
    for clave, etiqueta, tipo in CLASES_YOLO:
        cant = conteos.get(clave, 0)
        if tipo == "Artefacto":
            texto_val = f"{cant} (Artefacto)"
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
        "total_espermatozoides": round(total_esp, 1) if isinstance(total_esp, float) and not total_esp.is_integer() else int(total_esp),
        "normales": round(normales, 1) if isinstance(normales, float) and not normales.is_integer() else int(normales),
        "anormales": round(anormales, 1) if isinstance(anormales, float) and not anormales.is_integer() else int(anormales),
        "suciedad": round(suciedad, 1) if isinstance(suciedad, float) and not suciedad.is_integer() else int(suciedad),
        "pct_normal": pct_normal,
        "pct_anormal": pct_anormal,
        "diagnostico": diagnostico,
        "concentracion_est": concentracion_est,
        "motilidad_total": motilidad_total,
        "motilidad_progresiva": mot_prog_efectiva,
        "dosis_viables": max(dosis_viables, 0),
        "tabla_df": pd.DataFrame(filas),
    }


def generar_heatmap_desde_cajas(img_bgr: np.ndarray, cajas_xyxy, clases_ids, names_dict) -> Image.Image:
    """Genera un mapa de calor de densidad a partir de las detecciones reales de YOLOv8."""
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
        k = max(31, int(min(h, w) * 0.08) | 1)  # kernel impar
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
    conf: float = 0.25,
    iou: float = 0.45,
    vol_eyaculado_ml: float = 5.0,
) -> dict:
    """Ejecuta YOLOv8-Seg sobre una imagen estática o captura de cámara."""
    img_rgb = np.array(imagen_pil.convert("RGB"))
    img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)

    resultados = modelo.predict(source=img_bgr, conf=conf, iou=iou, agnostic_nms=True, verbose=False)
    r = resultados[0]

    # Imagen con máscaras y cajas
    img_anotada_bgr = r.plot(labels=True, boxes=True, masks=True)
    img_anotada_pil = Image.fromarray(cv2.cvtColor(img_anotada_bgr, cv2.COLOR_BGR2RGB))

    # Conteos de las 9 clases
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
    conf: float = 0.25,
    iou: float = 0.45,
    max_segundos: int = 15,
    max_frames_muestra: int = 24,
    vol_eyaculado_ml: float = 5.0,
) -> dict:
    """
    Analiza un video de hasta 15s muestreando frames uniformemente con YOLOv8-Seg
    + flujo óptico para estimar motilidad, cinemática y mapa de calor de densidad.
    """
    cap = cv2.VideoCapture(ruta_video)
    if not cap.isOpened():
        raise RuntimeError("No se pudo abrir el archivo de video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames_video = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    limite_frames = min(total_frames_video, int(fps * max_segundos)) if total_frames_video > 0 else int(fps * max_segundos)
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
             r = modelo.predict(source=frame, conf=conf, iou=iou, agnostic_nms=True, verbose=False)[0]
        frames_analizados += 1

        if frame_anotado_muestra is None:
                frame_anotado_muestra = Image.fromarray(
                    cv2.cvtColor(r.plot(labels=True, boxes=True, masks=True), cv2.COLOR_BGR2RGB)
                )

            # Flujo óptico para estimación de movimiento real entre frames muestreados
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
                        cv2.circle(acumulador_calor, (cx, cy), radius=radio, color=1.0, thickness=-1)

        frame_idx += 1

    cap.release()

    divisor = max(frames_analizados, 1)
    conteos_prom = {k: round(v / divisor, 1) for k, v in conteos_acum.items()}

    # Estimación de motilidad y cinemática derivada del movimiento real del clip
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

    # Mapa de calor acumulado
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

    # Cinemática estimada a partir de la velocidad media del flujo óptico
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

    # 1. Datos de identificación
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

    # 2. Parámetros generales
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

    # 3. Evaluación morfológica 9 clases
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

    # 4. Evidencia visual de segmentación (si cabe en la página)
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

    # Firmas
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
    """Muestra el reporte oficial estilizado en pantalla usando datos reales."""
    st.markdown(
        f"""
        <div class="report-container">
            <div class="report-header">
                <h2>🔬 BOVI-FERTIL-IA — REPORTE DE ANÁLISIS SEMINAL ({titulo_mod})</h2>
                <p style="color: #94A3B8; margin:0;">Sistema Inteligente de Evaluación Morfológica y Motilidad Bovina (YOLOv8-Seg)</p>
            </div>
            
            <h4 style="color: #60A5FA;">1. Datos de Identificación de la Muestra</h4>
            <p><b>Código del Toro / Donador:</b> {toro} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Raza:</b> {raza}</p>
            <p><b>Fecha de Recolección:</b> {datetime.date.today()} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Analista / Evaluador:</b> {evaluador}</p>
            
            <hr style="border-color: #334155;">
            
            <h4 style="color: #60A5FA;">2. Parámetros Generales y Diagnóstico</h4>
            <p><b>Espermatozoides Evaluados:</b> {metricas['total_espermatozoides']} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Morfología Normal:</b> {metricas['pct_normal']}%</p>
            <p><b>Concentración Estimada:</b> {metricas['concentracion_est']} mill/mL &nbsp;&nbsp;|&nbsp;&nbsp; <b>Dosis Viables Estimadas:</b> {metricas['dosis_viables']} pajuelas</p>
            <p><b>Diagnóstico Andrológico (BSE):</b> {metricas['diagnostico']}</p>
            
            <hr style="border-color: #334155;">
            
            <h4 style="color: #60A5FA;">3. Evaluación Morfológica por Categoría (9 Clases YOLOv8)</h4>
        """,
        unsafe_allow_html=True,
    )

    st.dataframe(
        metricas["tabla_df"][["Categoría Morfológica", "Conteo / Porcentaje"]],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown(
        """
            <div style="text-align: right; margin-top: 25px; border-top: 1px solid #334155; padding-top: 15px;">
                <p style="color: #94A3B8; font-size: 0.9rem; margin:0;"><b>Firma del Evaluador / Control de Calidad</b></p>
                <p style="color: #60A5FA; font-size: 0.85rem; margin:0;">Generado por Bovi-Fertil-IA — Universidad Técnica de Machala</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# INICIALIZAR ESTADOS DE SESIÓN
# ==========================================
defaults = {
    "logged_in": False,
    "username": "",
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

# ==========================================
# PANTALLA DE AUTENTICACIÓN (LOGIN / REGISTRO)
# ==========================================
if not st.session_state.logged_in:
    st.markdown('<p class="main-title">🔬 Bovi-Fertil-IA</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-title">Plataforma Inteligente de Análisis Seminal Bovino — Motor YOLOv8-Seg</p>',
        unsafe_allow_html=True,
    )
    st.markdown("---")

    col_l1, col_l2, col_l3 = st.columns([1, 2, 1])
    with col_l2:
        tab_login, tab_register = st.tabs(["🔑 Iniciar Sesión", "📝 Crear Cuenta Nueva"])

        with tab_login:
            st.markdown("### Acceso al Sistema")
            with st.form("login_form"):
                user_login = st.text_input("Usuario", placeholder="Ingresa tu usuario")
                pass_login = st.text_input(
                    "Contraseña", type="password", placeholder="••••••••"
                )
                btn_login = st.form_submit_button("🚀 Entrar al Sistema")

                if btn_login:
                    hashed_pass = hash_password(pass_login)
                    if (
                        user_login in db["usuarios"]
                        and db["usuarios"][user_login]["password"] == hashed_pass
                    ):
                        st.session_state.logged_in = True
                        st.session_state.username = user_login
                        st.success("🎉 ¡Acceso concedido con éxito!")
                        st.rerun()
                    else:
                        st.error("❌ Usuario o contraseña incorrectos.")

        with tab_register:
            st.markdown("### Registro de Nueva Cuenta")
            with st.form("register_form"):
                reg_user = st.text_input(
                    "Nuevo Usuario", placeholder="Crea tu usuario único"
                )
                reg_pass = st.text_input(
                    "Contraseña (mínimo 6 caracteres)",
                    type="password",
                    placeholder="••••••••",
                )
                btn_reg = st.form_submit_button("✨ Registrar Cuenta")

                if btn_reg:
                    if not reg_user or not reg_pass:
                        st.warning("⚠️ Por favor, completa todos los campos.")
                    elif len(reg_pass) < 6:
                        st.warning("⚠️ La contraseña debe tener al menos 6 caracteres.")
                    elif reg_user in db["usuarios"]:
                        st.error("❌ El nombre de usuario ya está en uso. Elige otro.")
                    else:
                        db["usuarios"][reg_user] = {
                            "password": hash_password(reg_pass)
                        }
                        guardar_base_datos(db)
                        st.success(
                            "✅ ¡Cuenta creada exitosamente! Ya puedes ir a la pestaña 'Iniciar Sesión'."
                        )

    st.stop()

# ==========================================
# USUARIO LOGUEADO - SIDEBAR Y CARGA YOLOv8
# ==========================================
st.markdown('<p class="main-title">🔬 Bovi-Fertil-IA</p>', unsafe_allow_html=True)
st.markdown(
    f'<p class="sub-title">Sesión activa: <b>{st.session_state.username}</b> | Motor: <b>YOLOv8-Seg (9 Clases)</b></p>',
    unsafe_allow_html=True,
)
st.markdown("---")

menu = st.sidebar.selectbox(
    "📌 Menú de Navegación",
    [
        "Inicio",
        "📸 Análisis por Imagen",
        "🎥 Análisis por Video (15s Lab)",
        "🔴 Cámara Web en Vivo",
        "Historial y Reportes",
        "Configuración",
    ],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🧠 Parámetros YOLOv8-Seg")
conf_yolo = st.sidebar.slider("Confianza mínima (conf)", 0.10, 0.90, 0.25, 0.05)
iou_yolo = st.sidebar.slider("Umbral IoU (NMS)", 0.20, 0.90, 0.45, 0.05)
vol_eyaculado = st.sidebar.number_input("Volumen del eyaculado (mL)", 1.0, 20.0, 5.0, 0.5)

ruta_modelo = buscar_ruta_modelo()
modelo_yolo = None

if ruta_modelo:
    try:
        modelo_yolo = cargar_modelo_yolo(ruta_modelo)
        st.sidebar.success(f"✅ Modelo cargado:\n`{ruta_modelo}`")
    except Exception as e:
        st.sidebar.error(f"❌ Error cargando `{ruta_modelo}`: {e}")
else:
    st.sidebar.warning("⚠️ No se encontró `models/best.pt` ni `best.pt` en el proyecto.")
    pesos_subidos = st.sidebar.file_uploader("Cargar `best.pt` manualmente", type=["pt"])
    if pesos_subidos is not None:
        os.makedirs("models", exist_ok=True)
        ruta_guardada = os.path.join("models", "best.pt")
        with open(ruta_guardada, "wb") as f:
            f.write(pesos_subidos.read())
        modelo_yolo = cargar_modelo_yolo(ruta_guardada)
        st.sidebar.success("✅ `models/best.pt` guardado y cargado.")

st.sidebar.markdown("---")
if st.sidebar.button("🚪 Cerrar Sesión"):
    for k in defaults:
        st.session_state[k] = defaults[k]
    st.rerun()

# ------------------------------------------
# 1. INICIO
# ------------------------------------------
if menu == "Inicio":
    st.header("🏠 Bienvenido al Núcleo de Bovi-Fertil-IA")
    st.write(
        "Sistema inteligente optimizado con **YOLOv8-Segmentation** para la evaluación morfológica automatizada (9 clases) y control de calidad seminal bovino."
    )

    col_1, col_2, col_3 = st.columns(3)
    with col_1:
        st.info("🧠 **YOLOv8-Seg (9 Clases)**\n\nSegmentación y clasificación automática de anomalías de cabeza, gotas y cola.")
    with col_2:
        st.success("📊 **Criterio Andrológico BSE**\n\nExclusión de artefactos (`dirt-particles`) y cálculo de dosis viables.")
    with col_3:
        st.warning("📁 **Trazabilidad y PDF**\n\nHistorial local en JSON y reportes descargables con evidencia segmentada.")

# ------------------------------------------
# 2. ANÁLISIS POR IMAGEN
# ------------------------------------------
elif menu == "📸 Análisis por Imagen":
    st.header("🔬 Módulo de Análisis por Imagen Estática (YOLOv8-Seg)")

    col_i1, col_i2 = st.columns(2)
    with col_i1:
        toro_img = st.text_input("Identificador del Toro (Imagen)", "TORO-IMG-01")
    with col_i2:
        raza_img = st.text_input("Raza (Imagen)", "Brahman")

    archivo = st.file_uploader(
        "📂 Cargar microfotografía de la muestra", type=["jpg", "jpeg", "png"]
    )

    if archivo:
        img = Image.open(archivo)

        if modelo_yolo is None:
            st.error("❌ Coloca tu archivo `best.pt` en `models/best.pt` (o cárgalo desde el menú lateral) para ejecutar YOLOv8.")
            st.image(img, caption="Muestra cargada (sin inferencia)", use_container_width=True)
        else:
            if st.button("🚀 Ejecutar Segmentación YOLOv8-Seg"):
                with st.spinner("🧠 Analizando morfología espermática con YOLOv8-Seg..."):
                    st.session_state.res_img = analizar_imagen_yolo(
                        img, modelo_yolo, conf=conf_yolo, iou=iou_yolo, vol_eyaculado_ml=vol_eyaculado
                    )
                    st.session_state.mostrar_reporte_img = False

            if st.session_state.res_img is not None:
                res = st.session_state.res_img
                m = res["metricas"]

                c_orig, c_yolo = st.columns(2)
                with c_orig:
                 st.image(img, caption="Muestra Original", use_container_width=True)
                with c_yolo:
                 st.image(res["imagen_anotada"], caption="Detección Morfológica YOLOv8", use_container_width=True)

                st.markdown("### 📊 Métricas Morfológicas Reales (YOLOv8-Seg)")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Espermatozoides", m["total_espermatozoides"], delta=f"Suciedad: {m['suciedad']}")
        m2.metric("Morfología Normal", f"{m['pct_normal']}%", delta=m["diagnostico"])
        m3.metric("Anómalos", f"{m['pct_anormal']}%", delta=f"{m['anormales']} cel.")
        m4.metric("Dosis Viables Est.", f"{m['dosis_viables']} pajuelas")

        st.markdown("### 🧬 Desglose de las 9 Clases")
        st.dataframe(m["tabla_df"], use_container_width=True, hide_index=True)

        col_b1, col_b2, col_b3 = st.columns(3)
        with col_b1:
                    if st.button("💾 Guardar Evaluación (Imagen)"):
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
                        st.success(f"✅ Expediente {eval_id} archivado en Historial Clínico.")
        with col_b2:
                    if st.button("👁️ Ver Reporte en Pantalla (Imagen)"):
                        st.session_state.mostrar_reporte_img = True

        with col_b3:
                    if st.button("📄 Generar PDF Oficial (Imagen)"):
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
                        st.success("✅ ¡PDF generado con resultados reales!")

                    if st.session_state.pdf_generado and "reporte_img_" in st.session_state.pdf_generado:
                     with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                        st.download_button(
                            label="📥 Descargar Reporte en PDF (Imagen)",
                            data=archivo_pdf,
                            file_name=os.path.basename(st.session_state.pdf_generado),
                            mime="application/pdf",
                        )

                     if st.session_state.mostrar_reporte_img:
                       renderizar_reporte_html(
                        toro_img, raza_img, st.session_state.username, "IMAGEN ESTÁTICA", m
                    )

# ------------------------------------------
# 3. ANÁLISIS POR VIDEO (15S LAB)
# ------------------------------------------
elif menu == "🎥 Análisis por Video (15s Lab)":
    st.header("🎥 Laboratorio de Video Seminal (Clip de 15 Segundos + YOLOv8)")

    col_v1, col_v2, col_v3 = st.columns(3)
    with col_v1:
        toro_id = st.text_input("Identificador del Toro (Video)", "EQ-24")
    with col_v2:
        raza_val = st.text_input("Raza / Especie (Video)", "Holstein")
    with col_v3:
        evaluador_val = st.text_input("Evaluador", st.session_state.username)

    st.markdown("---")
    video_cargado = st.file_uploader(
        "🎬 Subir Video de Análisis (Formatos: .mp4, .avi, .mov)",
        type=["mp4", "avi", "mov"],
    )

    if video_cargado is not None:
        video_path = os.path.join(DATA_DIR, video_cargado.name)
        with open(video_path, "wb") as f:
            f.write(video_cargado.read())

        st.video(video_path)

        if modelo_yolo is None:
            st.error("❌ Carga tu `best.pt` en `models/best.pt` o desde el panel lateral para analizar el video.")
        else:
            if st.button("🚀 Procesar Video 15s (YOLOv8-Seg + Motilidad + Mapa de Calor)"):
                with st.spinner("🔄 Ejecutando YOLOv8-Seg y flujo óptico sobre el clip..."):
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
                        st.error(f"❌ Error procesando el video: {e}")

            if st.session_state.res_vid is not None:
                res_v = st.session_state.res_vid
                m = res_v["metricas"]
                cin = res_v["cinematica"]

                st.success(f"✅ ¡Video analizado ({cin['Frames']} fotogramas muestreados con YOLOv8-Seg)!")

                col_vd1, col_vd2 = st.columns(2)
                with col_vd1:
                    if res_v["frame_muestra"] is not None:
                        st.image(res_v["frame_muestra"], caption="Fotograma Segmentado (YOLOv8-Seg)", use_container_width=True)
                with col_vd2:
                    if res_v["heatmap"] is not None:
                        st.image(res_v["heatmap"], caption="Mapa de Calor de Densidad Acumulada (15s)", use_container_width=True)

                st.markdown("### 📊 Resumen del Video (Promedios por Campo)")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Espermatozoides / Campo", m["total_espermatozoides"])
                m2.metric("Morfología Normal", f"{m['pct_normal']}%", delta=m["diagnostico"])
                m3.metric("Motilidad Total Est.", f"{m['motilidad_total']}%")
                m4.metric("Motilidad Progresiva Est.", f"{m['motilidad_progresiva']}%")

                st.markdown("### ⚡ Cinemática Espermática Estimada (Flujo Óptico)")
                k1, k2, k3, k4, k5 = st.columns(5)
                k1.metric("VAP", cin["VAP"])
                k2.metric("VSL", cin["VSL"])
                k3.metric("VCL", cin["VCL"])
                k4.metric("STR", cin["STR"])
                k5.metric("LIN", cin["LIN"])

                st.dataframe(m["tabla_df"], use_container_width=True, hide_index=True)

                if st.button("💾 Guardar en Historial (Video)"):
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
                        st.success(f"✅ Expediente {eval_id} archivado en Historial Clínico.")
                        guardar_base_datos(db)
                        st.success("✅ ¡Resultado guardado en historial!")

                with col_acc2:
                    if st.button("👁️ Ver Reporte en Pantalla (Video)"):
                        st.session_state.mostrar_reporte_vid = True

                with col_acc3:
                    if st.button("📄 Generar Archivo PDF (Video)"):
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
                        st.success("✅ ¡PDF de video generado!")

                if st.session_state.pdf_generado and "reporte_vid_" in st.session_state.pdf_generado:
                    with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                        st.download_button(
                            label="📥 Descargar Reporte Oficial en PDF (Video)",
                            data=archivo_pdf,
                            file_name=os.path.basename(st.session_state.pdf_generado),
                            mime="application/pdf",
                        )

                if st.session_state.mostrar_reporte_vid:
                    renderizar_reporte_html(toro_id, raza_val, evaluador_val, "VIDEO 15s", m)

# ------------------------------------------
# 4. CÁMARA WEB EN VIVO
# ------------------------------------------
elif menu == "🔴 Cámara Web en Vivo":
    st.header("🔴 Módulo de Cámara Web / Microscopio en Directo (YOLOv8)")

    col_c1, col_c2, col_c3 = st.columns(3)
    with col_c1:
        toro_cam = st.text_input("Identificador del Toro (Cámara)", "TORO-CAM-01")
    with col_c2:
        raza_cam = st.text_input("Raza / Especie (Cámara)", "Jersey")
    with col_c3:
        evaluador_cam = st.text_input("Evaluador (Cámara)", st.session_state.username)

    st.markdown("---")
    foto_capturada = st.camera_input("📷 Capturar Fotograma en Vivo")

    if foto_capturada is not None:
        img_cam = Image.open(foto_capturada)

        if modelo_yolo is None:
            st.error("❌ Carga tu `best.pt` en `models/best.pt` o desde el panel lateral para analizar la captura.")
        else:
            with st.spinner("🧠 Analizando captura con YOLOv8..."):
                res_c = analizar_imagen_yolo(
                    img_cam, modelo_yolo, conf=conf_yolo, iou=iou_yolo, vol_eyaculado_ml=vol_eyaculado
                )
                st.session_state.res_cam = res_c

            m = res_c["metricas"]

            col_vc1, col_vc2 = st.columns(2)
            with col_vc1:
                st.image(img_cam, caption="Captura Original", use_container_width=True)
            with col_vc2:
                st.image(res_c["imagen_anotada"], caption="Detección Morfológica YOLOv8", use_container_width=True)

            st.markdown("### 📊 Resumen de Análisis en Directo")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Espermatozoides", m["total_espermatozoides"], delta=f"Suciedad: {m['suciedad']}", delta_color="off")
            m2.metric(
                "Morfología Normal",
                f"{m['pct_normal']}%",
                delta=m["diagnostico"],
                delta_color="normal" if m["pct_normal"] >= 70 else "inverse",
            )
            m3.metric("Anómalos", f"{m['pct_anormal']}%", delta=f"{m['anormales']} cel.", delta_color="off")
            m4.metric("Dosis Viables Est.", f"{m['dosis_viables']} pajuelas")

            col_acc1, col_acc2, col_acc3 = st.columns(3)
            with col_acc1:
                if st.button("💾 Guardar en Historial (Cámara)"):
                    eval_id = guardar_registro_completo(
                        db=db,
                        usuario=st.session_state.username,
                        modo="Cámara Web",
                        toro=toro_cam,
                        raza=raza_cam,
                        vol_ml=vol_eyaculado,
                        conf=conf_yolo,
                        iou=iou_yolo,
                        conteos=res_c["conteos"],
                        metricas=m,
                        img_original=img_cam,
                        img_anotada=res_c["imagen_anotada"],
                    )
                    st.success(f"✅ Expediente {eval_id} archivado en Historial Clínico.")

            with col_acc2:
                if st.button("👁️ Ver Reporte en Pantalla (Cámara)"):
                    st.session_state.mostrar_reporte_cam = True

            with col_acc3:
                if st.button("📄 Generar Archivo PDF (Cámara)"):
                    pdf_path = os.path.join(DATA_DIR, f"reporte_cam_{toro_cam}.pdf")
                    generar_pdf_oficial(
                        toro_cam,
                        raza_cam,
                        evaluador_cam,
                        pdf_path,
                        m,
                        tipo_modulo="Camara Web",
                        imagen_evidencia=res_c["imagen_anotada"],
                    )
                    st.session_state.pdf_generado = pdf_path
                    st.success("✅ ¡PDF de cámara generado!")

            if st.session_state.pdf_generado and "reporte_cam_" in st.session_state.pdf_generado:
                with open(st.session_state.pdf_generado, "rb") as archivo_pdf:
                    st.download_button(
                        label="📥 Descargar Reporte Oficial en PDF (Cámara)",
                        data=archivo_pdf,
                        file_name=os.path.basename(st.session_state.pdf_generado),
                        mime="application/pdf",
                    )

            if st.session_state.mostrar_reporte_cam:
                renderizar_reporte_html(toro_cam, raza_cam, evaluador_cam, "CÁMARA WEB", m)
# ------------------------------------------
# 5. HISTORIAL Y REPORTES
# ------------------------------------------
elif menu == "Historial y Reportes":
    renderizar_historial_completo(db, st.session_state.username)

# ------------------------------------------
# 6. CONFIGURACIÓN
# ------------------------------------------
elif menu == "Configuración":
    st.header("⚙️ Configuración del Sistema")
    st.write(f"**Usuario actual:** `{st.session_state.username}`")
    st.write("Versión del software: **Bovi-Fertil-IA Pro v8.2 (YOLOv8-Seg Integrado)**")
    st.write(f"**Estado del modelo:** `{ruta_modelo if ruta_modelo else 'No detectado'}`")

    if modelo_yolo is not None:
        st.markdown("### 🏷️ Clases cargadas en tu `best.pt`")
        st.json(modelo_yolo.names)

    st.markdown("### 📥 Respaldo de Datos")
    st.write(
        "Puedes descargar el archivo completo de cuentas y registros (`bovi_users_db.json`) directamente desde aquí:"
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
        st.info("ℹ️ Aún no hay datos guardados para descargar.")