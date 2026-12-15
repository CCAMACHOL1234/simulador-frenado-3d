# Simulador 3D · Frenado de un vehículo en carreteras con pendiente

Proyecto final de **Dinámica · Ingeniería Civil · Universidad Nacional de Colombia**.

Laboratorio virtual que reproduce la maqueta del proyecto (pista inclinable de 1,80 m, carrito y patín de
fricción). Python calcula el movimiento con la segunda ley de Newton y la escena 3D (Three.js) reproduce
esas muestras: **no existe una física independiente en la animación**.

---

## 0. Uso en línea (sin instalar nada) — Streamlit Community Cloud

El proyecto está listo para publicarse gratis en https://share.streamlit.io desde un repositorio de GitHub:

* Archivo principal: `app.py` · Python 3.12 (en *Advanced settings*).
* Debe subirse **también la carpeta `.streamlit`** (contiene `config.toml`, que activa
  `enableStaticServing` para servir `static/vendor/three.module.min.js`). Si faltara, la escena intenta
  cargar Three.js desde jsDelivr/unpkg.
* La ruta de Three.js se resuelve respecto a la página de la app, por lo que funciona tanto en
  `localhost:8501` como en `https://<nombre>.streamlit.app` (que sirve la app bajo `/~/+/`).

---

## 1. Instalación en Windows (paso a paso)

1. **Instale Python** (una sola vez): https://www.python.org/downloads/ → versión 3.10 o superior.
   Durante la instalación **marque la casilla "Add python.exe to PATH"**.
2. **Descomprima** el ZIP `SIMULADOR_FRENADO_3D.zip` (clic derecho → *Extraer todo…*).
   No ejecute los archivos desde dentro del ZIP.
3. Abra la carpeta `SIMULADOR_FRENADO_3D` y haga **doble clic en `instalar.bat`**.
   Crea un entorno virtual `.venv`, instala las dependencias (necesita internet) y ejecuta las pruebas.
   Al final debe ver algo como `57 passed`.
4. Haga **doble clic en `iniciar_simulador.bat`**. Se abre el navegador en `http://localhost:8501`.
   Si no se abre solo, copie esa dirección en el navegador (Chrome, Edge o Firefox).
5. Para cerrar el simulador, cierre la ventana negra (consola).

> Si Windows muestra "Windows protegió su PC", pulse *Más información → Ejecutar de todas formas*.

### Con Visual Studio Code

1. *Archivo → Abrir carpeta…* → seleccione `SIMULADOR_FRENADO_3D`.
2. *Terminal → Nuevo terminal* y ejecute (si los .bat fallan):

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Si `py` no existe use `python` en su lugar. Si PowerShell no permite activar el entorno, use directamente
`.venv\Scripts\python.exe -m streamlit run app.py`.

Pruebas automáticas del modelo matemático:

```bat
.venv\Scripts\python.exe -m pytest pruebas -v
```

### macOS / Linux

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### Dependencias externas

* Paquetes de Python: `streamlit`, `plotly`, `numpy`, `pandas`, `pytest` (ver `requirements.txt`).
* **Three.js r160** viene incluido en `static/vendor/three.module.min.js` (licencia MIT), por lo que la
  escena 3D funciona **sin internet** una vez instalado. Solo si ese archivo faltara, la escena intenta
  cargarlo de `cdn.jsdelivr.net`.
* No se necesita Node.js.

---

## 2. Cómo usar el simulador

La aplicación tiene **cuatro secciones**: Simulador · Análisis de variables · Modelo matemático · Verificación.

