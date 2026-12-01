import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
import urllib.parse
from datetime import datetime
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Rastreador de Empleo y Encaje IA", page_icon="🎯", layout="wide")
st.title("🎯 Buscador de Empleo y Calculador de Encaje con tu CV (%)")
st.subheader("Cruza ofertas reales con tu currículum en PDF y filtra requisitos excluyentes")

st.sidebar.header("🔍 1. Qué Vacante Buscas")
puesto_buscado = st.sidebar.text_input("Puesto (en español o inglés):", "Administrativo")
ciudad_buscada = st.sidebar.text_input("Ciudad / Provincia:", "Barcelona")

st.sidebar.header("📄 2. Tu Currículum (PDF o Texto)")
cv_pdf = st.sidebar.file_uploader("Sube tu CV en PDF (Opcional):", type=["pdf"])
texto_cv_extraido = ""
if cv_pdf is not None:
    lector = PdfReader(cv_pdf)
    for pagina in lector.pages:
        texto_cv_extraido += (pagina.extract_text() or "") + " "
    st.sidebar.success("✅ CV en PDF leído correctamente.")

perfil_manual = st.sidebar.text_area(
    "O describe tus estudios, cursos y habilidades:",
    "Administración, contabilidad, grabación de datos, control documental, Excel, Python, análisis de datos, oficina, calidad, data, admin, support.",
    height=100
)
perfil_usuario = texto_cv_extraido.strip() if texto_cv_extraido.strip() else perfil_manual

st.sidebar.subheader("🚫 3. Filtros de Descarte")
sin_carnet = st.sidebar.checkbox("Avisar si exige carnet de conducir / coche", value=True)
sin_nadar = st.sidebar.checkbox("Avisar si exige natación o trabajo embarcado", value=True)
sin_catalan_c1 = st.sidebar.checkbox("Avisar si exige nivel alto de catalán (C1)", value=True)

def mapear_ingles(puesto):
    txt = puesto.lower().strip()
    mapa = {
        "datos": "data",
        "grabacion": "data",
        "grabación": "data",
        "administrativo": "admin",
        "administracion": "admin",
        "contabilidad": "finance",
        "laboratorio": "quality",
        "calidad": "quality",
        "soporte": "support",
        "analista": "analyst"
    }
    for esp, ing in mapa.items():
        if esp in txt:
            return ing
    return txt

def calcular_encaje(texto_oferta, texto_perfil):
    vectorizador = TfidfVectorizer(stop_words=None)
    matriz = vectorizador.fit_transform([texto_perfil.lower(), texto_oferta.lower()])
    similitud_cos = float(cosine_similarity(matriz[0:1], matriz[1:2]).item())
    palabras_perfil = set([p.strip(".,;:()") for p in texto_perfil.lower().split() if len(p) > 3])
    palabras_oferta = set([p.strip(".,;:()") for p in texto_oferta.lower().split() if len(p) > 3])
    coincidencias = sorted(list(palabras_perfil.intersection(palabras_oferta)))
    ratio_palabras = len(coincidencias) / max(1, min(len(palabras_perfil), len(palabras_oferta)))
    porcentaje = round(min(100.0, (similitud_cos * 55 + ratio_palabras * 45) * 1.45), 1)
    alertas = []
    txt_low = texto_oferta.lower()
    if sin_carnet and any(x in txt_low for x in ["carnet de conducir", "permiso b", "vehículo propio", "coche propio", "driving license"]):
        alertas.append("🚫 Exige carnet")
    if sin_nadar and any(x in txt_low for x in ["nadar", "natación", "embarcado", "mariner", "estibador"]):
        alertas.append("🚫 Exige natación/barco")
    if sin_catalan_c1 and any(x in txt_low for x in ["catalán c1", "català c1", "nivell c1", "catalán bilingüe"]):
        alertas.append("⚠️ Pide Catalán C1")
    estado = " | ".join(alertas) if alertas else "✅ Viable"
    return porcentaje, estado, coincidencias

def rastrear_remoto_europa(puesto):
    resultados = []
    palabra_ing = mapear_ingles(puesto)

    try:
        r_rem = requests.get(f"https://remotive.com{urllib.parse.quote_plus(palabra_ing)}", timeout=8)
        if r_rem.status_code == 200:
            for j in r_rem.json().get("jobs", [])[:15]:
                desc_limpia = BeautifulSoup(j.get("description", ""), "html.parser").get_text(" ")[:500]
                resultados.append({
                    "Fecha": str(j.get("publication_date", ""))[:10] or "Reciente",
                    "Puesto": f"{j.get('title')} — {j.get('company_name')} ({j.get('candidate_required_location', 'Remoto')})",
                    "Portal": "Remotive (Teletrabajo)",
                    "Desc": f"{j.get('title')} {desc_limpia}",
                    "URL": j.get("url")
                })
    except Exception:
        pass

    try:
        r_arb = requests.get("https://arbeitnow.com", timeout=8)
        if r_arb.status_code == 200:
            for job in r_arb.json().get("data", [])[:30]:
                titulo = str(job.get("title", ""))
                desc_limpia = BeautifulSoup(str(job.get("description", "")), "html.parser").get_text(" ")[:500]
                if palabra_ing in f"{titulo} {desc_limpia}".lower():
                    ts = job.get("created_at", 0)
                    fecha_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else "Reciente"
                    resultados.append({
                        "Fecha": fecha_str,
                        "Puesto": f"{titulo} — {job.get('company_name')} ({job.get('location', 'Europa')})",
                        "Portal": "Arbeitnow (Europa/Remoto)",
                        "Desc": f"{titulo} {desc_limpia}",
                        "URL": job.get("url")
                    })
    except Exception:
        pass

    return resultados

