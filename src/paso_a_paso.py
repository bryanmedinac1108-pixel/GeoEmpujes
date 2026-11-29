# Módulo de Desglose Algebraico Paso a Paso.                                                      # [V.1.3.1.0]
# Genera la reducción aritmética progresiva línea por línea para mostrar en pantalla y en PDF.   # [V.1.3.1.0]

import math                                                                                       # [V.1.3.1.0] Funciones trigonométricas y matemáticas estándar.
import re                                                                                         # [V.1.3.1.0] Expresiones regulares para detectar y reducir subexpresiones.
from calculo import calcular_K_dinamico, calcular_K_seed_whitman                                  # [V.1.3.1.0] Coeficientes sísmicos para sustitución en fórmulas.


def _fmt_num(val, dec=3):                                                                         # [V.1.3.1.0] Formatea números evitando ceros innecesarios al final.
    if abs(val) < 1e-12:                                                                          # [V.1.3.1.0] Trata valores residuales de punto flotante como cero exacto.
        val = 0.0                                                                                 # [V.1.3.1.0] Normaliza el valor a 0.0.
    txt = f"{val:.{dec}f}"                                                                        # [V.1.3.1.0] Aplica redondeo fijo a dec decimales.
    if "." in txt:                                                                                # [V.1.3.1.0] Si tiene punto decimal, limpia ceros a la derecha.
        txt = txt.rstrip("0").rstrip(".")                                                         # [V.1.3.1.0] Elimina ceros sobrantes y punto huérfano.
    return txt if txt != "-0" else "0"                                                            # [V.1.3.1.0] Evita representar el cero con signo negativo.


def _eval_seguro(expr_py):                                                                        # [V.1.3.1.0] Evalúa una expresión matemática en grados sexagesimales de forma segura.
    entorno = {                                                                                   # [V.1.3.1.0] Espacio de nombres restringido a funciones matemáticas.
        "__builtins__": {},                                                                       # [V.1.3.1.0] Bloquea funciones internas de Python por seguridad.
        "sin": lambda x: math.sin(math.radians(x)),                                               # [V.1.3.1.0] Seno con argumento en grados sexagesimales.
        "sen": lambda x: math.sin(math.radians(x)),                                               # [V.1.3.1.0] Alias en español para seno en grados.
        "cos": lambda x: math.cos(math.radians(x)),                                               # [V.1.3.1.0] Coseno con argumento en grados sexagesimales.
        "tan": lambda x: math.tan(math.radians(x)),                                               # [V.1.3.1.0] Tangente con argumento en grados sexagesimales.
        "atan": lambda x: math.degrees(math.atan(x)),                                             # [V.1.3.1.0] Arcotangente retornando grados sexagesimales.
        "asin": lambda x: math.degrees(math.asin(max(-1.0, min(1.0, x)))),                        # [V.1.3.1.0] Arcoseno protegido retornando grados.
        "sqrt": lambda x: math.sqrt(max(0.0, x)),                                                 # [V.1.3.1.0] Raíz cuadrada protegida contra negativos.
        "abs": abs,                                                                               # [V.1.3.1.0] Valor absoluto estándar.
        "pi": math.pi,                                                                            # [V.1.3.1.0] Constante matemática pi.
    }                                                                                             # [V.1.3.1.0] Fin del entorno matemático seguro.
    expr_clean = expr_py.replace("^", "**").replace("×", "*").replace("÷", "/")                   # [V.1.3.1.0] Normaliza operadores visuales a sintaxis Python.
    return float(eval(expr_clean, entorno, {}))                                                   # [V.1.3.1.0] Retorna el valor numérico flotante de la subexpresión.


