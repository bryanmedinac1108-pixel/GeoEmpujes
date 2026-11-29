"""
Módulo de Estabilidad de Muros (UNIDAD 2).
[V.2.1.0] Toma los resultados del empuje de tierras y evalúa si el muro resiste
o si falla por Volteo, Deslizamiento o Capacidad de Carga, e incluye autogeneración de bloques.
"""
import math  # [V.2.0] Trigonometría para fricción basal y coeficientes.
from modelos import CargaVertical  # [V.2.1.0] Estructura de bloques gravitacionales.


def generar_bloques_geometria_muro(
    altura, b_puntera, e_corona, e_base, b_talon, h_zapata,
    gamma_concreto=24.0, gamma_suelo=18.0, h_dentellon=0.0, b_dentellon=0.0
):  # [V.2.1.0] Descompone la sección del muro y el suelo sobre el talón en bloques verticales.
    bloques = []  # [V.2.1.0] Lista de objetos CargaVertical.
    H = max(0.0, float(altura))  # [V.2.1.0] Altura total del muro.
    bp = max(0.0, float(b_puntera))  # [V.2.1.0] Ancho de puntera.
    ec = max(0.0, float(e_corona))  # [V.2.1.0] Espesor en corona.
    eb = max(0.0, float(e_base))  # [V.2.1.0] Espesor base de pantalla.
    bt = max(0.0, float(b_talon))  # [V.2.1.0] Ancho de talón.
    hz = min(max(0.0, float(h_zapata)), H)  # [V.2.1.0] Peralte de zapata.
    hd = max(0.0, float(h_dentellon))  # [V.2.1.0] Altura de dentellón.
    bd = max(0.0, float(b_dentellon))  # [V.2.1.0] Ancho de dentellón.

    h_pant = max(0.0, H - hz)  # [V.2.1.0] Altura neta de pantalla sobre la zapata.
    B_tot = bp + eb + bt  # [V.2.1.0] Ancho total de base.

    # [V.2.1.0] 1. Zapata base de concreto
    if B_tot > 0 and hz > 0:  # [V.2.1.0]
        w_zap = B_tot * hz * gamma_concreto  # [V.2.1.0]
        bloques.append(CargaVertical("Zapata (Concreto)", w_zap, B_tot / 2.0))  # [V.2.1.0]

    # [V.2.1.0] 2. Pantalla rectangular + cuña trapezoidal (si eb > ec)
    if h_pant > 0 and min(ec, eb) > 0:  # [V.2.1.0]
        e_rect = min(ec, eb)  # [V.2.1.0]
        w_rect = e_rect * h_pant * gamma_concreto  # [V.2.1.0]
        x_rect = bp + e_rect / 2.0  # [V.2.1.0]
        bloques.append(CargaVertical("Pantalla recta (Concreto)", w_rect, x_rect))  # [V.2.1.0]

        if eb > ec + 1e-6:  # [V.2.1.0] Cuña inclinada de pantalla.
            b_tri = eb - ec  # [V.2.1.0]
            w_tri = 0.5 * b_tri * h_pant * gamma_concreto  # [V.2.1.0]
            x_tri = bp + ec + (b_tri / 3.0)  # [V.2.1.0]
            bloques.append(CargaVertical("Pantalla inclinada (Concreto)", w_tri, x_tri))  # [V.2.1.0]

    # [V.2.1.0] 3. Dentellón de concreto (si existe)
    if hd > 0 and bd > 0:  # [V.2.1.0]
        w_dent = bd * hd * gamma_concreto  # [V.2.1.0]
        x_dent = bp + bd / 2.0  # [V.2.1.0]
        bloques.append(CargaVertical("Dentellón (Concreto)", w_dent, x_dent))  # [V.2.1.0]

    # [V.2.1.0] 4. Bloque de suelo de relleno sobre el talón
    if bt > 0 and h_pant > 0:  # [V.2.1.0]
        w_suelo = bt * h_pant * gamma_suelo  # [V.2.1.0]
        x_suelo = bp + eb + (bt / 2.0)  # [V.2.1.0]
        bloques.append(CargaVertical("Relleno sobre talón (Suelo)", w_suelo, x_suelo))  # [V.2.1.0]

    return bloques  # [V.2.1.0]