| Zona | Contenido |
|---|---|
| **Panel izquierdo** | 1) **Inclinación**: deslizador 0–20° y botones **3°, 4° y 5°** (ángulos de la maqueta); muestra la pendiente en % y el desnivel entre extremos. 2) **Coeficiente efectivo μef** (0,05–0,90) con botones Baja 0,15 · Media 0,30 · Alta 0,60 (referencias teóricas, sin calibrar). 3) **Masa** en gramos (20–2000 g), convertida a kg, con el peso en N. 4) **Condición inicial**: *Soltar desde el reposo* (distancia de liberación o «desde la parte superior»; muestra la velocidad calculada al entrar al frenado) **o** *Iniciar en la zona de frenado* (v₀). Menú plegado **Modelo avanzado de frenado**: Fb constante. |
| **Simulador (3D)** | Maqueta con zonas de aceleración, frenado y seguridad, indicador de ángulo, vehículo y ruedas. Iniciar, Pausar/Reanudar, Reiniciar, Simular nuevamente, barra temporal, velocidad de reproducción (0,1× a 2×), cámaras Lateral/Superior/Libre/Seguir. **Mostrar fuerzas** activa el diagrama de cuerpo libre: fuerzas reales (mg, N, Fb) en trazo continuo, la descomposición de mg (mg sen θ, mg cos θ) dibujada aparte en trazo discontinuo, la resultante ΣF∥ y la aceleración (doble punta, no es fuerza), con leyenda y valores. Con la cámara **Lateral** el diagrama se amplía y sigue al vehículo. Debajo, las gráficas **posición, velocidad y aceleración vs. tiempo**, sincronizadas con la animación. |
| **Panel derecho** | Estado (verde: se detiene; amarillo: necesita más distancia; rojo: resistencia insuficiente; gris: sin movimiento), velocidad al iniciar el frenado, aceleración, t_f, d_f (o d_f teórica necesaria), posición absoluta de detención frente a distancia de frenado, y fuerzas: peso, normal, mg sen θ, Fb y resultante. |
| **Análisis de variables** | d_f vs. ángulo (con 3°/4°/5° marcados) y tabla 3°/4°/5°; d_f vs. μef (o vs. Fb); d_f vs. velocidad inicial (curvas para 3°, 4° y 5°); sección avanzada: efecto de la masa en los dos modelos. |
| **Modelo matemático** | Diagrama de cuerpo libre, hipótesis, segunda ley de Newton, cinemática, relación con trabajo y energía, desarrollo numérico del caso actual. |
| **Verificación** | Casos calculados en vivo que comparan el simulador con las fórmulas analíticas. |

Controles de la cámara: arrastrar = girar · rueda = zoom · clic derecho o Shift + arrastrar = desplazar ·
barra espaciadora = pausar/reanudar.

Al cambiar cualquier parámetro, Python recalcula todo y la escena se recarga con el escenario nuevo; nunca
se mezclan muestras de dos escenarios. Si cambia θ, la pista gira suavemente desde el ángulo anterior.

**Funciones internas conservadas pero no visibles en esta versión:** modelo de rodadura μr y tiempo de
reacción (fijados en 0), longitud de frenado variable, comparación experimental con CSV
(`experimental.py`), escenarios. Siguen cubiertas por las pruebas y pueden reactivarse. La versión completa
anterior está en la rama `version-completa` del repositorio.

---

## 3. Modelo físico (fisica.py)

Eje x paralelo a la pista, positivo en el descenso; g = 9,81 m/s².

* N = mg cos θ · mg∥ = mg sen θ
* Modelo A: Fb = μef·N → a = g (sen θ − μef cos θ) (la masa se cancela)
* Modelo B: Fb constante → a = g sen θ − Fb/m (la masa sí influye)
* Zonas sin patín (aceleración y seguridad): a = g (sen θ − μr cos θ), μr = 0 por defecto
* v = v₀ + at, x = x₀ + v₀t + ½at², v² = v₀² + 2aΔx
* Si a < 0: t_f = v₀/|a|, d_f = v₀²/(2|a|). Modelo A en descenso: se detiene solo si μef > tan θ.

Comprobación (documento guía): v₀ = 1,00 m/s, θ = 5°, μ = 0,30 → a = −2,077 m/s², t_f = 0,482 s,
d_f = 0,241 m.

### Hipótesis y simplificaciones

* H1–H5 del documento: movimiento rectilíneo, partícula, Fb constante, pendiente constante, sin aire.
  La rotación de las ruedas en 3D es **solo visual** (ángulo = x / r).