# --- BLOQUE 1: BÚSQUEDA DIRECTA EN PORTALES ESPAÑOLES (BARCELONA / TARRAGONA / ESPAÑA) ---
st.header(f"🇪🇸 1. Búsqueda Directa en Portales de España ({puesto_buscado} en {ciudad_buscada})")
q_es = urllib.parse.quote_plus(puesto_buscado)
loc_es = urllib.parse.quote_plus(ciudad_buscada)
c1, c2, c3, c4 = st.columns(4)
c1.link_button("🔎 Buscar en InfoJobs", f"https://infojobs.net{q_es}", use_container_width=True)
c2.link_button("🔎 Buscar en LinkedIn", f"https://linkedin.com{q_es}&location={loc_es}", use_container_width=True)
c3.link_button("🔎 Buscar en Indeed", f"https://indeed.com{q_es}&l={loc_es}", use_container_width=True)
c4.link_button("🔎 Buscar en Feina Activa", f"https://gencat.cat{q_es}", use_container_width=True)

st.divider()

# --- BLOQUE 2: RASTREO AUTOMÁTICO DE VACANTES TELETRABAJO / EUROPA CON FECHA ---
st.header(f"🌍 2. Rastreo Automático de Teletrabajo y Europa ('{puesto_buscado}' -> '{mapear_ingles(puesto_buscado)}')")
if st.button("🔎 Rastrear Vacantes Remotas / Europa Ahora", type="primary"):
    ofertas = rastrear_remoto_europa(puesto_buscado)
    if not ofertas:
        st.warning("⚠️ No hubo respuesta de las bolsas remotas en este momento. Inténtalo de nuevo en unos segundos.")
    else:
        filas = []
        for of in ofertas:
            pct, estado, coinc = calcular_encaje(of["Desc"], perfil_usuario)
            filas.append({
                "Fecha": of["Fecha"],
                "Encaje_Pct": pct,
                "Filtros": estado,
                "Puesto_y_Empresa": of["Puesto"],
                "Portal": of["Portal"],
                "Ir_a_Oferta": of["URL"]
            })
        df_res = pd.DataFrame(filas).sort_values(by=["Encaje_Pct", "Fecha"], ascending=[False, False])
        st.success(f"✅ Se han encontrado **{len(df_res)} vacantes reales activas** con fecha y enlace directo.")
        st.dataframe(
            df_res,
            column_config={
                "Encaje_Pct": st.column_config.ProgressColumn("Encaje CV (%)", format="%.1f%%", min_value=0, max_value=100),
                "Ir_a_Oferta": st.column_config.LinkColumn("Vacante Directa", display_text="👉 Ver Oferta y Postular")
            },
            hide_index=True,
            use_container_width=True
        )

st.divider()

# --- BLOQUE 3: EVALUADOR DE OFERTAS EN ESPAÑOL (INFOJOBS / ADECCO / LINKEDIN) ---
st.header("📋 3. Evaluar una Oferta en Español (Pega aquí el texto)")
texto_libre = st.text_area("Copia y pega los requisitos de cualquier oferta de InfoJobs, Adecco o LinkedIn para calcular tu % de encaje con tu CV:", height=110)
if st.button("Calcular Mi % de Encaje") and texto_libre.strip():
    pct_l, est_l, coinc_l = calcular_encaje(texto_libre, perfil_usuario)
    st.metric("Compatibilidad con tu CV", f"{pct_l}%")
    st.write(f"**Estado frente a tus filtros:** {est_l}")
    st.write(f"**Palabras clave coincidentes:** {', '.join(coinc_l) if coinc_l else 'Ninguna directa'}")
st.divider()
st.subheader("💬 Sugerencias y Apoyo al Proyecto")
url_gh = "https://github.com" + "/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues"
st.markdown(f"📩 **Contacto:** [nhemesysgonzalez@gmail.com](mailto:nhemesysgonzalez@gmail.com) | 💬 **[Comentarios y Sugerencias en GitHub](https://github.com/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues)**")
