"""
graficas.py — Figuras Plotly del simulador (todas calculadas con fisica.py).
"""

from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

import fisica

AZUL = "#1f6fd1"
NAVY = "#0b2545"
VERDE = "#2e9d5b"
NARANJA = "#ef7d1a"
ROJO = "#d63a3a"
GRIS = "#5f6b7a"
MORADO = "#8e44ad"
PALETA = [AZUL, NARANJA, VERDE, MORADO, ROJO, "#14a3b8", "#b8860b", GRIS]


def _base(fig: go.Figure, titulo: str, xt: str, yt: str, alto: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(text=titulo, font=dict(size=15, color=NAVY), x=0.01),
        height=alto, margin=dict(l=60, r=20, t=50, b=50),
        paper_bgcolor="white", plot_bgcolor="#fbfcfe",
        separators=",.",  # coma decimal
        font=dict(family="Segoe UI, Arial", color=NAVY, size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, font=dict(size=11)),
        hovermode="x unified",
    )
    fig.update_xaxes(title_text=xt, gridcolor="#e3e9f1", zeroline=True, zerolinecolor="#9aa5b4", showline=True, linecolor="#9aa5b4")
    fig.update_yaxes(title_text=yt, gridcolor="#e3e9f1", zeroline=True, zerolinecolor="#9aa5b4", showline=True, linecolor="#9aa5b4")
    return fig


def _eventos(fig: go.Figure, res: fisica.Resultado):
    if res.t_ini_fren is not None and res.t_ini_fren > 0:
        fig.add_vrect(x0=0, x1=res.t_ini_fren, fillcolor=AZUL, opacity=0.06, line_width=0)
    if res.t_ini_fren is not None:
        fin = res.t_detencion if res.resultado == fisica.RES_DETENIDO else (res.t_salida_fren or res.duracion)
        fig.add_vrect(x0=res.t_ini_fren, x1=fin, fillcolor=NARANJA, opacity=0.08, line_width=0)
        fig.add_vline(x=res.t_ini_fren, line=dict(color=NARANJA, dash="dash", width=1.5),
                      annotation_text="inicio del frenado", annotation_position="top right",
                      annotation_font=dict(size=10, color=NARANJA))
    if res.t_detencion is not None:
        fig.add_vline(x=res.t_detencion, line=dict(color=ROJO, dash="dash", width=1.5),
                      annotation_text=f"detención t = {res.t_detencion:.3f} s".replace(".", ","),
                      annotation_position="bottom right", annotation_font=dict(size=10, color=ROJO))
    if res.t_tope is not None:
        fig.add_vline(x=res.t_tope, line=dict(color=ROJO, dash="dot", width=1.5),
                      annotation_text="alcanza el tope", annotation_position="bottom left",
                      annotation_font=dict(size=10, color=ROJO))


def serie_temporal(res: fisica.Resultado, var: str) -> go.Figure:
    cfg = {
        "x": ("Posición vs. tiempo", "x (m)", AZUL, "linear"),
        "v": ("Velocidad vs. tiempo", "v (m/s)", VERDE, "linear"),
        "a": ("Aceleración vs. tiempo", "a (m/s²)", ROJO, "hv"),
    }[var]
    y = getattr(res, var)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=res.t, y=y, mode="lines", line=dict(color=cfg[2], width=2.6, shape=cfg[3]),
                             name=cfg[1], hovertemplate="t = %{x:.3f} s<br>%{y:.4f}<extra></extra>"))
    if var == "x":
        p = res.params
        fig.add_hline(y=p.x_ini_fren, line=dict(color=NARANJA, width=1, dash="dot"),
                      annotation_text="inicio zona de frenado", annotation_font=dict(size=10, color=NARANJA),
                      annotation_position="top left")
        fig.add_hline(y=p.x_fin_fren, line=dict(color=GRIS, width=1, dash="dot"),
                      annotation_text="fin zona de frenado", annotation_font=dict(size=10, color=GRIS),
                      annotation_position="bottom left")
    _eventos(fig, res)
    fig.update_layout(showlegend=False)
    return _base(fig, cfg[0], "t (s)", cfg[1], alto=320)


def _recortar(d: np.ndarray, techo: float) -> np.ndarray:
    d = d.astype(float).copy()
    d[~np.isfinite(d)] = np.nan
    d[d > techo] = np.nan
    return d


