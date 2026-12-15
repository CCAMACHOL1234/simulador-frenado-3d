"""
app.py — Laboratorio virtual: frenado de un vehículo en una pista con pendiente.

Proyecto final de Dinámica · Ingeniería Civil · Universidad Nacional de Colombia.

Ejecutar:   streamlit run app.py
(o con iniciar_simulador.bat en Windows)

Arquitectura
------------
* fisica.py      → modelo matemático (única fuente de verdad) y geometría de la maqueta.
* graficas.py    → figuras Plotly del análisis de variables.
* escena3d.html  → maqueta 3D (Three.js) con las gráficas x(t), v(t), a(t) sincronizadas.
                   Recibe las muestras t, x, v, a calculadas en Python y solo las reproduce.
* experimental.py→ lectura de CSV y comparación con ensayos (se conserva para ampliaciones
                   futuras y para las pruebas; no se muestra en esta versión de la interfaz).
"""

from __future__ import annotations

import base64
import importlib
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import fisica
import graficas

# Streamlit Cloud puede conservar en memoria la versión anterior de estos módulos
# después de actualizar el repositorio. Si falta algo de la versión actual, se recargan.
if not hasattr(fisica, "ANGULOS_MAQUETA") or not hasattr(graficas, "distancia_vs_velocidad"):
    fisica = importlib.reload(fisica)
    graficas = importlib.reload(graficas)

RAIZ = Path(__file__).parent

