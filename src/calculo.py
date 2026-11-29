# Módulo de Cálculo Geotécnico - Unidad 1.                                                          # [V.1.3.1.0]
# Aplicación de Coulomb / Rankine para K estático, Mononobe-Okabe para sismo, Jarquio y Boussinesq. # [V.1.3.1.0]
# Incorporación del cálculo de la Profundidad de la Grieta de Tensión (z_c) y anulación de tracción. # [V.1.3.1.0]
# Incorporación del método simplificado de Seed y Whitman para la comparativa sísmica de clase.     # [V.1.3.1.0]
# Incorpora Mayne & Kulhawy (OCR), Chu (1991), Mazindrani & Ganjali (1997), grieta antes/después,   # [V.1.3.1.0]
# ponderación Ka/K0, descomposición Ph/Pv, comparativa completa sismo y desplazamiento pasivo Δx.  # [V.1.3.1.0]

import math                                                                                           # [V.1.3.1.0] Funciones trigonométricas y operaciones matemáticas estándar.
from modelos import Caso, Resultado, FilaResultado, AreaDetalle                                       # [V.1.3.1.0] Estructuras de datos del modelo geotécnico.

# [V.1.3.1.0] Tabla referencial de desplazamientos laterales relativos (Δx / H) para estado pasivo (Clase 3).
RANGOS_DESPLAZAMIENTO_PASIVO = {                                                                      # [V.1.3.1.0] Diccionario de rangos (mínimo, máximo) de Δx/H por tipo de suelo.
    "Arena densa": (0.005, 0.010),                                                                    # [V.1.3.1.0] Arena densa: requiere 0.5% a 1.0% de H.
    "Arena media": (0.010, 0.020),                                                                    # [V.1.3.1.0] Arena media: requiere 1.0% a 2.0% de H.
    "Arena suelta": (0.020, 0.040),                                                                   # [V.1.3.1.0] Arena suelta: requiere 2.0% a 4.0% de H.
    "Arcilla rígida": (0.010, 0.020),                                                                 # [V.1.3.1.0] Arcilla rígida: requiere 1.0% a 2.0% de H.
    "Arcilla blanda": (0.020, 0.050),                                                                 # [V.1.3.1.0] Arcilla blanda: requiere 2.0% a 5.0% de H.
}                                                                                                     # [V.1.3.1.0] Fin de la tabla referencial de desplazamientos pasivos.


def calcular_K0(phi, ocr=1.0):                                                                        # [V.1.3.1.0] Calcula K0 por Jaky (1944) o Mayne & Kulhawy (1982) si OCR > 1.
    phi_r = math.radians(phi)                                                                         # [V.1.3.1.0] Convierte el ángulo de fricción interna efectiva φ' a radianes.
    k0_nc = 1.0 - math.sin(phi_r)                                                                     # [V.1.3.1.0] Fórmula de Jaky para suelos normalmente consolidados: 1 - sen(φ').
    if ocr is not None and ocr > 1.0:                                                                 # [V.1.3.1.0] Evalúa si existe sobreconsolidación (OCR > 1).
        return k0_nc * (ocr ** math.sin(phi_r))                                                       # [V.1.3.1.0] Fórmula de Mayne & Kulhawy (1982): (1 - sen φ') * OCR^(sen φ').
    return k0_nc                                                                                      # [V.1.3.1.0] Retorna el coeficiente K0 normalmente consolidado.


def calcular_Ka_chu_1991(phi, alpha, beta):                                                           # [V.1.3.1.0] Generalización de Rankine con muro inclinado y talud inclinado (Chu, 1991).
    phi_r = math.radians(phi)                                                                         # [V.1.3.1.0] Convierte el ángulo de fricción interna φ' a radianes.
    alpha_r = math.radians(alpha)                                                                     # [V.1.3.1.0] Convierte el ángulo de inclinación del relleno α a radianes.
    theta_muro_r = math.radians(90.0 - beta)                                                          # [V.1.3.1.0] Calcula inclinación del trasdós respecto a la vertical θ = 90° - β.
    if abs(alpha) >= phi:                                                                             # [V.1.3.1.0] Evita que la pendiente del relleno iguale o supere φ' en la raíz.
        alpha_r = math.radians(max(-phi + 0.01, min(phi - 0.01, alpha)))                              # [V.1.3.1.0] Acota α dentro del dominio físicamente estable (-φ', +φ').
    sin_psi = max(-1.0, min(1.0, math.sin(alpha_r) / max(math.sin(phi_r), 1e-9)))                     # [V.1.3.1.0] Razón sen(α)/sen(φ') acotada al intervalo [-1, 1].
    psi_r = math.asin(sin_psi)                                                                        # [V.1.3.1.0] Ángulo auxiliar ψ = arcsen(sen α / sen φ') de Chu (1991).
    xi_r = psi_r - alpha_r + 2.0 * theta_muro_r                                                       # [V.1.3.1.0] Ángulo combinado ξ = ψ - α + 2θ usado en la expresión de Chu.
    num = math.cos(alpha_r) * math.sqrt(max(0.0, 1.0 + math.sin(phi_r)**2 - 2.0 * math.sin(phi_r) * math.cos(xi_r)))  # [V.1.3.1.0] Numerador de Chu (1991).
    den = (math.cos(theta_muro_r)**2) * (math.cos(alpha_r) + math.sqrt(max(0.0, math.sin(phi_r)**2 - math.sin(alpha_r)**2)))  # [V.1.3.1.0] Denominador de Chu (1991).
    return num / den if abs(den) > 1e-9 else 0.0                                                      # [V.1.3.1.0] Retorna el coeficiente activo generalizado Ka de Chu (1991).


def calcular_Ka_mazindrani_ganjali(phi, alpha, cohesion, sigma_v):                                    # [V.1.3.1.0] Rankine generalizado con cohesión y relleno inclinado (Mazindrani & Ganjali, 1997).
    phi_r = math.radians(phi)                                                                         # [V.1.3.1.0] Convierte el ángulo de fricción interna φ' a radianes.
    alpha_r = math.radians(alpha)                                                                     # [V.1.3.1.0] Convierte la pendiente del relleno α a radianes.
    cos_a = math.cos(alpha_r)                                                                         # [V.1.3.1.0] Coseno de la pendiente del relleno cos(α).
    cos_p = math.cos(phi_r)                                                                           # [V.1.3.1.0] Coseno del ángulo de fricción interna cos(φ').
    sin_p = math.sin(phi_r)                                                                           # [V.1.3.1.0] Seno del ángulo de fricción interna sen(φ').
    sv_eff = max(sigma_v, 1e-3)                                                                       # [V.1.3.1.0] Evita división por cero cuando σ'v = 0 en la corona.
    c_norm = cohesion / sv_eff                                                                        # [V.1.3.1.0] Parámetro adimensional normalizado c' / (γ·z) = c' / σ'v.
    termino_raiz = cos_a**2 - cos_p**2 + 4.0 * (c_norm**2) * (cos_p**2) + 4.0 * c_norm * cos_a * sin_p * cos_p  # [V.1.3.1.0] Radicando de Mazindrani & Ganjali.
    raiz = math.sqrt(max(0.0, termino_raiz))                                                          # [V.1.3.1.0] Raíz cuadrada protegida contra valores negativos.
    ka_mg = (1.0 / (cos_p**2)) * (2.0 * (cos_a**2) + 2.0 * c_norm * cos_a * sin_p - 2.0 * cos_a * raiz) - 1.0  # [V.1.3.1.0] Coeficiente Ka' de Mazindrani & Ganjali.
    return ka_mg                                                                                      # [V.1.3.1.0] Retorna el coeficiente Ka' efectivo para el esfuerzo σ'v.


