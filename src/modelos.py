# Módulo de Modelos de Datos del Sistema Geotécnico.                                             # [V.1.3.1.0]
# Incorpora estructuras para empujes laterales (Unidad 1) y verificación de estabilidad (Unidad 2).  # [V.1.3.1.0]
# Agrega OCR (Mayne & Kulhawy), grieta de tracción, condición intermedia Ka/K0 y sismo comparativo. # [V.1.3.1.0]

from dataclasses import dataclass, field                                                            # [V.1.3.1.0] Decorador y fábrica de campos por defecto para estructuras de datos.
from typing import List, Optional, Dict                                                               # [V.1.3.1.0] Anotaciones de tipado estricto para listas, opcionales y diccionarios.


@dataclass                                                                                            # [V.1.3.1.0] Define la estructura de datos de cada estrato del relleno.
class Estrato:                                                                                        # [V.1.3.1.0] Clase que almacena las propiedades físicas y resistentes de una capa.
    h: float                                                                                          # [V.1.3.1.0] Espesor vertical del estrato (m).
    gamma: float                                                                                      # [V.1.3.1.0] Peso específico natural o seco por encima del nivel freático (kN/m³).
    gamma_sat: float                                                                                  # [V.1.3.1.0] Peso específico saturado por debajo del nivel freático (kN/m³).
    phi: float                                                                                        # [V.1.3.1.0] Ángulo de fricción interna efectiva del suelo φ' (°).
    cohesion: float                                                                                   # [V.1.3.1.0] Cohesión efectiva del suelo c' (kPa).
    delta: float                                                                                      # [V.1.3.1.0] Ángulo de fricción en la interfaz muro-suelo δ (°).
    ocr: float = 1.0                                                                                  # [V.1.3.1.0] Relación de sobreconsolidación (OCR) para K0 de Mayne & Kulhawy (1982).
    tipo_suelo: str = "Arena media"                                                                   # [V.1.3.1.0] Clasificación del suelo para estimar desplazamiento pasivo (Δx/H).


@dataclass                                                                                            # [V.1.3.1.0] Define la estructura de datos de cada sobrecarga superficial.
class Carga:                                                                                          # [V.1.3.1.0] Clase que representa una carga externa aplicada sobre el relleno.
    tipo: str                                                                                         # [V.1.3.1.0] Tipo de sobrecarga: 'uniforme', 'franja', 'lineal' o 'puntual'.
    magnitud: float                                                                                   # [V.1.3.1.0] Magnitud de la carga (kPa para uniforme/franja; kN/m lineal; kN puntual).
    a: float                                                                                          # [V.1.3.1.0] Distancia horizontal desde la corona del muro hasta el inicio de carga (m).
    b: float                                                                                          # [V.1.3.1.0] Ancho de aplicación de la carga distribuida en franja finita (m).


@dataclass                                                                                            # [V.1.3.1.0] Define la geometría y parámetros de la zapata de cimentación (Unidad 2).
class DatosZapata:                                                                                    # [V.1.3.1.0] Clase intacta de Unidad 2 para dimensiones de cimentación.
    B: float                                                                                          # [V.1.3.1.0] Ancho total de la base de la zapata (m).
    b_puntera: float                                                                                  # [V.1.3.1.0] Longitud de la puntera o pie delantero (m).
    b_talon: float                                                                                    # [V.1.3.1.0] Longitud del talón posterior (m).
    h_zapata: float                                                                                   # [V.1.3.1.0] Peralte o espesor de la zapata (m).
    df: float                                                                                         # [V.1.3.1.0] Profundidad de desplante frontal (m).
    delta_base: float                                                                                 # [V.1.3.1.0] Ángulo de fricción en la base de cimentación (°).
    q_adm: float                                                                                      # [V.1.3.1.0] Capacidad portante admisible del terreno de fundación (kPa).


