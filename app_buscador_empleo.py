import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import urllib.parse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Rastreador de Empleo y Encaje IA", page_icon="🎯", layout="wide")
st.title("🎯 Buscador Inteligente de Empleo por Sector y Calculador de Encaje (%)")
st.subheader("Centraliza portales de empleo, ETTs, directorios portuarios/químicos y calcula tu compatibilidad real")
st.write("Herramienta abierta en **Python** diseñada para filtrar vacantes por sector, generar enlaces directos a las principales plataformas y ETTs de España y medir tu afinidad real frente a los requisitos de cada oferta.")

# --- BARRA LATERAL: SECTOR, PERFIL Y RESTRICCIONES ---
st.sidebar.header("🧭 1. Sector y Búsqueda")
sector_elegido = st.sidebar.selectbox(
    "Selecciona el ámbito o directorio:",
    (
        "Todos los Portales y ETTs (España)",
        "Sector Portuario y Economía Azul (Tarragona / Cataluña)",
        "Polo Químico y Laboratorios (AEQT / Calidad)",
        "100% Teletrabajo / Remoto (España)"
    )
)
puesto_buscado = st.sidebar.text_input("Puesto o palabra clave:", "Grabación de datos")
ciudad_buscada = st.sidebar.text_input("Ciudad o Provincia:", "Tarragona")

st.sidebar.header("👤 2. Tu Perfil y Condiciones")
perfil_usuario = st.sidebar.text_area(
    "Describe brevemente tus estudios, cursos y habilidades:",
    "Administración, contabilidad, grabación de datos, control documental, Excel, Python, análisis de datos, oficina, atención al detalle, laboratorio, calidad.",
    height=120
)

st.sidebar.subheader("🚫 Filtros Obligatorios (Descarte)")
sin_carnet = st.sidebar.checkbox("Descartar ofertas que exijan carnet de conducir / coche propio", value=True)
sin_nadar = st.sidebar.checkbox("Descartar ofertas embarcadas o que exijan natación", value=True)
sin_catalan_c1 = st.sidebar.checkbox("Avisar si exigen nivel alto de catalán (C1)", value=True)

# --- SECCIÓN 1: ENLACES DIRECTOS PRE-FILTRADOS POR SECTOR ---
st.header(f"🌐 1. Portales, ETTs y Directorios Activos — {sector_elegido}")
st.write("Haz clic en cualquiera de las plataformas oficiales para abrir la búsqueda ya filtrada y activar su campana de alerta:")

q_url = urllib.parse.quote_plus(puesto_buscado)
loc_url = urllib.parse.quote_plus(ciudad_buscada)

if sector_elegido == "Sector Portuario y Economía Azul (Tarragona / Cataluña)":
    portales = [
        ("Port de Tarragona (Empleo)", "https://porttarragona.cat"),
        ("APPORTT (Empresas Puerto)", "https://apportt.com"),
        ("Puertos del Estado (Convocatorias)", "https://puertos.es"),
        ("Cluster Acuiplus (Acuicultura)", "https://acuiplus.org"),
        ("BlueNetCat (Red Marítima)", "https://bluenetcat.cat"),
        ("Tarragona Impulsa (Bolsa)", "https://tarragona.cat"),
        ("InfoJobs (Logística/Puerto)", f"https://infojobs.net{q_url}+puerto&provinceIds=43"),
        ("LinkedIn (Economía Azul)", f"https://linkedin.com{q_url}+portuario&location={loc_url}")
    ]
elif sector_elegido == "Polo Químico y Laboratorios (AEQT / Calidad)":
    portales = [
        ("AEQT (Química Tarragona)", "https://aeqt.com"),
        ("InfoJobs (Química/Laboratorio)", f"https://infojobs.net{q_url}+laboratorio&provinceIds=43"),
        ("LinkedIn (Calidad/Lab)", f"https://linkedin.com{q_url}+laboratorio&location={loc_url}"),
        ("SGS España (Empleo)", "https://sgs.com"),
        ("Applus+ (Ofertas)", "https://applus.com"),
        ("Eurofins (Carreras)", "https://eurofins.com"),
        ("Indeed (Química/Control)", f"https://indeed.com{q_url}+quimica&l={loc_url}"),
        ("Feina Activa (SOC Cataluña)", f"https://gencat.cat{q_url}")
    ]
elif sector_elegido == "100% Teletrabajo / Remoto (España)":
    portales = [
        ("LinkedIn (100% Remoto)", f"https://linkedin.com{q_url}&location=Espa%C3%B1a&f_WT=2"),
        ("InfoJobs (Teletrabajo)", f"https://infojobs.net{q_url}&teleworkingIds=2"),
        ("Indeed (Remoto España)", f"https://indeed.com{q_url}&l=Teletrabajo"),
        ("Tecnoempleo (Remoto TIC/Datos)", f"https://tecnoempleo.com{q_url}&en_remoto=1"),
        ("Servinform (BPO / Datos)", "https://servinform.es"),
        ("Randstad (Teletrabajo)", f"https://randstad.es{q_url}&l=Teletrabajo"),
        ("Adecco (Remoto)", f"https://adecco.es{q_url}&l=Teletrabajo"),
        ("JobToday (Contratación Rápida)", "https://jobtoday.com")
    ]