def calcular_angulo_plano_falla(phi, alpha, beta, delta, condicion, metodo):                          # [V.1.3.1.0] Determina el ángulo del plano de falla crítico θ_f (°).
    phi_r, alpha_r, beta_r, delta_r = map(math.radians, [phi, alpha, beta, delta])                    # [V.1.3.1.0] Convierte todos los ángulos geométricos a radianes.
    if condicion == 'reposo':                                                                         # [V.1.3.1.0] En estado en reposo no se forma superficie de rotura plástica.
        return 0.0                                                                                    # [V.1.3.1.0] Retorna 0.0° como indicador sin cuña de falla.
    if metodo == 'Rankine' and abs(alpha) < 1e-5 and abs(beta - 90.0) < 1e-5:                         # [V.1.3.1.0] Caso clásico de Rankine (muro vertical y relleno horizontal).
        return 45.0 + (phi / 2.0) if condicion == 'activa' else 45.0 - (phi / 2.0)                    # [V.1.3.1.0] Fórmula clásica 45° + φ'/2 (activa) o 45° - φ'/2 (pasiva).
    if metodo == 'Rankine':                                                                           # [V.1.3.1.0] Caso Rankine con superficie de relleno inclinada un ángulo α.
        sin_ratio = max(-1.0, min(1.0, math.sin(alpha_r) / max(math.sin(phi_r), 1e-9)))               # [V.1.3.1.0] Relación sen(α)/sen(φ') acotada a [-1, 1].
        eps = math.asin(sin_ratio)                                                                    # [V.1.3.1.0] Ángulo auxiliar ε del círculo de Mohr inclinado.
        if condicion == 'activa':                                                                     # [V.1.3.1.0] Orientación del plano de falla activo en talud inclinado.
            return 45.0 + (phi / 2.0) + (alpha / 2.0) - math.degrees(eps) / 2.0                       # [V.1.3.1.0] Ángulo crítico activo respecto a la horizontal (°).
        return 45.0 - (phi / 2.0) + (alpha / 2.0) + math.degrees(eps) / 2.0                           # [V.1.3.1.0] Ángulo crítico pasivo respecto a la horizontal (°).
    mejor_ang = 45.0 + (phi / 2.0) if condicion == 'activa' else 45.0 - (phi / 2.0)                   # [V.1.3.1.0] Inicializa ángulo de búsqueda para la cuña de Coulomb.
    extremo = -1e18 if condicion == 'activa' else 1e18                                                # [V.1.3.1.0] Inicializa el extremo a optimizar (máximo activo, mínimo pasivo).
    for deg_10 in range(int((alpha + 1) * 10), int((beta - 1) * 10)):                                 # [V.1.3.1.0] Barre planos de falla ρ cada 0.1° entre α y β.
        rho = math.radians(deg_10 / 10.0)                                                             # [V.1.3.1.0] Convierte el ángulo tentativo de cuña ρ a radianes.
        w_adim = math.sin(beta_r - rho) * math.sin(beta_r - alpha_r) / max(math.sin(rho - alpha_r), 1e-9)  #Factor geométrico de peso de la cuña.
        if condicion == 'activa':                                                                     # [V.1.3.1.0] Búsqueda del máximo empuje activo en Coulomb.
            den = math.sin(beta_r - delta_r - phi_r + rho)                                            # [V.1.3.1.0] Denominador del equilibrio vectorial activo.
            if den <= 1e-6: continue                                                                  # [V.1.3.1.0] Descarta ángulos fuera del dominio físico.
            p_adim = w_adim * math.sin(rho - phi_r) / den                                             # [V.1.3.1.0] Empuje activo adimensional para el plano ρ.
            if p_adim > extremo:                                                                      # [V.1.3.1.0] Actualiza el plano crítico si se halló un empuje mayor.
                extremo = p_adim                                                                      # [V.1.3.1.0] Guarda el nuevo máximo empuje adimensional.
                mejor_ang = deg_10 / 10.0                                                             # [V.1.3.1.0] Guarda el ángulo crítico de falla en grados.
        else:                                                                                         # [V.1.3.1.0] Búsqueda del mínimo empuje pasivo en Coulomb.
            den = math.sin(beta_r + delta_r + phi_r - rho)                                            # [V.1.3.1.0] Denominador del equilibrio vectorial pasivo.
            if den <= 1e-6: continue                                                                  # [V.1.3.1.0] Descarta ángulos fuera del dominio físico.
            p_adim = w_adim * math.sin(rho + phi_r) / den                                             # [V.1.3.1.0] Empuje pasivo adimensional para el plano ρ.
            if p_adim < extremo:                                                                      # [V.1.3.1.0] Actualiza el plano crítico si se halló una resistencia menor.
                extremo = p_adim                                                                      # [V.1.3.1.0] Guarda el nuevo mínimo empuje pasivo adimensional.
                mejor_ang = deg_10 / 10.0                                                             # [V.1.3.1.0] Guarda el ángulo crítico de falla en grados.
    return mejor_ang                                                                                  # [V.1.3.1.0] Retorna el ángulo crítico de la superficie de falla (°).


def calcular_K_estatico(phi, alpha, beta, delta, condicion, metodo, ocr=1.0):                         # [V.1.3.1.0] Calcula Ka, Kp o K0 (incluyendo OCR y Chu 1991).
    phi_r, alpha_r, beta_r, delta_r = map(math.radians, [phi, alpha, beta, delta])                    # [V.1.3.1.0] Convierte los ángulos de entrada a radianes.
    if condicion == 'reposo':                                                                         # [V.1.3.1.0] Evalúa si la condición solicitada es empuje en reposo.
        return calcular_K0(phi, ocr)                                                                  # [V.1.3.1.0] Aplica Jaky (1944) o Mayne & Kulhawy (1982) según OCR.
    if metodo == 'Rankine':                                                                           # [V.1.3.1.0] Evalúa si el método seleccionado es la teoría de Rankine.
        if abs(beta - 90.0) > 1e-5 and condicion == 'activa':                                         # [V.1.3.1.0] Si el muro está inclinado (β != 90°), usa Chu (1991).
            return calcular_Ka_chu_1991(phi, alpha, beta)                                             # [V.1.3.1.0] Retorna Ka generalizado de Chu (1991).
        cos_a = math.cos(alpha_r)                                                                     # [V.1.3.1.0] Coseno del ángulo de inclinación del relleno α.
        raiz = math.sqrt(abs(math.cos(alpha_r)**2 - math.cos(phi_r)**2))                              # [V.1.3.1.0] Radical de Rankine protegido con valor absoluto.
        if condicion == 'activa':                                                                     # [V.1.3.1.0] Condición activa de Rankine.
            return cos_a * ((cos_a - raiz) / (cos_a + raiz))                                          # [V.1.3.1.0] Retorna coeficiente activo Ka de Rankine.
        else:                                                                                         # [V.1.3.1.0] Condición pasiva de Rankine.
            return cos_a * ((cos_a + raiz) / (cos_a - raiz))                                          # [V.1.3.1.0] Retorna coeficiente pasivo Kp de Rankine.
    if metodo == 'Coulomb':                                                                           # [V.1.3.1.0] Evalúa si el método seleccionado es la teoría de Coulomb.
        sen_b = math.sin(beta_r)                                                                      # [V.1.3.1.0] Seno del ángulo de inclinación del trasdós β.
        if condicion == 'activa':                                                                     # [V.1.3.1.0] Resolución para condición activa de Coulomb.
            num = math.sin(beta_r + phi_r)**2                                                         # [V.1.3.1.0] Numerador sen²(β + φ') de Coulomb activo.
            den1 = sen_b**2 * math.sin(beta_r - delta_r)                                              # [V.1.3.1.0] Primer factor del denominador de Coulomb activo.
            val_raiz = (math.sin(phi_r + delta_r)*math.sin(phi_r - alpha_r))/(math.sin(beta_r - delta_r)*math.sin(alpha_r + beta_r))  # [V.1.3.1.0] Radicando de Coulomb activo.
            if val_raiz < 0: val_raiz = 0                                                             # [V.1.3.1.0] Evita raíces negativas si α > φ'.
            den2 = (1.0 + math.sqrt(val_raiz))**2                                                     # [V.1.3.1.0] Segundo factor cuadrático del denominador.
            return num / (den1 * den2) if den1*den2 != 0 else 0.0                                     # [V.1.3.1.0] Retorna Ka de Coulomb protegiendo división por cero.
        else:                                                                                         # [V.1.3.1.0] Resolución para condición pasiva de Coulomb.
            num = math.sin(beta_r - phi_r)**2                                                         # [V.1.3.1.0] Numerador sen²(β - φ') de Coulomb pasivo.
            den1 = sen_b**2 * math.sin(beta_r + delta_r)                                              # [V.1.3.1.0] Primer factor del denominador de Coulomb pasivo.
            val_raiz = (math.sin(phi_r + delta_r)*math.sin(phi_r + alpha_r))/(math.sin(beta_r + delta_r)*math.sin(alpha_r + beta_r))  # [V.1.3.1.0] Radicando de Coulomb pasivo.
            if val_raiz < 0: val_raiz = 0                                                             # [V.1.3.1.0] Evita raíces negativas en el radicando pasivo.
            den2 = (1.0 - math.sqrt(val_raiz))**2                                                     # [V.1.3.1.0] Segundo factor cuadrático del denominador pasivo.
            return num / (den1 * den2) if den1*den2 != 0 else 0.0                                     # [V.1.3.1.0] Retorna Kp de Coulomb protegiendo división por cero.
    return 0.0                                                                                        # [V.1.3.1.0] Retorno por defecto si no coincide ningún método.


