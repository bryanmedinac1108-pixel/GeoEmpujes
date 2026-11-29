# Módulo de Gráficos Geotécnicos con Matplotlib.                                                     # [V.2.3.2]
# Renderiza el perfil físico del muro y los polígonos de presión resultantes.                         # [V.2.3.2]
# En modo Personalizado aplica directamente e_corona y b_base sin depender de tipo_muro.              # [V.2.3.2]

import math                                                                                           # [V.1.1.0] Trigonometría y ángulos.
import matplotlib.patches as patches                                                                  # [V.1.1.0] Polígonos de muro, estratos y presiones.
import matplotlib.lines as mlines                                                                     # [V.1.2.1] Líneas de la leyenda.
from matplotlib.patches import FancyArrowPatch                                                        # [V.2.2.0] Flechas con cabeza en puntos.


# =====================================================================================================
# [V.2.2.0] PALETA Y ESTILOS GLOBALES
# =====================================================================================================
COLORES_ESTRATOS = ['#f1dfc1', '#e2c192', '#c99b6c', '#a6764b', '#7e5535', '#5f3e27']                 # [V.1.2.1] Tonos tierra de claro a oscuro.
COLOR_MURO = '#8c8f93'                                                                                # [V.2.2.0] Gris concreto.
BORDE_MURO = '#2b2b2b'                                                                                # [V.2.2.0] Borde del concreto.
COLOR_NF = '#1f6fd1'                                                                                  # [V.2.2.0] Azul del nivel freático.
COLOR_CARGA = '#c0392b'                                                                               # [V.2.2.0] Rojo de sobrecargas en el perfil.
COLOR_RESULTANTE = '#cc0000'                                                                          # [V.2.2.0] Rojo de la gran flecha del empuje.
COLORES_COMP = {'Suelo': '#2e8b3a', 'Agua': '#1f6fd1', 'Sobrecarga': '#e07b00', 'Sismo': '#c62828'}   # [V.1.2.1] Línea de cada componente.
RELLENOS_COMP = {'Suelo': '#e3f2e1', 'Agua': '#d6e8fb', 'Sobrecarga': '#ffecd2', 'Sismo': '#fde2e2'}  # [V.2.2.0] Relleno de cada componente.
CLAVE_COMPONENTE = {'Suelo': 'Suelo', 'Agua': 'Agua', 'Sobrecarga': 'Sobrecarga', 'Sismo': 'Incremento sísmico'}  # [V.2.2.0]
CAJA_ETIQUETA = dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#b5b5b5', alpha=0.92, linewidth=0.6)  # [V.2.2.0]
CAJA_SIMPLE = dict(boxstyle='square,pad=0.15', facecolor='white', edgecolor='none', alpha=0.85)       # [V.2.2.0]


# =====================================================================================================
# [V.2.2.0] FUNCIONES AUXILIARES
# =====================================================================================================
def _fmt(valor):                                                                                      # [V.2.2.0]
    """[V.2.2.0] Formatea un número con decimales adaptativos."""                                      # [V.2.2.0]
    a = abs(valor)                                                                                    # [V.2.2.0] Magnitud del valor.
    if a >= 100: return f"{valor:.1f}"                                                                # [V.2.2.0] Valores grandes: 1 decimal.
    if a >= 1: return f"{valor:.2f}"                                                                  # [V.2.2.0] Valores normales: 2 decimales.
    return f"{valor:.3f}"                                                                             # [V.2.2.0] Valores pequeños: 3 decimales.


def _renderer(ax):                                                                                    # [V.2.2.0]
    """[V.2.2.0] Obtiene el renderizador para medir textos en píxeles."""                              # [V.2.2.0]
    try:                                                                                              # [V.2.2.0]
        canvas = ax.figure.canvas                                                                     # [V.2.2.0] Lienzo de la figura.
        if hasattr(canvas, 'get_renderer'): return canvas.get_renderer()                              # [V.2.2.0] TkAgg / Agg.
        return ax.figure._get_renderer()                                                              # [V.2.2.0] Respaldo.
    except Exception:                                                                                 # [V.2.2.0]
        return None                                                                                   # [V.2.2.0]


def _fijar_limites(ax, x0, x1, z_sup, z_inf):                                                         # [V.2.2.0]
    """[V.2.2.0] Fija límites con el eje z invertido (profundidad positiva hacia abajo)."""           # [V.2.2.0]
    ax.set_xlim(min(x0, x1), max(x0, x1))                                                             # [V.2.2.0] Eje horizontal normal.
    ax.set_ylim(max(z_sup, z_inf), min(z_sup, z_inf))                                                 # [V.2.2.0] Eje vertical invertido.


def _expandir_limites_a_textos(ax, renderer, margen_px=6, iteraciones=4):                             # [V.2.2.0]
    """[V.2.2.0] Agranda los ejes lo justo para que ningún texto quede cortado en los bordes."""      # [V.2.2.0]
    if renderer is None: return                                                                       # [V.2.2.0]
    for _ in range(iteraciones):                                                                      # [V.2.2.0]
        try: ax.apply_aspect()                                                                        # [V.2.2.0]
        except Exception: pass                                                                        # [V.2.2.0]
        inv = ax.transData.inverted()                                                                 # [V.2.2.0] Píxeles -> datos.
        x0, x1 = sorted(ax.get_xlim()); y0, y1 = sorted(ax.get_ylim())                                # [V.2.2.0] Límites actuales.
        nx0, nx1, ny0, ny1 = x0, x1, y0, y1                                                           # [V.2.2.0] Candidatos.
        for t in ax.texts:                                                                            # [V.2.2.0]
            if not t.get_visible() or not t.get_text().strip(): continue                              # [V.2.2.0]
            try: bb = t.get_window_extent(renderer).padded(margen_px)                                 # [V.2.2.0]
            except Exception: continue                                                                # [V.2.2.0]
            (ax0, ay0), (ax1, ay1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])                  # [V.2.2.0]
            nx0, nx1 = min(nx0, ax0, ax1), max(nx1, ax0, ax1)                                         # [V.2.2.0]
            ny0, ny1 = min(ny0, ay0, ay1), max(ny1, ay0, ay1)                                         # [V.2.2.0]
        tol = 1e-9 + 1e-4 * max(x1 - x0, y1 - y0)                                                     # [V.2.2.0]
        if nx0 > x0 - tol and nx1 < x1 + tol and ny0 > y0 - tol and ny1 < y1 + tol: break             # [V.2.2.0]
        _fijar_limites(ax, nx0, nx1, ny0, ny1)                                                        # [V.2.2.0]


