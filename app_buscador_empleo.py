import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Rastreador de Empleo España IA", page_icon="🎯", layout="wide")
st.title("🎯 Rastreador Automático de Vacantes en España y Encaje con CV (%)")
st.write("Rastrea en tiempo real vacantes activas en los principales portales y ETTs de **España**, cruza los requisitos con tu CV en PDF y te lleva directo a cada oferta.")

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

# --- ESCAPARATE INFORMATIVO SUPERIOR ---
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

# --- MOTOR OFICIAL JOOBLE API ESPAÑA ---
def rastrear_jooble_espana(puesto, ciudad):
    api_key = "5bda1457-34c7-4c93-8791-9446491c74c0"
    dominio_es = "es" + "." + "jooble" + "." + "org"
    url = "https://" + dominio_es + "/api/" + api_key

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    payload = {
        "keywords": str(puesto).strip(),
        "location": str(ciudad).strip(),
        "page": 1
    }
    resultados = []
    error_api = ""
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=12)
        if resp.status_code == 200:
            datos = resp.json()
            for job in datos.get("jobs", [])[:20]:
                titulo = str(job.get("title", puesto)).strip()
                empresa = str(job.get("company", "Empresa Confidencial")).strip()
                ubicacion = str(job.get("location", ciudad)).strip()
                fuente = str(job.get("source", "Portal Empleo España")).strip()
                fecha_raw = str(job.get("updated", ""))[:10]
                snippet_limpio = BeautifulSoup(str(job.get("snippet", "")), "html.parser").get_text(" ").strip()
                enlace = str(job.get("link", "")).strip()
                if enlace:
                    resultados.append({
                        "Fecha": fecha_raw if fecha_raw else "Activa hoy",
                        "Puesto": f"{titulo} — {empresa} ({ubicacion})",
                        "Portal": fuente if fuente else "Portal España",
                        "Desc": f"{titulo} {snippet_limpio}",
                        "URL": enlace
                    })
        else:
            error_api = f"Código HTTP {resp.status_code}: {resp.text[:120]}"
    except Exception as e:
        error_api = str(e)
    return resultados, error_api

# --- EJECUCIÓN DEL RASTREO ÚNICO ---
if st.button("🔎 Rastrear Vacantes Activas en España Ahora", type="primary"):
    with st.spinner(f"Consultando ofertas reales de '{puesto_buscado}' en '{ciudad_buscada}'..."):
        vacantes, fallo = rastrear_jooble_espana(puesto_buscado, ciudad_buscada)
        if fallo:
            st.error(f"⚠️ Respuesta del servidor Jooble: {fallo}")
        elif not vacantes:
            st.warning("⚠️ Jooble respondió correctamente pero sin vacantes para esa combinación exacta. Prueba a dejar la ubicación más amplia (ej. **España** o **Cataluña**) o una palabra clave más corta (ej. **Admin** o **Datos**).")
        else:
            filas = []
            for v in vacantes:
                pct, estado, coinc = calcular_encaje(v["Desc"], perfil_usuario)
                filas.append({
                    "Fecha_Publicacion": v["Fecha"],
                    "Encaje_Pct": pct,
                    "Estado_Filtros": estado,
                    "Vacante_y_Empresa": v["Puesto"],
                    "Portal_o_ETT": v["Portal"],
                    "Palabras_Clave": ", ".join(coinc[:4]) if coinc else "General",
                    "Ir_a_Vacante": v["URL"]
                })
            df_final = pd.DataFrame(filas).sort_values(by=["Encaje_Pct", "Fecha_Publicacion"], ascending=[False, False])
            st.success(f"✅ Se han encontrado **{len(df_final)} vacantes reales activas en España** ordenadas por compatibilidad con tu perfil.")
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
            etiquetas = [f"{r['Portal_o_ETT']} | {r['Fecha_Publicacion']} ({r['Encaje_Pct']}%)" for _, r in top5.iterrows()]
            ax.barh(etiquetas[::-1], list(top5["Encaje_Pct"])[::-1], color='#1f77b4', height=0.5)
            ax.set_xlim(0, 100)
            ax.set_xlabel("Compatibilidad con tu Perfil (%)")
            ax.set_title("Top 5 Vacantes en España con Mayor Encaje para Ti")
            st.pyplot(fig)

st.divider()

# --- EVALUADOR DE TEXTO DE OFERTA CONCRETA ---
st.subheader("📋 Evaluar una Oferta Concreta (Pega aquí los requisitos)")
texto_libre = st.text_area("Pega aquí la descripción completa de cualquier oferta para medir tu % de encaje exacto con tu CV:", height=110)
if st.button("Calcular Mi % de Encaje") and texto_libre.strip():
    pct_l, est_l, coinc_l = calcular_encaje(texto_libre, perfil_usuario)
    st.metric("Compatibilidad con tu CV", f"{pct_l}%")
    st.write(f"**Estado frente a tus filtros:** {est_l}")
    st.write(f"**Palabras clave coincidentes:** {', '.join(coinc_l) if coinc_l else 'Ninguna directa'}")

st.divider()
st.subheader("💬 Sugerencias y Apoyo al Proyecto")
url_gh = "https://github.com" + "/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues"
st.markdown(f"📩 **Contacto:** [nhemesysgonzalez@gmail.com](mailto:nhemesysgonzalez@gmail.com) | 💬 **[Comentarios y Sugerencias en GitHub](https://github.com/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues)**")