def calcular_K_dinamico(phi, alpha, beta, delta, kh, kv, condicion='activa'):                         # [V.1.3.1.0] Coeficiente dinámico de Mononobe-Okabe (activo Kae y pasivo Kpe).
    if kh == 0 and kv == 0:                                                                           # [V.1.3.1.0] Si no hay aceleración sísmica, coincide con Coulomb estático.
        return calcular_K_estatico(phi, alpha, beta, delta, condicion, 'Coulomb')                     # [V.1.3.1.0] Retorna el coeficiente estático correspondiente.
    theta_r = math.atan(kh / max(1.0 - kv, 1e-6))                                                     # [V.1.3.1.0] Calcula el ángulo inercial sísmico θ = atan(kh / (1 - kv)).
    phi_r, alpha_r, beta_r, delta_r = map(math.radians, [phi, alpha, beta, delta])                    # [V.1.3.1.0] Convierte los ángulos del problema a radianes.
    if condicion == 'activa':                                                                         # [V.1.3.1.0] Formulación sísmica activa de Mononobe-Okabe (Kae).
        num = math.sin(beta_r + phi_r - theta_r)**2                                                   # [V.1.3.1.0] Numerador sen²(β + φ' - θ).
        den1 = math.cos(theta_r) * (math.sin(beta_r)**2) * math.sin(beta_r - delta_r - theta_r)       # [V.1.3.1.0] Primer factor del denominador dinámico activo.
        val_raiz = (math.sin(phi_r + delta_r) * math.sin(phi_r - alpha_r - theta_r)) / max(math.sin(beta_r - delta_r - theta_r) * math.sin(alpha_r + beta_r), 1e-9)  # [V.1.3.1.0] Radicando sísmico activo.
        if val_raiz < 0: val_raiz = 0.0                                                               # [V.1.3.1.0] Protege contra radicandos negativos cuando φ' - α - θ < 0.
        den2 = (1.0 + math.sqrt(val_raiz))**2                                                         # [V.1.3.1.0] Segundo factor cuadrático del denominador.
        return num / (den1 * den2) if abs(den1 * den2) > 1e-9 else 0.0                                # [V.1.3.1.0] Retorna el coeficiente sísmico activo Kae.
    else:                                                                                             # [V.1.3.1.0] Formulación sísmica pasiva de Mononobe-Okabe (Kpe).
        num = math.sin(beta_r - phi_r - theta_r)**2                                                   # [V.1.3.1.0] Numerador sen²(β - φ' - θ) para empuje pasivo sísmico.
        den1 = math.cos(theta_r) * (math.sin(beta_r)**2) * math.sin(beta_r + delta_r - theta_r)       # [V.1.3.1.0] Primer factor del denominador dinámico pasivo.
        val_raiz = (math.sin(phi_r + delta_r) * math.sin(phi_r + alpha_r - theta_r)) / max(math.sin(beta_r + delta_r - theta_r) * math.sin(alpha_r + beta_r), 1e-9)  # [V.1.3.1.0] Radicando sísmico pasivo.
        if val_raiz < 0: val_raiz = 0.0                                                               # [V.1.3.1.0] Protege contra valores negativos en la raíz pasiva.
        den2 = (1.0 - math.sqrt(val_raiz))**2                                                         # [V.1.3.1.0] Segundo factor cuadrático del denominador pasivo.
        return num / (den1 * den2) if abs(den1 * den2) > 1e-9 else 0.0                                # [V.1.3.1.0] Retorna el coeficiente sísmico pasivo Kpe.


def calcular_K_seed_whitman(phi, alpha, beta, delta, kh, kv, condicion='activa'):                     # [V.1.3.1.0] Método simplificado de Seed & Whitman para comparativa sísmica.
    if kh == 0 and kv == 0:                                                                           # [V.1.3.1.0] Si no existe sismo, retorna el valor estático de Coulomb.
        return calcular_K_estatico(phi, alpha, beta, delta, condicion, 'Coulomb')                     # [V.1.3.1.0] Retorna Ka o Kp estático de Coulomb.
    theta = math.atan(kh / max(1.0 - kv, 1e-6))                                                       # [V.1.3.1.0] Calcula el ángulo inercial sísmico θ = atan(kh / (1 - kv)).
    beta_mod = beta - math.degrees(theta)                                                             # [V.1.3.1.0] Rota la inclinación del muro: β' = β - θ.
    alpha_mod = alpha + math.degrees(theta)                                                           # [V.1.3.1.0] Rota la pendiente del relleno: α' = α + θ.
    return calcular_K_estatico(phi, alpha_mod, beta_mod, delta, condicion, 'Coulomb')                 # [V.1.3.1.0] Aplica la fórmula estática de Coulomb con β' y α'.


def calcular_grieta_tension(cohesion, gamma, ka):                                                     # [V.1.3.1.0] Calcula la profundidad de la grieta de tensión zc (m).
    if cohesion <= 0 or ka <= 0 or gamma <= 0: return 0.0                                             # [V.1.3.1.0] Sin cohesión o sin Ka válido no existe grieta de tracción.
    return (2.0 * cohesion * math.sqrt(ka)) / gamma                                                   # [V.1.3.1.0] Fórmula analítica zc = (2 * c' * √Ka) / γ.


def boussinesq_franja(q, a_p, b_p, z):                                                                # [V.1.3.1.0] Presión horizontal puntual en z por carga de franja (Boussinesq modificado).
    if z <= 0: return 0.0                                                                             # [V.1.3.1.0] En z <= 0 la presión inducida por franja separada es nula.
    beta_rad = math.atan((a_p + b_p)/z) - math.atan(a_p/z)                                            # [V.1.3.1.0] Ángulo subtendido β entre bordes de la franja desde profundidad z.
    alpha_rad = math.atan(z/(a_p + b_p))                                                              # [V.1.3.1.0] Ángulo α desde el borde lejano de la franja.
    return (2.0 * q / math.pi) * (beta_rad - math.sin(beta_rad)*math.cos(2.0*alpha_rad))              # [V.1.3.1.0] Ecuación de elasticidad modificada para distribución continua en z.


def calcular_angulo_resultante(caso: Caso, delta_eff: float) -> float:                                # [V.1.3.1.0] Calcula la inclinación de la resultante respecto a la horizontal (°).
    if caso.metodo in ('Rankine', 'Jaky'):                                                            # [V.1.3.1.0] En Rankine y Jaky la resultante es paralela al relleno (α).
        return caso.alpha                                                                             # [V.1.3.1.0] Retorna el ángulo α del relleno en grados.
    return (90.0 - caso.beta) + delta_eff                                                             # [V.1.3.1.0] En Coulomb la resultante forma (90° - β) + δ con la horizontal.