def desglosar_operacion(expr_inicial, dec=3):                                                     # [V.1.3.1.0] Reduce una expresión algebraica paso a paso hasta el resultado final.
    actual = str(expr_inicial).strip()                                                            # [V.1.3.1.0] Toma la cadena inicial con los valores ya sustituidos.
    pasos = [actual]                                                                              # [V.1.3.1.0] Lista de pasos iniciando con la expresión sustituida.

    def _registrar(nueva):                                                                        # [V.1.3.1.0] Agrega un paso solo si cambió respecto al anterior.
        nonlocal actual                                                                           # [V.1.3.1.0] Permite actualizar la cadena actual en el ámbito externo.
        if nueva != actual:                                                                       # [V.1.3.1.0] Evita duplicar líneas idénticas en la reducción.
            actual = nueva                                                                        # [V.1.3.1.0] Actualiza el estado actual de la expresión.
            pasos.append(nueva)                                                                   # [V.1.3.1.0] Añade la nueva línea reducida al historial.

    # [V.1.3.1.0] Paso A y B combinados: primero simplifica paréntesis internos, luego evalúa f(num).
    patron_func = re.compile(r"\b(sin|sen|cos|tan|atan|asin|sqrt|abs)\(([-+]?\d+(?:\.\d+)?)\)")  # [V.1.3.1.0] Detecta f(número).
    patron_paren = re.compile(r"\(([^()]+)\)")                                                  # [V.1.3.1.0] Detecta paréntesis sin paréntesis anidados.
    for _ in range(25):                                                                           # [V.1.3.1.0] Límite de iteraciones para evitar ciclos infinitos.
        matches = list(patron_paren.finditer(actual))                                             # [V.1.3.1.0] Obtiene todos los paréntesis internos actuales.
        if not matches:                                                                           # [V.1.3.1.0] Si no hay paréntesis, pasa a reducción lineal.
            break                                                                                 # [V.1.3.1.0] Sale del bucle de paréntesis.
        cambio = False                                                                            # [V.1.3.1.0] Bandera que indica si se redujo algún paréntesis.
        nueva = actual                                                                            # [V.1.3.1.0] Copia la cadena para aplicar reemplazos.
        for m in reversed(matches):                                                               # [V.1.3.1.0] Procesa de derecha a izquierda para conservar índices.
            contenido = m.group(1).strip()                                                        # [V.1.3.1.0] Extrae el contenido interior del paréntesis.
            if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", contenido):                                 # [V.1.3.1.0] Si ya es un solo número (ej. (16)), quita los paréntesis.
                inicio, fin = m.span()                                                            # [V.1.3.1.0] Obtiene posiciones del paréntesis en la cadena.
                if inicio > 0 and nueva[inicio - 1].isalpha():                                    # [V.1.3.1.0] Si pertenece a una función f(x), evalúa f(x).
                    m_f = re.search(r"\b(sin|sen|cos|tan|atan|asin|sqrt|abs)$", nueva[:inicio])  # [V.1.3.1.0] Busca el nombre de la función previa.
                    if m_f:                                                                       # [V.1.3.1.0] Si encontró función previa, la evalúa completa.
                        val_f = _fmt_num(_eval_seguro(f"{m_f.group(1)}({contenido})"), dec + 1)   # [V.1.3.1.0] Calcula f(x).
                        nueva = nueva[:m_f.start()] + val_f + nueva[fin:]                         # [V.1.3.1.0] Reemplaza f(x) por su resultado numérico.
                        cambio = True                                                             # [V.1.3.1.0] Marca que hubo reducción.
                        continue                                                                  # [V.1.3.1.0] Continúa con el siguiente paréntesis.
                nueva = nueva[:inicio] + contenido + nueva[fin:]                                  # [V.1.3.1.0] Elimina paréntesis redundantes alrededor de número único.
                cambio = True                                                                     # [V.1.3.1.0] Marca que hubo simplificación.
            else:                                                                                 # [V.1.3.1.0] Si dentro hay una operación (ej. (1+3)), la evalúa.
                try:                                                                              # [V.1.3.1.0] Intenta evaluar la operación interna.
                    val_in = _fmt_num(_eval_seguro(contenido), dec + 1)                           # [V.1.3.1.0] Calcula el resultado del paréntesis interno.
                    inicio, fin = m.span()                                                        # [V.1.3.1.0] Obtiene límites del paréntesis.
                    es_arg_func = inicio > 0 and nueva[inicio - 1].isalpha()                      # [V.1.3.1.0] Conserva paréntesis solo si es argumento de función.
                    tiene_mas_ops = any(op in contenido for op in ("+", "-", "*", "/", "^"))      # [V.1.3.1.0] Verifica si había operación compuesta dentro.
                    reemplazo = f"({val_in})" if (es_arg_func or tiene_mas_ops and ("(" in nueva[:inicio] or ")" in nueva[fin:])) else val_in  # [V.1.3.1.0] Formato limpio.
                    nueva = nueva[:inicio] + reemplazo + nueva[fin:]                            # [V.1.3.1.0] Reemplaza el paréntesis evaluado.
                    cambio = True                                                                 # [V.1.3.1.0] Marca que hubo reducción.
                except Exception:                                                                 # [V.1.3.1.0] Ignora si aún contiene funciones pendientes.
                    pass                                                                          # [V.1.3.1.0] Continúa sin alterar.
        if not cambio:                                                                            # [V.1.3.1.0] Si no hubo cambios en esta pasada, detiene el bucle.
            break                                                                                 # [V.1.3.1.0] Sale del bucle de paréntesis.
        _registrar(nueva)                                                                         # [V.1.3.1.0] Registra la nueva línea reducida.

    for _ in range(15):                                                                           # [V.1.3.1.0] Evalúa funciones trigonométricas/raíces pendientes.
        if not patron_func.search(actual):                                                        # [V.1.3.1.0] Sale si ya no hay funciones f(num).
            break                                                                                 # [V.1.3.1.0] Interrumpe el bucle de funciones.
        nueva = patron_func.sub(lambda m: _fmt_num(_eval_seguro(m.group(0)), dec + 1), actual)    # [V.1.3.1.0] Reemplaza cada f(num) por su valor decimal.
        _registrar(nueva)                                                                         # [V.1.3.1.0] Registra el paso tras evaluar funciones.

    # [V.1.3.1.0] Paso C: Reduce potencias restantes, luego multiplicaciones/divisiones y finalmente sumas/restas.
    patron_pot = re.compile(r"([-+]?\d+(?:\.\d+)?)\s*\^\s*([-+]?\d+(?:\.\d+)?)")        # [V.1.3.1.0] Detecta a ^ b.
    if patron_pot.search(actual):                                                                 # [V.1.3.1.0] Si existen potencias pendientes en nivel raíz.
        nueva = patron_pot.sub(lambda m: _fmt_num(_eval_seguro(m.group(0)), dec + 1), actual)     # [V.1.3.1.0] Evalúa las potencias.
        _registrar(nueva)                                                                         # [V.1.3.1.0] Registra el paso tras potencias.

    patron_md = re.compile(r"([-+]?\d+(?:\.\d+)?)\s*([*/×÷])\s*([-+]?\d+(?:\.\d+)?)")     # [V.1.3.1.0] Detecta a * b o a / b.
    for _ in range(15):                                                                           # [V.1.3.1.0] Reduce productos y cocientes de izquierda a derecha.
        m = patron_md.search(actual)                                                              # [V.1.3.1.0] Busca la primera multiplicación o división.
        if not m:                                                                                 # [V.1.3.1.0] Sale cuando solo quedan sumas o restas.
            break                                                                                 # [V.1.3.1.0] Interrumpe el bucle de productos/cocientes.
        val_md = _fmt_num(_eval_seguro(m.group(0)), dec + 1)                                      # [V.1.3.1.0] Calcula el producto o cociente puntual.
        nueva = actual[:m.start()] + val_md + actual[m.end():]                                    # [V.1.3.1.0] Sustituye la suboperación en la cadena.
        _registrar(nueva)                                                                         # [V.1.3.1.0] Registra el paso intermedio.

    # [V.1.3.1.0] Paso D: Evalúa el resultado final consolidado de la expresión completa.
    try:                                                                                          # [V.1.3.1.0] Evalúa el valor final de la expresión completa.
        res_final = _fmt_num(_eval_seguro(actual), dec)                                           # [V.1.3.1.0] Formatea el resultado final con dec decimales.
        _registrar(res_final)                                                                     # [V.1.3.1.0] Añade el número final como última línea.
    except Exception:                                                                             # [V.1.3.1.0] Protección ante expresiones simbólicas no numéricas.
        pass                                                                                      # [V.1.3.1.0] Conserva los pasos obtenidos hasta el momento.

    return pasos                                                                                  # [V.1.3.1.0] Retorna la lista ordenada de pasos algebraicos.