def distancia_vs_pendiente(p: fisica.Parametros, mus_extra: list[float] | None = None) -> go.Figure:
    th = np.round(np.arange(0.0, 20.0001, 0.1), 4)
    fig = go.Figure()
    techo = max(2.5 * p.L_fren, 1.0)
    curvas = [(p.mu_ef if p.modelo == "A" else None, "actual")]
    if p.modelo == "A":
        curvas += [(m, "extra") for m in (mus_extra or []) if abs(m - p.mu_ef) > 1e-9]
    for k, (mu, tipo) in enumerate(curvas):
        q = p if tipo == "actual" else p.copia(mu_ef=mu)
        b = fisica.barrido(q, "theta_deg", th)
        if p.modelo == "A":
            nombre = f"μef = {q.mu_ef:.2f}".replace(".", ",") + (" (actual)" if tipo == "actual" else "")
        else:
            nombre = f"Fb = {q.Fb:.2f} N (actual)".replace(".", ",")
        fig.add_trace(go.Scatter(
            x=th, y=_recortar(b["d_f"], techo), mode="lines", name=nombre,
            line=dict(color=PALETA[k % len(PALETA)], width=3 if tipo == "actual" else 2,
                      dash="solid" if tipo == "actual" else "dash"),
            hovertemplate="θ = %{x:.1f}°<br>d_f = %{y:.3f} m<extra>" + nombre + "</extra>"))
    # Ángulos de la maqueta física (3°, 4°, 5°)
    angs = list(fisica.ANGULOS_MAQUETA)
    b37 = fisica.barrido(p, "theta_deg", angs)
    txt = [("no se detiene" if not np.isfinite(d) else f"{d:.3f} m".replace(".", ",")) for d in b37["d_f"]]
    fig.add_trace(go.Scatter(x=angs, y=_recortar(b37["d_f"], techo), mode="markers+text",
                             name="ángulos de la maqueta (" + ", ".join(f"{a:g}°" for a in angs) + ")",
                             marker=dict(size=11, color="white", line=dict(color=NAVY, width=2.5)),
                             text=txt, textposition="top center", textfont=dict(size=11, color=NAVY)))
    # Punto actual
    ba = fisica.barrido(p, "theta_deg", [p.theta_deg])
    if np.isfinite(ba["d_f"][0]) and ba["d_f"][0] <= techo:
        fig.add_trace(go.Scatter(x=[p.theta_deg], y=ba["d_f"], mode="markers", name="configuración actual",
                                 marker=dict(size=14, color=ROJO, symbol="diamond", line=dict(color="white", width=1.5))))
    fig.add_hline(y=p.L_fren, line=dict(color=NARANJA, dash="dash", width=2),
                  annotation_text=f"longitud de la zona de frenado = {p.L_fren:.2f} m".replace(".", ","),
                  annotation_font=dict(color=NARANJA, size=11), annotation_position="top left")
    # Ángulo crítico
    if p.modelo == "A":
        thc = fisica.angulo_critico_deg(p.mu_ef)
        etiqueta = f"θc = arctan μef = {thc:.1f}°".replace(".", ",")
    else:
        r = p.Fb / (p.masa * p.g)
        thc = math.degrees(math.asin(r)) if r < 1 else None
        etiqueta = f"θc = arcsen(Fb/mg) = {thc:.1f}°".replace(".", ",") if thc is not None else ""
    if thc is not None and thc <= 20:
        fig.add_vrect(x0=thc, x1=20, fillcolor=ROJO, opacity=0.07, line_width=0)
        fig.add_vline(x=thc, line=dict(color=ROJO, width=1.5, dash="dot"), annotation_text=etiqueta + " · no se detiene",
                      annotation_font=dict(color=ROJO, size=11), annotation_position="top right")
    modo = (f"v₀ = {p.v0:.2f} m/s constante" if p.modo == "v0"
            else f"soltado a {p.s_suelta:.2f} m: la velocidad de entrada cambia con θ").replace(".", ",")
    fig.update_yaxes(range=[0, techo * 1.02])
    return _base(fig, f"Distancia de frenado vs. ángulo ({modo})", "Ángulo θ (°)", "Distancia de frenado d_f (m)", alto=420)


def _curvas_angulos(p: fisica.Parametros) -> list[tuple[float, str, dict]]:
    """Ángulos a dibujar: los de la maqueta y, si es distinto, el actual."""
    angs = list(fisica.ANGULOS_MAQUETA)
    if all(abs(a - p.theta_deg) > 1e-9 for a in angs):
        angs.append(p.theta_deg)
    out = []
    for k, a in enumerate(angs):
        actual = abs(a - p.theta_deg) < 1e-9
        estilo = dict(color=PALETA[k % len(PALETA)], width=3.4 if actual else 2, dash="solid" if actual else "dash")
        out.append((a, f"θ = {a:g}°".replace(".", ",") + (" (actual)" if actual else ""), estilo))
    return out