def _evitar_solapes(ax, renderer, movibles, obstaculos=(), sep_px=2):                                 # [V.2.2.0]
    """[V.2.2.0] Desplaza verticalmente las etiquetas movibles para evitar superposición."""          # [V.2.2.0]
    if renderer is None: return                                                                       # [V.2.2.0]
    ocupados = []                                                                                     # [V.2.2.0]
    for o in obstaculos:                                                                              # [V.2.2.0]
        try: ocupados.append(o.get_window_extent(renderer))                                           # [V.2.2.0]
        except Exception: pass                                                                        # [V.2.2.0]
    for t in movibles:                                                                                # [V.2.2.0]
        try: bb = t.get_window_extent(renderer)                                                       # [V.2.2.0]
        except Exception: continue                                                                    # [V.2.2.0]
        mejor = None                                                                                  # [V.2.2.0]
        for sentido in (1, -1):                                                                       # [V.2.2.0]
            caja, dy_acum = bb, 0.0                                                                   # [V.2.2.0]
            for _ in range(200):                                                                      # [V.2.2.0]
                choque = next((c for c in ocupados if caja.overlaps(c)), None)                        # [V.2.2.0]
                if choque is None: break                                                              # [V.2.2.0]
                dy = (choque.y1 - caja.y0 + sep_px) if sentido > 0 else (choque.y0 - caja.y1 - sep_px)  # [V.2.2.0]
                caja = caja.translated(0, dy); dy_acum += dy                                          # [V.2.2.0]
            if mejor is None or abs(dy_acum) < abs(mejor[0]): mejor = (dy_acum, caja)                 # [V.2.2.0]
        dy_total, bb = mejor                                                                          # [V.2.2.0]
        if dy_total:                                                                                  # [V.2.2.0]
            trans = t.get_transform()                                                                 # [V.2.2.0]
            px, py = trans.transform(t.get_position())                                                # [V.2.2.0]
            t.set_position(tuple(trans.inverted().transform((px, py + dy_total))))                    # [V.2.2.0]
        ocupados.append(bb)                                                                           # [V.2.2.0]


def _colocar_leyenda(ax, renderer, handles, fijos, otros):                                            # [V.2.2.0]
    """[V.2.2.0] Ubica la leyenda en la esquina con menor obstrucción."""                             # [V.2.2.0]
    if not handles: return None                                                                       # [V.2.2.0]
    opciones = ['upper right', 'lower right', 'upper left', 'lower left', 'center right']              # [V.2.2.0]
    if renderer is None: return ax.legend(handles=handles, loc=opciones[0], fontsize=8, framealpha=0.92)  # [V.2.2.0]
    def cajas(lista):                                                                                 # [V.2.2.0]
        out = []                                                                                      # [V.2.2.0]
        for t in lista:                                                                               # [V.2.2.0]
            try: out.append(t.get_window_extent(renderer))                                            # [V.2.2.0]
            except Exception: pass                                                                    # [V.2.2.0]
        return out                                                                                    # [V.2.2.0]
    c_fijos, c_otros = cajas(fijos), cajas(otros)                                                     # [V.2.2.0]
    mejor, mejor_costo = opciones[0], None                                                            # [V.2.2.0]
    for loc in opciones:                                                                              # [V.2.2.0]
        leg = ax.legend(handles=handles, loc=loc, fontsize=8, framealpha=0.92)                        # [V.2.2.0]
        bb = leg.get_window_extent(renderer)                                                          # [V.2.2.0]
        costo = 1000 * sum(bb.overlaps(c) for c in c_fijos) + sum(bb.overlaps(c) for c in c_otros)   # [V.2.2.0]
        if mejor_costo is None or costo < mejor_costo: mejor, mejor_costo = loc, costo                # [V.2.2.0]
        if costo == 0: break                                                                          # [V.2.2.0]
    return ax.legend(handles=handles, loc=mejor, fontsize=8, framealpha=0.92)                         # [V.2.2.0]


def _cota_vertical(ax, x, z1, z2, texto, tick, color='black', lw=0.9, negrita=False, ha='center', dx_texto=0.0):  # [V.2.2.0]
    """[V.2.2.0] Dibuja una cota vertical con topes y flecha doble."""                                # [V.2.2.0]
    ax.plot([x - tick, x + tick], [z1, z1], color=color, lw=0.8)                                      # [V.2.2.0] Tope superior.
    ax.plot([x - tick, x + tick], [z2, z2], color=color, lw=0.8)                                      # [V.2.2.0] Tope inferior.
    ax.annotate('', xy=(x, z1), xytext=(x, z2), arrowprops=dict(arrowstyle='<->', color=color, lw=lw, shrinkA=0, shrinkB=0))  # [V.2.2.0]
    return ax.text(x + dx_texto, (z1 + z2) / 2.0, texto, va='center', ha=ha, fontsize=8,              # [V.2.2.0]
                   fontweight='bold' if negrita else 'normal', color=color, bbox=CAJA_SIMPLE, zorder=6)  # [V.2.2.0]


def _cota_horizontal(ax, z, x1, x2, texto, tick, color='black'):                                      # [V.2.2.0]
    """[V.2.2.0] Dibuja una cota horizontal con topes."""                                             # [V.2.2.0]
    ax.plot([x1, x1], [z - tick, z + tick], color=color, lw=0.8)                                      # [V.2.2.0] Tope izquierdo.
    ax.plot([x2, x2], [z - tick, z + tick], color=color, lw=0.8)                                      # [V.2.2.0] Tope derecho.
    ax.annotate('', xy=(x1, z), xytext=(x2, z), arrowprops=dict(arrowstyle='<->', color=color, lw=0.9, shrinkA=0, shrinkB=0))  # [V.2.2.0]
    return ax.text((x1 + x2) / 2.0, z, texto, ha='center', va='center', fontsize=8, color=color, bbox=CAJA_SIMPLE, zorder=6)  # [V.2.2.0]


def _arco(ax, cx, cz, r, ang_ini, ang_fin, color):                                                    # [V.2.2.0]
    """[V.2.2.0] Arco de ángulo en coordenadas de datos."""                                           # [V.2.2.0]
    n = 24                                                                                            # [V.2.2.0] Resolución.
    angs = [math.radians(ang_ini + (ang_fin - ang_ini) * i / n) for i in range(n + 1)]                # [V.2.2.0]
    ax.plot([cx + r * math.cos(a) for a in angs], [cz - r * math.sin(a) for a in angs], color=color, lw=1.0, zorder=7)  # [V.2.2.0]


