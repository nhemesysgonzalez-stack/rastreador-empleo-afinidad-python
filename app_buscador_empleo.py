import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
import urllib.parse
import re
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Rastreador de Empleo España IA", page_icon="🎯", layout="wide")
st.title("🎯 Rastreador Inteligente de Vacantes en España y Encaje con CV (%)")
st.write("Analiza tu currículum en PDF, filtra ofertas recientes en **España** (últimos 15 días) y calcula la afinidad real basada en competencias técnicas y de oficina.")

# --- PALABRAS VACÍAS EN ESPAÑOL (PARA NO INFLAR EL PORCENTAJE) ---
STOPWORDS_ES = {
    "para", "como", "con", "por", "una", "uno", "unos", "unas", "los", "las", "del", "este", "esta",
    "estos", "estas", "pero", "más", "mas", "sin", "sobre", "entre", "hasta", "desde", "durante",
    "mediante", "según", "segun", "hacia", "tras", "donde", "cuando", "quien", "cual", "cuyo",
    "todo", "toda", "todos", "todas", "otro", "otra", "otros", "otras", "mismo", "misma", "tan",
    "tanto", "muy", "bien", "mal", "aquí", "aqui", "allí", "alli", "ahora", "antes", "después",
    "tiempo", "persona", "personas", "empresa", "empresas", "trabajo", "trabajos", "puesto", "puestos",
    "oferta", "ofertas", "jornada", "completa", "parcial", "contrato", "salario", "incorporación",
    "inmediata", "experiencia", "valorable", "imprescindible", "requisitos", "funciones", "tareas",
    "buscamos", "precisa", "selecciona", "importante", "sector", "zona", "provincia", "españa",
    "autónoma", "autonomo", "laboral", "equipo", "capacidad", "actitud", "ganas", "buen", "ambiente",
    "anos", "años", "meses", "días", "dias", "horas", "turno", "turnos", "lunes", "viernes", "nivel"
}

def limpiar_tokens(texto):
    palabras = re.findall(r"[a-záéíóúüñ]{4,}", texto.lower())
    return [p for p in palabras if p not in STOPWORDS_ES]

# --- BARRA LATERAL ---
st.sidebar.header("🔍 1. Parámetros de Búsqueda")
puesto_buscado = st.sidebar.text_input("Puesto (si lo dejas vacío, se deduce de tu CV):", "Administrativo")
ciudad_buscada = st.sidebar.text_input("Ciudad o Provincia (ej. Barcelona, Tarragona, Madrid):", "Tarragona")

st.sidebar.header("📄 2. Tu Currículum (PDF o Texto)")
cv_pdf = st.sidebar.file_uploader("Sube tu CV en PDF:", type=["pdf"])
texto_cv_extraido = ""
if cv_pdf is not None:
    lector = PdfReader(cv_pdf)
    for pagina in lector.pages:
        texto_cv_extraido += (pagina.extract_text() or "") + " "
    st.sidebar.success(f"✅ CV leído ({len(texto_cv_extraido)} caracteres extraídos).")

perfil_manual = st.sidebar.text_area(
    "O describe tus estudios, cursos y habilidades:",
    "Administración, contabilidad, grabación de datos, control documental, atención al cliente, Excel, Python, análisis de datos, oficina, archivo, calidad, laboratorio.",
    height=110
)
perfil_usuario = texto_cv_extraido.strip() if texto_cv_extraido.strip() else perfil_manual

st.sidebar.subheader("🚫 3. Filtros Reales de Descarte")
ocultar_barreras = st.sidebar.checkbox("Ocultar ofertas que exijan carnet de conducir o natación", value=True)
solo_oficina_lab = st.sidebar.checkbox("Excluir oficios manuales (albañilería, carpintería, limpieza, repartidor)", value=True)
avisar_catalan_c1 = st.sidebar.checkbox("Avisar si exigen Catalán C1", value=True)
umbral_minimo = st.sidebar.slider("Encaje mínimo para mostrar oferta (%):", 0, 60, 15)

# Si el usuario borró el puesto pero subió CV, deducimos palabra clave real
puesto_efectivo = puesto_buscado.strip()
if not puesto_efectivo:
    tokens_cv = limpiar_tokens(perfil_usuario)
    puesto_efectivo = tokens_cv[0].capitalize() if tokens_cv else "Administrativo"

ciudad_efectiva = ciudad_buscada.strip() if ciudad_buscada.strip() else "España"

st.info(
    f"📌 **Búsqueda Activa:** **{puesto_efectivo}** en **{ciudad_efectiva}** (solo vacantes de los últimos 15 días en portales y ETTs de España)."
)