def distancia_vs_friccion(p: fisica.Parametros) -> go.Figure:
    """d_f contra μef (modelo A) o contra Fb (modelo B) para 3°, 4° y 5°."""
    techo = max(2.5 * p.L_fren, 1.0)
    fig = go.Figure()
    q = p.copia(modo="v0", v0=_v_entrada(p)) if p.modo == "reposo" else p
    if p.modelo == "A":
        var, xs = "mu_ef", np.round(np.arange(0.05, 0.9001, 0.005), 4)
        xt, hov = "Coeficiente efectivo de fricción μef", "μef = %{x:.3f}"
        titulo = "Distancia de frenado vs. coeficiente efectivo de fricción"
    else:
        var, xs = "Fb", np.round(np.linspace(0.0, max(4.0, 2.5 * p.Fb), 400), 5)
        xt, hov = "Fuerza resistente constante Fb (N)", "Fb = %{x:.3f} N"
        titulo = "Distancia de frenado vs. fuerza resistente (modelo avanzado)"
    for a, nombre, estilo in _curvas_angulos(p):
        b = fisica.barrido(q.copia(theta_deg=a), var, xs)
        fig.add_trace(go.Scatter(x=xs, y=_recortar(b["d_f"], techo), mode="lines", name=nombre, line=estilo,
                                 hovertemplate=hov + "<br>d_f = %{y:.3f} m<extra>" + nombre + "</extra>"))
    # Umbral para el ángulo actual
    if p.modelo == "A":
        crit = math.tan(p.theta)
        txt = f"μef = tan θ = {crit:.3f}"
        x_act = p.mu_ef
    else:
        crit = p.masa * p.g * math.sin(p.theta)
        txt = f"Fb = mg sen θ = {crit:.3f} N"
        x_act = p.Fb
    fig.add_vrect(x0=float(xs[0]), x1=max(crit, float(xs[0]) + 1e-6), fillcolor=ROJO, opacity=0.07, line_width=0)
    fig.add_vline(x=crit, line=dict(color=ROJO, dash="dot", width=1.5),
                  annotation_text=(txt + " · no se detiene").replace(".", ","), annotation_font=dict(color=ROJO, size=11))
    ba = fisica.barrido(q, var, [x_act])
    if np.isfinite(ba["d_f"][0]) and ba["d_f"][0] <= techo:
        fig.add_trace(go.Scatter(x=[x_act], y=ba["d_f"], mode="markers", name="configuración actual",
                                 marker=dict(size=14, color=ROJO, symbol="diamond", line=dict(color="white", width=1.5))))
    fig.add_hline(y=p.L_fren, line=dict(color=NARANJA, dash="dash", width=2),
                  annotation_text=f"zona de frenado = {p.L_fren:.2f} m".replace(".", ","),
                  annotation_font=dict(color=NARANJA, size=11), annotation_position="top right")
    fig.update_yaxes(range=[0, techo * 1.02])
    return _base(fig, titulo, xt, "Distancia de frenado d_f (m)", alto=420)


def _v_entrada(p: fisica.Parametros) -> float:
    """Velocidad al iniciar el frenado del escenario (dada o calculada)."""
    if p.modo == "v0":
        return p.v0
    al = fisica.aceleracion_libre(p)
    return fisica.velocidad_tras_recorrido(0.0, al, p.s_suelta) if al > 0 else 0.0


def distancia_vs_velocidad(p: fisica.Parametros) -> go.Figure:
    """d_f contra la velocidad al iniciar el frenado, para 3°, 4° y 5°."""
    techo = max(2.5 * p.L_fren, 1.0)
    vs = np.round(np.linspace(0.0, 3.0, 301), 4)
    q = p.copia(modo="v0")
    fig = go.Figure()
    for a, nombre, estilo in _curvas_angulos(p):
        b = fisica.barrido(q.copia(theta_deg=a), "v0", vs)
        fig.add_trace(go.Scatter(x=vs, y=_recortar(b["d_f"], techo), mode="lines", name=nombre, line=estilo,
                                 hovertemplate="v₀ = %{x:.2f} m/s<br>d_f = %{y:.3f} m<extra>" + nombre + "</extra>"))
    v_act = _v_entrada(p)
    ba = fisica.barrido(q, "v0", [v_act])
    if np.isfinite(ba["d_f"][0]) and ba["d_f"][0] <= techo:
        fig.add_trace(go.Scatter(x=[v_act], y=ba["d_f"], mode="markers", name="configuración actual",
                                 marker=dict(size=14, color=ROJO, symbol="diamond", line=dict(color="white", width=1.5))))
    fig.add_hline(y=p.L_fren, line=dict(color=NARANJA, dash="dash", width=2),
                  annotation_text=f"zona de frenado = {p.L_fren:.2f} m".replace(".", ","),
                  annotation_font=dict(color=NARANJA, size=11), annotation_position="top left")
    fig.update_yaxes(range=[0, techo * 1.02])
    if p.modelo == "A":
        cond = f"μef = {p.mu_ef:.2f}".replace(".", ",")
    else:
        cond = f"Fb = {p.Fb:.2f} N, m = {p.masa * 1000:.0f} g".replace(".", ",")
    return _base(fig, f"Distancia de frenado vs. velocidad inicial ({cond}): d_f = v₀² / (2|a|)",
                 "Velocidad al iniciar el frenado v₀ (m/s)", "Distancia de frenado d_f (m)", alto=420)