# =====================================================================================================
# PERFIL GEOTÉCNICO
# =====================================================================================================
def renderizar_perfil(
    ax, altura, estratos, cargas=None, nf_val=None, alpha=0.0, beta=90.0,
    tipo_muro="Rectangular", modo_muro="Genérico", b_base=2.0, e_pantalla=0.5,
    unidad_L="m", b_puntera=0.0, b_talon=0.0, h_zapata=0.0, e_corona=None,
    h_dentellon=0.0, b_dentellon=0.0, relleno_a_la_izquierda=False
):  # [V.2.3.2] Firma sincronizada; aplica espesor de corona independiente en modo Personalizado.
    """
    [V.2.3.2] Dibuja el muro (genérico simple o personalizado con corona/base/zapata/talón/dentellón),
    los estratos coloreados, sobrecargas, nivel freático y todas las cotas.
    """
    ax.clear(); ax.axis('off')                                                                        # [V.1.1.0] Limpia lienzo.
    try: H = float(altura)                                                                            # [V.2.2.0] Asegura número.
    except (TypeError, ValueError): H = 0.0                                                           # [V.2.2.0]
    if H <= 0:                                                                                        # [V.1.2.1] Altura inválida.
        ax.text(0.5, 0.5, "Ingrese una altura H > 0 para dibujar el muro", transform=ax.transAxes,    # [V.2.2.0]
                ha='center', va='center', color='gray', fontsize=10)                                  # [V.2.2.0]
        return                                                                                        # [V.1.1.0]

    u = 0.05 * H                                                                                      # [V.2.2.0] Unidad gráfica proporcional a H.
    tick = 0.25 * u                                                                                   # [V.2.2.0] Topes de cota.
    signo_x = -1.0 if relleno_a_la_izquierda else 1.0                                                 # [V.2.3.1] Espejo si relleno está a la izquierda.

    beta_plot = 89.0 if (modo_muro == "Genérico" and tipo_muro == "Trapezoidal" and beta >= 90.0) else beta  # [V.2.3.2]

    def x_desplazamiento(z_val):                                                                      # [V.1.1.0] Desplazamiento horizontal por β.
        if abs(beta_plot - 90.0) < 1e-5: return 0.0                                                   # [V.1.1.0] Vertical.
        return - (H - z_val) / math.tan(math.radians(beta_plot))                                      # [V.1.1.0] Inclinación.

    desp_corona = x_desplazamiento(0.0)                                                               # [V.1.1.0] Desplazamiento en corona.
    ec_in = float(e_corona) if (e_corona is not None and float(e_corona) > 0) else float(e_pantalla)  # [V.2.3.2] Espesor corona ingresado.

    # [V.2.3.2] Geometría del muro: en Personalizado usa directamente eb y ec_in (sin filtrar por tipo_muro)
    if modo_muro == "Personalizado":                                                                  # [V.2.3.2] Modo detallado.
        eb = max(0.05, float(b_base))                                                                 # [V.2.3.2] Ancho base pantalla.
        ec = max(0.05, ec_in)                                                                         # [V.2.3.2] Espesor corona independiente de tipo_muro.
        bp = max(0.0, float(b_puntera))                                                               # [V.2.3.1] Puntera.
        bt = max(0.0, float(b_talon))                                                                 # [V.2.3.1] Talón.
        hz = min(max(0.0, float(h_zapata)), 0.5 * H)                                                  # [V.2.3.1] Peralte zapata.
        hd = max(0.0, float(h_dentellon))                                                             # [V.2.3.1] Alto dentellón.
        bd = max(0.0, float(b_dentellon))                                                             # [V.2.3.1] Ancho dentellón.

        if bp > 0 or bt > 0 or hz > 0:                                                                # [V.2.3.2] Muro con zapata.
            B_tot = bp + eb + bt                                                                      # [V.2.3.1] Ancho total base zapata.
            x_bot_izq, x_bot_der = 0.0, B_tot                                                         # [V.2.3.1] Extremos de base.
            x_pant_base_izq = bp                                                                      # [V.2.3.1] Inicio pantalla en zapata.
            x_pant_base_der = bp + eb                                                                 # [V.2.3.1] Trasdós pantalla en zapata.
            x_top_der = x_pant_base_der                                                               # [V.2.3.2] Trasdós vertical en pantalla (talud al frente).
            x_top_izq = x_top_der - ec                                                                # [V.2.3.2] Corona definida directamente por ec.
            z_zap = H - hz                                                                            # [V.2.3.1] Cota superior de zapata.
            pts_muro = [                                                                              # [V.2.3.1] Polígono sin dentellón.
                [x_top_izq, 0.0], [x_top_der, 0.0], [x_pant_base_der, z_zap],                         # [V.2.3.1]
                [x_bot_der, z_zap], [x_bot_der, H], [x_bot_izq, H],                                   # [V.2.3.1]
                [x_bot_izq, z_zap], [x_pant_base_izq, z_zap],                                         # [V.2.3.1]
            ]                                                                                         # [V.2.3.1]
            if hd > 0 and bd > 0:                                                                     # [V.2.3.1] Incorpora dentellón inferior.
                xd_izq = min(max(0.0, bp), B_tot - bd)                                                # [V.2.3.1]
                xd_der = xd_izq + min(bd, B_tot)                                                      # [V.2.3.1]
                pts_muro = [                                                                          # [V.2.3.1] Polígono con dentellón.
                    [x_top_izq, 0.0], [x_top_der, 0.0], [x_pant_base_der, z_zap],                     # [V.2.3.1]
                    [x_bot_der, z_zap], [x_bot_der, H], [xd_der, H],                                  # [V.2.3.1]
                    [xd_der, H + hd], [xd_izq, H + hd], [xd_izq, H],                                  # [V.2.3.1]
                    [x_bot_izq, H], [x_bot_izq, z_zap], [x_pant_base_izq, z_zap],                     # [V.2.3.1]
                ]                                                                                     # [V.2.3.1]
        else:                                                                                         # [V.2.3.2] Personalizado sin zapata (gravedad).
            x_bot_izq, x_bot_der = 0.0, eb                                                            # [V.2.3.2]
            x_top_der = eb + desp_corona                                                              # [V.2.3.2] Respeta inclinación β si existe.
            x_top_izq = x_top_der - ec                                                                # [V.2.3.2] Aplica espesor de corona ec.
            pts_muro = [[x_top_izq, 0], [x_top_der, 0], [x_bot_der, H], [x_bot_izq, H]]               # [V.2.3.2]
    else:                                                                                             # [V.2.3.1] Modo Genérico: muro simple.
        if tipo_muro == "Trapezoidal":                                                                # [V.1.1.0]
            ec = 0.5                                                                                  # [V.1.1.0]
            b = max(ec + 0.1, ec - 2 * desp_corona)                                                   # [V.1.1.0]
            x_bot_izq, x_bot_der = 0.0, b                                                             # [V.1.1.0]
            x_top_izq, x_top_der = (b - ec) / 2.0, (b + ec) / 2.0                                     # [V.1.1.0]
        else:                                                                                         # [V.1.1.0]
            b = 0.5                                                                                   # [V.1.1.0]
            x_bot_izq, x_bot_der = 0.0, b                                                             # [V.1.1.0]
            x_top_izq, x_top_der = x_bot_izq + desp_corona, x_bot_der + desp_corona                   # [V.1.1.0]
        pts_muro = [[x_top_izq, 0], [x_top_der, 0], [x_bot_der, H], [x_bot_izq, H]]                   # [V.1.1.0]

    def mx(x):                                                                                        # [V.2.3.1] Transforma X según lado del relleno.
        return x * signo_x                                                                            # [V.2.3.1]

    pts_muro_plot = [[mx(px), pz] for px, pz in pts_muro]                                             # [V.2.3.1] Polígono orientado.
    ax.add_patch(patches.Polygon(pts_muro_plot, facecolor=COLOR_MURO, edgecolor=BORDE_MURO, linewidth=1.6, hatch='..', zorder=4))  # [V.2.2.0]

    def x_trasdos(z_val): return x_top_der + (x_bot_der - x_top_der) * (z_val / H)                    # [V.1.1.0] Línea de trasdós.

    try: Rw = ax.bbox.width / max(ax.bbox.height, 1.0)                                                # [V.2.2.0] Proporción del panel.
    except Exception: Rw = 2.5                                                                        # [V.2.2.0]
    t_a = max(0.0, math.tan(math.radians(alpha)))                                                     # [V.2.2.0]
    c_fijo = (max(x_bot_der, x_top_der) - min(x_bot_izq, x_top_izq)) + 14 * u                       # [V.2.2.0]
    den = 1.0 - 0.8 * Rw * t_a                                                                        # [V.2.2.0]
    L_rell = (0.8 * Rw * 1.3 * H - c_fijo) / den if den > 0.05 else 1.5 * H                           # [V.2.2.0]
    L_rell = min(max(L_rell, 1.5 * H), 4.0 * H)                                                       # [V.2.2.0]
    X_MAX = max(x_bot_der, x_top_der) + L_rell                                                        # [V.1.2.1] Extensión del relleno.
    def z_surf(x_val): return - (x_val - x_top_der) * math.tan(math.radians(alpha))                   # [V.1.1.0] Superficie inclinada α.

    x_min_muro = min(x_bot_izq, x_top_izq)                                                            # [V.2.2.0]
    z_sup_terreno = min(0.0, z_surf(X_MAX))                                                           # [V.2.2.0]
    z_inf_terreno = max(pz for _, pz in pts_muro)                                                     # [V.2.3.1] Incluye dentellón si existe.

    _fijar_limites(ax, min(mx(x_min_muro - 4 * u), mx(X_MAX + 8 * u)),
                   max(mx(x_min_muro - 4 * u), mx(X_MAX + 8 * u)),
                   z_sup_terreno - 4 * u, z_inf_terreno + 3 * u)                                      # [V.2.3.1]
    ax.set_aspect('equal')                                                                            # [V.1.1.0]
    try:                                                                                              # [V.2.2.0]
        x0, x1 = ax.get_xlim(); y1, y0 = ax.get_ylim()                                                # [V.2.2.0]
        px_por_m = 0.85 * min(ax.bbox.width / abs(x1 - x0), ax.bbox.height / abs(y1 - y0))            # [V.2.2.0]
    except Exception:                                                                                 # [V.2.2.0]
        px_por_m = 1e9                                                                                # [V.2.2.0]

    def etiqueta_estrato(i, est, saturado, h_disp):                                                   # [V.2.2.0]
        g = f"γsat = {est.gamma_sat}" if saturado else f"γ = {est.gamma}"                             # [V.2.2.0]
        alto_px = h_disp * px_por_m                                                                   # [V.2.2.0]
        if alto_px >= 58: return f"Estrato {i+1}\n{g}\nφ' = {est.phi}°\nc' = {est.cohesion}"          # [V.1.2.1]
        if alto_px >= 16: return f"E{i+1}: {g} · φ' = {est.phi}° · c' = {est.cohesion}"               # [V.2.2.0]
        return f"E{i+1}"                                                                              # [V.2.2.0]

    textos_movibles = []                                                                              # [V.2.2.0]
    geometrias_estratos = []                                                                          # [V.1.1.0]
    z_acc = 0.0                                                                                       # [V.1.1.0]

    if not estratos:                                                                                  # [V.1.1.0] Sin estratos.
        pts = [[mx(x_top_der), 0], [mx(X_MAX), z_surf(X_MAX)], [mx(X_MAX), H], [mx(x_bot_der), H]]    # [V.2.3.1]
        ax.add_patch(patches.Polygon(pts, facecolor='#f0e6d2', alpha=0.5, edgecolor='black', linestyle='--', zorder=1))  # [V.1.1.0]
        ax.text(mx((x_top_der + X_MAX) / 2), H / 2, "Sin estratos", ha='center', va='center', color='gray', fontweight='bold')  # [V.2.3.1]
    else:                                                                                             # [V.1.1.0] Con estratos.
        for i, est in enumerate(estratos):                                                            # [V.1.1.0]
            if est.h <= 0: continue                                                                   # [V.2.2.0]
            z_bot = min(z_acc + est.h, H)                                                             # [V.1.1.0]
            x_top_left, x_bot_left = x_trasdos(z_acc), x_trasdos(z_bot)                               # [V.1.1.0]
            z_top_der = z_surf(X_MAX) if i == 0 else z_acc                                            # [V.1.2.1]
            pts = [[mx(x_top_left), z_acc], [mx(X_MAX), z_top_der], [mx(X_MAX), z_bot], [mx(x_bot_left), z_bot]]  # [V.2.3.1]
            ax.add_patch(patches.Polygon(pts, facecolor=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],  # [V.1.2.1]
                                         alpha=0.9, edgecolor='#5a4632', linewidth=0.9, zorder=1))    # [V.1.2.1]
            xc = mx((max(x_top_left, x_bot_left) + X_MAX) / 2.0)                                      # [V.2.3.1]

            if nf_val is not None and z_top_der < nf_val - 1e-5 and z_bot > nf_val + 1e-5:            # [V.1.2.1]
                tramos = [(z_top_der, nf_val, False), (nf_val, z_bot, True)]                          # [V.1.2.1]
            else:                                                                                     # [V.1.2.1]
                sat = nf_val is not None and z_top_der >= nf_val - 1e-5                               # [V.1.2.1]
                tramos = [(z_top_der, z_bot, sat)]                                                    # [V.1.2.1]
            for za, zb, sat in tramos:                                                                # [V.2.2.0]
                t = ax.text(xc, (za + zb) / 2.0, etiqueta_estrato(i, est, sat, zb - max(za, z_acc)), # [V.1.2.1]
                            ha='center', va='center', fontsize=8, bbox=CAJA_ETIQUETA, zorder=5)       # [V.1.2.1]
                textos_movibles.append(t)                                                             # [V.2.2.0]

            geometrias_estratos.append((z_acc, z_bot, z_bot - z_acc))                                 # [V.1.2.1]
            z_acc = z_bot                                                                             # [V.1.1.0]
            if z_acc >= H: break                                                                      # [V.1.1.0]

        if z_acc < H - 1e-6:                                                                          # [V.2.2.0]
            pts = [[mx(x_trasdos(z_acc)), z_acc], [mx(X_MAX), z_acc], [mx(X_MAX), H], [mx(x_bot_der), H]]  # [V.2.3.1]
            ax.add_patch(patches.Polygon(pts, facecolor='white', edgecolor='#999999', hatch='//',     # [V.2.2.0]
                                         linestyle='--', linewidth=0.8, zorder=1))                    # [V.2.2.0]
            t = ax.text(mx((x_trasdos(z_acc) + X_MAX) / 2), (z_acc + H) / 2, "Sin datos de estrato",  # [V.2.3.1]
                        ha='center', va='center', fontsize=8, color='#777777', bbox=CAJA_SIMPLE, zorder=5)  # [V.2.2.0]
            textos_movibles.append(t)                                                                 # [V.2.2.0]

    # [V.2.3.1] Línea de superficie del relleno y terreno natural
    ax.plot([mx(x_top_der), mx(X_MAX)], [0.0, z_surf(X_MAX)], color='#4a3626', lw=1.6, zorder=3)      # [V.2.3.1]
    ax.plot([mx(x_min_muro - 3 * u), mx(X_MAX)], [H, H], color='#4a3626', lw=1.6, zorder=3)           # [V.2.3.1]
    for k in range(10):                                                                               # [V.2.2.0]
        xk = x_min_muro - 3 * u + k * (X_MAX - x_min_muro + 3 * u) / 10.0                             # [V.2.2.0]
        ax.plot([mx(xk), mx(xk - 0.6 * u)], [H, H + 0.6 * u], color='#4a3626', lw=0.7, zorder=3)      # [V.2.3.1]

    # [V.2.3.1] Sobrecargas
    if cargas:                                                                                        # [V.1.1.0]
        for c in cargas:                                                                              # [V.1.1.0]
            try: tipo, mag, a_dist, b_dist = str(c[0]).strip().lower(), float(c[1]), float(c[2]), float(c[3])  # [V.1.1.0]
            except (ValueError, IndexError, TypeError): continue                                      # [V.1.2.1]
            x_start = x_top_der if tipo == 'uniforme' else x_top_der + a_dist                         # [V.1.1.0]
            x_end = X_MAX if tipo == 'uniforme' else (x_start + b_dist if tipo == 'franja' else x_start)  # [V.1.2.1]
            z1, z2 = z_surf(x_start), z_surf(x_end)                                                   # [V.1.1.0]
            if tipo in ['uniforme', 'franja']:                                                        # [V.1.1.0]
                h_c = 1.2 * u                                                                         # [V.1.2.1]
                ax.add_patch(patches.Polygon([[mx(x_start), z1], [mx(x_start), z1 - h_c], [mx(x_end), z2 - h_c], [mx(x_end), z2]],  # [V.2.3.1]
                                             facecolor=COLOR_CARGA, alpha=0.65, edgecolor='darkred', zorder=4))   # [V.1.2.1]
                n_fl = max(2, int(abs(x_end - x_start) / (2.5 * u)))                                  # [V.2.2.0]
                for k in range(n_fl + 1):                                                             # [V.2.2.0]
                    xk = x_start + (x_end - x_start) * k / n_fl                                       # [V.2.2.0]
                    zk = z_surf(xk)                                                                   # [V.2.2.0]
                    ax.annotate('', xy=(mx(xk), zk), xytext=(mx(xk), zk - h_c), arrowprops=dict(arrowstyle='->', color='darkred', lw=0.8), zorder=5)  # [V.2.3.1]
                t = ax.text(mx((x_start + x_end) / 2), (z1 + z2) / 2 - h_c - 0.3 * u, f"q = {mag}",   # [V.2.3.1]
                            ha='center', va='bottom', color='darkred', fontsize=8, fontweight='bold', bbox=CAJA_SIMPLE, zorder=6)  # [V.1.2.1]
            else:                                                                                     # [V.1.1.0]
                ax.annotate('', xy=(mx(x_start), z1), xytext=(mx(x_start), z1 - 3 * u),               # [V.2.3.1]
                            arrowprops=dict(arrowstyle='-|>', color='darkred', lw=2.0, mutation_scale=12), zorder=5)  # [V.1.2.1]
                t = ax.text(mx(x_start), z1 - 3.2 * u, f"Q = {mag}", ha='center', va='bottom', color='darkred',  # [V.2.3.1]
                            fontsize=8, fontweight='bold', bbox=CAJA_SIMPLE, zorder=6)                # [V.1.2.1]
            textos_movibles.append(t)                                                                 # [V.2.2.0]

    # [V.2.3.1] Nivel freático
    if nf_val is not None and 0 <= nf_val < H:                                                        # [V.1.2.1]
        zw = nf_val                                                                                   # [V.1.1.0]
        ax.add_patch(patches.Polygon([[mx(x_trasdos(zw)), zw], [mx(X_MAX), zw], [mx(X_MAX), H], [mx(x_bot_der), H]],  # [V.2.3.1]
                                     facecolor=COLOR_NF, alpha=0.10, edgecolor='none', zorder=2))     # [V.2.2.0]
        ax.plot([mx(x_trasdos(zw)), mx(X_MAX)], [zw, zw], color=COLOR_NF, linestyle='--', linewidth=1.5, zorder=3)  # [V.2.3.1]
        xt = X_MAX - 2.0 * u                                                                          # [V.1.2.1]
        ax.plot([mx(xt), mx(xt - 0.5 * u), mx(xt + 0.5 * u), mx(xt)], [zw, zw - 0.8 * u, zw - 0.8 * u, zw], color=COLOR_NF, lw=1.2, zorder=6)  # [V.2.3.1]
        t = ax.text(mx(xt - 0.8 * u), zw - 0.3 * u, f"NF (z = {zw} {unidad_L})", color=COLOR_NF, fontsize=8,  # [V.2.3.1]
                    va='bottom', ha='left' if relleno_a_la_izquierda else 'right', fontweight='bold', bbox=CAJA_SIMPLE, zorder=6)  # [V.2.3.1]
        textos_movibles.append(t)                                                                     # [V.2.2.0]

    # [V.2.3.2] Cotas H, corona (si es distinto de base), base y estratos
    x_cota_h = mx(x_min_muro - 2.0 * u)                                                               # [V.2.3.1]
    ax.plot([x_cota_h, mx(x_min_muro)], [0, 0], color='#888888', lw=0.6, ls=':')                      # [V.2.3.1]
    t_H = _cota_vertical(ax, x_cota_h, 0.0, H, f"H = {H:.2f} {unidad_L}", tick, negrita=True)         # [V.1.2.1]
    t_H.set_rotation(90)                                                                              # [V.1.1.0]

    t_b = _cota_horizontal(ax, z_inf_terreno + 2.0 * u, min(mx(x_bot_izq), mx(x_bot_der)), max(mx(x_bot_izq), mx(x_bot_der)),  # [V.2.3.1]
                           f"B = {abs(x_bot_der - x_bot_izq):.2f} {unidad_L}", tick)                  # [V.2.3.1]
    textos_cota = [t_b]                                                                               # [V.2.2.0]
    if modo_muro == "Personalizado" and abs((x_top_der - x_top_izq) - (x_bot_der - x_bot_izq)) > 1e-4:  # [V.2.3.2] Cota superior en corona.
        textos_cota.append(_cota_horizontal(ax, -1.8 * u, min(mx(x_top_izq), mx(x_top_der)), max(mx(x_top_izq), mx(x_top_der)),
                                            f"e = {abs(x_top_der - x_top_izq):.2f} {unidad_L}", tick))  # [V.2.3.2]

    x_cota_parcial = mx(X_MAX + 1.0 * u)                                                              # [V.2.3.1]
    textos_parciales = []                                                                             # [V.2.2.0]
    hay_parcial = False                                                                               # [V.2.2.0]
    ha_est = 'right' if relleno_a_la_izquierda else 'left'                                            # [V.2.3.1]
    dx_est = -0.4 * u if relleno_a_la_izquierda else 0.4 * u                                          # [V.2.3.1]

    for z_a, z_b, h_e in geometrias_estratos:                                                         # [V.1.1.0]
        if nf_val is not None and z_a < nf_val < z_b:                                                 # [V.1.1.0]
            hay_parcial = True                                                                        # [V.2.2.0]
            textos_parciales.append(_cota_vertical(ax, x_cota_parcial, z_a, nf_val, f"{nf_val - z_a:.2f} {unidad_L}", tick, color='#1f4e8c', ha=ha_est, dx_texto=dx_est))  # [V.2.3.1]
            textos_parciales.append(_cota_vertical(ax, x_cota_parcial, nf_val, z_b, f"{z_b - nf_val:.2f} {unidad_L}", tick, color='#1f4e8c', ha=ha_est, dx_texto=dx_est))  # [V.2.3.1]

    x_cota_total = mx(X_MAX + (1.0 if not hay_parcial else 3.5) * u)                                  # [V.2.3.1]
    rend = _renderer(ax)                                                                              # [V.2.2.0]
    for z_a, z_b, h_e in geometrias_estratos:                                                         # [V.1.1.0]
        ax.plot([mx(X_MAX), x_cota_total], [z_a, z_a], color='#888888', lw=0.5, ls=':')               # [V.2.3.1]
        textos_cota.append(_cota_vertical(ax, x_cota_total, z_a, z_b, f"{h_e:.2f} {unidad_L}", tick, negrita=True, ha=ha_est, dx_texto=dx_est))  # [V.2.3.1]
    if geometrias_estratos:                                                                           # [V.2.2.0]
        ax.plot([mx(X_MAX), x_cota_total], [geometrias_estratos[-1][1]] * 2, color='#888888', lw=0.5, ls=':')  # [V.2.3.1]

    ax.set_title("Perfil Geotécnico y Estratigrafía", fontweight='bold', fontsize=10)                 # [V.1.1.0]

    _fijar_limites(ax, min(x_cota_h, x_cota_total) - 1.5 * u, max(x_cota_h, x_cota_total) + 1.5 * u,  # [V.2.3.1]
                   z_sup_terreno - 2 * u, z_inf_terreno + 3 * u)                                      # [V.2.3.1]
    _expandir_limites_a_textos(ax, rend)                                                              # [V.2.2.0]
    for _ in range(2):                                                                                # [V.2.2.0]
        _evitar_solapes(ax, rend, textos_parciales + textos_movibles, obstaculos=textos_cota + [t_H]) # [V.2.2.0]
        _expandir_limites_a_textos(ax, rend)                                                          # [V.2.2.0]