@dataclass                                                                                            # [V.1.3.1.0] Define el caso completo de análisis geotécnico a resolver.
class Caso:                                                                                           # [V.1.3.1.0] Agrupa geometría, estratigrafía, nivel freático, sismo, cargas y opciones U1.
    altura: float                                                                                     # [V.1.3.1.0] Altura total del muro de contención H (m).
    estratos: List[Estrato]                                                                           # [V.1.3.1.0] Lista ordenada de estratos desde la corona hasta la base.
    condicion: str                                                                                    # [V.1.3.1.0] Estado de empuje: 'activa', 'pasiva' o 'reposo'.
    metodo: str                                                                                       # [V.1.3.1.0] Teoría analítica: 'Rankine', 'Coulomb' o 'Jaky'.
    z_agua: Optional[float]                                                                           # [V.1.3.1.0] Profundidad del nivel freático medida desde la corona (m) o None.
    gamma_agua: float                                                                                 # [V.1.3.1.0] Peso específico del agua γw (kN/m³).
    alpha: float                                                                                      # [V.1.3.1.0] Ángulo de inclinación de la superficie del relleno α (°).
    beta: float                                                                                       # [V.1.3.1.0] Ángulo de inclinación del trasdós del muro respecto a horizontal β (°).
    kh: float                                                                                         # [V.1.3.1.0] Coeficiente de aceleración sísmica horizontal kh (adimensional).
    kv: float                                                                                         # [V.1.3.1.0] Coeficiente de aceleración sísmica vertical kv (adimensional).
    cargas: List[Carga]                                                                               # [V.1.3.1.0] Lista de sobrecargas aplicadas sobre el terreno.
    zapata: Optional[DatosZapata] = None                                                              # [V.1.3.1.0] Datos opcionales de zapata para módulos de Unidad 2.
    ignorar_grieta: bool = False                                                                      # [V.1.3.1.0] True: evalúa empuje ANTES de grieta; False: DESPUÉS de grieta (anula tracción).
    agua_en_grieta: bool = False                                                                      # [V.1.3.1.0] True: incorpora presión hidrostática dentro de la grieta de tensión zc.
    ponderar_reposo: float = 0.0                                                                      # [V.1.3.1.0] Factor w en [0, 1] para estado intermedio K = (1 - w)*Ka + w*K0.


@dataclass                                                                                            # [V.1.3.1.0] Representa una fila discreta del perfil vertical de presiones.
class FilaResultado:                                                                                  # [V.1.3.1.0] Almacena esfuerzos verticales, coeficientes y presiones laterales en cota z.
    z: float                                                                                          # [V.1.3.1.0] Profundidad medida desde la corona del muro (m).
    estrato: int                                                                                      # [V.1.3.1.0] Número identificador del estrato activo en esa profundidad.
    sigma_v: float                                                                                    # [V.1.3.1.0] Esfuerzo vertical efectivo σ'v a profundidad z (kPa).
    k: float                                                                                          # [V.1.3.1.0] Coeficiente de empuje lateral aplicado (Ka, Kp o K0).
    suelo: float                                                                                      # [V.1.3.1.0] Presión horizontal efectiva ejercida por el suelo (kPa).
    agua: float                                                                                       # [V.1.3.1.0] Presión hidrostática de poros u = γw * hw (kPa).
    carga: float                                                                                      # [V.1.3.1.0] Incremento de presión lateral debido a sobrecargas (kPa).
    sismo: float                                                                                      # [V.1.3.1.0] Incremento dinámico de presión debido al sismo (kPa).
    total: float                                                                                      # [V.1.3.1.0] Presión lateral total resultante a profundidad z (kPa).
    carga_inf: float = 0.0                                                                            # [V.1.3.1.0] Componente auxiliar para sobrecargas uniformes extensas (kPa).


@dataclass                                                                                            # [V.1.3.1.0] Representa cada polígono elemental (triángulo/rectángulo) integrado.
class AreaDetalle:                                                                                    # [V.1.3.1.0] Guarda fuerza, centroide y dimensiones de cada subárea del diagrama.
    id: int                                                                                           # [V.1.3.1.0] Número correlativo del área parcial para rotulado en gráfico.
    componente: str                                                                                   # [V.1.3.1.0] Origen de la presión: 'Suelo', 'Agua', 'Sobrecarga' o 'Sismo'.
    forma: str                                                                                        # [V.1.3.1.0] Geometría elemental: 'Triángulo', 'Rectángulo' o analítica.
    fuerza: float                                                                                     # [V.1.3.1.0] Fuerza resultante parcial por metro de longitud (kN/m).
    z_centro: float                                                                                   # [V.1.3.1.0] Profundidad del centroide medida desde la corona (m).
    y_base: float                                                                                     # [V.1.3.1.0] Brazo de palanca vertical medido desde la base del muro (m).
    p_centro: float                                                                                   # [V.1.3.1.0] Ordenada de presión en el centroide para ubicar vectores (kPa).
    p_calc: float = 0.0                                                                               # [V.1.3.1.0] Ordenada base utilizada en la fórmula geométrica de área (kPa).
    h_tramo: float = 0.0                                                                              # [V.1.3.1.0] Altura vertical del sub-tramo integrado (m).