# --- CÁLCULO REAL DE ENCAJE (SIN PALABRAS VACÍAS) ---
def evaluar_vacante_real(titulo_of, desc_of, texto_perfil):
    texto_completo_of = f"{titulo_of} {desc_of}"
    tokens_perfil = limpiar_tokens(texto_perfil)
    tokens_oferta = limpiar_tokens(texto_completo_of)
    
    if not tokens_perfil or not tokens_oferta:
        return 0.0, "Descartada", []

    set_perfil = set(tokens_perfil)
    set_oferta = set(tokens_oferta)
    coincidencias = sorted(list(set_perfil.intersection(set_oferta)))
    
    # Similitud TF-IDF solo sobre palabras técnicas/profesionales limpias
    vec = TfidfVectorizer()
    matriz = vec.fit_transform([" ".join(tokens_perfil), " ".join(tokens_oferta)])
    sim_tfidf = float(cosine_similarity(matriz[0:1], matriz[1:2]).item())
    
    # Bonus si el título de la oferta coincide con palabras del perfil
    tokens_titulo = set(limpiar_tokens(titulo_of))
    coinc_titulo = len(set_perfil.intersection(tokens_titulo))
    
    porcentaje = (sim_tfidf * 70.0) + (len(coincidencias) * 4.5) + (coinc_titulo * 12.0)
    porcentaje = round(min(100.0, porcentaje), 1)
    
    txt_low = texto_completo_of.lower()
    barreras = []
    if any(x in txt_low for x in ["carnet de conducir", "permiso b", "vehículo propio", "coche propio", "carnet b"]):
        barreras.append("Exige carnet")
    if any(x in txt_low for x in ["nadar", "natación", "embarcado", "mariner", "estibador"]):
        barreras.append("Exige natación/barco")
        
    oficios_excluidos = ["albañil", "albañilería", "carpintero", "carpintería", "fontanero", "soldador", "repartidor", "mozo de almacén", "limpieza", "camarero", "cocinero", "peluquer"]
    es_oficio_manual = any(of in txt_low for of in oficios_excluidos)
    
    if ocultar_barreras and barreras:
        return 0.0, "Descartada", []
    if solo_oficina_lab and es_oficio_manual:
        return 0.0, "Descartada", []
        
    avisos = []
    if barreras:
        avisos.extend([f"🚫 {b}" for b in barreras])
    if avisar_catalan_c1 and any(x in txt_low for x in ["catalán c1", "català c1", "nivell c1", "catalán bilingüe"]):
        avisos.append("⚠️ Pide Catalán C1")
        
    estado = " | ".join(avisos) if avisos else "✅ Viable"
    return porcentaje, estado, coincidencias

# --- MOTOR OFICIAL ADZUNA ESPAÑA (SOLO ÚLTIMOS 15 DÍAS) ---
def rastrear_adzuna_fresco(puesto, ciudad):
    app_id = "77181321"
    app_key = "df102c3be95c8de12afd392e95c644ae"
    dominio = "api" + "." + "adzuna" + "." + "com"
    ruta = "/v1/api/jobs/es/search/1"
    q_what = urllib.parse.quote_plus(puesto)
    q_where = urllib.parse.quote_plus(ciudad)
    url = f"https://{dominio}{ruta}?app_id={app_id}&app_key={app_key}&results_per_page=30&what={q_what}&where={q_where}&max_days_old=15&sort_by=date"
    
    resultados = []
    error_api = ""
    try:
        resp = requests.get(url, timeout=12)
        if resp.status_code == 200:
            for job in resp.json().get("results", []):
                titulo = BeautifulSoup(str(job.get("title", puesto)), "html.parser").get_text(" ").strip()
                empresa = str(job.get("company", {}).get("display_name", "Empresa en España")).strip()
                ubicacion = str(job.get("location", {}).get("display_name", ciudad)).strip()
                fecha_raw = str(job.get("created", ""))[:10]
                desc_limpia = BeautifulSoup(str(job.get("description", "")), "html.parser").get_text(" ").strip()
                enlace = str(job.get("redirect_url", "")).strip()
                if enlace:
                    resultados.append({
                        "Fecha": fecha_raw if fecha_raw else "Reciente",
                        "Titulo": titulo,
                        "Puesto_Empresa": f"{titulo} — {empresa} ({ubicacion})",
                        "Desc": desc_limpia,
                        "URL": enlace
                    })
        else:
            error_api = f"Error HTTP {resp.status_code}"
    except Exception as e:
        error_api = str(e)
    return resultados, error_api

# --- EJECUCIÓN ---
if st.button("🔎 Rastrear Vacantes Recientes y Filtrar por Mi CV", type="primary"):
    with st.spinner(f"Buscando vacantes de los últimos 15 días para '{puesto_efectivo}' en '{ciudad_efectiva}'..."):
        vacantes, fallo = rastrear_adzuna_fresco(puesto_efectivo, ciudad_efectiva)
        if fallo:
            st.error(f"⚠️ Error al consultar ofertas: {fallo}")
        elif not vacantes:
            st.warning(f"⚠️ No hay vacantes publicadas en los últimos 15 días para '{puesto_efectivo}' en '{ciudad_efectiva}'. Prueba a cambiar la ciudad a **Barcelona** o **España**.")
        else:
            filas = []
            for v in vacantes:
                pct, estado, coinc = evaluar_vacante_real(v["Titulo"], v["Desc"], perfil_usuario)
                if estado != "Descartada" and pct >= umbral_minimo:
                    filas.append({
                        "Fecha": v["Fecha"],
                        "Encaje_Pct": pct,
                        "Estado": estado,
                        "Vacante_y_Empresa": v["Puesto_Empresa"],
                        "Competencias_Coincidentes": ", ".join(coinc[:5]) if coinc else "Afinidad general",
                        "Ir_a_Vacante": v["URL"]
                    })
            if not filas:
                st.warning("⚠️ Las ofertas encontradas hoy no superan tus filtros o el porcentaje mínimo de encaje. Baja un poco el deslizador de 'Encaje mínimo' a la izquierda o amplía la ciudad a **España**.")
            else:
                df_final = pd.DataFrame(filas).sort_values(by=["Encaje_Pct", "Fecha"], ascending=[False, False])
                st.success(f"✅ Se han seleccionado **{len(df_final)} vacantes reales recientes** que superan tus filtros y encajan con tu perfil.")
                st.dataframe(
                    df_final,
                    column_config={

st.markdown(f"📩 **Contacto:** [nhemesysgonzalez@gmail.com](mailto:nhemesysgonzalez@gmail.com) | 💬 **[Comentarios y Sugerencias en GitHub](https://github.com/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues)**")