def resolver(caso: Caso) -> Resultado:                                                                # [V.1.3.1.0] Motor principal de cálculo de empujes laterales (Unidad 1).
    filas = []                                                                                        # [V.1.3.1.0] Lista que almacenará las filas discretas del perfil vertical.
    H = caso.altura                                                                                   # [V.1.3.1.0] Altura total del muro H en metros.
    dz = 0.005                                                                                        # [V.1.3.1.0] Paso diferencial de integración numérica (5 mm).
    puntos_z = [i * dz for i in range(int(H / dz) + 1)]                                               # [V.1.3.1.0] Malla vertical de profundidades z desde 0 hasta H.
    if puntos_z[-1] < H: puntos_z.append(H)                                                           # [V.1.3.1.0] Asegura que el último punto coincida exactamente con H.
    
    sigma_v = 0.0                                                                                     # [V.1.3.1.0] Acumulador del esfuerzo vertical efectivo σ'v (kPa).
    z_anterior = 0.0                                                                                  # [V.1.3.1.0] Profundidad de la iteración previa para integrar incrementos.
    
    esf_suelo, esf_agua, esf_sismo = [], [], []                                                       # [V.1.3.1.0] Arreglos de presiones por componente para integración.
    esf_sismo_sw = []                                                                                 # [V.1.3.1.0] Arreglo paralelo de presiones sísmicas con Seed & Whitman.
    esf_c_unif, esf_c_3d = [], []                                                                     # [V.1.3.1.0] Arreglos de presiones por sobrecargas uniformes y 3D.

    est_top = caso.estratos[0]                                                                        # [V.1.3.1.0] Estrato superior en contacto con la corona del muro.
    ka_top = calcular_K_estatico(est_top.phi, caso.alpha, caso.beta, est_top.delta, 'activa', caso.metodo, est_top.ocr)  # [V.1.3.1.0] Ka superior para grieta zc.
    zc_grieta = calcular_grieta_tension(est_top.cohesion, est_top.gamma, ka_top) if (caso.condicion == 'activa' and est_top.cohesion > 0) else 0.0  # [V.1.3.1.0] Profundidad grieta zc.
    if caso.z_agua is not None and zc_grieta > caso.z_agua:                                           # [V.1.3.1.0] Limita la grieta de tensión si alcanza el nivel freático.
        zc_grieta = caso.z_agua                                                                       # [V.1.3.1.0] Trunca zc a la profundidad del nivel freático.
    zc_grieta = min(zc_grieta, H)                                                                     # [V.1.3.1.0] Asegura que zc no exceda la altura total del muro H.

    angulo_falla = calcular_angulo_plano_falla(est_top.phi, caso.alpha, caso.beta, est_top.delta, caso.condicion, caso.metodo)  # [V.1.3.1.0] Ángulo del plano de falla (°).

    for z in puntos_z:                                                                                # [V.1.3.1.0] Recorre cada cota z desde la corona (0) hasta la base (H).
        z_acumulado, est_actual, num_est = 0.0, caso.estratos[-1], len(caso.estratos)                 # [V.1.3.1.0] Inicializa búsqueda del estrato activo en cota z.
        for i, est in enumerate(caso.estratos):                                                       # [V.1.3.1.0] Itera sobre los estratos ingresados.
            z_acumulado += est.h                                                                      # [V.1.3.1.0] Suma el espesor acumulado hasta la base del estrato i.
            if z <= z_acumulado + 1e-5:                                                               # [V.1.3.1.0] Identifica el estrato que contiene la profundidad z.
                est_actual = est; num_est = i + 1; break                                              # [V.1.3.1.0] Asigna el estrato actual y su índice (1-based).
                
        es_sat = caso.z_agua is not None and z > caso.z_agua                                          # [V.1.3.1.0] Determina si la cota z se ubica bajo el nivel freático.
        delta_z = z - z_anterior                                                                      # [V.1.3.1.0] Calcula el incremento diferencial de profundidad Δz.
        
        if es_sat and caso.z_agua is not None and z_anterior < caso.z_agua:                           # [V.1.3.1.0] Caso en que el nivel freático cruza dentro del paso Δz.
            sigma_v += ((caso.z_agua - z_anterior) * est_actual.gamma) + ((z - caso.z_agua) * (est_actual.gamma_sat - caso.gamma_agua))  # [V.1.3.1.0] Tramo seco + sumergido.
        else:                                                                                         # [V.1.3.1.0] Caso estándar dentro de una misma zona (seca o saturada).
            sigma_v += delta_z * ((est_actual.gamma_sat - caso.gamma_agua) if es_sat else est_actual.gamma)  # [V.1.3.1.0] Incrementa esfuerzo vertical efectivo σ'v.

        K_base = calcular_K_estatico(est_actual.phi, caso.alpha, caso.beta, est_actual.delta, caso.condicion, caso.metodo, est_actual.ocr)  # [V.1.3.1.0] K estático base.
        if caso.condicion == 'activa' and getattr(caso, 'ponderar_reposo', 0.0) > 0.0:                # [V.1.3.1.0] Evalúa si se solicitó condición intermedia Ka/K0 (Clase 5).
            w_rep = max(0.0, min(1.0, caso.ponderar_reposo))                                          # [V.1.3.1.0] Acota el peso de reposo w al intervalo [0, 1].
            K0_est = calcular_K0(est_actual.phi, est_actual.ocr)                                      # [V.1.3.1.0] Calcula K0 del estrato actual.
            Ka = (1.0 - w_rep) * K_base + w_rep * K0_est                                              # [V.1.3.1.0] Pondera linealmente: K = (1 - w)*Ka + w*K0.
        else:                                                                                         # [V.1.3.1.0] Caso estándar sin ponderación intermedia.
            Ka = K_base                                                                               # [V.1.3.1.0] Mantiene el coeficiente estático puro.
        raiz_K = math.sqrt(max(0.0, Ka))                                                              # [V.1.3.1.0] Calcula √K protegiendo contra valores negativos.
        
        if caso.condicion == 'activa':                                                                # [V.1.3.1.0] Cálculo de presión lateral activa del suelo.
            if caso.metodo == 'Rankine' and abs(caso.alpha) > 1e-5 and est_actual.cohesion > 0:       # [V.1.3.1.0] Rankine con talud inclinado y cohesión (Mazindrani & Ganjali).
                if z <= zc_grieta and not getattr(caso, 'ignorar_grieta', False):                     # [V.1.3.1.0] Anula presión dentro de la grieta de tensión tras fisurarse.
                    p_suelo = 0.0                                                                     # [V.1.3.1.0] Presión nula en la zona agrietada.
                else:                                                                                 # [V.1.3.1.0] Calcula presión activa inclinada con Mazindrani & Ganjali (1997).
                    ka_mg = calcular_Ka_mazindrani_ganjali(est_actual.phi, caso.alpha, est_actual.cohesion, sigma_v)  # [V.1.3.1.0] Ka' normalizado.
                    p_suelo = max(0.0, ka_mg * sigma_v * math.cos(math.radians(caso.alpha)))          # [V.1.3.1.0] Presión lateral en talud inclinado cohesivo.
            else:                                                                                     # [V.1.3.1.0] Formulación estándar de Rankine/Coulomb con cohesión: K*σ'v - 2c'√K.
                p_suelo = (Ka * sigma_v) - 2.0 * est_actual.cohesion * raiz_K                         # [V.1.3.1.0] Incluye término negativo de tracción por cohesión.
                if not getattr(caso, 'ignorar_grieta', False):                                        # [V.1.3.1.0] Si es DESPUÉS de la grieta, anula esfuerzos de tracción.
                    if (z <= zc_grieta and est_actual.cohesion > 0) or p_suelo < 0.0:                 # [V.1.3.1.0] Detecta zona fisurada por tensión.
                        p_suelo = 0.0                                                                 # [V.1.3.1.0] Anula presiones negativas por pérdida de contacto.
        elif caso.condicion == 'pasiva':                                                              # [V.1.3.1.0] Cálculo de presión lateral pasiva del suelo.
            p_suelo = (Ka * sigma_v) + 2.0 * est_actual.cohesion * raiz_K                             # [V.1.3.1.0] En pasivo la cohesión suma resistencia: Kp*σ'v + 2c'√Kp.
        else:                                                                                         # [V.1.3.1.0] Cálculo de presión lateral en reposo.
            p_suelo = Ka * sigma_v                                                                    # [V.1.3.1.0] Presión horizontal en reposo: K0 * σ'v.

        p_agua = (z - caso.z_agua) * caso.gamma_agua if es_sat else 0.0                               # [V.1.3.1.0] Presión hidrostática u = γw * (z - z_NF).
        if getattr(caso, 'agua_en_grieta', False) and zc_grieta > 0 and z <= zc_grieta:               # [V.1.3.1.0] Si se activa agua en grieta de tensión, suma presión hidrostática.
            p_agua += z * caso.gamma_agua                                                             # [V.1.3.1.0] Agrega u_grieta = γw * z dentro de la grieta zc.
        
        p_c_unif = sum(c.magnitud * Ka for c in caso.cargas if c.tipo.lower() == 'uniforme')          # [V.1.3.1.0] Presión constante por sobrecarga uniforme extensa.
        p_c_fran = sum(boussinesq_franja(c.magnitud, c.a, c.b, z) for c in caso.cargas if c.tipo.lower() == 'franja')  # [V.1.3.1.0] Presión por franja finita.
        
        p_c_3d = 0.0                                                                                  # [V.1.3.1.0] Inicializa acumulador para sobrecargas lineales y puntuales.
        for c in caso.cargas:                                                                         # [V.1.3.1.0] Recorre todas las sobrecargas definidas en el caso.
            tipo = c.tipo.lower()                                                                     # [V.1.3.1.0] Normaliza el tipo de sobrecarga en minúsculas.
            if tipo in ['lineal', 'puntual']:                                                         # [V.1.3.1.0] Aplica ecuaciones de elasticidad de Boussinesq (Clase 3).
                m = c.a / H if H > 0 else 0                                                           # [V.1.3.1.0] Parámetro adimensional de distancia m = x / H.
                n = z / H if H > 0 else 0                                                             # [V.1.3.1.0] Parámetro adimensional de profundidad n = z / H.
                if z > 0:                                                                             # [V.1.3.1.0] Evalúa en profundidades estrictamente positivas.
                    if tipo == 'lineal':                                                              # [V.1.3.1.0] Sobrecarga en línea paralela al muro (F/L).
                        if m > 0.4:                                                                   # [V.1.3.1.0] Rama m > 0.4 según teoría de elasticidad modificada.
                            den = (m*m + n*n)**2                                                      # [V.1.3.1.0] Denominador (m² + n²)².
                            if den > 1e-9: p_c_3d += (4.0 * c.magnitud / (math.pi * H)) * (m*m*n / den)  # [V.1.3.1.0] Presión lateral por carga lineal (m > 0.4).
                        else:                                                                         # [V.1.3.1.0] Rama m <= 0.4 (cercana a la corona del muro).
                            den = (0.16 + n*n)**2                                                     # [V.1.3.1.0] Denominador (0.16 + n²)².
                            p_c_3d += (c.magnitud / H) * (0.203 * n / den)                            # [V.1.3.1.0] Presión lateral por carga lineal (m <= 0.4).
                    elif tipo == 'puntual':                                                           # [V.1.3.1.0] Sobrecarga concentrada puntual (F).
                        if m > 0.4:                                                                   # [V.1.3.1.0] Rama m > 0.4 para carga puntual.
                            den = (m*m + n*n)**3                                                      # [V.1.3.1.0] Denominador (m² + n²)³.
                            if den > 1e-9: p_c_3d += (1.77 * c.magnitud / (H*H)) * (m*m*n*n / den)    # [V.1.3.1.0] Presión lateral por carga puntual (m > 0.4).
                        else:                                                                         # [V.1.3.1.0] Rama m <= 0.4 para carga puntual.
                            den = (0.16 + n*n)**3                                                     # [V.1.3.1.0] Denominador (0.16 + n²)³.
                            p_c_3d += (0.28 * c.magnitud / (H*H)) * (n*n / den)                       # [V.1.3.1.0] Presión lateral por carga puntual (m <= 0.4).

        p_carga_total = p_c_unif + p_c_fran + p_c_3d                                                  # [V.1.3.1.0] Suma total de presiones laterales por sobrecargas.
        
        p_sismo = 0.0                                                                                 # [V.1.3.1.0] Inicializa incremento de presión sísmica (Mononobe-Okabe).
        p_sismo_sw_z = 0.0                                                                            # [V.1.3.1.0] Inicializa incremento de presión sísmica (Seed & Whitman).
        if (abs(caso.kh) > 0 or abs(caso.kv) > 0) and caso.condicion in ('activa', 'pasiva'):         # [V.1.3.1.0] Evalúa condición pseudoestática si kh != 0 o kv != 0.
            factor_kv = max(0.0, 1.0 - caso.kv)  #Factor vertical sísmico (1 - kv) de Mononobe-Okabe.
            Kae = calcular_K_dinamico(est_actual.phi, caso.alpha, caso.beta, est_actual.delta, caso.kh, caso.kv, caso.condicion)  # [V.1.3.1.0] K dinámico M-O.
            Ksw = calcular_K_seed_whitman(est_actual.phi, caso.alpha, caso.beta, est_actual.delta, caso.kh, caso.kv, caso.condicion)  # [V.1.3.1.0] K dinámico S-W.
            p_din_total = sigma_v * Kae * factor_kv                                                   # [V.1.3.1.0] Presión dinámica total Mononobe-Okabe: σ'v * Kae * (1 - kv).
            p_din_sw = sigma_v * Ksw * factor_kv                                                      # [V.1.3.1.0] Presión dinámica total Seed & Whitman: σ'v * Ksw * (1 - kv).
            if caso.condicion == 'activa':                                                            # [V.1.3.1.0] En activo el sismo incrementa el empuje sobre el estático.
                p_sismo = max(0.0, p_din_total - max(0.0, p_suelo))                                   # [V.1.3.1.0] Incremento neto Δσ_AE (Mononobe-Okabe).
                p_sismo_sw_z = max(0.0, p_din_sw - max(0.0, p_suelo))                                 # [V.1.3.1.0] Incremento neto Δσ_AE (Seed & Whitman).
            else:                                                                                     # [V.1.3.1.0] En pasivo el sismo reduce la resistencia pasiva disponible.
                p_sismo = p_din_total - max(0.0, p_suelo)                                             # [V.1.3.1.0] Variación neta Δσ_PE (Mononobe-Okabe).
                p_sismo_sw_z = p_din_sw - max(0.0, p_suelo)                                           # [V.1.3.1.0] Variación neta Δσ_PE (Seed & Whitman).
            
        p_total = p_suelo + p_agua + p_carga_total + p_sismo                                          # [V.1.3.1.0] Presión horizontal total en la profundidad z.
        filas.append(FilaResultado(z, num_est, sigma_v, Ka, p_suelo, p_agua, p_carga_total, p_sismo, p_total))  # [V.1.3.1.0] Registra fila de cálculo.
        
        esf_suelo.append(p_suelo)                                                                     # [V.1.3.1.0] Guarda presión de suelo en cota z.
        esf_agua.append(p_agua)                                                                       # [V.1.3.1.0] Guarda presión de agua en cota z.
        esf_sismo.append(p_sismo)                                                                     # [V.1.3.1.0] Guarda presión sísmica M-O en cota z.
        esf_sismo_sw.append(p_sismo_sw_z)                                                             # [V.1.3.1.0] Guarda presión sísmica S-W en cota z.
        esf_c_unif.append(p_c_unif)                                                                   # [V.1.3.1.0] Guarda presión de sobrecarga uniforme en cota z.
        esf_c_3d.append(p_c_3d)                                                                       # [V.1.3.1.0] Guarda presión de sobrecarga puntual/lineal en cota z.
        z_anterior = z                                                                                # [V.1.3.1.0] Actualiza profundidad anterior para el siguiente paso.

    def integrar_arreglo(presiones):                                                                  # [V.1.3.1.0] Integra numéricamente un diagrama p(z) por trapecios.
        F, M_base = 0.0, 0.0                                                                          # [V.1.3.1.0] Inicializa fuerza resultante y momento respecto a la base.
        for i in range(len(puntos_z)-1):                                                              # [V.1.3.1.0] Recorre cada franja diferencial [z1, z2].
            z1, z2 = puntos_z[i], puntos_z[i+1]                                                       # [V.1.3.1.0] Cotas superior e inferior del trapecio diferencial.
            p1, p2 = presiones[i], presiones[i+1]                                                     # [V.1.3.1.0] Presiones superior e inferior del trapecio.
            h_tr = z2 - z1                                                                            # [V.1.3.1.0] Altura diferencial del trapecio.
            dF = (p1 + p2) * h_tr / 2.0                                                               # [V.1.3.1.0] Área del trapecio diferencial = fuerza dF.
            zc = z1 + h_tr/2 if abs(p1 + p2) < 1e-9 else z1 + h_tr * (p1 + 2*p2) / (3*(p1 + p2))      # [V.1.3.1.0] Profundidad del centroide del trapecio.
            F += dF                                                                                   # [V.1.3.1.0] Acumula la fuerza resultante total.
            M_base += dF * (H - zc)                                                                   # [V.1.3.1.0] Acumula el momento respecto a la base (brazo = H - zc).
        y_b = M_base / F if abs(F) > 1e-9 else 0.0                                                    # [V.1.3.1.0] Altura de aplicación resultante medida desde la base.
        return F, M_base, y_b                                                                         # [V.1.3.1.0] Retorna tupla (Fuerza, Momento, Brazo).

    P_s, M_s, y_s = integrar_arreglo(esf_suelo)                                                       # [V.1.3.1.0] Resultante del empuje de suelo.
    P_w, M_w, y_w = integrar_arreglo(esf_agua)                                                        # [V.1.3.1.0] Resultante del empuje hidrostático del agua.
    P_c_unif, M_c_unif, _ = integrar_arreglo(esf_c_unif)                                              # [V.1.3.1.0] Resultante de sobrecargas uniformes.
    P_c_3d, M_c_3d, _ = integrar_arreglo(esf_c_3d)                                                    # [V.1.3.1.0] Resultante de sobrecargas puntuales y lineales.
    
    P_c_fran, M_c_fran = 0.0, 0.0                                                                     # [V.1.3.1.0] Inicializa fuerza y momento por sobrecarga en franja.
    for c in caso.cargas:                                                                             # [V.1.3.1.0] Aplica solución analítica de Jarquio (1981) para franja finita.
        if c.tipo.lower() == 'franja':                                                                # [V.1.3.1.0] Filtra sobrecargas de tipo franja finita.
            b_prime = c.a; a_prime = c.b                                                              # [V.1.3.1.0] b': distancia al muro; a': ancho de la franja cargada.
            theta1 = math.degrees(math.atan(b_prime / H))                                             # [V.1.3.1.0] Ángulo θ1 hacia el borde cercano de la franja (°).
            theta2 = math.degrees(math.atan((a_prime + b_prime) / H))                                 # [V.1.3.1.0] Ángulo θ2 hacia el borde lejano de la franja (°).
            if (theta2 - theta1) > 0:                                                                 # [V.1.3.1.0] Verifica ancho positivo de franja.
                P_q = (c.magnitud / 90.0) * (H * (theta2 - theta1))                                   # [V.1.3.1.0] Fuerza resultante lateral de Jarquio (1981).
                R = ((a_prime + b_prime)**2) * (90.0 - theta2)                                        # [V.1.3.1.0] Término geométrico R de Jarquio.
                Q = (b_prime**2) * (90.0 - theta1)                                                    # [V.1.3.1.0] Término geométrico Q de Jarquio.
                num_y = (H**2)*(theta2 - theta1) + (R - Q) - 57.3 * a_prime * H                       # [V.1.3.1.0] Numerador de ubicación vertical de Jarquio.
                y_q = H - (num_y / (2.0 * H * (theta2 - theta1)))                                     # [V.1.3.1.0] Brazo de aplicación y_q desde la base (m).
                P_c_fran += P_q; M_c_fran += (P_q * y_q)                                              # [V.1.3.1.0] Acumula fuerza y momento de franja.
                
    P_c_total = P_c_unif + P_c_fran + P_c_3d                                                          # [V.1.3.1.0] Fuerza total por sobrecargas.
    M_c_total = M_c_unif + M_c_fran + M_c_3d                                                          # [V.1.3.1.0] Momento total por sobrecargas.
    y_c_total = M_c_total / P_c_total if abs(P_c_total) > 1e-9 else 0.0                               # [V.1.3.1.0] Brazo resultante de sobrecargas desde la base.

    P_sismo_neto, M_sismo_neto, y_sismo_neto = 0.0, 0.0, 0.0                                          # [V.1.3.1.0] Inicializa resultados del incremento sísmico.
    comparativa_sismo = None                                                                          # [V.1.3.1.0] Inicializa diccionario comparativo M-O vs Seed & Whitman.
    if (abs(caso.kh) > 0 or abs(caso.kv) > 0) and caso.condicion in ('activa', 'pasiva'):             # [V.1.3.1.0] Evalúa el bloque sísmico cuando existen coeficientes sísmicos.
        P_sismo_neto, _, _ = integrar_arreglo(esf_sismo)                                              # [V.1.3.1.0] Incremento sísmico neto ΔP_E con Mononobe-Okabe.
        y_sismo_neto = 0.6 * H                                                                        # [V.1.3.1.0] Altura normativa de aplicación de ΔP_E: 0.6*H desde la base.
        M_sismo_neto = P_sismo_neto * y_sismo_neto                                                    # [V.1.3.1.0] Momento volcante generado por ΔP_E.

        P_sismo_sw_neto, _, _ = integrar_arreglo(esf_sismo_sw)                                        # [V.1.3.1.0] Incremento sísmico neto ΔP_E con Seed & Whitman.
        P_ae_mo = P_s + P_sismo_neto                                                                  # [V.1.3.1.0] Empuje dinámico total P_AE = P_a + ΔP_E (Mononobe-Okabe).
        P_ae_sw = P_s + P_sismo_sw_neto                                                               # [V.1.3.1.0] Empuje dinámico total P_AE = P_a + ΔP_E (Seed & Whitman).
        y_ae_mo = ((P_s * y_s) + (P_sismo_neto * 0.6 * H)) / P_ae_mo if abs(P_ae_mo) > 1e-9 else 0.0  # [V.1.3.1.0] Punto de aplicación resultante y_AE (M-O).
        y_ae_sw = ((P_s * y_s) + (P_sismo_sw_neto * 0.6 * H)) / P_ae_sw if abs(P_ae_sw) > 1e-9 else 0.0  # [V.1.3.1.0] Punto de aplicación resultante y_AE (S-W).
        k_mo_top = calcular_K_dinamico(est_top.phi, caso.alpha, caso.beta, est_top.delta, caso.kh, caso.kv, caso.condicion)  # [V.1.3.1.0] K_AE M-O.
        k_sw_top = calcular_K_seed_whitman(est_top.phi, caso.alpha, caso.beta, est_top.delta, caso.kh, caso.kv, caso.condicion)  # [V.1.3.1.0] K_AE S-W.
        comparativa_sismo = {                                                                         # [V.1.3.1.0] Almacena métricas completas para tabla, notas y PDF.
            'Mononobe-Okabe': (k_mo_top, P_ae_mo, P_sismo_neto, y_ae_mo),                             # [V.1.3.1.0] Tupla (K_AE, P_AE, ΔP_E, y_AE) de Mononobe-Okabe.
            'Seed & Whitman': (k_sw_top, P_ae_sw, P_sismo_sw_neto, y_ae_sw)                           # [V.1.3.1.0] Tupla (K_AE, P_AE, ΔP_E, y_AE) de Seed & Whitman.
        }                                                                                             # [V.1.3.1.0] Fin del diccionario comparativo sísmico.

    delta_rep = caso.estratos[-1].delta if caso.estratos else 0.0                                     # [V.1.3.1.0] Ángulo δ representativo para descomposición vectorial.
    ang_res_deg = calcular_angulo_resultante(caso, delta_rep)                                         # [V.1.3.1.0] Ángulo de inclinación de la resultante (°).
    ang_res_rad = math.radians(ang_res_deg)                                                           # [V.1.3.1.0] Convierte el ángulo de la resultante a radianes.
    P_inclinado = P_s + P_sismo_neto                                                                  # [V.1.3.1.0] Fuerza inclinada de tierra + sismo.
    P_horiz_suelo = P_inclinado * math.cos(ang_res_rad)                                               # [V.1.3.1.0] Componente horizontal Ph = P * cos(θ_res).
    P_vert_suelo = P_inclinado * math.sin(ang_res_rad)                                                # [V.1.3.1.0] Componente vertical Pv = P * sen(θ_res).

    P_tot = P_s + P_w + P_c_total + P_sismo_neto                                                      # [V.1.3.1.0] Empuje lateral total combinado (kN/m).
    M_tot = M_s + M_w + M_c_total + M_sismo_neto                                                      # [V.1.3.1.0] Momento total combinado respecto a la base (kN·m/m).
    y_tot = (M_tot / P_tot) if abs(P_tot) > 1e-9 else 0.0                                             # [V.1.3.1.0] Brazo de palanca total resultante y_T (m).
    
    comp = {                                                                                          # [V.1.3.1.0] Diccionario de resumen por componente y descomposición Ph/Pv.
        'Suelo': (P_s, M_s, y_s),                                                                     # [V.1.3.1.0] Aporte neto del suelo.
        'Agua': (P_w, M_w, y_w),                                                                      # [V.1.3.1.0] Aporte neto de la presión hidrostática.
        'Sobrecarga': (P_c_total, M_c_total, y_c_total),                                              # [V.1.3.1.0] Aporte neto de las sobrecargas.
        'Incremento sísmico': (P_sismo_neto, M_sismo_neto, y_sismo_neto),                             # [V.1.3.1.0] Aporte neto del incremento dinámico.
        'Componente Horizontal (Ph)': (P_horiz_suelo + P_w + P_c_total, M_tot, y_tot),                # [V.1.3.1.0] Empuje horizontal total proyectado Ph.
        'Componente Vertical (Pv)': (P_vert_suelo, 0.0, 0.0)                                          # [V.1.3.1.0] Componente vertical estabilizante Pv.
    }                                                                                                 # [V.1.3.1.0] Fin del diccionario de componentes.

    desplazamiento_pasivo = None                                                                      # [V.1.3.1.0] Inicializa estimación de desplazamiento pasivo.
    if caso.condicion == 'pasiva':                                                                    # [V.1.3.1.0] Calcula desplazamiento requerido Δx si la condición es pasiva.
        rango_rel = RANGOS_DESPLAZAMIENTO_PASIVO.get(est_top.tipo_suelo, (0.010, 0.020))              # [V.1.3.1.0] Obtiene rango (Δx/H) según el tipo de suelo.
        desplazamiento_pasivo = (rango_rel[0] * H, rango_rel[1] * H)                                  # [V.1.3.1.0] Convierte a desplazamiento físico en metros (Δx_min, Δx_max).

    detalles = []                                                                                     # [V.1.3.1.0] Lista de áreas geométricas elementales para tabla y gráfico.
    area_idx = 1                                                                                      # [V.1.3.1.0] Contador secuencial de áreas parciales.
    
    def extraer_detalles_arr(presiones, nombre_comp, force_numerical=False):                          # [V.1.3.1.0] Descompone cada perfil en triángulos y rectángulos.
        nonlocal area_idx                                                                             # [V.1.3.1.0] Permite incrementar el contador global area_idx.
        chunks, chunk_z, chunk_p = [], [], []                                                         # [V.1.3.1.0] Lista de tramos continuos separados por estrato o NF.
        z_agua_eval = caso.z_agua if caso.z_agua is not None else 9999.0                              # [V.1.3.1.0] Cota de referencia del nivel freático.
        current_id = f"{filas[0].estrato}_{filas[0].z > z_agua_eval}"                                 # [V.1.3.1.0] Identificador del primer tramo vertical.
        
        for f, p_val in zip(filas, presiones):                                                        # [V.1.3.1.0] Agrupa los puntos pertenecientes al mismo tramo continuo.
            c_id = f"{f.estrato}_{f.z > z_agua_eval}"                                                 # [V.1.3.1.0] Identificador (estrato, estado saturado) en cota z.
            if c_id != current_id:                                                                    # [V.1.3.1.0] Detecta frontera de estrato o cruce del nivel freático.
                chunks.append((chunk_z, chunk_p)); chunk_z, chunk_p = [f.z], [p_val]                  # [V.1.3.1.0] Cierra el tramo anterior e inicia uno nuevo.
                current_id = c_id                                                                     # [V.1.3.1.0] Actualiza el identificador del tramo activo.
            else:                                                                                     # [V.1.3.1.0] Continúa acumulando puntos dentro del mismo tramo.
                chunk_z.append(f.z); chunk_p.append(p_val)                                            # [V.1.3.1.0] Añade cota z y presión p_val.
        if chunk_z: chunks.append((chunk_z, chunk_p))                                                 # [V.1.3.1.0] Agrega el último tramo acumulado.
            
        TOL = 0.1                                                                                     # [V.1.3.1.0] Tolerancia numérica de presión despreciable (kPa).
        new_chunks = []                                                                               # [V.1.3.1.0] Lista de tramos subdivididos si hay cambio de signo.
        for z_arr, p_arr in chunks:                                                                   # [V.1.3.1.0] Divide tramos que cruzan por cero (tracción a compresión).
            p_top, p_bot = p_arr[0], p_arr[-1]                                                        # [V.1.3.1.0] Presiones en el techo y base del tramo.
            if p_top * p_bot < -TOL:                                                                  # [V.1.3.1.0] Detecta cambio de signo entre techo y base.
                h_tr = z_arr[-1] - z_arr[0]                                                           # [V.1.3.1.0] Altura total del tramo con cambio de signo.
                z_zero = z_arr[0] + h_tr * abs(p_top) / (abs(p_top) + abs(p_bot))                     # [V.1.3.1.0] Interpola la cota exacta donde p(z) = 0.
                new_chunks.append(([z_arr[0], z_zero], [p_top, 0.0]))                                 # [V.1.3.1.0] Subtramo superior (tracción).
                new_chunks.append(([z_zero, z_arr[-1]], [0.0, p_bot]))                                # [V.1.3.1.0] Subtramo inferior (compresión).
            else:                                                                                     # [V.1.3.1.0] Tramo sin cambio de signo.
                new_chunks.append((z_arr, p_arr))                                                     # [V.1.3.1.0] Conserva el tramo íntegro.

        for z_arr, p_arr in new_chunks:                                                               # [V.1.3.1.0] Calcula geometría y fuerza de cada subtramo.
            if all(abs(p) <= TOL for p in p_arr): continue                                            # [V.1.3.1.0] Omite tramos con presión prácticamente nula.
            z_top, z_bot = z_arr[0], z_arr[-1]                                                        # [V.1.3.1.0] Cotas superior e inferior del subtramo.
            p_top, p_bot = p_arr[0], p_arr[-1]                                                        # [V.1.3.1.0] Presiones superior e inferior del subtramo.
            h_tr = z_bot - z_top                                                                      # [V.1.3.1.0] Altura del subtramo (m).
            if h_tr <= 1e-9: continue                                                                 # [V.1.3.1.0] Omite tramos de espesor nulo.
            
            if force_numerical:                                                                       # [V.1.3.1.0] Integración numérica directa para curvas no lineales (3D).
                F_num, M_coro = 0.0, 0.0                                                              # [V.1.3.1.0] Inicializa fuerza y momento respecto a corona.
                for i in range(len(z_arr)-1):                                                         # [V.1.3.1.0] Integra trapecio por trapecio.
                    z1, z2 = z_arr[i], z_arr[i+1]                                                     # [V.1.3.1.0] Cotas del diferencial.
                    p1, p2 = p_arr[i], p_arr[i+1]                                                     # [V.1.3.1.0] Presiones del diferencial.
                    h = z2 - z1                                                                       # [V.1.3.1.0] Espesor diferencial.
                    dF = (p1 + p2) * h / 2.0                                                          # [V.1.3.1.0] Fuerza diferencial.
                    zc = z1 + h/2 if abs(p1+p2)<1e-9 else z1 + h*(p1+2*p2)/(3*(p1+p2))                # [V.1.3.1.0] Centroide diferencial.
                    F_num += dF; M_coro += dF * zc                                                    # [V.1.3.1.0] Acumula fuerza y momento respecto a z=0.
                zc_total = M_coro / F_num if abs(F_num) > 1e-9 else z_top + h_tr/2                    # [V.1.3.1.0] Centroide vertical desde la corona.
                y_base = H - zc_total                                                                 # [V.1.3.1.0] Brazo de palanca respecto a la base del muro.
                max_p = max(abs(p) for p in p_arr)                                                    # [V.1.3.1.0] Presión máxima registrada en la curva.
                detalles.append(AreaDetalle(area_idx, nombre_comp, 'Integración numérica', F_num, zc_total, y_base, 0.0, max_p, h_tr))  # [V.1.3.1.0] Registra detalle.
                area_idx += 1                                                                         # [V.1.3.1.0] Incrementa identificador de área.
                continue                                                                              # [V.1.3.1.0] Pasa al siguiente subtramo.
                
            if abs(p_bot) > TOL and abs(p_top) <= TOL:                                                # [V.1.3.1.0] Caso triángulo con vértice superior en cero.
                F = (p_bot * h_tr) / 2.0                                                              # [V.1.3.1.0] Área de triángulo = base * altura / 2.
                detalles.append(AreaDetalle(area_idx, nombre_comp, 'Triángulo', F, z_top + h_tr*(2/3), H - (z_top + h_tr*(2/3)), p_bot / 3.0, p_bot, h_tr))  # [V.1.3.1.0]
                area_idx += 1                                                                         # [V.1.3.1.0] Incrementa contador de área.
            elif abs(p_top) > TOL and abs(p_bot) <= TOL:                                              # [V.1.3.1.0] Caso triángulo invertido con base superior.
                F = (p_top * h_tr) / 2.0                                                              # [V.1.3.1.0] Área de triángulo invertido.
                detalles.append(AreaDetalle(area_idx, nombre_comp, 'Triángulo', F, z_top + h_tr*(1/3), H - (z_top + h_tr*(1/3)), p_top / 3.0, p_top, h_tr))  # [V.1.3.1.0]
                area_idx += 1                                                                         # [V.1.3.1.0] Incrementa contador de área.
            else:                                                                                     # [V.1.3.1.0] Caso trapecio: se descompone en rectángulo + triángulo.
                sign = 1 if p_top > 0 else -1                                                         # [V.1.3.1.0] Conserva el signo de compresión (+) o tracción (-).
                min_p_abs = min(abs(p_top), abs(p_bot))                                               # [V.1.3.1.0] Ordenada menor del trapecio.
                min_p = min_p_abs * sign                                                              # [V.1.3.1.0] Base del rectángulo con signo.
                F_rect = min_p * h_tr                                                                 # [V.1.3.1.0] Fuerza del bloque rectangular.
                detalles.append(AreaDetalle(area_idx, nombre_comp, 'Rectángulo', F_rect, z_top + h_tr/2, H - (z_top + h_tr/2), min_p / 2.0, min_p, h_tr))  # [V.1.3.1.0]
                area_idx += 1                                                                         # [V.1.3.1.0] Incrementa contador de área.
                if abs(p_bot - p_top) > TOL:                                                          # [V.1.3.1.0] Si las ordenadas difieren, agrega el triángulo residual.
                    F_tri = (p_bot - p_top) * h_tr / 2.0                                              # [V.1.3.1.0] Fuerza del triángulo residual.
                    zc_tri = z_top + h_tr*(2/3) if abs(p_bot) > abs(p_top) else z_top + h_tr*(1/3)    # [V.1.3.1.0] Centroide según orientación del triángulo.
                    detalles.append(AreaDetalle(area_idx, nombre_comp, 'Triángulo', F_tri, zc_tri, H - zc_tri, min_p + (p_bot - p_top)/3.0, (p_bot - p_top), h_tr))  # [V.1.3.1.0]
                    area_idx += 1                                                                     # [V.1.3.1.0] Incrementa contador de área.

    extraer_detalles_arr(esf_suelo, 'Suelo')                                                          # [V.1.3.1.0] Extrae áreas geométricas del componente Suelo.
    extraer_detalles_arr(esf_agua, 'Agua')                                                            # [V.1.3.1.0] Extrae áreas geométricas del componente Agua.
    if abs(P_c_unif) > 1e-5: extraer_detalles_arr(esf_c_unif, 'Sobrecarga')                           # [V.1.3.1.0] Extrae áreas de sobrecarga uniforme.
    if abs(P_c_3d) > 1e-5: extraer_detalles_arr(esf_c_3d, 'Sobrecarga', force_numerical=True)         # [V.1.3.1.0] Extrae áreas de sobrecarga puntual/lineal.
    if abs(P_c_fran) > 1e-5:                                                                          # [V.1.3.1.0] Registra detalle analítico de Jarquio para franja.
        y_c_fran = M_c_fran / P_c_fran if abs(P_c_fran) > 1e-9 else 0.0                               # [V.1.3.1.0] Brazo vertical de Jarquio desde la base.
        p_max_boussinesq = sum(boussinesq_franja(c.magnitud, c.a, c.b, H - y_c_fran) for c in caso.cargas if c.tipo.lower() == 'franja')  # [V.1.3.1.0] Ordenada visual.
        detalles.append(AreaDetalle(area_idx, 'Sobrecarga', 'Solución de Jarquio', P_c_fran, H - y_c_fran, y_c_fran, p_max_boussinesq / 2.0, P_c_fran, H))  # [V.1.3.1.0]
        area_idx += 1                                                                                 # [V.1.3.1.0] Incrementa contador de área.
    if abs(P_sismo_neto) > 1e-5: extraer_detalles_arr(esf_sismo, 'Sismo')                             # [V.1.3.1.0] Extrae áreas del incremento sísmico.

    notas_resultado = [f"Plano de falla crítico θ_f ≈ {angulo_falla:.1f}° | Inclinación resultante = {ang_res_deg:.1f}° (Ph = {P_horiz_suelo:.2f}, Pv = {P_vert_suelo:.2f} kN/m)."]  # [V.1.3.1.0]
    if zc_grieta > 0:                                                                                 # [V.1.3.1.0] Agrega nota explicativa de la grieta de tensión zc.
        estado_g = "ANTES de grieta (tracción incluida)" if getattr(caso, 'ignorar_grieta', False) else "DESPUÉS de grieta (tracción anulada)"  # [V.1.3.1.0]
        notas_resultado.append(f"Grieta de tracción z_c = {zc_grieta:.2f} m ({estado_g}).")          # [V.1.3.1.0]
    if comparativa_sismo:                                                                             # [V.1.3.1.0] Agrega resumen comparativo Mononobe-Okabe vs Seed & Whitman.
        mo = comparativa_sismo['Mononobe-Okabe']                                                      # [V.1.3.1.0] Tupla de resultados Mononobe-Okabe.
        sw = comparativa_sismo['Seed & Whitman']                                                      # [V.1.3.1.0] Tupla de resultados Seed & Whitman.
        dif_pct = abs(mo[1] - sw[1]) / max(mo[1], 1e-9) * 100.0                                       # [V.1.3.1.0] Diferencia porcentual entre ambos métodos sísmicos.
        notas_resultado.append(                                                                       # [V.1.3.1.0] Añade la línea comparativa a las notas de salida.
            f"Comparativa Sísmica -> Mononobe-Okabe: K_AE={mo[0]:.4f}, P_AE={mo[1]:.2f} kN/m (ΔP_E={mo[2]:.2f}, y_AE={mo[3]:.2f} m) | "  # [V.1.3.1.0]
            f"Seed & Whitman: K_AE={sw[0]:.4f}, P_AE={sw[1]:.2f} kN/m (ΔP_E={sw[2]:.2f}, y_AE={sw[3]:.2f} m) | Dif: {dif_pct:.2f}%."  # [V.1.3.1.0]
        )                                                                                             # [V.1.3.1.0] Fin de la nota comparativa sísmica.
    if desplazamiento_pasivo:                                                                         # [V.1.3.1.0] Agrega nota de desplazamiento horizontal requerido en pasivo.
        notas_resultado.append(f"Desplazamiento requerido para estado pasivo ({est_top.tipo_suelo}): {desplazamiento_pasivo[0]*1000:.1f} a {desplazamiento_pasivo[1]*1000:.1f} mm.")  # [V.1.3.1.0]

    return Resultado(                                                                                 # [V.1.3.1.0] Construye y retorna el objeto Resultado completo.
        caso=caso, filas=filas, total=P_tot, momento=M_tot, y=y_tot, componentes=comp, detalles=detalles,  # [V.1.3.1.0]
        notas=notas_resultado, comparativa_sismo=comparativa_sismo, desplazamiento_pasivo=desplazamiento_pasivo,  # [V.1.3.1.0]
        zc_grieta=zc_grieta, angulo_falla=angulo_falla                                                # [V.1.3.1.0]
    )                                                                                                 # [V.1.3.1.0] Fin de la función resolver.


def resolver_con_grieta_alternativa(caso: Caso) -> Resultado:  # [V.1.3.1.1] Calcula el escenario complementario de grieta de tracción para inspección en Resultados.
    from dataclasses import replace  # [V.1.3.1.1] Copia el caso alternando ignorar_grieta sin mutar el original.
    caso_alt = replace(caso, ignorar_grieta=not getattr(caso, 'ignorar_grieta', False))  # [V.1.3.1.1] Invierte el estado de grieta de tracción.
    return resolver(caso_alt)  # [V.1.3.1.1] Ejecuta el motor de cálculo para el escenario alternativo.