def evaluar_estabilidad(
    empuje_horizontal, momento_empuje, fuerzas_verticales, ancho_base, suelo_base,
    incluir_pasivo=False, empuje_pasivo_base=0.0, profundidad_desplante=0.0,
    fs_min_volteo=2.0, fs_min_desliz=1.5, fs_min_capacidad=3.0
):  # [V.2.1.0] Verifica Volteo, Deslizamiento y Presiones en la base.
    peso_total = 0.0  # [V.2.0] Sumatoria fuerzas verticales V.
    momento_resistente = 0.0  # [V.2.0] Sumatoria momentos estabilizantes M_R.

    for fuerza in fuerzas_verticales:  # [V.2.0]
        peso_total += fuerza.peso  # [V.2.0]
        momento_resistente += fuerza.peso * fuerza.brazo_x  # [V.2.0]

    # [V.2.0] 1. Verificación por Volteo
    fs_volteo = (momento_resistente / momento_empuje) if momento_empuje > 0 else 999.0  # [V.2.0]

    # [V.2.1.0] 2. Verificación por Deslizamiento
    phi_rad = math.radians(suelo_base.phi_base)  # [V.2.0]
    fuerza_friccion = peso_total * math.tan(suelo_base.k1 * phi_rad)  # [V.2.0]
    fuerza_adhesion = ancho_base * (suelo_base.k2 * suelo_base.c_base)  # [V.2.0]
    aporte_pasivo = max(0.0, float(empuje_pasivo_base)) if incluir_pasivo else 0.0  # [V.2.1.0]
    fuerza_resistente_total = fuerza_friccion + fuerza_adhesion + aporte_pasivo  # [V.2.1.0]
    fs_deslizamiento = (fuerza_resistente_total / empuje_horizontal) if empuje_horizontal > 0 else 999.0  # [V.2.0]

    # [V.2.0] 3. Presiones de contacto en la base
    momento_neto = momento_resistente - momento_empuje  # [V.2.0]
    x_barra = momento_neto / peso_total if peso_total > 0 else 0.0  # [V.2.0]
    excentricidad = (ancho_base / 2.0) - x_barra  # [V.2.0]
    q_max, q_min = 0.0, 0.0  # [V.2.0]
    estado_presiones = ""  # [V.2.0]

    if peso_total > 0:  # [V.2.0]
        limite_tercio = ancho_base / 6.0  # [V.2.0]
        q_base = peso_total / ancho_base  # [V.2.0]
        factor_excentricidad = (6.0 * excentricidad) / ancho_base  # [V.2.0]
        if abs(excentricidad) <= limite_tercio:  # [V.2.0]
            q_max = q_base * (1.0 + abs(factor_excentricidad))  # [V.2.0]
            q_min = q_base * (1.0 - abs(factor_excentricidad))  # [V.2.0]
            estado_presiones = "Conforme (Resultante en tercio central; toda la base en compresión)"  # [V.2.0]
        else:  # [V.2.0]
            denom = max(1e-6, ancho_base - 2.0 * abs(excentricidad))  # [V.2.1.0]
            q_max = (4.0 * peso_total) / (3.0 * denom)  # [V.2.0]
            q_min = 0.0  # [V.2.0]
            estado_presiones = "¡Alerta! Excentricidad fuera del tercio central (El talón se levanta)"  # [V.2.0]

    return {
        "fs_volteo": fs_volteo,
        "fs_deslizamiento": fs_deslizamiento,
        "excentricidad": excentricidad,
        "limite_tercio": ancho_base / 6.0,
        "q_max": q_max,
        "q_min": q_min,
        "estado": estado_presiones,
        "sumatoria_vertical": peso_total,
        "momento_resistente": momento_resistente
    }