* H6: la rodadura está incluida en μef/Fb dentro de la zona de frenado; fuera de ella solo actúa μr.
  No se cuenta dos veces. La fricción del patín no se aplica en la zona de aceleración.
* μef se define respecto a la **normal total** N = mg cos θ; la precarga del patín (Np) solo determina Fb.
* Detención: se calcula el instante exacto; después v = 0 y a = 0 (sin extrapolar ni retroceder).
* Reposo estático: se toma μs = μef (o Fs,max = Fb). Es conservador porque en la realidad μs ≥ μk.
* Tope final: no frena. Si el carrito lo alcanza, la simulación termina en el contacto y se informa la
  velocidad; el choque no se modela.
* x es la posición del centro del carrito (donde está el patín). d_f es una diferencia de posiciones y no
  cambia si se mide con el frente del carrito.
* **Geometría centralizada** al inicio de `fisica.py` (dimensiones de diseño, no editables desde la
  interfaz): `L_TOTAL = 1,80 m`, `L_FREN = 0,80 m`, `L_SEG = 0,20 m`, `L_ACEL = L_TOTAL − L_FREN − L_SEG
  = 0,80 m`, `LARGO_CARRO = 0,18 m`, `ESPESOR_TOPE = 0,03 m`, `ANGULOS_MAQUETA = (3, 4, 5)`. Al confirmar
  las medidas del montaje basta con cambiar esos valores.

Los valores de μef "bajo/medio/alto" (0,15 / 0,30 / 0,60) y la Fb del modelo avanzado (1,00 N por defecto)
son **parámetros de simulación provisionales**; no corresponden a un material real hasta calibrarlos en la
maqueta.

---

## 4. Datos experimentales (CSV) — *función interna, no visible en la interfaz actual*

Formato (`datos/ejemplo.csv`), separador `;` o `,`, coma o punto decimal:

```
ensayo;repeticion;theta_deg;masa_kg;v0_m_s;modelo;mu_ef;Fb_N;d_exp_m;t_exp_s;observaciones
A2;1;5,0;0,350;0,95;A;0,30;;0,23;0,47;
```

* `v0_m_s`: velocidad medida al **inicio** de la zona de frenado.
* `modelo` A → use `mu_ef`; modelo B → use `Fb_N`.
* Error (%) = |sim − exp| / |exp| × 100. Si exp = 0 el error relativo no está definido: se muestra vacío
  y se reporta la diferencia absoluta.
* Las filas con el mismo `ensayo` se promedian (media ± desviación estándar).
* La columna `mu_ef_calibrado_ec15` calcula μef con la ecuación (15) a partir de v₀ y d_exp.

**Las filas de `datos/ejemplo.csv` son FICTICIAS** (marcadas así): solo muestran el formato.

---

## 5. Estructura

```
SIMULADOR_FRENADO_3D/
├── app.py                  Interfaz Streamlit (4 secciones: simulador, análisis, modelo, verificación)
├── fisica.py               Modelo matemático (fuente de verdad) y geometría de la maqueta
├── graficas.py             Figuras Plotly
├── experimental.py         Lectura de CSV y comparación con ensayos (conservado, no visible)
├── escena3d.html           Maqueta 3D (Three.js) + reproducción y mini-gráficas
├── static/vendor/          three.module.min.js (r160, MIT)
├── .streamlit/config.toml  Tema y servicio de archivos estáticos
├── datos/ejemplo.csv       Plantilla de formato (valores ficticios)
├── pruebas/test_fisica.py  57 pruebas automáticas
├── requirements.txt
├── instalar.bat
└── iniciar_simulador.bat
```

## 6. Problemas frecuentes

* **"python no se reconoce"**: reinstale Python marcando *Add python.exe to PATH*.
* **La escena 3D sale en blanco**: actualice el navegador (Chrome/Edge) y verifique que WebGL esté activo
  (aceleración por hardware). Recargue la página con F5.
* **Puerto ocupado**: cierre otras ventanas del simulador o cambie `--server.port 8501` por `8502` en
  `iniciar_simulador.bat`.
* **El proxy/antivirus bloquea la instalación**: ejecute los comandos de la sección 1 manualmente.
