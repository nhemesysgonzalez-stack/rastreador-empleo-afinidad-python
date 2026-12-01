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

st.set_page_config(page_title="Rastreador Automático de Empleo IA", page_icon="🎯", layout="wide")
st.title("🎯 Rastreador Automático de Vacantes y Calculador de Encaje (%)")
st.subheader("Extrae vacantes reales con fecha de publicación, cruza los requisitos con tu CV y te lleva directo a la oferta")
st.write("Introduce el puesto, ciudad o modalidad remota y sube tu CV en PDF. El motor en **Python** consulta ofertas reales abiertas, ordena por fecha y afinidad y te entrega el enlace directo.")

st.sidebar.header("🔍 1. Qué Vacante Buscas")
puesto_buscado = st.sidebar.text_input("Puesto o palabra clave (ej. Data, Admin, Python):", "Data")
ciudad_buscada = st.sidebar.text_input("Ciudad / País (ej. Tarragona, Spain, Remote):", "Spain")

st.sidebar.header("📄 2. Tu Currículum (PDF o Texto)")
cv_pdf = st.sidebar.file_uploader("Sube tu CV en PDF (Opcional):", type=["pdf"])
texto_cv_extraido = ""
if cv_pdf is not None:
    lector = PdfReader(cv_pdf)
    for pagina in lector.pages:
        texto_cv_extraido += (pagina.extract_text() or "") + " "
    st.sidebar.success("✅ CV en PDF cargado y leído.")

perfil_manual = st.sidebar.text_area(
    "O describe tus estudios, cursos y habilidades:",
    "Administración, contabilidad, grabación de datos, control documental, Excel, Python, análisis de datos, oficina, calidad, data, admin.",
    height=100
)
perfil_usuario = texto_cv_extraido.strip() if texto_cv_extraido.strip() else perfil_manual

st.sidebar.subheader("🚫 3. Filtros de Descarte Automático")
sin_carnet = st.sidebar.checkbox("Descartar si exige carnet de conducir / coche", value=True)
sin_nadar = st.sidebar.checkbox("Descartar si exige natación o trabajo embarcado", value=True)
sin_catalan_c1 = st.sidebar.checkbox("Avisar si exige nivel alto de catalán (C1)", value=True)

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

def rastrear_vacantes_reales(puesto, ciudad):
    resultados = []
    q_low = puesto.lower().strip()
    c_low = ciudad.lower().strip()
    try:
        r_arb = requests.get("https://arbeitnow.com", timeout=8)
        if r_arb.status_code == 200:
            for job in r_arb.json().get("data", []):
                titulo = str(job.get("title", ""))
                ubicacion = str(job.get("location", ""))
                desc_limpia = BeautifulSoup(str(job.get("description", "")), "html.parser").get_text(" ")
                texto_completo = f"{titulo} {ubicacion} {desc_limpia}".lower()
                if q_low in texto_completo or any(pal in texto_completo for pal in q_low.split() if len(pal) > 3):
                    if c_low in texto_completo or "spain" in texto_completo or "remote" in texto_completo or c_low in ["espana", "españa", "remoto"]:
                        ts = job.get("created_at", 0)
                        fecha_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else "Reciente"
                        resultados.append({"Fecha": fecha_str, "Puesto": f"{titulo} — {job.get('company_name')} ({ubicacion})", "Portal": "Arbeitnow", "Desc": f"{titulo} {desc_limpia[:600]}", "URL": job.get("url")})
    except Exception:
        pass
    try:
        r_rem = requests.get(f"https://remotive.com{urllib.parse.quote_plus(puesto)}", timeout=8)
        if r_rem.status_code == 200:
            for j in r_rem.json().get("jobs", [])[:12]:
                desc_limpia = BeautifulSoup(j.get("description", ""), "html.parser").get_text(" ")[:600]
                resultados.append({"Fecha": str(j.get("publication_date", ""))[:10] or "Reciente", "Puesto": f"{j.get('title')} — {j.get('company_name')} ({j.get('candidate_required_location', 'Remoto')})", "Portal": "Remotive", "Desc": f"{j.get('title')} {desc_limpia}", "URL": j.get("url")})
    except Exception:
        pass
    try:
        r_muse = requests.get(f"https://themuse.com{urllib.parse.quote_plus(ciudad)}&page=1", timeout=8)
        if r_muse.status_code == 200:
            for m in r_muse.json().get("results", [])[:10]:
                titulo_m = str(m.get("name", ""))
                desc_m = BeautifulSoup(str(m.get("contents", "")), "html.parser").get_text(" ")[:600]
                if q_low in f"{titulo_m} {desc_m}".lower() or len(resultados) < 3:
                    resultados.append({"Fecha": str(m.get("publication_date", ""))[:10] or "Reciente", "Puesto": f"{titulo_m} — {m.get('company', {}).get('name', 'Empresa')}", "Portal": "The Muse", "Desc": f"{titulo_m} {desc_m}", "URL": m.get("refs", {}).get("landing_page", "")})
    except Exception:
        pass
    return resultados