# =====================================================================================================
# DIAGRAMA DE PRESIONES
# =====================================================================================================
def renderizar_presiones(ax, resultado, scale_z=1.0, scale_p=1.0, unidad_p="kPa", unidad_z="m", scale_F=1.0, unidad_F="kN/m", visibles=None, titulo_custom="Esfuerzos Horizontales Analíticos", modo_apilado=True):  # [V.1.3.1.2]
    """
    [V.1.3.1.2] Dibuja los polígonos de presión (Sobrecargas, Suelo, Sismo, Agua), los vectores parciales
    y la flecha roja del empuje resultante.
    """
    vis = {'Suelo': True, 'Agua': True, 'Sobrecarga': True, 'Sismo': True, 'Vectores': True}          # [V.1.3.1.2]
    if visibles:                                                                                      # [V.1.3.1.2]
        vis.update(visibles)                                                                          # [V.1.3.1.2]

    ax.clear()                                                                                        # [V.1.3.1.2]
    ax.axis('on')                                                                                     # [V.1.3.1.2]
    ax.spines['top'].set_visible(False)                                                               # [V.1.3.1.2]
    ax.spines['right'].set_visible(False)                                                             # [V.1.3.1.2]
    ax.grid(False)                                                                                    # [V.1.3.1.2]
    if not resultado or not resultado.filas:                                                          # [V.1.3.1.2]
        ax.axis('off')                                                                                # [V.1.3.1.2]
        ax.text(0.5, 0.5, "Presione «Calcular» para ver los esfuerzos", transform=ax.transAxes, ha='center', va='center', color='gray')  # [V.1.3.1.2]
        return                                                                                        # [V.1.3.1.2]

    H_disp = resultado.caso.altura * scale_z                                                          # [V.1.3.1.2]
    beta = resultado.caso.beta                                                                        # [V.1.3.1.2]
    tan_t = math.tan(math.radians(resultado.caso.alpha))                                              # [V.1.3.1.2]

    arr_carga = [f.carga * scale_p if vis.get('Sobrecarga') else 0.0 for f in resultado.filas]        # [V.1.3.1.2]
    arr_suelo = [f.suelo * scale_p if vis.get('Suelo') else 0.0 for f in resultado.filas]             # [V.1.3.1.2]
    arr_sismo = [f.sismo * scale_p if vis.get('Sismo') else 0.0 for f in resultado.filas]             # [V.1.3.1.2]
    arr_agua = [f.agua * scale_p if vis.get('Agua') else 0.0 for f in resultado.filas]                # [V.1.3.1.2]

    if modo_apilado:                                                                                  # [V.1.3.1.2]
        off_carga = [0.0] * len(resultado.filas)                                                      # [V.1.3.1.2]
        off_suelo = list(arr_carga)                                                                   # [V.1.3.1.2]
        off_sismo = [c + s for c, s in zip(arr_carga, arr_suelo)]                                     # [V.1.3.1.2]
        off_agua = [0.0] * len(resultado.filas)                                                       # [V.1.3.1.2]
        todos_vals = (
            [o + v for o, v in zip(off_carga, arr_carga)] +
            [o + v for o, v in zip(off_suelo, arr_suelo)] +
            [o + v for o, v in zip(off_sismo, arr_sismo)] +
            arr_agua + [0.0]
        )                                                                                             # [V.1.3.1.2]
    else:                                                                                             # [V.1.3.1.2]
        off_carga = [0.0] * len(resultado.filas)                                                      # [V.1.3.1.2]
        off_suelo = [0.0] * len(resultado.filas)                                                      # [V.1.3.1.2]
        off_sismo = [0.0] * len(resultado.filas)                                                      # [V.1.3.1.2]
        off_agua = [0.0] * len(resultado.filas)                                                       # [V.1.3.1.2]
        todos_vals = arr_carga + arr_suelo + arr_sismo + arr_agua + [0.0]                             # [V.1.3.1.2]

    min_p_vis = min(todos_vals)                                                                       # [V.1.3.1.2]
    max_p_vis = max(todos_vals)                                                                       # [V.1.3.1.2]
    span_p = max_p_vis - min_p_vis                                                                    # [V.1.3.1.2]
    if span_p <= 1e-12:                                                                               # [V.1.3.1.2]
        span_p = 1.0                                                                                  # [V.1.3.1.2]
    ratio_z_x = H_disp / span_p                                                                       # [V.1.3.1.2]
    umbral_p = 0.005 * span_p                                                                         # [V.1.3.1.2]

    def x_muro(z_disp):                                                                               # [V.1.3.1.2]
        if abs(beta - 90.0) < 1e-5:                                                                   # [V.1.3.1.2]
            return 0.0                                                                                # [V.1.3.1.2]
        return (z_disp / math.tan(math.radians(beta))) / ratio_z_x                                    # [V.1.3.1.2]

    def transform(z_disp, p_scaled):                                                                  # [V.1.3.1.2]
        return x_muro(z_disp) + p_scaled, z_disp - (p_scaled * ratio_z_x) * tan_t                     # [V.1.3.1.2]

    puntos_x, puntos_z = [x_muro(0), x_muro(H_disp)], [0.0, H_disp]                                   # [V.1.3.1.2]
    etiquetas_valor = []                                                                              # [V.1.3.1.2]
    obstaculos = []                                                                                   # [V.1.3.1.2]
    etiquetas_id = []                                                                                 # [V.1.3.1.2]

    w = 0.04 * span_p                                                                                 # [V.1.3.1.2]
    ax.add_patch(patches.Polygon(
        [(x_muro(0), 0), (x_muro(H_disp), H_disp), (x_muro(H_disp) - w, H_disp), (x_muro(0) - w, 0)],
        facecolor=COLOR_MURO, edgecolor=BORDE_MURO, linewidth=1.2, zorder=4
    ))                                                                                                # [V.1.3.1.2]
    puntos_x.append(min(x_muro(0), x_muro(H_disp)) - w)                                               # [V.1.3.1.2]

    z_agua_eval = resultado.caso.z_agua if resultado.caso.z_agua is not None else float('inf')        # [V.1.3.1.2]

    def dibujar_capa(p_arr_scaled, off_arr_scaled, comp, is_water=False, draw_subdivisions=True):     # [V.1.3.1.2]
        if all(abs(p) < 1e-12 for p in p_arr_scaled):                                                 # [V.1.3.1.2]
            return                                                                                    # [V.1.3.1.2]
        color_fill, color_line = RELLENOS_COMP[comp], COLORES_COMP[comp]                              # [V.1.3.1.2]

        chunks, ch_z, ch_off, ch_p = [], [], [], []                                                   # [V.1.3.1.2]
        current_id = (resultado.filas[0].estrato, resultado.filas[0].z > z_agua_eval)                 # [V.1.3.1.2]
        for f, off_v, p_v in zip(resultado.filas, off_arr_scaled, p_arr_scaled):                      # [V.1.3.1.2]
            c_id = (f.estrato, f.z > z_agua_eval)                                                     # [V.1.3.1.2]
            z_disp = f.z * scale_z                                                                    # [V.1.3.1.2]
            if c_id != current_id:                                                                    # [V.1.3.1.2]
                chunks.append((ch_z, ch_off, ch_p))                                                   # [V.1.3.1.2]
                ch_z, ch_off, ch_p = [z_disp], [off_v], [p_v]                                         # [V.1.3.1.2]
                current_id = c_id                                                                     # [V.1.3.1.2]
            else:                                                                                     # [V.1.3.1.2]
                ch_z.append(z_disp)                                                                   # [V.1.3.1.2]
                ch_off.append(off_v)                                                                  # [V.1.3.1.2]
                ch_p.append(p_v)                                                                      # [V.1.3.1.2]
        if ch_z:                                                                                      # [V.1.3.1.2]
            chunks.append((ch_z, ch_off, ch_p))                                                       # [V.1.3.1.2]

        last_z_bot, last_x_bot = None, None                                                           # [V.1.3.1.2]
        for z_arr, o_arr, p_arr in chunks:                                                            # [V.1.3.1.2]
            if not z_arr or all(abs(p) < 1e-12 for p in p_arr):                                       # [V.1.3.1.2]
                continue                                                                              # [V.1.3.1.2]
            pts = [transform(z, o) for z, o in zip(z_arr, o_arr)]                                     # [V.1.3.1.2]
            pts += [transform(z, o + p) for z, o, p in zip(reversed(z_arr), reversed(o_arr), reversed(p_arr))]  # [V.1.3.1.2]
            ax.add_patch(patches.Polygon(pts, facecolor=color_fill, alpha=0.72 if is_water else 0.85, edgecolor='none', zorder=1))  # [V.1.3.1.2]

            out = [transform(z, o + p) for z, o, p in zip(z_arr, o_arr, p_arr)]                       # [V.1.3.1.2]
            ax.plot([o[0] for o in out], [o[1] for o in out], color=color_line, linestyle='--' if is_water else '-', linewidth=1.6, zorder=2)  # [V.1.3.1.2]
            puntos_x.extend(o[0] for o in out)                                                        # [V.1.3.1.2]
            puntos_z.extend(o[1] for o in out)                                                        # [V.1.3.1.2]

            z_top, z_bot = z_arr[0], z_arr[-1]                                                        # [V.1.3.1.2]
            val_top, val_bot = o_arr[0] + p_arr[0], o_arr[-1] + p_arr[-1]                             # [V.1.3.1.2]
            in_top, in_bot = transform(z_top, o_arr[0]), transform(z_bot, o_arr[-1])                  # [V.1.3.1.2]
            xt, zt = out[0]                                                                           # [V.1.3.1.2]
            xb, zb = out[-1]                                                                          # [V.1.3.1.2]

            if z_bot < H_disp - 1e-6:                                                                 # [V.1.3.1.2]
                ax.plot([in_bot[0], xb], [in_bot[1], zb], color='gray', linestyle=':', linewidth=1.0, zorder=2)  # [V.1.3.1.2]
            if draw_subdivisions and abs(p_arr[-1] - p_arr[0]) > umbral_p and abs(p_arr[0]) > umbral_p:  # [V.1.3.1.2]
                x_rect_bot, z_rect_bot = transform(z_bot, o_arr[-1] + p_arr[0])                       # [V.1.3.1.2]
                ax.plot([xt, x_rect_bot], [zt, z_rect_bot], color='gray', linestyle=':', linewidth=0.9, zorder=2)  # [V.1.3.1.2]

            repetido = (last_z_bot is not None and abs(z_top - last_z_bot) < 1e-6 and abs(val_top - last_x_bot) < umbral_p)  # [V.1.3.1.2]
            if abs(p_arr[0]) > umbral_p and not repetido:                                             # [V.1.3.1.2]
                etiquetas_valor.append(ax.text(
                    xt, zt, f" {_fmt(val_top)}" if val_top >= 0 else f"{_fmt(val_top)} ",
                    va='bottom', ha='left' if val_top >= 0 else 'right', fontsize=8,
                    color=color_line, bbox=CAJA_SIMPLE, zorder=9
                ))                                                                                    # [V.1.3.1.2]
            if abs(p_arr[-1]) > umbral_p and (abs(val_bot - val_top) > umbral_p or abs(z_bot - H_disp) < 1e-6):  # [V.1.3.1.2]
                etiquetas_valor.append(ax.text(
                    xb, zb, f" {_fmt(val_bot)}" if val_bot >= 0 else f"{_fmt(val_bot)} ",
                    va='top', ha='left' if val_bot >= 0 else 'right', fontsize=8,
                    color=color_line, bbox=CAJA_SIMPLE, zorder=9
                ))                                                                                    # [V.1.3.1.2]
            last_z_bot, last_x_bot = z_bot, val_bot                                                   # [V.1.3.1.2]

    if vis['Sobrecarga']:                                                                             # [V.1.3.1.2]
        dibujar_capa(arr_carga, off_carga, 'Sobrecarga', draw_subdivisions=False)                     # [V.1.3.1.2]
    if vis['Suelo']:                                                                                  # [V.1.3.1.2]
        dibujar_capa(arr_suelo, off_suelo, 'Suelo', draw_subdivisions=True)                           # [V.1.3.1.2]
    if vis['Sismo']:                                                                                  # [V.1.3.1.2]
        dibujar_capa(arr_sismo, off_sismo, 'Sismo', draw_subdivisions=True)                           # [V.1.3.1.2]
    if vis['Agua']:                                                                                   # [V.1.3.1.2]
        dibujar_capa(arr_agua, off_agua, 'Agua', is_water=True, draw_subdivisions=False)              # [V.1.3.1.2]

    sum_P, sum_M = 0.0, 0.0                                                                           # [V.1.3.1.2]
    for comp, clave in CLAVE_COMPONENTE.items():                                                      # [V.1.3.1.2]
        if vis.get(comp):                                                                             # [V.1.3.1.2]
            P_c, M_c = resultado.componentes.get(clave, (0.0, 0.0, 0.0))[:2]                          # [V.1.3.1.2]
            sum_P += P_c                                                                              # [V.1.3.1.2]
            sum_M += M_c                                                                              # [V.1.3.1.2]
    falta_alguno = any(abs(resultado.componentes.get(cl, (0.0,))[0]) > 1e-9 and not vis.get(cp) for cp, cl in CLAVE_COMPONENTE.items())  # [V.1.3.1.2]
    lbl_title = "E_PARCIAL" if falta_alguno else "E_TOTAL"                                            # [V.1.3.1.2]

    max_F = max([abs(d.fuerza) for d in resultado.detalles] + [abs(sum_P), 1e-12]) * abs(scale_F)     # [V.1.3.1.2]
    x_borde_dibujo = max(puntos_x)                                                                    # [V.1.3.1.2]

    if vis.get('Vectores', True):                                                                     # [V.1.3.1.2]
        for d in resultado.detalles:                                                                  # [V.1.3.1.2]
            if not vis.get(d.componente, True):                                                       # [V.1.3.1.2]
                continue                                                                              # [V.1.3.1.2]
            if abs(d.fuerza * scale_F) < 0.01 * max_F:                                                # [V.1.3.1.2]
                continue                                                                              # [V.1.3.1.2]
            z_c = d.z_centro * scale_z                                                                # [V.1.3.1.2]
            color_arrow = COLORES_COMP.get(d.componente, 'gray')                                      # [V.1.3.1.2]
            p_pos = d.p_centro * scale_p                                                              # [V.1.3.1.2]
            if modo_apilado and d.componente in ('Suelo', 'Sismo'):                                   # [V.1.3.1.2]
                idx_f = min(len(resultado.filas) - 1, max(0, int(round(d.z_centro / 0.005))))         # [V.1.3.1.2]
                if d.componente == 'Suelo':                                                           # [V.1.3.1.2]
                    p_pos += off_suelo[idx_f]                                                         # [V.1.3.1.2]
                elif d.componente == 'Sismo':                                                         # [V.1.3.1.2]
                    p_pos += off_sismo[idx_f]                                                         # [V.1.3.1.2]
            xc, zc_shape = transform(z_c, p_pos)                                                      # [V.1.3.1.2]
            ax.annotate('', xy=(x_muro(z_c), z_c), xytext=(xc, zc_shape), arrowprops=dict(arrowstyle='-|>', color=color_arrow, lw=1.3, mutation_scale=10, alpha=0.9), zorder=5)  # [V.1.3.1.2]
            etiquetas_id.append(ax.text(xc, zc_shape, f"({d.id})", ha='center', va='center', fontsize=8, color=color_arrow, fontweight='bold', bbox=CAJA_SIMPLE, zorder=9))  # [V.1.3.1.2]

        if abs(sum_P * scale_F) > 1e-3 * max_F and abs(sum_P) > 1e-12:                                # [V.1.3.1.2]
            Y_T = (sum_M / sum_P) * scale_z                                                           # [V.1.3.1.2]
            z_T = H_disp - Y_T                                                                        # [V.1.3.1.2]
            x_wall = x_muro(z_T)                                                                      # [V.1.3.1.2]
            x_cola = x_borde_dibujo + 0.30 * span_p                                                   # [V.1.3.1.2]
            ax.add_patch(FancyArrowPatch((x_cola, z_T), (x_wall, z_T), arrowstyle='simple,head_length=1.1,head_width=1.3,tail_width=0.45', mutation_scale=16, facecolor=COLOR_RESULTANTE, edgecolor='#7a0000', linewidth=0.8, alpha=0.95, zorder=8))  # [V.1.3.1.2]
            ax.plot([x_cola, x_cola], [z_T, H_disp], color=COLOR_RESULTANTE, lw=0.8, ls='--', zorder=3)  # [V.1.3.1.2]
            ax.plot([x_cola - 0.02 * span_p, x_cola + 0.02 * span_p], [H_disp, H_disp], color=COLOR_RESULTANTE, lw=0.8)  # [V.1.3.1.2]
            t_res = ax.annotate(
                f"{lbl_title} = {_fmt(sum_P * scale_F)} {unidad_F}\ny_T = {_fmt(Y_T)} {unidad_z}",
                xy=(x_cola, z_T), xytext=(6, 0), textcoords='offset points', va='center', ha='left',
                color=COLOR_RESULTANTE, fontweight='bold', fontsize=9,
                bbox=dict(boxstyle='round,pad=0.35', facecolor='white', edgecolor=COLOR_RESULTANTE, linewidth=1.0), zorder=9
            )                                                                                         # [V.1.3.1.2]
            obstaculos.append(t_res)                                                                  # [V.1.3.1.2]
            puntos_x.append(x_cola)                                                                   # [V.1.3.1.2]

    x_lo, x_hi = min(puntos_x), max(puntos_x)                                                         # [V.1.3.1.2]
    pad_x = 0.06 * (x_hi - x_lo if x_hi > x_lo else span_p)                                           # [V.1.3.1.2]
    z_lo = min(puntos_z + [0.0])                                                                      # [V.1.3.1.2]
    pad_z = 0.05 * H_disp if H_disp > 0 else 0.5                                                      # [V.1.3.1.2]
    _fijar_limites(ax, x_lo - pad_x, x_hi + pad_x, z_lo - pad_z, H_disp + pad_z)                      # [V.1.3.1.2]
    ax.axhline(H_disp, color='#4a3626', lw=1.2, zorder=3)                                             # [V.1.3.1.2]

    leyenda = []                                                                                      # [V.1.3.1.2]
    nombres = {'Sobrecarga': 'Sobrecargas', 'Suelo': 'Suelo', 'Sismo': 'Sismo', 'Agua': 'Agua'}       # [V.1.3.1.2]
    for comp in ['Sobrecarga', 'Suelo', 'Sismo', 'Agua']:                                             # [V.1.3.1.2]
        if vis.get(comp):                                                                             # [V.1.3.1.2]
            leyenda.append(mlines.Line2D([0], [0], color=COLORES_COMP[comp], lw=1.5, linestyle='--' if comp == 'Agua' else '-', label=nombres[comp]))  # [V.1.3.1.2]
    if vis.get('Vectores', True) and abs(sum_P) > 1e-12:                                              # [V.1.3.1.2]
        leyenda.append(mlines.Line2D([0], [0], color=COLOR_RESULTANTE, lw=3, label='Resultante'))     # [V.1.3.1.2]
    ax.set_xlabel(f"Presión horizontal ({unidad_p})", fontsize=9)                                     # [V.1.3.1.2]
    ax.set_ylabel(f"Profundidad z ({unidad_z})", fontsize=9)                                         # [V.1.3.1.2]
    ax.set_xticks([])                                                                                 # [V.1.3.1.2]
    ax.tick_params(axis='y', labelsize=8)                                                             # [V.1.3.1.2]
    ax.set_title(titulo_custom, fontweight='bold', fontsize=10)                                       # [V.1.3.1.2]

    rend = _renderer(ax)                                                                              # [V.1.3.1.2]
    _expandir_limites_a_textos(ax, rend)                                                              # [V.1.3.1.2]
    leg = _colocar_leyenda(ax, rend, leyenda, obstaculos, etiquetas_valor + etiquetas_id)             # [V.1.3.1.2]
    etiquetas_valor.sort(key=lambda t: t.get_position()[1])                                           # [V.1.3.1.2]
    etiquetas_id.sort(key=lambda t: t.get_position()[1])                                              # [V.1.3.1.2]
    for _ in range(2):                                                                                # [V.1.3.1.2]
        _evitar_solapes(ax, rend, etiquetas_id + etiquetas_valor, obstaculos=obstaculos + ([leg] if leg else []))  # [V.1.3.1.2]
        _expandir_limites_a_textos(ax, rend)                                                          # [V.1.3.1.2]