@dataclass                                                                                            # [V.1.3.1.0] Estructura de resultados de estabilidad geotécnica (Unidad 2).
class ResultadoEstabilidad:                                                                           # [V.1.3.1.0] Clase intacta de Unidad 2 para factores de seguridad y presiones basales.
    W_muro: float                                                                                     # [V.1.3.1.0] Peso propio del muro de concreto (kN/m).
    W_suelo: float                                                                                    # [V.1.3.1.0] Peso del bloque de suelo sobre el talón (kN/m).
    M_resistente: float                                                                               # [V.1.3.1.0] Sumatoria de momentos estabilizantes respecto a la puntera (kN·m/m).
    M_actuante: float                                                                                 # [V.1.3.1.0] Momento de volteo actuante (kN·m/m).
    FS_volteo: float                                                                                  # [V.1.3.1.0] Factor de seguridad frente al volteo.
    FS_deslizamiento: float                                                                           # [V.1.3.1.0] Factor de seguridad frente al deslizamiento.
    excentricidad: float                                                                              # [V.1.3.1.0] Excentricidad de la resultante en la base e (m).
    e_max: float                                                                                      # [V.1.3.1.0] Excentricidad máxima admisible del tercio central B/6 (m).
    q_max: float                                                                                      # [V.1.3.1.0] Presión máxima transmitida en la puntera (kPa).
    q_min: float                                                                                      # [V.1.3.1.0] Presión mínima transmitida en el talón (kPa).
    q_ult: float                                                                                      # [V.1.3.1.0] Capacidad de carga última del suelo de cimentación (kPa).
    FS_capacidad: float                                                                               # [V.1.3.1.0] Factor de seguridad por capacidad portante.
    cumple_volteo: bool                                                                               # [V.1.3.1.0] Indicador booleano de cumplimiento al volteo.
    cumple_deslizamiento: bool                                                                        # [V.1.3.1.0] Indicador booleano de cumplimiento al deslizamiento.
    cumple_excentricidad: bool                                                                        # [V.1.3.1.0] Indicador booleano de cumplimiento del tercio central.
    cumple_capacidad: bool                                                                            # [V.1.3.1.0] Indicador booleano de cumplimiento por capacidad de carga.


@dataclass                                                                                            # [V.1.3.1.0] Contenedor global con todos los resultados de la Unidad 1 (y enlace U2).
class Resultado:                                                                                      # [V.1.3.1.0] Devuelve perfil discreto, fuerzas, momentos, brazos y comparativas U1.
    caso: Caso                                                                                        # [V.1.3.1.0] Referencia al objeto Caso evaluado.
    filas: List[FilaResultado]                                                                        # [V.1.3.1.0] Lista completa de puntos calculados cada dz.
    total: float                                                                                      # [V.1.3.1.0] Fuerza de empuje lateral resultante total (kN/m).
    momento: float                                                                                    # [V.1.3.1.0] Momento total respecto a la base del muro (kN·m/m).
    y: float                                                                                          # [V.1.3.1.0] Altura de aplicación resultante y_T desde la base (m).
    componentes: Dict[str, tuple]                                                                     # [V.1.3.1.0] Diccionario con (Fuerza, Momento, Brazo) por componente.
    detalles: List[AreaDetalle] = field(default_factory=list)                                         # [V.1.3.1.0] Lista de áreas geométricas elementales desglosadas.
    notas: List[str] = field(default_factory=list)                                                    # [V.1.3.1.0] Mensajes técnicos y alertas de verificación del análisis.
    estabilidad: Optional[ResultadoEstabilidad] = None                                                # [V.1.3.1.0] Resultado opcional de estabilidad geotécnica (Unidad 2).
    comparativa_sismo: Optional[Dict[str, tuple]] = None                                              # [V.1.3.1.0] Comparativa Mononobe-Okabe vs Seed & Whitman: (K, P_AE, ΔP_E, y_AE).
    desplazamiento_pasivo: Optional[tuple] = None                                                     # [V.1.3.1.0] Rango de desplazamiento horizontal requerido (Δx_min, Δx_max) en m.
    zc_grieta: float = 0.0                                                                            # [V.1.3.1.0] Profundidad de grieta de tracción zc calculada en cabeza (m).
    angulo_falla: float = 0.0                                                                         # [V.1.3.1.0] Ángulo del plano crítico de falla respecto a horizontal (°).


@dataclass                                                                                            # [V.1.3.1.0] Bloque gravitacional para el metrado de pesos de Unidad 2.
class CargaVertical:                                                                                  # [V.1.3.1.0] Clase intacta de Unidad 2 para cargas verticales estabilizantes.
    nombre: str                                                                                       # [V.1.3.1.0] Nombre descriptivo del bloque de concreto o suelo.
    peso: float                                                                                       # [V.1.3.1.0] Peso vertical por metro de longitud de muro (kN/m).
    brazo_x: float                                                                                    # [V.1.3.1.0] Distancia horizontal del centroide respecto a la puntera (m).


@dataclass                                                                                            # [V.1.3.1.0] Parámetros resistentes del suelo bajo la cimentación (Unidad 2).
class SueloCimentacion:                                                                               # [V.1.3.1.0] Clase intacta de Unidad 2 para fricción y adhesión basal.
    phi_base: float                                                                                   # [V.1.3.1.0] Ángulo de fricción interna del suelo de fundación (°).
    c_base: float                                                                                     # [V.1.3.1.0] Cohesión del suelo de fundación (kPa).
    k1: float = 0.67                                                                                  # [V.1.3.1.0] Factor de reducción de fricción base-muro (1/2 a 2/3).
    k2: float = 0.67                                                                                  # [V.1.3.1.0] Factor de reducción de adhesión base-muro (1/2 a 2/3).