st.header(f"🚀 Vacantes Reales Encontradas para: '{puesto_buscado}' ({ciudad_buscada})")
if st.button("🔎 Rastrear Vacantes Reales Ahora (Con Fecha y Enlace Directo)", type="primary"):
    ofertas_encontradas = rastrear_vacantes_reales(puesto_buscado, ciudad_buscada)
    if not ofertas_encontradas:
        st.warning("⚠️ No se encontraron vacantes abiertas con esa palabra exacta hoy. Prueba con palabras más amplias como **Data**, **Admin**, **Python** o **Support**.")
    else:
        tabla_evaluada = []
        for of in ofertas_encontradas:
            pct, estado, coinc = calcular_encaje(of["Desc"], perfil_usuario)
            tabla_evaluada.append({"Fecha": of["Fecha"], "Encaje_Pct": pct, "Estado_Filtros": estado, "Puesto_y_Empresa": of["Puesto"], "Portal": of["Portal"], "Palabras_Clave": ", ".join(coinc[:4]) if coinc else "General", "Ir_a_Oferta": of["URL"]})
        df_resultados = pd.DataFrame(tabla_evaluada).sort_values(by=["Encaje_Pct", "Fecha"], ascending=[False, False])
        st.success(f"✅ Se han encontrado **{len(df_resultados)} vacantes reales activas** con enlace directo a la oferta.")
        st.dataframe(
            df_resultados,
            column_config={
                "Encaje_Pct": st.column_config.ProgressColumn("Encaje CV (%)", format="%.1f%%", min_value=0, max_value=100),
                "Ir_a_Oferta": st.column_config.LinkColumn("Vacante Directa", display_text="👉 Ver Oferta y Postular")
            },
            hide_index=True,
            use_container_width=True
        )
        top5 = df_resultados.head(5)
        fig, ax = plt.subplots(figsize=(8, 2.5))
        etiquetas = [f"{r['Portal']} | {r['Fecha']} ({r['Encaje_Pct']}%)" for _, r in top5.iterrows()]
        ax.barh(etiquetas[::-1], list(top5["Encaje_Pct"])[::-1], color='#1f77b4', height=0.5)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Compatibilidad con tu Perfil (%)")
        ax.set_title("Top 5 Ofertas Reales con Mayor Encaje")
        st.pyplot(fig)

st.divider()
st.subheader("📋 Evaluar una Oferta de InfoJobs, Adecco o LinkedIn")
st.write("Copia aquí el texto de cualquier oferta que veas en InfoJobs o Adecco para calcular tu % de encaje exacto y detectar requisitos ocultos:")
texto_libre = st.text_area("Pega aquí la descripción y requisitos de la oferta:", height=110)
if st.button("Analizar Oferta Pegada") and texto_libre.strip():
    pct_l, est_l, coinc_l = calcular_encaje(texto_libre, perfil_usuario)
    st.metric("Encaje Exacto con tu CV", f"{pct_l}%")
    st.write(f"**Estado frente a tus filtros:** {est_l}")
    st.write(f"**Palabras clave de tu CV detectadas:** {', '.join(coinc_l) if coinc_l else 'Ninguna directa'}")

st.divider()
st.subheader("💬 Sugerencias y Apoyo al Proyecto")
url_gh = "https://github.com" + "/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues"
st.markdown(f"📩 **Contacto:** [nhemesysgonzalez@gmail.com](mailto:nhemesysgonzalez@gmail.com) | 💬 **[Comentarios y Sugerencias en GitHub](https://github.com/nhemesysgonzalez-stack/rastreador-empleo-afinidad-python/issues)**")