def generar_memoria_paso_a_paso(resultado, scale_z=1.0, scale_p=1.0, scale_gamma=1.0, lbl_z="m", lbl_p="kPa", lbl_gamma="kN/m³"):  # [V.1.3.1.0]
    """[V.1.3.1.0] Construye la estructura completa de secciones, fórmulas, sustituciones y reducciones paso a paso."""  # [V.1.3.1.0]
    c = resultado.caso                                                                            # [V.1.3.1.0] Referencia al caso geotécnico calculado.
    lbl_F = f"{lbl_p}·{lbl_z}"                                                                    # [V.1.3.1.0] Etiqueta de fuerza por metro de muro (ej. kPa·m = kN/m).
    lbl_M = f"{lbl_p}·{lbl_z}²"                                                                   # [V.1.3.1.0] Etiqueta de momento por metro de muro (ej. kN·m/m).
    scale_F = scale_p * scale_z                                                                   # [V.1.3.1.0] Factor de escala para fuerzas lineales.
    bloques = []                                                                                  # [V.1.3.1.0] Lista de bloques estructurados para GUI y PDF.

    # [V.1.3.1.0] 1. Coeficientes de empuje lateral por estrato (K0, Ka, Kp y sísmicos).
    items_k = []                                                                                  # [V.1.3.1.0] Lista de cálculos de coeficientes por estrato.
    hay_sismo = abs(c.kh) > 1e-12 or abs(c.kv) > 1e-12                                            # [V.1.3.1.0] Verifica si existe solicitación sísmica.
    for i, est in enumerate(c.estratos):                                                          # [V.1.3.1.0] Recorre cada estrato del perfil.
        k_val = next((f.k for f in resultado.filas if f.estrato == i + 1), 0.0)                   # [V.1.3.1.0] Obtiene el coeficiente K calculado para el estrato.
        ocr_val = getattr(est, "ocr", 1.0)                                                        # [V.1.3.1.0] Obtiene el OCR del estrato (1.0 por defecto).
        if c.condicion == "reposo":                                                               # [V.1.3.1.0] Desglose paso a paso para condición en reposo.
            if ocr_val > 1.0:                                                                     # [V.1.3.1.0] Fórmula de Mayne & Kulhawy (1982).
                formula = "K0 = (1 - sen(φ')) * OCR ^ sen(φ')"                                   # [V.1.3.1.0] Expresión simbólica.
                expr = f"(1 - sen({est.phi})) * ({ocr_val} ^ sen({est.phi}))"                     # [V.1.3.1.0] Expresión sustituida.
            else:                                                                                 # [V.1.3.1.0] Fórmula de Jaky (1944).
                formula = "K0 = 1 - sen(φ')"                                                      # [V.1.3.1.0] Expresión simbólica.
                expr = f"1 - sen({est.phi})"                                                      # [V.1.3.1.0] Expresión sustituida.
            pasos = desglosar_operacion(expr, dec=4)                                              # [V.1.3.1.0] Genera los pasos intermedios de K0.
            pasos[-1] = f"{k_val:.4f}"                                                            # [V.1.3.1.0] Asegura coherencia exacta con el motor.
            items_k.append((f"Estrato {i+1} — Coeficiente en reposo K0", formula, pasos))         # [V.1.3.1.0] Agrega bloque de K0.
        elif c.metodo == "Rankine":                                                               # [V.1.3.1.0] Desglose paso a paso para Rankine.
            if abs(c.beta - 90.0) > 1e-5 and c.condicion == "activa":                             # [V.1.3.1.0] Caso muro inclinado (Chu, 1991).
                formula = f"Ka (Chu, 1991) con φ'={est.phi}°, α={c.alpha}°, β={c.beta}°"          # [V.1.3.1.0] Descripción simbólica.
                pasos = [f"Ka = {k_val:.4f}"]                                                     # [V.1.3.1.0] Resultado directo de Chu (1991).
            else:                                                                                 # [V.1.3.1.0] Fórmula analítica de Rankine.
                s1 = "-" if c.condicion == "activa" else "+"                                      # [V.1.3.1.0] Signo del numerador.
                s2 = "+" if c.condicion == "activa" else "-"                                      # [V.1.3.1.0] Signo del denominador.
                nom_k = "Ka" if c.condicion == "activa" else "Kp"                                 # [V.1.3.1.0] Nombre del coeficiente.
                formula = f"{nom_k} = cos(α) * (cos(α) {s1} sqrt(cos(α)^2 - cos(φ')^2)) / (cos(α) {s2} sqrt(cos(α)^2 - cos(φ')^2))"  # [V.1.3.1.0]
                expr = f"cos({c.alpha}) * (cos({c.alpha}) {s1} sqrt(cos({c.alpha})^2 - cos({est.phi})^2)) / (cos({c.alpha}) {s2} sqrt(cos({c.alpha})^2 - cos({est.phi})^2))"  # [V.1.3.1.0]
                pasos = desglosar_operacion(expr, dec=4)                                          # [V.1.3.1.0] Genera cada línea intermedia.
                pasos[-1] = f"{k_val:.4f}"                                                        # [V.1.3.1.0] Fija el valor final exacto.
            items_k.append((f"Estrato {i+1} — Rankine ({c.condicion})", formula, pasos))          # [V.1.3.1.0] Agrega bloque de Rankine.
        elif c.metodo == "Coulomb":                                                               # [V.1.3.1.0] Desglose paso a paso para Coulomb.
            if c.condicion == "activa":                                                           # [V.1.3.1.0] Coulomb activo paso a paso.
                formula = "Ka = sen(β + φ')^2 / (sen(β)^2 * sen(β - δ) * (1 + sqrt((sen(φ' + δ) * sen(φ' - α)) / (sen(β - δ) * sen(α + β))))^2)"  # [V.1.3.1.0]
                expr = f"sen({c.beta} + {est.phi})^2 / (sen({c.beta})^2 * sen({c.beta} - {est.delta}) * (1 + sqrt((sen({est.phi} + {est.delta}) * sen({est.phi} - {c.alpha})) / (sen({c.beta} - {est.delta}) * sen({c.alpha} + {c.beta}))))^2)"  # [V.1.3.1.0]
            else:                                                                                 # [V.1.3.1.0] Coulomb pasivo paso a paso.
                formula = "Kp = sen(β - φ')^2 / (sen(β)^2 * sen(β + δ) * (1 - sqrt((sen(φ' + δ) * sen(φ' + α)) / (sen(β + δ) * sen(α + β))))^2)"  # [V.1.3.1.0]
                expr = f"sen({c.beta} - {est.phi})^2 / (sen({c.beta})^2 * sen({c.beta} + {est.delta}) * (1 - sqrt((sen({est.phi} + {est.delta}) * sen({est.phi} + {c.alpha})) / (sen({c.beta} + {est.delta}) * sen({c.alpha} + {c.beta}))))^2)"  # [V.1.3.1.0]
            pasos = desglosar_operacion(expr, dec=4)                                              # [V.1.3.1.0] Reduce progresivamente la fórmula de Coulomb.
            pasos[-1] = f"{k_val:.4f}"                                                            # [V.1.3.1.0] Asegura precisión exacta.
            items_k.append((f"Estrato {i+1} — Coulomb ({c.condicion})", formula, pasos))          # [V.1.3.1.0] Agrega bloque de Coulomb.

        if hay_sismo and c.condicion in ("activa", "pasiva"):                                     # [V.1.3.1.0] Desglose sísmico si hay sismo.
            theta_deg = math.degrees(math.atan2(c.kh, 1.0 - c.kv))                                # [V.1.3.1.0] Ángulo sísmico θ en grados.
            pasos_th = desglosar_operacion(f"atan({c.kh} / (1 - {c.kv}))", dec=3)                 # [V.1.3.1.0] Reducción paso a paso de θ.
            pasos_th[-1] = f"{theta_deg:.3f}°"                                                    # [V.1.3.1.0] Resultado final de θ en grados.
            items_k.append((f"Estrato {i+1} — Ángulo inercial sísmico θ", "θ = atan(kh / (1 - kv))", pasos_th))  # [V.1.3.1.0]

            ke = calcular_K_dinamico(est.phi, c.alpha, c.beta, est.delta, c.kh, c.kv, c.condicion)  # [V.1.3.1.0] Coeficiente Mononobe-Okabe.
            ke_sw = calcular_K_seed_whitman(est.phi, c.alpha, c.beta, est.delta, c.kh, c.kv, c.condicion)  # [V.1.3.1.0] Coeficiente Seed & Whitman.
            th_r = round(theta_deg, 3)                                                            # [V.1.3.1.0] Valor redondeado para visualización limpia.
            if c.condicion == "activa":                                                           # [V.1.3.1.0] Desglose Mononobe-Okabe activo.
                f_mo = "K_AE = sen(β + φ' - θ)^2 / (cos(θ) * sen(β)^2 * sen(β - δ - θ) * (1 + sqrt((sen(φ' + δ) * sen(φ' - α - θ)) / (sen(β - δ - θ) * sen(α + β))))^2)"  # [V.1.3.1.0]
                e_mo = f"sen({c.beta} + {est.phi} - {th_r})^2 / (cos({th_r}) * sen({c.beta})^2 * sen({c.beta} - {est.delta} - {th_r}) * (1 + sqrt((sen({est.phi} + {est.delta}) * sen({est.phi} - {c.alpha} - {th_r})) / (sen({c.beta} - {est.delta} - {th_r}) * sen({c.alpha} + {c.beta}))))^2)"  # [V.1.3.1.0]
                p_mo = desglosar_operacion(e_mo, dec=4)                                           # [V.1.3.1.0] Pasos de Mononobe-Okabe.
                p_mo[-1] = f"{ke:.4f}"                                                            # [V.1.3.1.0] Resultado final K_AE.
                items_k.append((f"Estrato {i+1} — Mononobe-Okabe (K_AE)", f_mo, p_mo))            # [V.1.3.1.0] Agrega bloque M-O.

                b_mod = round(c.beta - theta_deg, 3)                                              # [V.1.3.1.0] Ángulo β' = β - θ.
                a_mod = round(c.alpha + theta_deg, 3)                                             # [V.1.3.1.0] Ángulo α' = α + θ.
                f_sw = "Seed & Whitman: β' = β - θ, α' = α + θ -> Coulomb(φ', α', β', δ)"        # [V.1.3.1.0] Descripción Seed & Whitman.
                p_sw = [                                                                          # [V.1.3.1.0] Pasos explícitos de Seed & Whitman.
                    f"β' = {c.beta} - {th_r} = {b_mod}°  |  α' = {c.alpha} + {th_r} = {a_mod}°",  # [V.1.3.1.0] Sustitución angular.
                    f"Coulomb({est.phi}°, {a_mod}°, {b_mod}°, {est.delta}°) = {ke_sw:.4f}"        # [V.1.3.1.0] Evaluación final.
                ]                                                                                 # [V.1.3.1.0] Fin pasos Seed & Whitman.
                items_k.append((f"Estrato {i+1} — Seed & Whitman (K_AE)", f_sw, p_sw))            # [V.1.3.1.0] Agrega bloque S-W.

    bloques.append(("1. Cálculo de Coeficientes de Empuje (Paso a Paso)", items_k))              # [V.1.3.1.0] Registra sección 1 en la memoria.

    # [V.1.3.1.0] 2. Esfuerzos verticales efectivos y presiones laterales en cotas críticas.
    items_esf = []                                                                                # [V.1.3.1.0] Lista de cálculos en profundidades críticas.
    criticos = []                                                                                 # [V.1.3.1.0] Puntos singulares del perfil.
    for i, f in enumerate(resultado.filas):                                                       # [V.1.3.1.0] Identifica cotas de cambio de estrato, NF y base.
        if i == 0:                                                                                # [V.1.3.1.0] Cima del muro.
            criticos.append((f, "Cima del muro"))                                                 # [V.1.3.1.0] Registra z = 0.
            continue                                                                              # [V.1.3.1.0] Continúa al siguiente punto.
        prev = resultado.filas[i - 1]                                                             # [V.1.3.1.0] Fila inmediata superior.
        if prev.estrato != f.estrato:                                                             # [V.1.3.1.0] Frontera entre dos estratos distintos.
            criticos.append((prev, f"Base Estrato {prev.estrato}"))                               # [V.1.3.1.0] Cota final del estrato superior.
            criticos.append((f, f"Techo Estrato {f.estrato}"))                                    # [V.1.3.1.0] Cota inicial del estrato inferior.
        elif prev.agua == 0 and f.agua > 0:                                                       # [V.1.3.1.0] Aparición del nivel freático.
            criticos.append((f, "Nivel Freático (NF)"))                                           # [V.1.3.1.0] Cota del nivel freático.
        elif i == len(resultado.filas) - 1:                                                       # [V.1.3.1.0] Base del muro.
            criticos.append((f, f"Base del Muro (Estrato {f.estrato})"))                          # [V.1.3.1.0] Cota z = H.

    for f, desc in criticos:                                                                      # [V.1.3.1.0] Desglosa las operaciones en cada cota crítica.
        z_s = f.z * scale_z                                                                       # [V.1.3.1.0] Profundidad escalada.
        sv_s = f.sigma_v * scale_p                                                                # [V.1.3.1.0] Esfuerzo vertical efectivo escalado.
        sh_s = f.suelo * scale_p                                                                  # [V.1.3.1.0] Presión horizontal del suelo escalada.
        est = c.estratos[f.estrato - 1]                                                           # [V.1.3.1.0] Estrato correspondiente.
        c_val = est.cohesion * scale_p                                                            # [V.1.3.1.0] Cohesión escalada.
        if c_val > 0 and c.condicion == "activa":                                                 # [V.1.3.1.0] Presión activa con cohesión.
            form = f"σh = σ'v * K - 2 * c' * sqrt(K)  [z = {z_s:.2f} {lbl_z}]"                    # [V.1.3.1.0] Fórmula simbólica.
            expr = f"({sv_s:.2f} * {f.k:.4f}) - (2 * {c_val:.2f} * sqrt({f.k:.4f}))"              # [V.1.3.1.0] Sustitución numérica.
            pasos = desglosar_operacion(expr, dec=2)                                              # [V.1.3.1.0] Reducción paso a paso.
            pasos[-1] = f"{sh_s:.2f} {lbl_p}"                                                     # [V.1.3.1.0] Resultado con unidad.
        elif c_val > 0 and c.condicion == "pasiva":                                               # [V.1.3.1.0] Presión pasiva con cohesión.
            form = f"σh = σ'v * K + 2 * c' * sqrt(K)  [z = {z_s:.2f} {lbl_z}]"                    # [V.1.3.1.0] Fórmula simbólica.
            expr = f"({sv_s:.2f} * {f.k:.4f}) + (2 * {c_val:.2f} * sqrt({f.k:.4f}))"              # [V.1.3.1.0] Sustitución numérica.
            pasos = desglosar_operacion(expr, dec=2)                                              # [V.1.3.1.0] Reducción paso a paso.
            pasos[-1] = f"{sh_s:.2f} {lbl_p}"                                                     # [V.1.3.1.0] Resultado con unidad.
        else:                                                                                     # [V.1.3.1.0] Presión granular sin cohesión.
            form = f"σh = σ'v * K  [z = {z_s:.2f} {lbl_z}]"                                       # [V.1.3.1.0] Fórmula simbólica.
            expr = f"{sv_s:.2f} * {f.k:.4f}"                                                      # [V.1.3.1.0] Sustitución numérica.
            pasos = desglosar_operacion(expr, dec=2)                                              # [V.1.3.1.0] Reducción paso a paso.
            pasos[-1] = f"{sh_s:.2f} {lbl_p}"                                                     # [V.1.3.1.0] Resultado con unidad.
        if f.agua > 1e-6 and c.z_agua is not None:                                                # [V.1.3.1.0] Agrega cálculo de presión de poros si existe agua.
            hw_s = max(0.0, (f.z - c.z_agua) * scale_z)                                           # [V.1.3.1.0] Columna de agua hw.
            gw_s = c.gamma_agua * scale_gamma                                                     # [V.1.3.1.0] Peso unitario del agua escalado.
            p_u = desglosar_operacion(f"{gw_s:.2f} * {hw_s:.2f}", dec=2)                          # [V.1.3.1.0] Pasos de u = γw * hw.
            pasos.append(f"Presión de poros: u = {' = '.join(p_u)} {lbl_p}")                      # [V.1.3.1.0] Añade línea de presión hidrostática.
        items_esf.append((f"z = {z_s:.2f} {lbl_z} ({desc}) | σ'v = {sv_s:.2f} {lbl_p}", form, pasos))  # [V.1.3.1.0] Registra cota.

    bloques.append(("2. Esfuerzos Horizontales en Puntos Críticos (Paso a Paso)", items_esf))       # [V.1.3.1.0] Registra sección 2 en la memoria.

    # [V.1.3.1.0] 3. Integración de áreas geométricas elementales (E1, E2, ...).
    items_areas = []                                                                              # [V.1.3.1.0] Lista de desglose de áreas geométricas.
    for d in resultado.detalles:                                                                  # [V.1.3.1.0] Recorre cada área elemental calculada.
        if abs(d.fuerza * scale_F) <= 0.005:                                                      # [V.1.3.1.0] Omite áreas nulas o despreciables.
            continue                                                                              # [V.1.3.1.0] Pasa al siguiente detalle.
        f_val = d.fuerza * scale_F                                                                # [V.1.3.1.0] Fuerza resultante escalada.
        h_s = d.h_tramo * scale_z                                                                 # [V.1.3.1.0] Altura del tramo escalada.
        p1_s = d.p_calc * scale_p                                                                 # [V.1.3.1.0] Ordenada base de presión escalada.
        y_s = d.y_base * scale_z                                                                  # [V.1.3.1.0] Brazo respecto a la base escalado.
        if d.forma == "Triángulo":                                                                # [V.1.3.1.0] Área de triángulo: (base * altura) / 2.
            form = f"E{d.id} = (p_base * h) / 2"                                                  # [V.1.3.1.0] Fórmula del triángulo.
            expr = f"({p1_s:.2f} * {h_s:.2f}) / 2"                                                # [V.1.3.1.0] Sustitución numérica.
            pasos = desglosar_operacion(expr, dec=3)                                              # [V.1.3.1.0] Reducción aritmética paso a paso.
            pasos[-1] = f"{f_val:.3f} {lbl_F}  (Brazo y{d.id} = {y_s:.3f} {lbl_z})"               # [V.1.3.1.0] Resultado final y brazo.
        elif d.forma == "Rectángulo":                                                             # [V.1.3.1.0] Área de rectángulo: base * altura.
            form = f"E{d.id} = p_base * h"                                                        # [V.1.3.1.0] Fórmula del rectángulo.
            expr = f"{p1_s:.2f} * {h_s:.2f}"                                                      # [V.1.3.1.0] Sustitución numérica.
            pasos = desglosar_operacion(expr, dec=3)                                              # [V.1.3.1.0] Reducción aritmética paso a paso.
            pasos[-1] = f"{f_val:.3f} {lbl_F}  (Brazo y{d.id} = {y_s:.3f} {lbl_z})"               # [V.1.3.1.0] Resultado final y brazo.
        else:                                                                                     # [V.1.3.1.0] Integración numérica o fórmula de Jarquio.
            form = f"E{d.id} ({d.forma})"                                                         # [V.1.3.1.0] Etiqueta del método.
            pasos = [f"E{d.id} = {f_val:.3f} {lbl_F}  (Brazo y{d.id} = {y_s:.3f} {lbl_z})"]       # [V.1.3.1.0] Resultado integrado.
        items_areas.append((f"Área E{d.id} — {d.componente} ({d.forma})", form, pasos))           # [V.1.3.1.0] Agrega área a la lista.

    bloques.append(("3. Cálculo de Fuerzas Parciales por Áreas (Paso a Paso)", items_areas))      # [V.1.3.1.0] Registra sección 3 en la memoria.

    # [V.1.3.1.0] 4. Resultante total, momento respecto a la base y punto de aplicación y_T.
    items_tot = []                                                                                # [V.1.3.1.0] Lista de sumatorias finales.
    terminos_F = []                                                                               # [V.1.3.1.0] Términos individuales de fuerza para sumar.
    terminos_M = []                                                                               # [V.1.3.1.0] Términos individuales de producto F * y para momento.
    for nombre_c in ["Suelo", "Agua", "Sobrecarga", "Incremento sísmico"]:                        # [V.1.3.1.0] Recorre las 4 componentes principales.
        vals = resultado.componentes.get(nombre_c, (0.0, 0.0, 0.0))                               # [V.1.3.1.0] Obtiene (F, M, y) de la componente.
        if abs(vals[0] * scale_F) > 0.005:                                                        # [V.1.3.1.0] Incluye solo componentes activas.
            fv = vals[0] * scale_F                                                                # [V.1.3.1.0] Fuerza escalada.
            yv = vals[2] * scale_z                                                                # [V.1.3.1.0] Brazo escalado.
            terminos_F.append(f"{fv:.3f}")                                                        # [V.1.3.1.0] Añade sumando de fuerza.
            terminos_M.append(f"({fv:.3f} * {yv:.3f})")                                           # [V.1.3.1.0] Añade producto F * y.

    if terminos_F:                                                                                # [V.1.3.1.0] Si hay componentes activas, desglosa suma y división.
        expr_F = " + ".join(terminos_F)                                                           # [V.1.3.1.0] Expresión de suma de fuerzas.
        pasos_F = desglosar_operacion(expr_F, dec=3)                                              # [V.1.3.1.0] Reduce la suma paso a paso.
        pasos_F[-1] = f"{resultado.total * scale_F:.3f} {lbl_F}"                                  # [V.1.3.1.0] Valor total de empuje.
        items_tot.append(("Empuje Lateral Resultante Total (E_total)", "E_total = Σ P_i", pasos_F))  # [V.1.3.1.0] Agrega bloque de E_total.

        expr_M = " + ".join(terminos_M)                                                           # [V.1.3.1.0] Expresión de suma de momentos.
        pasos_M = desglosar_operacion(expr_M, dec=3)                                              # [V.1.3.1.0] Reduce cada producto y luego la suma.
        m_tot_s = resultado.momento * scale_F * scale_z                                           # [V.1.3.1.0] Momento total escalado.
        pasos_M[-1] = f"{m_tot_s:.3f} {lbl_M}"                                                    # [V.1.3.1.0] Valor total de momento.
        items_tot.append(("Momento Total Respecto a la Base (M_total)", "M_total = Σ (P_i * y_i)", pasos_M))  # [V.1.3.1.0] Agrega bloque de M_total.

        e_tot_s = resultado.total * scale_F                                                       # [V.1.3.1.0] Empuje total escalado.
        expr_Y = f"{m_tot_s:.3f} / {e_tot_s:.3f}"                                                 # [V.1.3.1.0] Cociente M_total / E_total.
        pasos_Y = desglosar_operacion(expr_Y, dec=3)                                              # [V.1.3.1.0] Reduce división paso a paso.
        pasos_Y[-1] = f"{resultado.y * scale_z:.3f} {lbl_z}"                                      # [V.1.3.1.0] Altura final y_T.
        items_tot.append(("Altura de Aplicación Resultante (y_T)", "y_T = M_total / E_total", pasos_Y))  # [V.1.3.1.0] Agrega bloque de y_T.

    bloques.append(("4. Resultante Total y Línea de Acción (Paso a Paso)", items_tot))             # [V.1.3.1.0] Registra sección 4 en la memoria.
    return bloques                                                                                # [V.1.3.1.0] Retorna los 4 bloques estructurados.


def formatear_expresion_matematica(expr_str: str) -> str:  # [V.1.3.1.4] Convierte expresiones estilo código/ASCII a notación matemática limpia.
    s = str(expr_str)  # [V.1.3.1.4] Asegura tipo cadena.
    s = s.replace("sqrt(", "√(")  # [V.1.3.1.4] Reemplaza sqrt(...) por símbolo radical √(...).
    s = s.replace("sin(", "sen(")  # [V.1.3.1.4] Usa notación trigonométrica sen(...).
    s = s.replace("atan(", "arctan(")  # [V.1.3.1.4] Usa arctan(...) en lugar de atan(...).
    s = s.replace("^2", "²")  # [V.1.3.1.4] Reemplaza exponente ^2 por superíndice ².
    s = s.replace("^3", "³")  # [V.1.3.1.4] Reemplaza exponente ^3 por superíndice ³.
    s = s.replace("*", " · ")  # [V.1.3.1.4] Reemplaza asterisco * por punto medio ·.
    return s  # [V.1.3.1.4] Retorna expresión con presentación matemática limpia.