def distancia_vs_masa(p: fisica.Parametros, Fb_B: float) -> go.Figure:
    """Muestra que la masa se cancela en el modelo A pero no en el B (eje en gramos)."""
    ms = np.round(np.linspace(0.02, 2.00, 199), 4)
    pa = p.copia(modelo="A")
    pb = p.copia(modelo="B", Fb=Fb_B)
    ba = fisica.barrido(pa, "masa", ms)
    bb = fisica.barrido(pb, "masa", ms)
    techo = max(2.5 * p.L_fren, 1.0)
    gramos = ms * 1000.0
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=gramos, y=_recortar(ba["d_f"], techo),
                             name=f"Fb = μef·N (μef = {pa.mu_ef:.2f})".replace(".", ","),
                             line=dict(color=AZUL, width=3),
                             hovertemplate="m = %{x:.0f} g<br>d_f = %{y:.3f} m<extra></extra>"))
    fig.add_trace(go.Scatter(x=gramos, y=_recortar(bb["d_f"], techo),
                             name=f"Fb constante = {Fb_B:.2f} N".replace(".", ","),
                             line=dict(color=NARANJA, width=3, dash="dash"),
                             hovertemplate="m = %{x:.0f} g<br>d_f = %{y:.3f} m<extra></extra>"))
    r = p.g * math.sin(p.theta)
    if r > 0 and Fb_B > 0 and Fb_B / r <= 2.0:
        mc = Fb_B / r
        fig.add_vline(x=mc * 1000, line=dict(color=ROJO, dash="dot", width=1.5),
                      annotation_text=f"masa crítica Fb/(g sen θ) = {mc * 1000:.0f} g".replace(".", ","),
                      annotation_font=dict(color=ROJO, size=11), annotation_position="top left")
    fig.add_vline(x=p.masa * 1000, line=dict(color=GRIS, dash="dot"), annotation_text="masa actual",
                  annotation_font=dict(size=10, color=GRIS), annotation_position="bottom right")
    fig.add_hline(y=p.L_fren, line=dict(color=NARANJA, dash="dot", width=1))
    fig.update_yaxes(range=[0, techo * 1.02])
    return _base(fig, f"Efecto de la masa a θ = {p.theta_deg:g}°: con Fb = μef·N no influye; con Fb constante sí".replace(".", ","),
                 "Masa del vehículo m (g)", "Distancia de frenado d_f (m)", alto=400)


def barras_escenarios(tabla, columna: str, titulo: str, yt: str) -> go.Figure:
    fig = go.Figure()
    vals = [v if v is not None and np.isfinite(v) else None for v in tabla[columna]]
    colores = [PALETA[i % len(PALETA)] for i in range(len(tabla))]
    txt = ["no se detiene" if v is None else f"{v:.3f}".replace(".", ",") for v in vals]
    fig.add_trace(go.Bar(x=tabla["Escenario"], y=[v if v is not None else 0 for v in vals], marker_color=colores,
                         text=txt, textposition="outside"))
    fig.update_layout(showlegend=False, hovermode="closest")
    return _base(fig, titulo, "", yt, alto=320)


def comparacion_experimental(res) -> go.Figure:
    fig = go.Figure()
    ok = res[np.isfinite(res["d_exp_m"].astype(float)) & np.isfinite(res["d_sim_m"].astype(float))]
    if not ok.empty:
        lim = float(max(ok["d_exp_m"].max(), ok["d_sim_m"].max())) * 1.15
        fig.add_trace(go.Scatter(x=[0, lim], y=[0, lim], mode="lines", name="coincidencia perfecta",
                                 line=dict(color=GRIS, dash="dash")))
        fig.add_trace(go.Scatter(x=ok["d_exp_m"], y=ok["d_sim_m"], mode="markers+text", name="ensayos",
                                 text=ok["ensayo"], textposition="top center",
                                 marker=dict(size=11, color=AZUL, line=dict(color="white", width=1)),
                                 hovertemplate="d_exp = %{x:.3f} m<br>d_sim = %{y:.3f} m<extra>%{text}</extra>"))
    fig.update_layout(hovermode="closest")
    return _base(fig, "Distancia de frenado: simulada contra experimental", "d_exp (m)", "d_sim (m)", alto=380)