st.set_page_config(
    page_title="Simulador de frenado en pendiente 3D",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Valores predeterminados de los controles
# ---------------------------------------------------------------------------
MODO_REPOSO = "Soltar desde el reposo"
MODO_V0 = "Iniciar en la zona de frenado"
MODOS = [MODO_REPOSO, MODO_V0]

S_MIN = 0.05                                                   # m
S_MAX = round(fisica.L_ACEL - fisica.LARGO_CARRO / 2.0, 2)      # cola del carrito en el extremo superior

DEFAULTS = {
    "theta": 5.0,
    "mu": 0.30,
    "masa_g": 350,
    "modo": MODO_V0,
    "v0": 1.00,
    "s_suelta": 0.50,
    "usar_B": False,
    "Fb": 1.00,
}

for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
st.session_state.setdefault("nonce", 0)


def poner(clave, valor):
    st.session_state[clave] = valor


def restaurar():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    for k in ("w_v0", "w_s"):
        st.session_state.pop(k, None)


def copiar(origen, destino):
    """Guarda el valor de un control que solo se muestra en uno de los modos.

    Streamlit borra el estado de un control con clave cuando deja de dibujarse;
    por eso el valor se conserva en una clave aparte (v0 / s_suelta).
    """
    st.session_state[destino] = st.session_state[origen]


def soltar_arriba():
    st.session_state.s_suelta = S_MAX
    st.session_state.w_s = S_MAX


def simular_otra_vez():
    st.session_state.nonce += 1
    st.session_state.autoplay = True


def coma(texto: str) -> str:
    """Cambia el punto decimal por coma en los mensajes del modelo."""
    return re.sub(r"(?<=\d)\.(?=\d)", ",", texto)


def f(v, d=3, unidad=""):
    """Formato numérico con coma decimal."""
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "—"
    s = f"{v:.{d}f}".replace(".", ",").replace("-", "−")
    return f"{s} {unidad}".strip()


# ---------------------------------------------------------------------------
# Estilos (mismos colores de la versión anterior)
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
  .block-container{padding-top:3.2rem;padding-bottom:2rem;max-width:1700px}
  [data-testid="stSidebar"]{background:#0b2545}
  [data-testid="stSidebar"] *{color:#e8eef7}
  [data-testid="stSidebar"] .stSlider [data-baseweb="slider"] div[role="slider"]{background:#8db3e2;border-color:#8db3e2}
  [data-testid="stSidebar"] button{background:#13315c;border:1px solid #2c4d7a}
  [data-testid="stSidebar"] button:hover{border-color:#8db3e2;background:#1b3f72}
  [data-testid="stSidebar"] [data-testid="stExpander"]{background:#0f2e55;border-color:#2c4d7a}
  [data-testid="stSidebar"] input{color:#0b2545!important}
  [data-testid="stSidebar"] .stButton button{padding:.25rem .3rem;min-height:2.2rem}
  [data-testid="stSidebar"] .stButton button p{font-size:.86rem;white-space:nowrap}
  [data-testid="stSidebar"] h3{font-size:.95rem;letter-spacing:.06em;text-transform:uppercase;color:#8db3e2!important;margin:.6rem 0 .2rem}
  .encabezado{background:linear-gradient(110deg,#0b2545 0%,#13315c 60%,#1f6fd1 130%);color:#fff;padding:16px 22px;border-radius:12px;margin-bottom:12px}
  .encabezado .sup{font-size:.72rem;letter-spacing:.22em;color:#8db3e2;text-transform:uppercase;font-weight:600}
  .encabezado h1{font-size:1.55rem;margin:.15rem 0 .1rem;color:#fff;padding:0}
  .encabezado .sub{font-size:.88rem;color:#cfdcf0}
  .tarjetas{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
  .tarjeta{background:#fff;border:1px solid #d6dfeb;border-top:3px solid #1f6fd1;border-radius:9px;padding:8px 11px;min-width:0}
  .tarjeta.ancha{grid-column:1 / -1}
  .tarjeta .et{font-size:.7rem;color:#5f6b7a;text-transform:uppercase;letter-spacing:.03em;line-height:1.25;min-height:1.8em}
  .tarjeta .va{font-size:1.18rem;font-weight:700;color:#0b2545;font-variant-numeric:tabular-nums;white-space:nowrap}
  .tarjeta .no{font-size:.7rem;color:#5f6b7a}
  .estado{border-radius:11px;padding:12px 14px;color:#fff;margin-bottom:9px}
  .estado .t1{font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;opacity:.85}
  .estado .t2{font-size:1.15rem;font-weight:800;margin:.1rem 0}
  .estado .t3{font-size:.82rem;opacity:.95;line-height:1.35}
  .nota{font-size:.78rem;color:#5f6b7a}
  .posicion{font-size:.78rem;color:#13315c;background:#e6edf6;border-radius:8px;padding:7px 10px;margin-top:8px;line-height:1.4}
  .subt{font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#13315c;margin:10px 0 6px}
  div[data-testid="stTabs"] button p{font-weight:600;font-size:.98rem}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# A. PANEL LATERAL — CUATRO SECCIONES DE CONTROL
# ---------------------------------------------------------------------------
sb = st.sidebar
sb.markdown("## ⚙️ Controles del experimento")

# --- 1. Inclinación ---------------------------------------------------------
sb.markdown("### 1 · Inclinación de la carretera")
sb.slider("Ángulo θ (°)", 0.0, 20.0, step=0.5, key="theta", format="%.1f")
cols = sb.columns(len(fisica.ANGULOS_MAQUETA))
for c, ang in zip(cols, fisica.ANGULOS_MAQUETA):
    c.button(f"{ang:g}°", on_click=poner, args=("theta", float(ang)), width="stretch",
             help="Ángulo de la maqueta física")
theta = float(st.session_state.theta)
desnivel_cm = fisica.L_TOTAL * math.sin(math.radians(theta)) * 100
sb.caption(
    f"Pendiente p = 100·tan θ = **{f(fisica.pendiente_porcentaje(theta), 2)} %**  \n"
    f"Desnivel entre extremos Δh = {f(fisica.L_TOTAL, 2)} m · sen θ = **{f(desnivel_cm, 1)} cm**"
    + ("  \n⭐ Ángulo de la maqueta física" if theta in fisica.ANGULOS_MAQUETA else "")
)

# --- Modelo avanzado (se lee antes para decidir qué mostrar) -----------------
usar_B = bool(st.session_state.usar_B)
modelo = "B" if usar_B else "A"

# --- 2. Coeficiente efectivo de fricción -------------------------------------
sb.markdown("### 2 · Coeficiente efectivo de fricción")
sb.slider("μef", 0.05, 0.90, step=0.01, key="mu", format="%.2f", disabled=usar_B)
c1, c2, c3 = sb.columns(3)
c1.button("Baja", on_click=poner, args=("mu", 0.15), width="stretch", help="μef = 0,15", disabled=usar_B)
c2.button("Media", on_click=poner, args=("mu", 0.30), width="stretch", help="μef = 0,30", disabled=usar_B)
c3.button("Alta", on_click=poner, args=("mu", 0.60), width="stretch", help="μef = 0,60", disabled=usar_B)
if usar_B:
    sb.caption("Desactivado: está activo el **modelo avanzado** (Fb constante).")
else:
    sb.caption("Fb = μef·N. Valores de referencia teóricos (0,15 · 0,30 · 0,60), sin calibrar con la maqueta.")

# --- 3. Masa ----------------------------------------------------------------
sb.markdown("### 3 · Masa del vehículo")
sb.slider("Masa m (g)", 20, 2000, step=10, key="masa_g")
masa = st.session_state.masa_g / 1000.0
sb.caption(f"m = **{f(masa, 3)} kg** · Peso W = m·g = **{f(masa * fisica.G, 3)} N**")

# --- 4. Condición inicial ----------------------------------------------------
sb.markdown("### 4 · Condiciones iniciales")
sb.radio("Condición inicial", MODOS, key="modo", label_visibility="collapsed")
modo = "reposo" if st.session_state.modo == MODO_REPOSO else "v0"
if modo == "reposo":
    st.session_state.s_suelta = min(max(float(st.session_state.s_suelta), S_MIN), S_MAX)
    if "w_s" not in st.session_state:
        st.session_state.w_s = st.session_state.s_suelta
    sb.slider("Distancia de liberación antes de la zona de frenado s (m)", S_MIN, S_MAX, step=0.01,
              key="w_s", format="%.2f", on_change=copiar, args=("w_s", "s_suelta"))
    sb.button("⤒ Soltar desde la parte superior", on_click=soltar_arriba, width="stretch")
    s_act = float(st.session_state.s_suelta)
    a1 = fisica.aceleracion_libre(fisica.Parametros(theta_deg=theta, mu_r=0.0))
    v_ent = fisica.velocidad_tras_recorrido(0.0, a1, s_act) if a1 > 0 else 0.0
    sb.caption(f"Se libera en x = **{f(fisica.L_ACEL - s_act, 2)} m** desde el extremo superior.  \n"
               f"Velocidad calculada al entrar a la zona de frenado: v = √(2·g·sen θ·s) = **{f(v_ent, 3)} m/s**")
else:
    if "w_v0" not in st.session_state:
        st.session_state.w_v0 = st.session_state.v0
    sb.slider("Velocidad al iniciar el frenado v₀ (m/s)", 0.0, 3.0, step=0.01, key="w_v0", format="%.2f",
              on_change=copiar, args=("w_v0", "v0"))
    sb.caption("El vehículo comienza en el inicio de la zona de frenado.")

# --- Modelo avanzado ---------------------------------------------------------
with sb.expander("Modelo avanzado de frenado", expanded=False):
    st.checkbox("Usar fuerza resistente constante Fb", key="usar_B",
                help="a = g·sen θ − Fb/m. Permite estudiar cómo influye la masa cuando Fb no depende de N.")
    st.slider("Fuerza resistente Fb (N)", 0.0, 5.0, step=0.01, key="Fb", format="%.2f",
              disabled=not st.session_state.usar_B)
    st.caption("Modelo principal: Fb = μef·N. Con Fb constante, la aceleración sí depende de la masa.")

sb.markdown("---")
c1, c2 = sb.columns(2)
c1.button("↺ Restaurar", on_click=restaurar, width="stretch")
c2.button("↻ Simular nuevamente", on_click=simular_otra_vez, width="stretch", type="primary")

# ---------------------------------------------------------------------------
# Cálculo (Python = fuente de verdad). Rodadura y tiempo de reacción fijos en 0.
# ---------------------------------------------------------------------------
P = fisica.Parametros(
    theta_deg=theta, masa=masa, modelo=modelo,
    mu_ef=float(st.session_state.mu), Fb=float(st.session_state.Fb), mu_r=0.0,
    modo=modo, v0=float(st.session_state.v0), s_suelta=float(st.session_state.s_suelta),
    t_reaccion=0.0,
)
R = fisica.simular(P)
if not R.valido:
    st.error("Parámetros inválidos: " + " ".join(R.errores))
    st.stop()
FZ = R.fuerzas


# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.markdown(
    """
<div class="encabezado">
  <div class="sup">Universidad Nacional de Colombia · Dinámica · Ingeniería Civil</div>
  <h1>Simulación y análisis dinámico del frenado de un vehículo en carreteras con pendiente</h1>
  <div class="sub">Laboratorio virtual 3D · Segunda ley de Newton · a = g (sen θ − μef cos θ) · d<sub>f</sub> = v₀² / (2|a|)</div>
</div>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Escena 3D
# ---------------------------------------------------------------------------
def datos_escena(res: fisica.Resultado) -> dict:
    p = res.params

    def lst(a, d=6):
        return [round(float(v), d) for v in a]

    def fin(v):
        return None if v is None or not math.isfinite(v) else float(v)

    return {
        "theta_deg": p.theta_deg,
        "pendiente_pct": fisica.pendiente_porcentaje(p.theta_deg),
        "masa": p.masa, "modelo": p.modelo, "g": p.g,
        "geo": {
            "L_total": p.L_total, "ancho": fisica.ANCHO_PISTA, "L_fren": p.L_fren, "L_seg": p.L_seg,
            "largo_carro": p.largo_carro, "espesor_tope": p.espesor_tope,
            "x_ini_fren": p.x_ini_fren, "x_fin_fren": p.x_fin_fren, "x_max": p.x_max,
        },
        "fuerzas": {
            "peso": FZ["peso"], "normal": FZ["normal"], "par": FZ["peso_paralelo"],
            "perp": FZ["peso_perpendicular"], "Fb": FZ["fuerza_frenado"], "Frod": FZ["fuerza_rodadura"],
        },
        "tray": {"t": lst(res.t), "x": lst(res.x), "v": lst(res.v), "a": lst(res.a),
                 "fase": [int(v) for v in res.fase], "F": lst(res.F_res)},
        "eventos": {
            "x_inicio": res.x_inicio, "t_ini_fren": fin(res.t_ini_fren), "t_det": fin(res.t_detencion),
            "x_det": fin(res.x_detencion) if res.resultado == fisica.RES_DETENIDO else None,
            "d_real": fin(res.d_frenado_real), "d_f_teo": fin(res.d_f_teorico), "t_tope": fin(res.t_tope),
        },
        "resultado": res.resultado,
        "mensaje": coma(res.mensaje),
        "nonce": st.session_state.nonce,
        "autoplay": bool(st.session_state.pop("autoplay", False)),
    }


def mostrar_html(html: str, alto: int) -> None:
    """Inserta la escena 3D. Usa st.iframe (Streamlit reciente) o components.html."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=alto)
    else:
        components.html(html, height=alto, scrolling=False)


@st.cache_data(show_spinner=False)
def _leer_plantilla(mtime: float) -> str:  # mtime forma parte de la clave de caché
    return (RAIZ / "escena3d.html").read_text(encoding="utf-8")


def plantilla_html() -> str:
    """Lee escena3d.html (se vuelve a leer si el archivo cambia)."""
    return _leer_plantilla((RAIZ / "escena3d.html").stat().st_mtime)


# Estados: verde = se detiene; amarillo = necesita más distancia; rojo = resistencia insuficiente.
COLOR_RES = {
    fisica.RES_DETENIDO: ("#2e9d5b", "#ffffff"), fisica.RES_EXCEDE: ("#f2b705", "#0b2545"),
    fisica.RES_INSUFICIENTE: ("#d63a3a", "#ffffff"), fisica.RES_SIN_MOVIMIENTO: ("#5f6b7a", "#ffffff"),
}
TITULO_RES = {
    fisica.RES_DETENIDO: "Se detiene dentro de la zona de frenado",
    fisica.RES_EXCEDE: "Desacelera, pero necesita más distancia",
    fisica.RES_INSUFICIENTE: "Resistencia insuficiente: no desacelera",
    fisica.RES_SIN_MOVIMIENTO: "Sin movimiento",
}
# Colores de las fuerzas: los mismos de la escena 3D
CF = {"peso": "#c0392b", "normal": "#1f6fd1", "par": "#e07a73", "freno": "#ef7d1a", "neta": "#7d3c98",
      "acel": "#16a085", "cin": "#0b2545"}


def tarjeta(et, va, no="", color=None, ancha=False):
    estilo = f' style="border-top-color:{color}"' if color else ""
    cls = "tarjeta ancha" if ancha else "tarjeta"
    return f'<div class="{cls}"{estilo}><div class="et">{et}</div><div class="va">{va}</div><div class="no">{no}</div></div>'


def panel_resultados():
    fondo, texto = COLOR_RES[R.resultado]
    st.markdown(
        f'<div class="estado" style="background:{fondo};color:{texto}">'
        f'<div class="t1">Estado del experimento</div><div class="t2">{TITULO_RES[R.resultado]}</div>'
        f'<div class="t3">{coma(R.mensaje)}</div></div>', unsafe_allow_html=True)
    for adv in R.advertencias:
        if not adv.startswith("Condición (12)"):          # ya lo dice el estado
            st.caption("⚠️ " + coma(adv))

    t_f, d_f = R.t_f_teorico, R.d_f_teorico
    st.markdown('<div class="subt">Movimiento durante el frenado</div>', unsafe_allow_html=True)
    if R.resultado == fisica.RES_DETENIDO:
        et_d, no_d = "Distancia de frenado d_f", f"v₀²/(2|a|) · usa {f(R.d_frenado_real / P.L_fren * 100, 0)} % de {f(P.L_fren, 2)} m"
    elif R.resultado == fisica.RES_EXCEDE:
        et_d, no_d = "d_f teórica necesaria", f"con resistencia constante · supera los {f(P.L_fren, 2)} m disponibles"
    else:
        et_d, no_d = "Distancia de frenado d_f", "no existe: a ≥ 0"
    cards = [
        tarjeta("Velocidad al iniciar el frenado", f(R.v_entrada, 3, "m/s"),
                "dada" if modo == "v0" else "calculada: v = √(2·a·s)", CF["cin"]),
        tarjeta("Aceleración en el frenado", f(R.a_frenado, 3, "m/s²"),
                "negativa = desacelera" if R.a_frenado < 0 else "no desacelera", CF["acel"]),
        tarjeta("Tiempo de frenado t_f", f(t_f, 3, "s") if math.isfinite(t_f) else "∞ · no se detiene",
                "t_f = v₀/|a|", CF["cin"]),
        tarjeta(et_d, f(d_f, 3, "m") if math.isfinite(d_f) else "∞ · no se detiene", no_d,
                {fisica.RES_DETENIDO: "#2e9d5b", fisica.RES_EXCEDE: "#f2b705"}.get(R.resultado, "#d63a3a")),
    ]
    st.markdown('<div class="tarjetas">' + "".join(cards) + "</div>", unsafe_allow_html=True)

    # Posición absoluta (desde el extremo superior) ≠ distancia recorrida en el frenado
    if R.resultado == fisica.RES_DETENIDO:
        txt = (f"📍 <b>Posición de detención</b> sobre la pista: x = {f(R.x_detencion, 3)} m (medida desde el extremo superior).<br>"
               f"📏 <b>Distancia de frenado</b>: d_f = x − {f(P.x_ini_fren, 2)} m = {f(R.d_frenado_real, 3)} m "
               "(medida desde el inicio de la zona de frenado).")
    elif R.t_tope is not None:
        txt = (f"📍 El vehículo sale de la zona de frenado (x = {f(P.x_fin_fren, 2)} m) y su frente alcanza el tope "
               f"(x = {f(P.x_max, 2)} m) a {f(R.v_tope, 3)} m/s. El choque no se modela.")
    else:
        txt = f"📍 El vehículo permanece en x = {f(R.x_final, 3)} m (medida desde el extremo superior)."
    st.markdown(f'<div class="posicion">{txt}</div>', unsafe_allow_html=True)

    st.markdown('<div class="subt">Fuerzas en la zona de frenado</div>', unsafe_allow_html=True)
    F_neta = FZ["peso_paralelo"] - FZ["fuerza_frenado"]
    cards = [
        tarjeta("Peso W = mg", f(FZ["peso"], 3, "N"), f"m = {f(P.masa * 1000, 0)} g = {f(P.masa, 3)} kg", CF["peso"]),
        tarjeta("Normal N = mg cos θ", f(FZ["normal"], 3, "N"), "perpendicular a la pista", CF["normal"]),
        tarjeta("Componente paralela mg sen θ", f(FZ["peso_paralelo"], 3, "N"), "a favor del descenso", CF["par"]),
        tarjeta("Fuerza resistente Fb", f(FZ["fuerza_frenado"], 3, "N"),
                "Fb = μef·N" if modelo == "A" else "constante (modelo avanzado)", CF["freno"]),
        tarjeta("Fuerza resultante ΣF∥ = mg sen θ − Fb", f(F_neta, 3, "N"),
                ("negativa: apunta hacia arriba de la pendiente y frena" if F_neta < 0 else
                 "no negativa: no hay desaceleración") + f" · ΣF∥ = m·a", CF["neta"], ancha=True),
    ]
    st.markdown('<div class="tarjetas">' + "".join(cards) + "</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# SECCIONES
# ---------------------------------------------------------------------------
tabs = st.tabs(["🚗 Simulador", "📊 Análisis de variables", "📘 Modelo matemático", "✅ Verificación"])

# --- 1. Simulador -------------------------------------------------------------
with tabs[0]:
    col3d, colres = st.columns([3.1, 1.25], gap="medium")
    with col3d:
        datos = datos_escena(R)
        html = plantilla_html().replace("/*__DATOS__*/null", json.dumps(datos, ensure_ascii=False))
        mostrar_html(html, 850)
        st.caption("Arrastrar: girar · Rueda: zoom · Clic derecho o Shift + arrastrar: desplazar · Espacio: pausar/reanudar · "
                   "Clic en las gráficas: ir a ese instante. Con **Mostrar fuerzas** y la cámara **Lateral** se ve el "
                   "diagrama de cuerpo libre ampliado.")
    with colres:
        panel_resultados()

# --- 2. Análisis de variables -------------------------------------------------
with tabs[1]:
    st.caption("Cada curva se calcula con `fisica.py` manteniendo constantes las demás variables del panel izquierdo. "
               "La línea naranja es la longitud de la zona de frenado; la zona roja, donde el vehículo no desacelera.")
    st.plotly_chart(graficas.distancia_vs_pendiente(P))
    angs = list(fisica.ANGULOS_MAQUETA)
    b = fisica.barrido(P, "theta_deg", angs)
    st.dataframe(pd.DataFrame({
        "θ (°)": [f(a, 1) for a in angs],
        "Pendiente (%)": [f(fisica.pendiente_porcentaje(a), 2) for a in angs],
        "Desnivel Δh (cm)": [f(fisica.L_TOTAL * math.sin(math.radians(a)) * 100, 1) for a in angs],
        "v al iniciar el frenado (m/s)": [f(v, 3) for v in b["v_entrada"]],
        "a (m/s²)": [f(v, 3) for v in b["a_frenado"]],
        "t_f (s)": [f(v, 3) if np.isfinite(v) else "no se detiene" for v in b["t_f"]],
        "d_f (m)": [f(v, 3) if np.isfinite(v) else "no se detiene" for v in b["d_f"]],
        "¿Se detiene en la zona?": ["Sí" if c else "No" for c in b["cabe"]],
    }), width="stretch", hide_index=True)
    st.plotly_chart(graficas.distancia_vs_friccion(P))
    st.plotly_chart(graficas.distancia_vs_velocidad(P))
    with st.expander("Avanzado · Efecto de la masa en los dos modelos", expanded=False):
        Fb_comp = float(st.session_state.Fb)
        st.plotly_chart(graficas.distancia_vs_masa(P, Fb_comp))
        st.info(f"Con Fb = μef·N, la fuerza resistente crece con m igual que mg sen θ: **m se cancela** y "
                f"a = g(sen θ − μef cos θ). Con Fb constante (aquí {f(Fb_comp, 2)} N, ajustable en "
                "«Modelo avanzado de frenado»), a = g sen θ − Fb/m **sí depende de m**: un vehículo más pesado "
                "frena peor con la misma fuerza.", icon="💡")


# --- 3. Modelo matemático -----------------------------------------------------
def svg_dcl() -> str:
    """Diagrama de cuerpo libre estático (ángulo exagerado a 20° para que se lea)."""
    th = math.radians(20)
    cx, cy = 300, 170
    ux, uy = math.cos(th), math.sin(th)          # dirección de descenso (pantalla: y hacia abajo)
    nx, ny = math.sin(th), -math.cos(th)         # normal hacia afuera

    def fl(x0, y0, dx, dy, largo, col, dash=False, ancho=3):
        x1, y1 = x0 + dx * largo, y0 + dy * largo
        d = ' stroke-dasharray="7 5"' if dash else ""
        return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{col}" stroke-width="{ancho}"{d} '
                f'marker-end="url(#p{col[1:]})"/>')

    cols = [CF["peso"], CF["normal"], CF["par"], CF["freno"]]
    marcas = "".join(
        f'<marker id="p{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in cols)
    x0, y0 = cx - 260 * ux, cy - 260 * uy
    x1, y1 = cx + 230 * ux, cy + 230 * uy
    bx, by = cx - nx * 0, cy
    caja = (f'<g transform="translate({cx},{cy}) rotate(20)"><rect x="-38" y="-30" width="76" height="30" rx="6" '
            f'fill="#dfe8f3" stroke="#13315c" stroke-width="1.5"/></g>')
    ccx, ccy = cx + nx * 15, cy + ny * 15
    partes = [
        f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="#8a6d4b" stroke-width="5"/>',
        f'<line x1="{x0:.0f}" y1="{y1:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="#9aa5b4" stroke-width="1.5" stroke-dasharray="4 4"/>',
        f'<path d="M {x1 - 70:.0f} {y1:.0f} A 70 70 0 0 0 {x1 - 70 * ux:.0f} {y1 - 70 * uy:.0f}" fill="none" stroke="#0b2545" stroke-width="1.5"/>',
        f'<text x="{x1 - 98:.0f}" y="{y1 - 9:.0f}" font-size="15" fill="#0b2545">θ</text>',
        caja,
        fl(ccx, ccy, 0, 1, 120, CF["peso"]),
        fl(ccx, ccy, nx, ny, 113, CF["normal"]),
        fl(ccx, ccy, ux, uy, 41, CF["par"], dash=True, ancho=2.5),
        fl(ccx, ccy, -nx, -ny, 113, CF["par"], dash=True, ancho=2.5),
        fl(ccx, ccy, -ux, -uy, 85, CF["freno"]),
        f'<text x="{ccx + 6:.0f}" y="{ccy + 135:.0f}" font-size="14" fill="{CF["peso"]}" font-weight="700">mg</text>',
        f'<text x="{ccx + nx * 120 + 6:.0f}" y="{ccy + ny * 120:.0f}" font-size="14" fill="{CF["normal"]}" font-weight="700">N</text>',
        f'<text x="{ccx + ux * 48 + 4:.0f}" y="{ccy + uy * 48 + 18:.0f}" font-size="13" fill="{CF["par"]}">mg sen θ</text>',
        f'<text x="{ccx - nx * 113 - 96:.0f}" y="{ccy - ny * 113 + 4:.0f}" font-size="13" fill="{CF["par"]}">mg cos θ</text>',
        f'<text x="{ccx - ux * 95 - 30:.0f}" y="{ccy - uy * 95 - 8:.0f}" font-size="14" fill="{CF["freno"]}" font-weight="700">F<tspan baseline-shift="sub" font-size="10">b</tspan></text>',
        f'<line x1="{x1 - 120:.0f}" y1="40" x2="{x1 - 120 + 60 * ux:.0f}" y2="{40 + 60 * uy:.0f}" stroke="#0b2545" stroke-width="1.5" marker-end="url(#p{CF["peso"][1:]})"/>',
        f'<text x="{x1 - 120 + 64 * ux:.0f}" y="{44 + 60 * uy:.0f}" font-size="13" fill="#0b2545">+x (descenso)</text>',
    ]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 340" width="100%" font-family="Segoe UI, Arial">'
           f'<defs>{marcas}</defs><rect width="600" height="340" fill="#fbfcfe"/>{"".join(partes)}'
           f'<text x="12" y="316" font-size="11" fill="#5f6b7a">Ángulo exagerado (20°) para que el diagrama se lea.</text>'
           f'<text x="12" y="332" font-size="11" fill="#5f6b7a">Líneas discontinuas: componentes de mg (reemplazan a mg, no se suman).</text></svg>')
    return base64.b64encode(svg.encode("utf-8")).decode("ascii")


with tabs[2]:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Diagrama de cuerpo libre")
        st.markdown(f'<img src="data:image/svg+xml;base64,{svg_dcl()}" style="width:100%;border:1px solid #d6dfeb;border-radius:9px">',
                    unsafe_allow_html=True)
        st.markdown("Eje **x** paralelo a la pista, **positivo en el descenso**; eje **y** perpendicular a la pista.")
        st.markdown("#### Hipótesis")
        st.markdown("""
- **Partícula** con movimiento rectilíneo sobre una pendiente constante.
- **Fuerza resistente constante** dentro de la zona de frenado; incluye la fricción del patín y la rodadura.
- Fuera de la zona de frenado el patín no toca la pista: no hay fuerza resistente (rodadura despreciada).
- Sin resistencia del aire. El giro de las ruedas en 3D es solo visual.
- Al detenerse se calcula el instante exacto; después v = 0 (no hay movimiento hacia atrás).
- El tope final no es un freno: si el vehículo llega a él, la simulación termina en el contacto.
""")
    with c2:
        st.markdown("#### Segunda ley de Newton")
        st.latex(r"\Sigma F_y = 0 \;\Rightarrow\; N = mg\cos\theta")
        st.latex(r"\Sigma F_x = ma \;\Rightarrow\; mg\,\mathrm{sen}\,\theta - F_b = ma")
        st.latex(r"\text{Modelo principal: } F_b=\mu_{ef}N \;\Rightarrow\; a = g\,(\mathrm{sen}\,\theta-\mu_{ef}\cos\theta)")
        st.latex(r"\text{Modelo avanzado: } F_b=\text{cte} \;\Rightarrow\; a = g\,\mathrm{sen}\,\theta - F_b/m")
        st.markdown("#### Cinemática con aceleración constante")
        st.latex(r"v=v_0+at \qquad x=x_0+v_0t+\tfrac12at^2 \qquad v^2=v_0^2+2a\,\Delta x")
        st.latex(r"a<0:\quad t_f=\frac{v_0}{|a|}\qquad d_f=\frac{v_0^2}{2|a|}")
        st.latex(r"\text{Se detiene} \iff \mu_{ef}>\tan\theta \;\; (F_b>mg\,\mathrm{sen}\,\theta) \qquad p(\%)=100\tan\theta")
        st.latex(r"\text{Soltado desde el reposo: } v_{entrada}=\sqrt{2\,g\,\mathrm{sen}\,\theta\; s}")
        st.markdown("#### Relación con trabajo y energía")
        st.latex(r"W_{neto}=\Delta K:\quad (mg\,\mathrm{sen}\,\theta - F_b)\,d_f = 0-\tfrac12 m v_0^2 \;\Rightarrow\; d_f=\frac{v_0^2}{2|a|}")
        st.markdown("La energía cinética inicial más la energía potencial liberada al bajar d_f es disipada por el "
                    "trabajo de Fb. **El código no calcula energías:** resuelve las ecuaciones cinemáticas; el teorema "
                    "trabajo–energía se presenta como justificación equivalente de d_f.")
        st.markdown("#### Desarrollo numérico del escenario actual")
        s, c = math.sin(P.theta), math.cos(P.theta)
        st.markdown(f"- sen θ = {f(s, 5)}; cos θ = {f(c, 5)}; tan θ = {f(math.tan(P.theta), 5)}")
        st.markdown(f"- m = {f(P.masa * 1000, 0)} g = {f(P.masa, 3)} kg → mg = **{f(FZ['peso'], 4)} N**; "
                    f"N = mg cos θ = **{f(FZ['normal'], 4)} N**; mg sen θ = **{f(FZ['peso_paralelo'], 4)} N**")
        if modelo == "A":
            st.markdown(f"- Fb = μef·N = {f(P.mu_ef, 2)} · {f(FZ['normal'], 4)} = **{f(FZ['fuerza_frenado'], 4)} N**")
            st.markdown(f"- a = 9,81 · ({f(s, 5)} − {f(P.mu_ef, 2)} · {f(c, 5)}) = **{f(R.a_frenado, 4)} m/s²**")
        else:
            st.markdown(f"- a = 9,81 · {f(s, 5)} − {f(P.Fb, 2)} / {f(P.masa, 3)} = **{f(R.a_frenado, 4)} m/s²**")
        if modo == "reposo":
            st.markdown(f"- Zona de aceleración: a₁ = g sen θ = {f(R.a_libre, 4)} m/s²; v = √(2·{f(R.a_libre, 4)}·{f(P.s_suelta, 2)}) "
                        f"= **{f(R.v_entrada, 4)} m/s**")
        if math.isfinite(R.t_f_teorico):
            st.markdown(f"- t_f = {f(R.v_entrada, 3)} / {f(abs(R.a_frenado), 4)} = **{f(R.t_f_teorico, 4)} s**")
            st.markdown(f"- d_f = {f(R.v_entrada, 3)}² / (2·{f(abs(R.a_frenado), 4)}) = **{f(R.d_f_teorico, 4)} m** "
                        f"({'cabe' if R.d_f_teorico <= P.L_fren else 'NO cabe'} en {f(P.L_fren, 2)} m)")
        else:
            st.markdown("- a ≥ 0 → **no hay desaceleración neta**: no existe t_f finito.")

# --- 4. Verificación ----------------------------------------------------------
with tabs[3]:
    st.markdown("#### Casos de comprobación (calculados en vivo con `fisica.py`)")
    st.caption("En cada caso, el valor esperado se calcula aparte con la fórmula analítica y se compara con lo que "
               "entrega el simulador.")
    casos = []
    ref = fisica.simular(fisica.Parametros(theta_deg=5.0, masa=0.35, mu_ef=0.30, v0=1.0))
    casos.append(("Caso del documento: m = 350 g, v₀ = 1 m/s, θ = 5°, μef = 0,30",
                  "a ≈ −2,08 m/s²; t_f ≈ 0,48 s; d_f ≈ 0,24 m",
                  f"a = {f(ref.a_frenado, 4)}; t_f = {f(ref.t_f_teorico, 4)}; d_f = {f(ref.d_f_teorico, 4)}",
                  abs(ref.a_frenado + 2.08) < 0.005 and abs(ref.t_f_teorico - 0.48) < 0.005 and abs(ref.d_f_teorico - 0.24) < 0.005))
    for th in fisica.ANGULOS_MAQUETA:
        r = fisica.simular(fisica.Parametros(theta_deg=th, mu_ef=0.30, v0=1.0))
        a_teo = 9.81 * (math.sin(math.radians(th)) - 0.30 * math.cos(math.radians(th)))
        d_teo = 1.0 / (2 * abs(a_teo))
        casos.append((f"θ = {th:g}° (μef = 0,30, v₀ = 1 m/s)", f"a = {f(a_teo, 4)}; d_f = {f(d_teo, 4)}",
                      f"a = {f(r.a_frenado, 4)}; d_f simulada = {f(r.d_frenado_real, 4)}",
                      abs(r.a_frenado - a_teo) < 1e-12 and r.resultado == fisica.RES_DETENIDO
                      and abs(r.d_frenado_real - d_teo) < 1e-9))
    r = fisica.simular(fisica.Parametros(theta_deg=4.0, modo="reposo", s_suelta=0.50))
    v_teo = math.sqrt(2 * 9.81 * math.sin(math.radians(4)) * 0.50)
    casos.append(("Soltado desde el reposo (θ = 4°, s = 0,50 m)", f"v = √(2 g sen θ s) = {f(v_teo, 4)} m/s",
                  f"v al iniciar el frenado = {f(r.v_entrada, 4)} m/s", abs(r.v_entrada - v_teo) < 1e-9))
    r = fisica.simular(fisica.Parametros(theta_deg=5.0, mu_ef=0.08))
    casos.append(("Resistencia insuficiente (θ = 5°, μef = 0,08 < tan 5° = 0,0875)", "no se detiene, t_f = ∞ (rojo)",
                  f"{r.resultado}; a = {f(r.a_frenado, 4)}", r.resultado == fisica.RES_INSUFICIENTE and math.isinf(r.t_f_teorico)))
    r = fisica.simular(fisica.Parametros(theta_deg=5.0, mu_ef=0.15))
    casos.append(("Longitud insuficiente (θ = 5°, μef = 0,15, v₀ = 1 m/s)", "d_f = 0,8185 m > 0,80 m (amarillo)",
                  f"{r.resultado}; d_f teórica = {f(r.d_f_teorico, 4)}; x máx = {f(float(r.x.max()), 3)} ≤ {f(r.params.x_max, 3)}",
                  r.resultado == fisica.RES_EXCEDE and abs(r.d_f_teorico - 0.8185) < 5e-4 and r.x.max() <= r.params.x_max + 1e-12))
    rb = fisica.simular(fisica.Parametros(theta_deg=5.0, modelo="B", Fb=0.15))
    casos.append(("Resistencia insuficiente, Fb constante (Fb = 0,15 N < mg sen θ = 0,299 N)", "no se detiene",
                  f"{rb.resultado}; a = {f(rb.a_frenado, 4)}", rb.resultado == fisica.RES_INSUFICIENTE))
    r = fisica.simular(fisica.Parametros(v0=0.0))
    casos.append(("v₀ = 0 con μef > tan θ", "permanece en reposo, d_f = 0", f"{r.resultado}; d = {f(r.d_frenado_real, 3)} m",
                  r.resultado == fisica.RES_DETENIDO and r.d_frenado_real == 0))
    ra1 = fisica.simular(fisica.Parametros(masa=0.2)); ra2 = fisica.simular(fisica.Parametros(masa=1.5))
    rb1 = fisica.simular(fisica.Parametros(masa=0.2, modelo="B", Fb=1.0)); rb2 = fisica.simular(fisica.Parametros(masa=1.5, modelo="B", Fb=1.0))
    casos.append(("Masa 200 g vs 1500 g · Fb = μef·N", "a no cambia", f"{f(ra1.a_frenado, 4)} vs {f(ra2.a_frenado, 4)}",
                  abs(ra1.a_frenado - ra2.a_frenado) < 1e-12))
    casos.append(("Masa 200 g vs 1500 g · Fb constante = 1 N", "a cambia", f"{f(rb1.a_frenado, 4)} vs {f(rb2.a_frenado, 4)}",
                  abs(rb1.a_frenado - rb2.a_frenado) > 0.1))
    r = fisica.simular(fisica.Parametros())
    casos.append(("Detención exacta sin movimiento inverso", "v ≥ 0 y x no decrece",
                  f"min v = {f(float(r.v.min()), 4)}; x monótona = {'sí' if np.all(np.diff(r.x) >= -1e-12) else 'no'}",
                  r.v.min() >= 0 and np.all(np.diff(r.x) >= -1e-12) and r.x[-1] == r.x_detencion))
    i = np.argmin(np.abs(r.t - r.t_detencion))
    casos.append(("Coherencia animación / gráficas / indicadores", "x(t_det) − x_inicio frenado = d_f",
                  f"{f(r.x[i] - r.params.x_ini_fren, 4)} vs {f(r.d_f_teorico, 4)}",
                  abs(r.x[i] - r.params.x_ini_fren - r.d_f_teorico) < 1e-9))
    df_c = pd.DataFrame(casos, columns=["Caso", "Esperado (fórmula analítica)", "Obtenido (simulador)", "¿Coincide?"])
    df_c["¿Coincide?"] = df_c["¿Coincide?"].map(lambda b: "✅ Sí" if b else "❌ No")
    st.dataframe(df_c, width="stretch", hide_index=True, height=36 * (len(df_c) + 1) + 4)
    st.caption("Las pruebas automáticas completas están en `pruebas/test_fisica.py` (ejecutar `python -m pytest pruebas`).")

st.markdown('<p class="nota" style="text-align:center;margin-top:1.5rem">Simulador académico · Los resultados son '
            'predicciones del modelo; su validez se comprueba con la maqueta física.</p>', unsafe_allow_html=True)
