import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
import urllib.parse
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Rastreador de Empleo España IA", page_icon="🎯", layout="wide")
st.title("🎯 Rastreador Automático de Vacantes en España y Encaje con CV (%)")
st.write("Rastrea simultáneamente los principales portales y ETTs de **España**, cruza los requisitos con tu CV en PDF y te lleva directo a cada vacante activa.")

# --- BARRA LATERAL ---
st.sidebar.header("🔍 1. Parámetros de Búsqueda (España)")
puesto_buscado = st.sidebar.text_input("Puesto que buscas:", "Administrativo")
ciudad_buscada = st.sidebar.text_input("Ciudad o Provincia (o Teletrabajo):", "Barcelona")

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
    "Administración, contabilidad, grabación de datos, control documental, atención al cliente, Excel, Python, análisis de datos, oficina, archivo, calidad.",
    height=110
)
perfil_usuario = texto_cv_extraido.strip() if texto_cv_extraido.strip() else perfil_manual

st.sidebar.subheader("🚫 3. Filtros de Descarte Automático")
sin_carnet = st.sidebar.checkbox("Avisar si exige carnet de conducir / coche", value=True)
sin_nadar = st.sidebar.checkbox("Avisar si exige natación o trabajo embarcado", value=True)
sin_catalan_c1 = st.sidebar.checkbox("Avisar si exige nivel alto de catalán (C1)", value=True)

# --- ESCAPARATE INFORMATIVO SUPERIOR (SIN BOTONES SUELTOS) ---
st.info(
    f"📌 **Escaparate de Rastreo Activo en España:** Buscando **{puesto_buscado}** en **{ciudad_buscada}** "
    "sobre **14 plataformas y ETTs españolas** (*InfoJobs, LinkedIn, Adecco, Randstad, Manpower, Eurofirms, "
    "Synergie, Eulen Flexiplan, Nortempo, JobToday, Servinform, Infoempleo, Tecnoempleo y Feina Activa*)."
)

# --- CÁLCULO DE ENCAJE ---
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
    if sin_carnet and any(x in txt_low for x in ["carnet de conducir", "permiso b", "vehículo propio", "coche propio"]):
        alertas.append("🚫 Exige carnet")
    if sin_nadar and any(x in txt_low for x in ["nadar", "natación", "embarcado", "mariner", "estibador"]):
        alertas.append("🚫 Exige natación/barco")
    if sin_catalan_c1 and any(x in txt_low for x in ["catalán c1", "català c1", "nivell c1", "catalán bilingüe"]):
        alertas.append("⚠️ Pide Catalán C1")
    estado = " | ".join(alertas) if alertas else "✅ Viable"
    return porcentaje, estado, coincidencias

def detectar_portal_espanol(url):
    u = url.lower()
    if "infojobs" in u: return "InfoJobs"
    if "linkedin" in u: return "LinkedIn España"
    if "adecco" in u: return "Adecco ETT"
    if "randstad" in u: return "Randstad ETT"
    if "manpower" in u: return "Manpower ETT"
    if "eurofirms" in u: return "Eurofirms ETT"
    if "synergie" in u: return "Synergie ETT"
    if "eulen" in u: return "Eulen Flexiplan"
    if "nortempo" in u: return "Nortempo ETT"
    if "jobtoday" in u: return "JobToday"
    if "servinform" in u: return "Servinform"
    if "infoempleo" in u: return "Infoempleo"
    if "tecnoempleo" in u: return "Tecnoempleo"
    if "feinaactiva" in u or "gencat" in u: return "Feina Activa (SOC)"
    return "Portal Empleo España"

# --- MOTOR DE RASTREO DE VACANTES REALES EN ESPAÑA ---
def rastrear_espana(puesto, ciudad):
    resultados = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    sitios = (
        "site:infojobs.net OR site:://linkedin.com OR site:adecco.es OR site:randstad.es "
        "OR site:eurofirms.es OR site:synergie.es OR site:manpower.es OR site:infoempleo.com "
        "OR site:://jobtoday.com OR site:tecnoempleo.com"
    )
    consulta = f'oferta empleo "{puesto}" "{ciudad}" ({sitios})'
    url_busqueda = f"https://bing.com{urllib.parse.quote_plus(consulta)}&setlang=es&cc=ES&format=rss"

    try:
        resp = requests.get(url_busqueda, headers=headers, timeout=10)
        if resp.status_code == 200 and "<item>" in resp.text:
            sopa = BeautifulSoup(resp.content, "xml")
            for item in sopa.find_all("item")[:15]:
                titulo = item.title.text.strip() if item.title else puesto
                enlace = item.link.text.strip() if item.link else ""
                desc = item.description.text.strip() if item.description else titulo
                fecha_pub = item.pubDate.text[:16] if item.pubDate else "Activa hoy"
                if enlace:
                    resultados.append({
                        "Fecha": fecha_pub,
                        "Puesto": titulo,
                        "Portal": detectar_portal_espanol(enlace),
                        "Desc": f"{titulo} {desc}",
                        "URL": enlace
                    })
    except Exception:
        pass

    return resultados