else:
    portales = [
        ("InfoJobs", f"https://infojobs.net{q_url}&provinceIds=43" if "tarragona" in ciudad_buscada.lower() else f"https://infojobs.net{q_url}"),
        ("Feina Activa (SOC Cataluña)", f"https://gencat.cat{q_url}"),
        ("LinkedIn Empleos", f"https://linkedin.com{q_url}&location={loc_url}"),
        ("Indeed España", f"https://indeed.com{q_url}&l={loc_url}"),
        ("JobToday España", "https://jobtoday.com"),
        ("Servinform (Grabación Datos)", "https://servinform.es"),
        ("Randstad España", f"https://randstad.es{q_url}&l={loc_url}"),
        ("Adecco España", f"https://adecco.es{q_url}&l={loc_url}"),
        ("Manpower España", f"https://manpower.es{q_url}&l={loc_url}"),
        ("Eurofirms (ETT)", f"https://eurofirms.es{q_url}&l={loc_url}"),
        ("Synergie España (ETT)", f"https://synergie.es{q_url}&l={loc_url}"),
        ("Eulen Flexiplan (ETT)", "https://eulen.com"),
        ("Nortempo (ETT)", "https://nortempo.com"),
        ("Jooble España (Agregador)", f"https://jooble.org{q_url.replace('+', '-')}/{loc_url.replace('+', '-')}"),
        ("Tecnoempleo (TIC / Datos)", f"https://tecnoempleo.com{q_url}&pr={loc_url}"),
        ("Tarragona Impulsa (Bolsa)", "https://tarragona.cat")
    ]

for i in range(0, len(portales), 4):
    cols_fila = st.columns(4)
    for idx, (nombre_p, enlace_p) in enumerate(portales[i:i+4]):
        cols_fila[idx].link_button(f"🔎 {nombre_p}", enlace_p, use_container_width=True)

st.divider()

# --- FUNCIÓN DE ANÁLISIS DE ENCAJE Y RESTRICCIONES ---
def evaluar_oferta(texto_oferta, texto_perfil):
    vectorizador = TfidfVectorizer(stop_words=None)
    matriz = vectorizador.fit_transform([texto_perfil.lower(), texto_oferta.lower()])
    similitud_cos = float(cosine_similarity(matriz[0:1], matriz[1:2]))
    
    palabras_perfil = set([p.strip(".,;:()") for p in texto_perfil.lower().split() if len(p) > 3])
    palabras_oferta = set([p.strip(".,;:()") for p in texto_oferta.lower().split() if len(p) > 3])
    coincidencias = sorted(list(palabras_perfil.intersection(palabras_oferta)))
    faltantes = sorted(list(palabras_oferta - palabras_perfil))[:8]
    
    ratio_palabras = len(coincidencias) / max(1, min(len(palabras_perfil), len(palabras_oferta)))
    porcentaje = round(min(100.0, (similitud_cos * 55 + ratio_palabras * 45) * 1.45), 1)
    
    alertas = []
    txt_low = texto_oferta.lower()
    if sin_carnet and any(x in txt_low for x in ["carnet de conducir", "permiso b", "vehículo propio", "coche propio"]):
        alertas.append("🚫 Exige carnet de conducir / vehículo")
    if sin_nadar and any(x in txt_low for x in ["nadar", "natación", "embarcado", "mariner", "estibador"]):
        alertas.append("🚫 Exige natación o trabajo embarcado")
    if sin_catalan_c1 and any(x in txt_low for x in ["catalán c1", "català c1", "nivell c1", "catalán bilingüe"]):
        alertas.append("⚠️ Pide nivel alto de catalán (C1)")
        
    return porcentaje, coincidencias, faltantes, alertas

# --- SECCIÓN 2: ANALIZADOR DE ENCAJE POR OFERTA ---
st.header("📊 2. Calculador de Porcentaje de Encaje (% Match)")
modo_analisis = st.radio(
    "Elige cómo evaluar las vacantes:",
    ("Evaluar una oferta concreta (Pegar texto)", "Comparar varias ofertas a la vez (Subir CSV / Excel)")
)

if modo_analisis == "Evaluar una oferta concreta (Pegar texto)":
    oferta_ejemplo = (
        "Se precisa Auxiliar Administrativo / Grabador de Datos para empresa logística en Tarragona. "
        "Funciones: grabación de datos, gestión documental de expedientes, archivo digital, uso avanzado de Excel y control de calidad. "
        "Trabajo en oficina, jornada completa. Se valora formación en administración o contabilidad."
    )
    texto_vacante = st.text_area("Pega aquí la descripción y requisitos de la oferta que encontraste:", oferta_ejemplo, height=140)
    
    if st.button("🚀 Calcular Mi Porcentaje de Encaje"):
        pct, coinc, falt, alertas = evaluar_oferta(texto_vacante, perfil_usuario)
        
        if alertas:
            for al in alertas:
                st.error(al)
        else:
            st.success("✅ La oferta cumple todas tus condiciones personales (sin barreras detectadas).")
            