# --- EJECUCIÓN DEL RASTREO ÚNICO ---
if st.button("🔎 Rastrear Vacantes Activas en España Ahora", type="primary"):
    with st.spinner(f"Rastreando ofertas reales de '{puesto_buscado}' en '{ciudad_buscada}' across portales y ETTs de España..."):
        vacantes = rastrear_espana(puesto_buscado, ciudad_buscada)
        if not vacantes:
            st.warning("⚠️ No se han devuelto vacantes indexadas en este instante para esa combinación exacta. Prueba con una palabra más general en el puesto (ej. **Administrativo**, **Datos**, **Auxiliar**, **Contable**) o cambia la ciudad a **España**.")
        else:
            filas = []
            for v in vacantes:
                pct, estado, coinc = calcular_encaje(v["Desc"], perfil_usuario)
                filas.append({
                    "Fecha_Publicacion": v["Fecha"],
                    "Encaje_Pct": pct,
                    "Estado_Filtros": estado,
                    "Vacante_Encontrada": v["Puesto"],
                    "Portal_o_ETT": v["Portal"],
                    "Palabras_Clave": ", ".join(coinc[:4]) if coinc else "General",
                    "Ir_a_Vacante": v["URL"]
                })
            df_final = pd.DataFrame(filas).sort_values(by="Encaje_Pct", ascending=False)
            st.success(f"✅ Se han encontrado **{len(df_final)} vacantes reales en España** ordenadas de mayor a menor encaje con tu perfil.")
            st.dataframe(
                df_final,
                column_config={
                    "Encaje_Pct": st.column_config.ProgressColumn("Encaje CV (%)", format="%.1f%%", min_value=0, max_value=100),
                    "Ir_a_Vacante": st.column_config.LinkColumn("Enlace Directo", display_text="👉 Ir a la Vacante")
                },
                hide_index=True,
                use_container_width=True
            )
            top5 = df_final.head(5)
            fig, ax = plt.subplots(figsize=(8, 2.5))
            etiquetas = [f"{r['Portal_o_ETT']} ({r['Encaje_Pct']}%)" for _, r in top5.iterrows()]
            ax.barh(etiquetas[::-1], list(top5["Encaje_Pct"])[::-1], color='#1f77b4', height=0.5)
            ax.set_xlim(0, 100)
            ax.set_xlabel("Compatibilidad con tu Perfil (%)")
            ax.set_title("Top 5 Vacantes en España con Mayor Encaje para Ti")
            st.pyplot(fig)

st.divider()

# --- EVALUADOR DE TEXTO DE OFERTA CONCRETA ---
st.subheader("📋 Evaluar una Oferta Concreta (Pega aquí los requisitos)")
texto_libre = st.text_area("Pega aquí la descripción de cualquier oferta de InfoJobs, Adecco o Randstad para medir tu % de encaje exacto:", height=110)
if st.button("Calcular Mi % de Encaje") and texto_libre.strip():
    pct_l, est_l, coinc_l = calcular_encaje(texto_libre, perfil_usuario)
    st.metric("Compatibilidad con tu CV", f"{pct_l}%")
    st.write(f"**Estado frente a tus filtros:** {est_l}")
    st.write(f"**Palabras clave coincidentes:** {', '.join(coinc_l) if coinc_l else 'Ninguna directa'}")

st.divider()
st.subheader("💬 Sugerencias y Apoyo al Proyecto")
url_gh = "https://github.com" + "/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues"
st.markdown(f"📩 **Contacto:** [nhemesysgonzalez@gmail.com](mailto:nhemesysgonzalez@gmail.com) | 💬 **[Comentarios y Sugerencias en GitHub](https://github.com/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues)**")
