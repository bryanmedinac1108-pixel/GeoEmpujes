# [V.2.3.7] Módulo Principal de Interfaz Gráfica (GUI) - Tkinter.
# [V.2.3.7] Oculta 'Tipo de muro' cuando se elige 'Personalizado' (y viceversa),
# [V.2.3.7] mantiene scroll responsivo sin huecos vacíos y actualiza espesor de corona en tiempo real.

import tkinter as tk  # [V.1.3.1.1] Librería estándar de Python para interfaces gráficas (Tkinter).
from tkinter import filedialog, messagebox, ttk  # [V.1.3.1.1] Diálogos, cuadros de mensaje y widgets ttk.
import json  # [V.1.3.1.1] Serialización y lectura de proyectos en formato JSON.
import os  # [V.1.3.1.1] Manejo de rutas y archivos del sistema operativo.
from matplotlib.figure import Figure  # [V.1.3.1.1] Contenedor gráfico principal de Matplotlib.
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk  # [V.1.3.1.1] Lienzo y barra en Tkinter.
from matplotlib.backends.backend_agg import FigureCanvasAgg  # [V.1.3.1.1] Renderizador fuera de pantalla para exportación gráfica.
from modelos import Caso, Carga, Estrato  # [V.1.3.1.1] Modelos de datos geotécnicos.
from calculo import resolver, resolver_con_grieta_alternativa, RANGOS_DESPLAZAMIENTO_PASIVO  # [V.1.3.1.1] Motor de cálculo.
from exportar import exportar  # [V.1.3.1.1] Exportador a CSV y Memoria de Cálculo PDF.
from graficos import renderizar_perfil, renderizar_presiones  # [V.1.3.1.1] Renderizadores gráficos del muro y presiones.


class Aplicacion(tk.Tk):  # [V.1.3.1.1] Ventana principal de la aplicación GeoEmpujes.
    def __init__(self):  # [V.1.3.1.1] Inicializa estado, unidades, menús, pestañas y gráficos diferidos.
        super().__init__()  # [V.1.3.1.1] Inicializa tk.Tk.
        try:  # [V.1.3.1.1] Intenta cargar el logotipo del proyecto desde ../recurso/logo.ico.
            directorio_actual = os.path.dirname(os.path.abspath(__file__))  # [V.1.3.1.1] Directorio src/.
            raiz_proyecto = os.path.dirname(directorio_actual)  # [V.1.3.1.1] Directorio raíz del proyecto.
            ruta_icono = os.path.join(raiz_proyecto, "recurso", "logo.ico")  # [V.1.3.1.1] Ruta al ícono.
            if os.path.exists(ruta_icono):  # [V.1.3.1.1] Aplica el ícono si existe en disco.
                self.iconbitmap(ruta_icono)  # [V.1.3.1.1] Asigna ícono de ventana.
        except Exception as e:  # [V.1.3.1.1] Captura errores no críticos al cargar el ícono.
            print(f"Error al intentar cargar el logotipo desde la carpeta recurso: {e}")  # [V.1.3.1.1] Log en consola.

        self.title('Empujes laterales | Grupo 2')  # [V.1.3.1.1] Título de la ventana.
        self.geometry('1350x780')  # [V.1.3.1.1] Dimensiones iniciales.
        self.minsize(1100, 650)  # [V.1.3.1.1] Tamaño mínimo.

        style = ttk.Style(self)  # [V.1.3.1.1] Gestor de estilos ttk.
        if 'clam' in style.theme_names():  # [V.1.3.1.1] Usa tema 'clam' cuando está disponible.
            style.theme_use('clam')  # [V.1.3.1.1] Activa tema 'clam'.
        style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'))  # [V.1.3.1.1] Estilo del título principal.
        style.configure('Head.TLabel', font=('Segoe UI', 11, 'bold'))  # [V.1.3.1.1] Estilo de subtítulos.
        style.configure('TButton', padding=7)  # [V.1.3.1.1] Relleno estándar de botones.

        self.resultado = None  # [V.1.3.1.1] Resultado activo de empujes laterales.
        self.resultado_base = None  # [V.1.3.1.1] Resultado calculado con la configuración original del caso.
        self.resultado_grieta_alt = None  # [V.1.3.1.1] Resultado complementario (antes/después de grieta).
        self.resultado_estabilidad = None  # [V.1.3.1.1] Resultado de estabilidad de Unidad 2.
        self.cargas_rows = []  # [V.1.3.1.1] Filas de sobrecargas superficiales.
        self.last_carga_idx = None  # [V.1.3.1.1] Último índice seleccionado con clic simple en sobrecargas.

        self.uni_L = tk.StringVar(value='m')  # [V.1.3.1.1] Unidad de longitud.
        self.uni_F = tk.StringVar(value='kN')  # [V.1.3.1.1] Unidad de fuerza.
        self.uni_P = tk.StringVar(value='kPa')  # [V.1.3.1.1] Unidad de presión/esfuerzo.
        self.uni_Gamma = tk.StringVar(value='kN/m³')  # [V.1.3.1.1] Unidad de peso específico.

        self.map_L = {'m': 1.0, 'cm': 0.01, 'mm': 0.001, 'ft': 0.3048, 'in': 0.0254}  # [V.1.3.1.1] Factores a metros.
        self.map_F = {'kN': 1.0, 'MN': 1000.0, 'N': 0.001, 'tonf': 9.80665, 'kgf': 0.00980665, 'lbf': 0.00444822, 'kip': 4.44822}  # [V.1.3.1.1] Factores a kN.
        self.map_P = {  # [V.1.3.1.1] Factores a kPa.
            'kPa': 1.0, 'MPa': 1000.0, 'Pa': 0.001, 'atm': 101.325, 'bar': 100.0,  # [V.1.3.1.1] Unidades métricas/atmosféricas.
            'tonf/m²': 9.80665, 'kgf/cm²': 98.0665, 'kgf/m²': 0.00980665,  # [V.1.3.1.1] Unidades gravitacionales.
            'psf': 0.0478803, 'ksf': 47.8803, 'psi': 6.89476,  # [V.1.3.1.1] Unidades imperiales.
            'kN/m²': 1.0, 'MN/m²': 1000.0, 'N/m²': 0.001  # [V.1.3.1.1] Equivalentes fuerza/área.
        }  # [V.1.3.1.1] Fin diccionario de presiones.
        self.map_Gamma = {  # [V.1.3.1.1] Factores a kN/m³.
            'kN/m³': 1.0, 'MN/m³': 1000.0, 'N/m³': 0.001,  # [V.1.3.1.1] Unidades SI.
            'tonf/m³': 9.80665, 'kgf/m³': 0.00980665, 'kgf/cm³': 9806.65,  # [V.1.3.1.1] Unidades técnicas.
            'g/cm³': 9.80665, 'lbf/ft³ (pcf)': 0.157147, 'kip/ft³ (kcf)': 157.147  # [V.1.3.1.1] Densidad/peso unitario.
        }  # [V.1.3.1.1] Fin diccionario de pesos específicos.

        self._menu_superior()  # [V.1.3.1.1] Construye menú superior.
        self._layout()  # [V.1.3.1.1] Construye estructura de paneles y pestañas.
        self._limpiar()  # [V.1.3.1.1] Carga valores por defecto.

        for var in (self.alpha, self.beta, self.b_base, self.e_pantalla, self.b_puntera, self.b_talon, self.h_zapata, self.h_dentellon, self.b_dentellon):  # [V.2.3.4]
            var.trace_add('write', self._actualizar_grafico_muro)  # [V.2.3.4] Redibuja perfil al cambiar dimensiones o ángulos.
        self.altura.trace_add('write', self._on_altura_trace)  # [V.1.3.1.1] Recalcula estratos al cambiar H.
        self.after(50, self._inicializar_graficos_tardios)  # [V.1.3.1.1] Inicializa lienzos Matplotlib tras cargar GUI.

    def _inicializar_graficos_tardios(self):  # [V.1.3.1.1] Crea figuras y lienzos de Matplotlib.
        if hasattr(self, 'canvas_perfil') and self.canvas_perfil is not None:  # [V.1.3.1.1] Evita doble creación.
            return  # [V.1.3.1.1] Sale si ya existe.

        self.fig_perfil = Figure(figsize=(10, 3.5), dpi=100)  # [V.2.3.3] Figura del perfil físico.
        self.fig_perfil.subplots_adjust(left=0.05, right=0.98, top=0.90, bottom=0.10)  # [V.2.3.3]
        self.ax_perfil = self.fig_perfil.add_subplot(111)  # [V.1.3.1.1] Eje del perfil.
        self.ax_perfil.axis('off')  # [V.1.3.1.1] Oculta ejes cartesianos por defecto.
        self.canvas_perfil = FigureCanvasTkAgg(self.fig_perfil, master=self.frame_perfil)  # [V.1.3.1.1] Lienzo Tkinter del perfil.
        self.toolbar_perfil = NavigationToolbar2Tk(self.canvas_perfil, self.frame_perfil)  # [V.1.3.1.1] Barra de navegación del perfil.
        self.toolbar_perfil.update()  # [V.1.3.1.1] Actualiza barra del perfil.
        self.canvas_perfil.get_tk_widget().pack(side='top', fill='both', expand=True)  # [V.1.3.1.1] Empaqueta lienzo del perfil.

        self.fig_resul = Figure(figsize=(5, 4), dpi=100)  # [V.2.3.3] Figura del diagrama de presiones.
        self.fig_resul.subplots_adjust(left=0.12, right=0.96, top=0.90, bottom=0.14)  # [V.2.3.3]
        self.ax_resul = self.fig_resul.add_subplot(111)  # [V.1.3.1.1] Eje de presiones.
        self.ax_resul.axis('off')  # [V.1.3.1.1] Oculta ejes antes del primer cálculo.
        self.canvas_resul = FigureCanvasTkAgg(self.fig_resul, master=self.frame_graf_resul)  # [V.1.3.1.1] Lienzo Tkinter de presiones.
        self.toolbar_resul = NavigationToolbar2Tk(self.canvas_resul, self.frame_graf_resul)  # [V.1.3.1.1] Barra de navegación de presiones.
        self.toolbar_resul.update()  # [V.1.3.1.1] Actualiza barra de presiones.
        self.canvas_resul.get_tk_widget().pack(side='top', fill='both', expand=True)  # [V.1.3.1.1] Empaqueta lienzo de presiones.

        self._actualizar_grafico_muro()  # [V.1.3.1.1] Dibuja perfil inicial.

    def _eval_math(self, expr):  # [V.1.3.1.1] Evalúa expresiones numéricas simples estilo celda.
        try:  # [V.1.3.1.1] Intenta evaluar expresión segura.
            expr = str(expr).strip().replace(',', '.')  # [V.1.3.1.1] Normaliza coma decimal a punto.
            if expr.startswith('='):  # [V.1.3.1.1] Quita '=' inicial si lo ingresan.
                expr = expr[1:]  # [V.1.3.1.1] Subcadena sin '='.
            if not expr:  # [V.1.3.1.1] Cadena vacía equivale a 0.0.
                return 0.0  # [V.1.3.1.1] Retorna 0.0.
            permitidos = "0123456789+-*/(). "  # [V.1.3.1.1] Caracteres permitidos.
            if all(c in permitidos for c in expr):  # [V.1.3.1.1] Valida alfabeto seguro.
                return float(eval(expr))  # [V.1.3.1.1] Evalúa aritmética básica.
            return float(expr)  # [V.1.3.1.1] Conversión directa a float.
        except Exception:  # [V.1.3.1.1] Ante error de sintaxis retorna 0.0.
            return 0.0  # [V.1.3.1.1] Valor seguro ante fallo.

    def _float(self, var):  # [V.1.3.1.1] Lee una StringVar como float evaluado.
        return self._eval_math(var.get())  # [V.1.3.1.1] Delega en _eval_math.

    def _menu_superior(self):  # [V.1.3.1.1] Crea barra de menú superior (Archivo / Configuración).
        menu_bar = tk.Menu(self)  # [V.1.3.1.1] Barra de menú.
        self.config(menu=menu_bar)  # [V.1.3.1.1] Asocia menú a la ventana.

        archivo_menu = tk.Menu(menu_bar, tearoff=0)  # [V.1.3.1.1] Menú Archivo.
        archivo_menu.add_command(label="Abrir proyecto...", command=self._abrir_proyecto)  # [V.1.3.1.1] Abrir JSON.
        archivo_menu.add_command(label="Guardar proyecto...", command=self._guardar_proyecto)  # [V.1.3.1.1] Guardar JSON.
        archivo_menu.add_separator()  # [V.1.3.1.1] Separador.
        archivo_menu.add_command(label="Salir", command=self.quit)  # [V.1.3.1.1] Cerrar aplicación.
        menu_bar.add_cascade(label="Archivo", menu=archivo_menu)  # [V.1.3.1.1] Añade Archivo.

        config_menu = tk.Menu(menu_bar, tearoff=0)  # [V.1.3.1.1] Menú Configuración.
        config_menu.add_command(label="Unidades de entrada...", command=self._config_unidades)  # [V.1.3.1.1] Abrir diálogo de unidades.
        menu_bar.add_cascade(label="Configuración", menu=config_menu)  # [V.1.3.1.1] Añade Configuración.

    def _layout(self):  # [V.1.3.1.1] Arma el layout principal con paneles divididos, pestañas y capas gráficas.
        outer = ttk.Frame(self, padding=15)  # [V.1.3.1.1] Contenedor exterior.
        outer.pack(fill='both', expand=True)  # [V.1.3.1.1] Expande contenedor exterior.
        ttk.Label(outer, text='Empujes laterales en muros', style='Title.TLabel').pack(anchor='w')  # [V.1.3.1.1] Título.
        self.lbl_unidades_sub = ttk.Label(outer, text='Personalizado')  # [V.1.3.1.1] Subtítulo de unidades activas.
        self.lbl_unidades_sub.pack(anchor='w', pady=(2, 10))  # [V.1.3.1.1] Empaqueta subtítulo.

        bottom = ttk.Frame(outer)  # [V.1.3.1.1] Barra inferior de acciones.
        bottom.pack(side='bottom', fill='x', pady=(12, 0))  # [V.1.3.1.1] Ubica barra abajo.
        ttk.Button(bottom, text='Limpiar datos', command=self._limpiar).pack(side='left')  # [V.1.3.1.1] Botón limpiar.
        self.btn_calcular = ttk.Button(bottom, text='Calcular Empujes y Estabilidad', command=self._calcular)  # [V.1.3.1.1] Botón calcular.
        self.btn_calcular.pack(side='right')  # [V.1.3.1.1] Ubica calcular a la derecha.
        self.btn_exportar = ttk.Button(bottom, text='Exportar Reporte (CSV + PDF)', command=self._exportar, state='disabled')  # [V.1.3.1.1] Botón exportar.
        self.btn_exportar.pack(side='right', padx=(0, 10))  # [V.1.3.1.1] Espaciado entre botones.

        self.main_pw_v = ttk.Panedwindow(outer, orient='vertical')  # [V.1.3.1.1] Divisor vertical superior/inferior.
        self.main_pw_v.pack(side='top', fill='both', expand=True)  # [V.1.3.1.1] Expande divisor vertical.

        self.top_pw_h = ttk.Panedwindow(self.main_pw_v, orient='horizontal')  # [V.1.3.1.1] Divisor horizontal pestañas/gráfico.
        self.main_pw_v.add(self.top_pw_h, weight=1)  # [V.1.3.1.1] Añade panel superior.

        self.frame_perfil = ttk.Frame(self.main_pw_v)  # [V.1.3.1.1] Panel inferior para perfil del muro.
        self.main_pw_v.add(self.frame_perfil, weight=1)  # [V.1.3.1.1] Añade panel inferior.

        self.frame_tabs = ttk.Frame(self.top_pw_h)  # [V.1.3.1.1] Panel izquierdo para pestañas.
        self.top_pw_h.add(self.frame_tabs, weight=1)  # [V.1.3.1.1] Añade panel de pestañas.

        self.tabs = ttk.Notebook(self.frame_tabs)  # [V.1.3.1.1] Cuaderno de pestañas.
        self.tabs.pack(fill='both', expand=True)  # [V.1.3.1.1] Expande cuaderno.

        self.frame_graf_resul = ttk.Frame(self.top_pw_h)  # [V.1.3.1.1] Panel derecho para gráfico de presiones.

        self.general = ttk.Frame(self.tabs, padding=10)  # [V.2.3.6] Pestaña 1 con padding compacto.
        self.estratos_tab = ttk.Frame(self.tabs, padding=18)  # [V.1.3.1.1] Pestaña 2.
        self.cargas_tab = ttk.Frame(self.tabs, padding=18)  # [V.1.3.1.1] Pestaña 3.
        self.estab_tab = ttk.Frame(self.tabs, padding=18)  # [V.1.3.1.1] Pestaña 4 (opcional según casilla).
        self.salida = ttk.Frame(self.tabs, padding=12)  # [V.1.3.1.1] Pestaña de resultados.

        self.tabs.add(self.general, text='1 · Datos generales')  # [V.1.3.1.1] Agrega pestaña 1.
        self.tabs.add(self.estratos_tab, text='2 · Estratos y agua')  # [V.1.3.1.1] Agrega pestaña 2.
        self.tabs.add(self.cargas_tab, text='3 · Sobrecargas')  # [V.1.3.1.1] Agrega pestaña 3.
        self.tabs.add(self.salida, text='4 · Resultados')  # [V.1.3.1.1] Agrega pestaña de resultados.

        self._general()  # [V.1.3.1.1] Construye pestaña 1.
        self._estratos()  # [V.1.3.1.1] Construye pestaña 2.
        self._cargas()  # [V.1.3.1.1] Construye pestaña 3.
        self._estabilidad()  # [V.1.3.1.1] Construye contenido de estabilidad.
        self._salida()  # [V.1.3.1.1] Construye pestaña de resultados.
        self._toggle_metodo()  # [V.1.3.1.1] Ajusta columnas de estratos.
        self._actualizar_textos_unidades()  # [V.1.3.1.1] Aplica etiquetas de unidades y visibilidad según modo.

        self.f_capas = ttk.Frame(self.frame_graf_resul)  # [V.1.3.1.1] Barra de visibilidad de capas en gráfico.
        self.f_capas.pack(side='top', fill='x', pady=(0, 2))  # [V.1.3.1.1] Empaqueta barra de capas.
        ttk.Label(self.f_capas, text="Capas visuales:").pack(side='left', padx=(0, 5))  # [V.1.3.1.1] Etiqueta de capas.

        self.vis_suelo = tk.BooleanVar(value=True)  # [V.1.3.1.1] Mostrar/ocultar Suelo.
        self.vis_agua = tk.BooleanVar(value=True)  # [V.1.3.1.1] Mostrar/ocultar Agua.
        self.vis_carga = tk.BooleanVar(value=True)  # [V.1.3.1.1] Mostrar/ocultar Sobrecargas.
        self.vis_sismo = tk.BooleanVar(value=True)  # [V.1.3.1.1] Mostrar/ocultar Sismo.
        self.vis_vectores = tk.BooleanVar(value=True)  # [V.1.3.1.1] Mostrar/ocultar Vectores.

        self.chk_suelo = ttk.Checkbutton(self.f_capas, text="Suelo", variable=self.vis_suelo, command=self._actualizar_resultados_por_unidad)  # [V.1.3.1.1]
        self.chk_suelo.pack(side='left', padx=3)  # [V.1.3.1.1] Empaqueta check Suelo.
        self.chk_agua = ttk.Checkbutton(self.f_capas, text="Agua", variable=self.vis_agua, command=self._actualizar_resultados_por_unidad)  # [V.1.3.1.1]
        self.chk_agua.pack(side='left', padx=3)  # [V.1.3.1.1] Empaqueta check Agua.
        self.chk_carga = ttk.Checkbutton(self.f_capas, text="Sobrecargas", variable=self.vis_carga, command=self._actualizar_resultados_por_unidad)  # [V.1.3.1.1]
        self.chk_carga.pack(side='left', padx=3)  # [V.1.3.1.1] Empaqueta check Sobrecargas.
        self.chk_sismo = ttk.Checkbutton(self.f_capas, text="Sismo", variable=self.vis_sismo, command=self._actualizar_resultados_por_unidad)  # [V.1.3.1.1]
        self.chk_sismo.pack(side='left', padx=3)  # [V.1.3.1.1] Empaqueta check Sismo.
        self.chk_vectores = ttk.Checkbutton(self.f_capas, text="Vectores (y)", variable=self.vis_vectores, command=self._actualizar_resultados_por_unidad)  # [V.1.3.1.1]
        self.chk_vectores.pack(side='left', padx=3)  # [V.1.3.1.1] Empaqueta check Vectores.

    def _entry(self, parent, row, text, value, width=14, column=0):  # [V.1.3.1.1] Crea etiqueta + entrada con evaluación matemática.
        lbl = ttk.Label(parent, text=text)  # [V.1.3.1.1] Etiqueta descriptiva.
        lbl.grid(row=row, column=column, padx=6, pady=6, sticky='w')  # [V.2.3.5] Ubica etiqueta.
        var = tk.StringVar(value=str(value))  # [V.1.3.1.1] Variable vinculada.
        ent = ttk.Entry(parent, textvariable=var, width=width)  # [V.1.3.1.1] Campo Entry.
        ent.grid(row=row, column=column + 1, padx=6, pady=6, sticky='ew')  # [V.2.3.6] Se adapta horizontalmente.
        def _aplicar_formula(evt):  # [V.1.3.1.1] Formatea expresión al salir o presionar Enter.
            var.set(f"{self._eval_math(var.get()):.3f}")  # [V.1.3.1.1] Actualiza valor numérico.
        ent.bind('<Return>', _aplicar_formula)  # [V.1.3.1.1] Dispara con Enter.
        ent.bind('<FocusOut>', _aplicar_formula)  # [V.1.3.1.1] Dispara al perder foco.
        return var, lbl, ent  # [V.1.3.1.1] Retorna controles creados.

    def _toggle_pestana_estabilidad(self, *args):  # [V.1.3.1.1] Muestra u oculta la pestaña de Estabilidad según la casilla del usuario.
        if not hasattr(self, 'tabs') or not hasattr(self, 'estab_tab'):  # [V.1.3.1.1] Verifica widgets existentes.
            return  # [V.1.3.1.1] Sale si aún no se inicializan.
        incluir = self.incluir_estabilidad.get()  # [V.1.3.1.1] Lee estado de la casilla.
        tabs_actuales = [self.tabs.tab(t, "text") for t in self.tabs.tabs()]  # [V.1.3.1.1] Títulos actuales.
        tiene_estab = any("Estabilidad" in t for t in tabs_actuales)  # [V.1.3.1.1] Comprueba si ya está visible.
        if incluir and not tiene_estab:  # [V.1.3.1.1] Inserta la pestaña de estabilidad antes de Resultados.
            idx_res = len(self.tabs.tabs()) - 1  # [V.1.3.1.1] Posición previa a Resultados.
            self.tabs.insert(idx_res, self.estab_tab, text='4 · Estabilidad (U2)')  # [V.1.3.1.1] Inserta pestaña.
            self.tabs.tab(self.salida, text='5 · Resultados')  # [V.1.3.1.1] Renumera Resultados a 5.
            self.btn_calcular.configure(text='Calcular Empujes y Estabilidad')  # [V.1.3.1.1] Actualiza texto del botón.
        elif not incluir and tiene_estab:  # [V.1.3.1.1] Oculta la pestaña de estabilidad si el usuario solo quiere empujes.
            if self.tabs.select() == str(self.estab_tab):  # [V.1.3.1.1] Si estaba activa, pasa a Datos generales.
                self.tabs.select(self.general)  # [V.1.3.1.1] Cambia pestaña activa.
            self.tabs.forget(self.estab_tab)  # [V.1.3.1.1] Oculta pestaña de estabilidad.
            self.tabs.tab(self.salida, text='4 · Resultados')  # [V.1.3.1.1] Renumera Resultados a 4.
            self.btn_calcular.configure(text='Calcular Empujes')  # [V.1.3.1.1] Ajusta texto del botón.

    def _general(self):  # [V.2.3.7] Construye pestaña 1 responsiva; alterna 'Tipo de muro' (Genérico) vs dimensiones detalladas (Personalizado).
        canvas = tk.Canvas(self.general, highlightthickness=0)  # [V.2.3.6] Canvas contenedor.
        scrollbar = ttk.Scrollbar(self.general, orient="vertical", command=canvas.yview)  # [V.2.3.6] Scrollbar vertical.
        scrollable_frame = ttk.Frame(canvas)  # [V.2.3.6] Contenedor interior de los bloques.

        self.canvas_general = canvas  # [V.2.3.6] Referencia al canvas de Datos generales.
        self.scrollbar_general = scrollbar  # [V.2.3.6] Referencia al scrollbar de Datos generales.
        self.scrollable_general = scrollable_frame  # [V.2.3.6] Referencia al frame interior.

        self.canvas_window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")  # [V.2.3.6] Ancla superior izquierda.
        canvas.configure(yscrollcommand=scrollbar.set)  # [V.2.3.6] Vincula barra con canvas.
        canvas.pack(side="left", fill="both", expand=True)  # [V.2.3.6] Expande canvas.

        def _ajustar_scroll_general(event=None):  # [V.2.3.6] Ajusta ancho y alto exacto sin dejar huecos vacíos abajo.
            canvas.update_idletasks()  # [V.2.3.6] Actualiza medidas reales de los widgets visibles.
            ancho_disp = max(1, canvas.winfo_width())  # [V.2.3.6] Ancho visible del canvas.
            alto_disp = max(1, canvas.winfo_height())  # [V.2.3.6] Alto visible del canvas.
            alto_req = scrollable_frame.winfo_reqheight()  # [V.2.3.6] Alto mínimo requerido por el formulario.

            if alto_req <= alto_disp:  # [V.2.3.6] Si sobra altura al estirar el panel, el formulario ocupa todo el alto.
                canvas.itemconfig(self.canvas_window_id, width=ancho_disp, height=alto_disp)  # [V.2.3.6] Llena todo el espacio.
                canvas.configure(scrollregion=(0, 0, ancho_disp, alto_disp))  # [V.2.3.6] Sin región extra.
                canvas.yview_moveto(0.0)  # [V.2.3.6] Mantiene pegado arriba.
                if scrollbar.winfo_ismapped():  # [V.2.3.6] Oculta scrollbar innecesario.
                    scrollbar.pack_forget()  # [V.2.3.6] Quita scrollbar.
            else:  # [V.2.3.6] Si el panel es más bajo que el contenido, usa alto_req y muestra scrollbar.
                canvas.itemconfig(self.canvas_window_id, width=ancho_disp, height=alto_req)  # [V.2.3.6] Alto real necesario.
                canvas.configure(scrollregion=(0, 0, ancho_disp, alto_req))  # [V.2.3.6] Región exacta para scroll.
                if not scrollbar.winfo_ismapped():  # [V.2.3.6] Muestra scrollbar cuando hace falta.
                    scrollbar.pack(side="right", fill="y")  # [V.2.3.6] Empaqueta scrollbar.

        self._ajustar_scroll_general = _ajustar_scroll_general  # [V.2.3.6] Expone ajuste global.

        scrollable_frame.bind("<Configure>", _ajustar_scroll_general)  # [V.2.3.6] Recalcula al cambiar contenido.
        canvas.bind("<Configure>", _ajustar_scroll_general)  # [V.2.3.6] Recalcula al agrandar/reducir panel o ventana.

        def _on_mousewheel_general(event):  # [V.2.3.6] Desplaza con rueda solo dentro del rango [0.0, 1.0].
            if scrollable_frame.winfo_reqheight() <= canvas.winfo_height():  # [V.2.3.6] Bloquea rueda si todo cabe.
                canvas.yview_moveto(0.0)  # [V.2.3.6] Mantiene fijo.
                return "break"  # [V.2.3.6] Detiene evento.
            top, bottom = canvas.yview()  # [V.2.3.6] Límites actuales.
            pasos = int(-1 * (event.delta / 120))  # [V.2.3.6] Dirección de rueda.
            if (pasos < 0 and top <= 0.0) or (pasos > 0 and bottom >= 1.0):  # [V.2.3.6] Frena en bordes.
                return "break"  # [V.2.3.6] Evita desplazamiento vacío.
            canvas.yview_scroll(pasos, "units")  # [V.2.3.6] Desplaza suavemente.
            return "break"  # [V.2.3.6] Evita doble salto.

        def _vincular_rueda_recursivo(widget):  # [V.2.3.6] Aplica control de rueda a cada widget hijo de Datos generales.
            widget.bind("<MouseWheel>", _on_mousewheel_general)  # [V.2.3.6] Vincula rueda.
            for hijo in widget.winfo_children():  # [V.2.3.6] Recorre hijos.
                _vincular_rueda_recursivo(hijo)  # [V.2.3.6] Recursivo.

        f_geo = ttk.LabelFrame(scrollable_frame, text='1. Geometría del Muro', padding=12)  # [V.2.3.6] Grupo geometría.
        f_geo.pack(side='top', fill='both', expand=True, pady=4, padx=4)  # [V.2.3.6] Se expande proporcionalmente.
        for col_idx in (1, 3): f_geo.columnconfigure(col_idx, weight=1)  # [V.2.3.6] Columnas de entrada responsivas.

        # [V.2.3.7] Fila 0: Modo de dimensiones + Altura total H
        ttk.Label(f_geo, text='Modificar dimensiones').grid(row=0, column=0, sticky='w', padx=6, pady=6)  # [V.2.3.7]
        self.modo_muro = tk.StringVar(value='Genérico')  # [V.1.3.1.1]
        combo_modo = ttk.Combobox(f_geo, textvariable=self.modo_muro, values=['Genérico', 'Personalizado'], state='readonly', width=15)  # [V.1.3.1.1]
        combo_modo.grid(row=0, column=1, padx=6, sticky='ew')  # [V.2.3.7]
        combo_modo.bind('<<ComboboxSelected>>', self._toggle_campos_muro)  # [V.1.3.1.1]

        self.altura, self.lbl_altura, _ = self._entry(f_geo, 0, 'Altura total H', 5.00, column=2)  # [V.2.3.7]

        # [V.2.3.7] Fila 1: Orientación relleno + Tipo de muro (solo visible en Genérico)
        self.lbl_orient = ttk.Label(f_geo, text='Orientación relleno')  # [V.2.3.7]
        self.lbl_orient.grid(row=1, column=0, padx=6, pady=6, sticky='w')  # [V.2.3.7]
        self.orientacion_relleno = tk.StringVar(value='Derecha')  # [V.2.3.0]
        self.combo_orient = ttk.Combobox(f_geo, textvariable=self.orientacion_relleno, values=['Derecha', 'Izquierda'], state='readonly', width=15)  # [V.2.3.0]
        self.combo_orient.grid(row=1, column=1, padx=6, pady=6, sticky='ew')  # [V.2.3.7]
        self.combo_orient.bind('<<ComboboxSelected>>', self._actualizar_grafico_muro)  # [V.2.3.0]

        self.lbl_tipo_muro = ttk.Label(f_geo, text='Tipo de muro')  # [V.2.3.7] Etiqueta solo visible en Genérico.
        self.lbl_tipo_muro.grid(row=1, column=2, sticky='w', padx=6, pady=6)  # [V.2.3.7]
        self.tipo_muro = tk.StringVar(value='Rectangular')  # [V.1.3.1.1]
        self.combo_tipo = ttk.Combobox(f_geo, textvariable=self.tipo_muro, values=['Rectangular', 'Trapezoidal'], state='readonly', width=15)  # [V.1.3.1.1]
        self.combo_tipo.grid(row=1, column=3, padx=6, sticky='ew')  # [V.2.3.7]
        self.combo_tipo.bind('<<ComboboxSelected>>', self._cambio_tipo_muro)  # [V.1.3.1.1]

        # [V.2.3.7] Filas 2..5: Campos detallados (solo visibles cuando modo_muro == 'Personalizado')
        self.b_base, self.lbl_b, self.ent_b = self._entry(f_geo, 2, 'Ancho base pantalla', 0.5, column=0)  # [V.2.3.0]
        self.e_pantalla, self.lbl_e, self.ent_e = self._entry(f_geo, 2, 'Espesor corona', 0.4, column=2)  # [V.2.3.0]
        self.b_puntera, self.lbl_punt, self.ent_punt = self._entry(f_geo, 3, 'Puntera (frente)', 0.5, column=0)  # [V.2.3.0]
        self.b_talon, self.lbl_tal, self.ent_tal = self._entry(f_geo, 3, 'Talón (relleno)', 1.5, column=2)  # [V.2.3.0]
        self.h_zapata, self.lbl_hzap, self.ent_hzap = self._entry(f_geo, 4, 'Peralte zapata', 0.5, column=0)  # [V.2.3.0]
        self.h_dentellon, self.lbl_hdent, self.ent_hdent = self._entry(f_geo, 4, 'Dentellón alto', 0.0, column=2)  # [V.2.3.0]
        self.b_dentellon, self.lbl_bdent, self.ent_bdent = self._entry(f_geo, 5, 'Dentellón ancho', 0.0, column=0)  # [V.2.3.0]

        f_ana = ttk.LabelFrame(scrollable_frame, text='2. Condiciones del Análisis', padding=12)  # [V.2.3.6]
        f_ana.pack(side='top', fill='both', expand=True, pady=4, padx=4)  # [V.2.3.6]
        for col_idx in (1, 3): f_ana.columnconfigure(col_idx, weight=1)  # [V.2.3.6]

        self.beta, _, _ = self._entry(f_ana, 0, 'Ángulo del muro β (°)', 90, column=0)  # [V.1.3.1.1]
        self.alpha, _, _ = self._entry(f_ana, 0, 'Ángulo del relleno α (°)', 0, column=2)  # [V.1.3.1.1]

        ttk.Label(f_ana, text='Condición').grid(row=1, column=0, sticky='w', padx=6, pady=6)  # [V.2.3.5]
        self.cond = tk.StringVar(value='activa')  # [V.1.3.1.1]
        self.combo_cond = ttk.Combobox(f_ana, textvariable=self.cond, values=['activa', 'pasiva', 'reposo'], state='readonly', width=15)  # [V.1.3.1.1]
        self.combo_cond.grid(row=1, column=1, padx=6, sticky='ew')  # [V.2.3.6]
        self.combo_cond.bind('<<ComboboxSelected>>', self._cambio_condicion)  # [V.1.3.1.1]

        ttk.Label(f_ana, text='Método').grid(row=1, column=2, sticky='w', padx=6, pady=6)  # [V.2.3.5]
        self.metodo = tk.StringVar(value='Rankine')  # [V.1.3.1.1]
        self.combo_metodo = ttk.Combobox(f_ana, textvariable=self.metodo, values=['Rankine', 'Coulomb'], state='readonly', width=15)  # [V.1.3.1.1]
        self.combo_metodo.grid(row=1, column=3, padx=6, sticky='ew')  # [V.2.3.6]
        self.combo_metodo.bind('<<ComboboxSelected>>', self._toggle_metodo)  # [V.1.3.1.1]

        self.incluir_estabilidad = tk.BooleanVar(value=False)  # [V.1.3.1.2]
        self.incluir_estabilidad.trace_add('write', self._toggle_pestana_estabilidad)  # [V.1.3.1.2]
        ttk.Checkbutton(f_ana, text='Incluir verificación de estabilidad (Unidad 2)', variable=self.incluir_estabilidad).grid(row=2, column=0, columnspan=4, padx=6, pady=4, sticky='w')  # [V.2.3.6]

        f_sis = ttk.LabelFrame(scrollable_frame, text="3. Sismo Pseudoestático (Mononobe-Okabe vs. Seed & Whitman; c' = 0)", padding=12)  # [V.2.3.6]
        f_sis.pack(side='top', fill='both', expand=True, pady=4, padx=4)  # [V.2.3.6]
        for col_idx in (1, 3): f_sis.columnconfigure(col_idx, weight=1)  # [V.2.3.6]

        self.kh, _, _ = self._entry(f_sis, 0, 'kh (0 = estático)', 0, column=0)  # [V.1.3.1.1]
        self.kv, _, _ = self._entry(f_sis, 0, 'kv (+ hacia arriba)', 0, column=2)  # [V.1.3.1.1]

        _vincular_rueda_recursivo(canvas)  # [V.2.3.5]
        self._toggle_campos_muro()  # [V.2.3.7]
        self.after_idle(_ajustar_scroll_general)  # [V.2.3.5]

    def _cambio_condicion(self, event=None):  # [V.1.3.1.1] Ajusta métodos disponibles según condición.
        if self.cond.get() == 'reposo':  # [V.1.3.1.1] Reposo usa Jaky / Mayne-Kulhawy.
            self.combo_metodo['values'] = ['Jaky / Mayne-Kulhawy']  # [V.1.3.1.1] Restringe opciones.
            self.metodo.set('Jaky / Mayne-Kulhawy')  # [V.1.3.1.1] Selecciona método.
        else:  # [V.1.3.1.1] Activo o pasivo usan Rankine o Coulomb.
            self.combo_metodo['values'] = ['Rankine', 'Coulomb']  # [V.1.3.1.1] Restringe opciones.
            if self.metodo.get() not in ['Rankine', 'Coulomb']:  # [V.1.3.1.1] Corrige si venía de reposo.
                self.metodo.set('Rankine')  # [V.1.3.1.1] Selecciona Rankine.
        self._toggle_metodo()  # [V.1.3.1.1] Actualiza columnas de estratos.
        self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

    def _toggle_metodo(self, event=None):  # [V.1.3.1.1] Muestra u oculta columnas de la tabla de estratos.
        if hasattr(self, 'tabla_e'):  # [V.1.3.1.1] Valida existencia de la tabla.
            if self.cond.get() == 'reposo':  # [V.1.3.1.4] Columnas para reposo.
                vis_cols = ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′', 'OCR']  # [V.1.3.1.4] Incluye OCR.
            elif self.cond.get() == 'pasiva':  # [V.1.3.1.4] En pasiva se muestra Tipo suelo para estimar Δx/H.
                if self.metodo.get() == 'Rankine':  # [V.1.3.1.4]
                    vis_cols = ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′', 'Tipo suelo']  # [V.1.3.1.4]
                else:  # [V.1.3.1.4]
                    vis_cols = ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′', 'δ (°)', 'Tipo suelo']  # [V.1.3.1.4]
            else:  # [V.1.3.1.4] En activa no es necesario mostrar Tipo suelo.
                if self.metodo.get() == 'Rankine':  # [V.1.3.1.4]
                    vis_cols = ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′']  # [V.1.3.1.4]
                else:  # [V.1.3.1.4]
                    vis_cols = ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′', 'δ (°)']  # [V.1.3.1.4]
            self.tabla_e.configure(displaycolumns=vis_cols)  # [V.1.3.1.1] Aplica columnas visibles.
            for c in vis_cols:  # [V.1.3.1.1] Configura ancho y alineación.
                self.tabla_e.column(c, minwidth=50, stretch=True, anchor='center')  # [V.1.3.1.1] Centra columna.
            self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

    def _cambio_tipo_muro(self, event=None):  # [V.2.3.4] Ajusta β por defecto al cambiar tipo de muro en modo Genérico.
        if self.modo_muro.get() == 'Genérico':  # [V.2.3.7] Solo aplica cuando el muro es Genérico.
            if self.tipo_muro.get() == 'Trapezoidal':  # [V.1.3.1.1] En trapezoidal β debe ser menor a 90°.
                if self._float(self.beta) >= 90:  # [V.1.3.1.1] Corrige si es >= 90°.
                    self.beta.set('45')  # [V.1.3.1.1] Asigna 45°.
            elif self.tipo_muro.get() == 'Rectangular':  # [V.1.3.1.1] En rectangular β es 90°.
                self.beta.set('90')  # [V.1.3.1.1] Asigna 90°.
        self._toggle_campos_muro()  # [V.2.3.4]

    def _toggle_campos_muro(self, event=None):  # [V.2.3.7] Alterna entre 'Tipo de muro' (Genérico) y dimensiones detalladas (Personalizado).
        campos_pers = [
            (self.lbl_b, self.ent_b),
            (self.lbl_e, self.ent_e),
            (self.lbl_punt, self.ent_punt),
            (self.lbl_tal, self.ent_tal),
            (self.lbl_hzap, self.ent_hzap),
            (self.lbl_hdent, self.ent_hdent),
            (self.lbl_bdent, self.ent_bdent),
        ]  # [V.2.3.0]
        if self.modo_muro.get() == 'Personalizado':  # [V.2.3.7] Muestra dimensiones detalladas y oculta 'Tipo de muro'.
            if hasattr(self, 'lbl_tipo_muro'):  # [V.2.3.7]
                self.lbl_tipo_muro.grid_remove()  # [V.2.3.7] Oculta etiqueta Tipo de muro.
                self.combo_tipo.grid_remove()  # [V.2.3.7] Oculta desplegable Tipo de muro.
            for lbl, ent in campos_pers:  # [V.2.3.0]
                lbl.grid()  # [V.2.3.0]
                ent.grid()  # [V.2.3.0]
        else:  # [V.2.3.7] En Genérico muestra 'Tipo de muro' y oculta puntera, talón, corona, zapata y dentellón.
            if hasattr(self, 'lbl_tipo_muro'):  # [V.2.3.7]
                self.lbl_tipo_muro.grid()  # [V.2.3.7] Muestra etiqueta Tipo de muro.
                self.combo_tipo.grid()  # [V.2.3.7] Muestra desplegable Tipo de muro.
            for lbl, ent in campos_pers:  # [V.2.3.0]
                lbl.grid_remove()  # [V.2.3.0]
                ent.grid_remove()  # [V.2.3.0]
        if hasattr(self, '_ajustar_scroll_general'):  # [V.2.3.5] Recalcula scrollregion tras cambiar altura del formulario.
            self._ajustar_scroll_general()  # [V.2.3.5]
        self._actualizar_grafico_muro()  # [V.2.3.0]

    def _tabla(self, parent, cols, height=9):  # [V.1.3.1.1] Crea un Treeview con scrollbar vertical.
        f = ttk.Frame(parent)  # [V.1.3.1.1] Contenedor tabla.
        f.pack(fill='both', expand=True, pady=8)  # [V.1.3.1.1] Expande contenedor.
        t = ttk.Treeview(f, columns=cols, show='headings', height=height, selectmode='extended')  # [V.1.3.1.1] Tabla.
        for col in cols:  # [V.1.3.1.1] Configura encabezados y columnas.
            t.heading(col, text=col)  # [V.1.3.1.1] Título de columna.
            t.column(col, minwidth=50, anchor='center', stretch=True)  # [V.1.3.1.1] Centrado.
        s = ttk.Scrollbar(f, orient='vertical', command=t.yview)  # [V.1.3.1.1] Scrollbar.
        t.configure(yscroll=s.set)  # [V.1.3.1.1] Vincula scroll.
        t.pack(side='left', fill='both', expand=True)  # [V.1.3.1.1] Empaqueta tabla.
        s.pack(side='right', fill='y')  # [V.1.3.1.1] Empaqueta scrollbar.
        return t  # [V.1.3.1.1] Retorna Treeview.

    def _estratos(self):  # [V.1.3.1.1] Construye pestaña 2: Nivel freático y tabla de estratos.
        top = ttk.LabelFrame(self.estratos_tab, text='Nivel freático', padding=10)  # [V.1.3.1.1] Marco nivel freático.
        top.pack(fill='x')  # [V.1.3.1.1] Expande horizontalmente.
        self.agua = tk.BooleanVar(value=False)  # [V.1.3.1.1] Activa/desactiva nivel freático.
        ttk.Checkbutton(top, text='Considerar agua', variable=self.agua).grid(row=0, column=0, padx=8)  # [V.1.3.1.1]
        self.nf, self.lbl_nf, self.ent_nf = self._entry(top, 1, 'NF', 0.0)  # [V.1.3.1.1] Cota NF.
        self.gamma_agua, self.lbl_g_agua, self.ent_g_agua = self._entry(top, 2, 'γagua', 9.81)  # [V.1.3.1.1] Peso agua.

        self.agua.trace_add('write', self._toggle_agua)  # [V.1.3.1.1] Habilita/deshabilita entradas de agua.
        self._toggle_agua()  # [V.1.3.1.1] Estado inicial de agua.
        self.nf.trace_add('write', self._actualizar_grafico_muro)  # [V.1.3.1.1] Redibuja al mover NF.

        botones = ttk.Frame(self.estratos_tab)  # [V.1.3.1.1] Barra inferior de estratos.
        botones.pack(side='bottom', fill='x', pady=(5, 0))  # [V.1.3.1.1] Ubica abajo.
        ttk.Button(botones, text='+ Agregar estrato', command=self._agregar_estrato).pack(side='left', padx=3)  # [V.1.3.1.1]
        ttk.Button(botones, text='Eliminar seleccionado(s)', command=self._eliminar_estrato).pack(side='left', padx=3)  # [V.1.3.1.1]
        ttk.Label(botones, text='(Doble clic para modificar. Shift/Ctrl para multi-selección)').pack(side='left', padx=15)  # [V.1.3.1.1]

        self.tabla_e = self._tabla(self.estratos_tab, ['#', 'h', 'γ', 'γsat', 'φ′ (°)', 'c′', 'δ (°)', 'OCR', 'Tipo suelo'], height=6)  # [V.1.3.1.1]
        self.tabla_e.bind('<Double-1>', lambda e: self._iniciar_edicion_estrato(e, self.tabla_e))  # [V.1.3.1.1] Edición doble clic.
        self.tabla_e.bind('<ButtonPress-1>', self._on_drag_start)  # [V.1.3.1.1] Inicio arrastre.
        self.tabla_e.bind('<ButtonRelease-1>', self._on_drag_release)  # [V.1.3.1.1] Fin arrastre.

    def _toggle_agua(self, *args):  # [V.1.3.1.1] Habilita o deshabilita campos de nivel freático.
        if hasattr(self, 'ent_nf') and hasattr(self, 'ent_g_agua'):  # [V.1.3.1.1] Verifica campos.
            estado = 'normal' if self.agua.get() else 'disabled'  # [V.1.3.1.1] Estado objetivo.
            self.ent_nf.configure(state=estado)  # [V.1.3.1.1] Aplica a NF.
            self.ent_g_agua.configure(state=estado)  # [V.1.3.1.1] Aplica a γagua.
            self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

    def _on_drag_start(self, event):  # [V.1.3.1.1] Guarda fila inicial al arrastrar estrato.
        row = self.tabla_e.identify_row(event.y)  # [V.1.3.1.1] Fila bajo puntero.
        self.drag_data = {'item': row} if row else None  # [V.1.3.1.1] Almacena selección.

    def _on_drag_release(self, event):  # [V.1.3.1.1] Mueve fila de estrato al soltar el ratón.
        if not getattr(self, 'drag_data', None) or not self.drag_data.get('item'):  # [V.1.3.1.1] Sin arrastre activo.
            return  # [V.1.3.1.1] Sale.
        target_row = self.tabla_e.identify_row(event.y)  # [V.1.3.1.1] Fila destino.
        item = self.drag_data['item']  # [V.1.3.1.1] Fila origen.
        if target_row and target_row != item:  # [V.1.3.1.1] Reordena si cambió de posición.
            self.tabla_e.move(item, '', self.tabla_e.index(target_row))  # [V.1.3.1.1] Mueve fila.
            self._renumerar()  # [V.1.3.1.1] Renumera índices.
            self._recalcular_estratos()  # [V.1.3.1.1] Recalcula espesores.
        self.drag_data = None  # [V.1.3.1.1] Limpia estado de arrastre.

    def _on_altura_trace(self, *args):  # [V.1.3.1.1] Recalcula espesores cuando cambia H.
        self._recalcular_estratos()  # [V.1.3.1.1] Delega recálculo.

    def _recalcular_estratos(self):  # [V.1.3.1.1] Distribuye espesores de estratos no bloqueados según H.
        h_total = self._float(self.altura)  # [V.1.3.1.1] Altura total H.
        if h_total <= 0:  # [V.1.3.1.1] Ignora si H <= 0.
            return  # [V.1.3.1.1] Sale.
        filas = self.tabla_e.get_children()  # [V.1.3.1.1] Filas actuales.
        if not filas:  # [V.1.3.1.1] Sin estratos solo redibuja.
            return self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

        locked_items = [item for item in filas if 'locked' in self.tabla_e.item(item, 'tags')]  # [V.1.3.1.1] Fijos.
        unlocked_items = [item for item in filas if item not in locked_items]  # [V.1.3.1.1] Libres.
        sum_locked = sum(self._eval_math(self.tabla_e.item(item, 'values')[1]) for item in locked_items)  # [V.1.3.1.1]
        h_remaining = h_total - sum_locked  # [V.1.3.1.1] Espesor restante.

        if h_remaining < 0 or (not unlocked_items and abs(h_remaining) > 1e-5):  # [V.1.3.1.1] Desbloquea si excede H.
            unlocked_items, locked_items, h_remaining = list(filas), [], h_total  # [V.1.3.1.1] Reinicia reparto.
            for item in filas:  # [V.1.3.1.1] Quita tag 'locked'.
                tags = list(self.tabla_e.item(item, 'tags'))  # [V.1.3.1.1] Copia tags.
                if 'locked' in tags:  # [V.1.3.1.1] Remueve 'locked'.
                    tags.remove('locked')  # [V.1.3.1.1] Quita marca.
                    self.tabla_e.item(item, tags=tags)  # [V.1.3.1.1] Aplica tags.

        if unlocked_items:  # [V.1.3.1.1] Reparte equitativamente entre estratos libres.
            h_new = h_remaining / len(unlocked_items)  # [V.1.3.1.1] Nuevo espesor por estrato libre.
            for item in unlocked_items:  # [V.1.3.1.1] Actualiza cada fila libre.
                vals = list(self.tabla_e.item(item, 'values'))  # [V.1.3.1.1] Valores de fila.
                vals[1] = f"{h_new:.3f}"  # [V.1.3.1.1] Asigna espesor.
                self.tabla_e.item(item, values=vals)  # [V.1.3.1.1] Guarda fila.

        self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

    def _iniciar_edicion_estrato(self, event, tree):  # [V.1.3.1.1] Edita celda de estrato con doble clic.
        if tree.identify("region", event.x, event.y) != "cell":  # [V.1.3.1.1] Solo sobre celdas.
            return  # [V.1.3.1.1] Sale.
        vis_cols = list(tree['displaycolumns'])  # [V.1.3.1.1] Columnas visibles.
        col_vis_idx = int(tree.identify_column(event.x)[1:]) - 1  # [V.1.3.1.1] Índice visible.
        if col_vis_idx < 0 or col_vis_idx >= len(vis_cols):  # [V.1.3.1.1] Valida rango.
            return  # [V.1.3.1.1] Sale.
        col_name = vis_cols[col_vis_idx]  # [V.1.3.1.1] Nombre de columna.
        all_cols = list(tree['columns'])  # [V.1.3.1.1] Todas las columnas.
        col_idx = all_cols.index(col_name)  # [V.1.3.1.1] Índice real.
        item_id = tree.focus()  # [V.1.3.1.1] Fila enfocada.
        if not item_id or col_idx == 0:  # [V.1.3.1.1] No edita el número de fila.
            return  # [V.1.3.1.1] Sale.

        x, y, w, h = tree.bbox(item_id, tree.identify_column(event.x))  # [V.1.3.1.1] Geometría de celda.
        if hasattr(self, '_editor_activo') and self._editor_activo.winfo_exists():  # [V.1.3.1.1] Cierra editor previo.
            self._editor_activo.destroy()  # [V.1.3.1.1] Destruye editor previo.

        val_actual = tree.item(item_id, 'values')[col_idx]  # [V.1.3.1.1] Valor actual.
        if col_name == 'Tipo suelo':  # [V.1.3.1.1] Desplegable para tipo de suelo.
            editor = ttk.Combobox(tree, values=list(RANGOS_DESPLAZAMIENTO_PASIVO.keys()), state='readonly')  # [V.1.3.1.1]
            editor.set(val_actual if val_actual in RANGOS_DESPLAZAMIENTO_PASIVO else "Arena media")  # [V.1.3.1.1]
        else:  # [V.1.3.1.1] Campo numérico/expresión para demás columnas.
            editor = ttk.Entry(tree)  # [V.1.3.1.1] Entry temporal.
            editor.insert(0, val_actual)  # [V.1.3.1.1] Inserta valor.
            editor.select_range(0, tk.END)  # [V.1.3.1.1] Selecciona texto.
        editor.place(x=x, y=y, width=w, height=h)  # [V.1.3.1.1] Posiciona sobre celda.
        editor.focus()  # [V.1.3.1.1] Enfoca editor.
        self._editor_activo = editor  # [V.1.3.1.1] Guarda referencia.

        def guardar_edicion(evt=None):  # [V.1.3.1.1] Guarda cambio en la celda.
            if not editor.winfo_exists():  # [V.1.3.1.1] Verifica widget vivo.
                return  # [V.1.3.1.1] Sale.
            nuevo_val = editor.get() if col_name == 'Tipo suelo' else f"{self._eval_math(editor.get()):.3f}"  # [V.1.3.1.1]
            valores = list(tree.item(item_id, 'values'))  # [V.1.3.1.1] Copia valores.
            valores[col_idx] = nuevo_val  # [V.1.3.1.1] Asigna nuevo valor.
            if col_idx == 1:  # [V.1.3.1.1] Bloquea espesor editado manualmente.
                tags = list(tree.item(item_id, 'tags'))  # [V.1.3.1.1] Copia tags.
                if 'locked' not in tags:  # [V.1.3.1.1] Agrega tag locked.
                    tags.append('locked')  # [V.1.3.1.1] Añade marca.
                    tree.item(item_id, tags=tags)  # [V.1.3.1.1] Aplica tag.
            tree.item(item_id, values=valores)  # [V.1.3.1.1] Actualiza fila.
            editor.destroy()  # [V.1.3.1.1] Cierra editor.
            if col_idx == 1:  # [V.1.3.1.1] Recalcula espesores libres si cambió h.
                self._recalcular_estratos()  # [V.1.3.1.1] Recalcula estratos.
            else:  # [V.1.3.1.1] Redibuja perfil.
                self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

        editor.bind('<Return>', guardar_edicion)  # [V.1.3.1.1] Guarda con Enter.
        editor.bind('<FocusOut>', guardar_edicion)  # [V.1.3.1.1] Guarda al perder foco.
        editor.bind('<Escape>', lambda e: editor.destroy())  # [V.1.3.1.1] Cancela con Escape.
        if col_name == 'Tipo suelo':  # [V.1.3.1.1] Guarda al elegir en combo.
            editor.bind('<<ComboboxSelected>>', guardar_edicion)  # [V.1.3.1.1] Dispara guardado.

    def _agregar_estrato(self):  # [V.1.3.1.1] Agrega fila nueva de estrato.
        num = len(self.tabla_e.get_children()) + 1  # [V.1.3.1.1] Siguiente número.
        self.tabla_e.insert('', 'end', values=[num, 0.0, 18, 20, 30, 0, 0, 1.0, "Arena media"])  # [V.1.3.1.1] Inserta fila.
        self._recalcular_estratos()  # [V.1.3.1.1] Distribuye espesor.

    def _eliminar_estrato(self):  # [V.1.3.1.1] Elimina estratos seleccionados.
        seleccionados = self.tabla_e.selection()  # [V.1.3.1.1] Selección actual.
        if not seleccionados:  # [V.1.3.1.1] Nada seleccionado.
            return  # [V.1.3.1.1] Sale.
        for item_id in seleccionados:  # [V.1.3.1.1] Borra cada fila elegida.
            self.tabla_e.delete(item_id)  # [V.1.3.1.1] Elimina fila.
        self._renumerar()  # [V.1.3.1.1] Renumera filas.
        self._recalcular_estratos()  # [V.1.3.1.1] Redistribuye espesores.

    def _renumerar(self):  # [V.1.3.1.1] Actualiza numeración correlativa 1..N en tabla de estratos.
        for j, item_id in enumerate(self.tabla_e.get_children(), 1):  # [V.1.3.1.1] Itera filas.
            v = list(self.tabla_e.item(item_id, 'values'))  # [V.1.3.1.1] Valores actuales.
            v[0] = j  # [V.1.3.1.1] Nuevo número.
            self.tabla_e.item(item_id, values=v)  # [V.1.3.1.1] Actualiza fila.

    def _cargas(self):  # [V.1.3.1.1] Construye pestaña 3: Sobrecargas externas.
        botones = ttk.Frame(self.cargas_tab)  # [V.1.3.1.1] Botonera inferior.
        botones.pack(side='bottom', fill='x', pady=(5, 0))  # [V.1.3.1.1] Empaqueta abajo.
        ttk.Button(botones, text='+ Agregar sobrecarga', command=self._agregar_carga).pack(side='left', padx=3)  # [V.1.3.1.1]
        ttk.Button(botones, text='Eliminar seleccionadas', command=self._eliminar_carga).pack(side='left', padx=3)  # [V.1.3.1.1]
        ttk.Label(botones, text='(Shift+Clic en las casillas para rango múltiple)').pack(side='left', padx=15)  # [V.1.3.1.1]

        ttk.Label(
            self.cargas_tab,
            text="Unidades de magnitud: uniforme/franja = F/L²; lineal = F/L; puntual = F. a = distancia al muro; b = ancho de franja.",
            foreground='#555555'
        ).pack(side='top', anchor='w', pady=(0, 4))  # [V.1.3.1.1] Nota aclaratoria.

        header = ttk.Frame(self.cargas_tab)  # [V.1.3.1.1] Encabezado de columnas de sobrecargas.
        header.pack(side='top', fill='x', pady=(5, 2))  # [V.1.3.1.1] Empaqueta encabezado.
        ttk.Label(header, text="Sel", width=4).grid(row=0, column=0, padx=2)  # [V.1.3.1.1] Columna selección.
        ttk.Label(header, text="Tipo de Carga", width=15).grid(row=0, column=1, padx=2)  # [V.1.3.1.1] Columna tipo.
        ttk.Label(header, text="Magnitud", width=12).grid(row=0, column=2, padx=2)  # [V.1.3.1.1] Columna magnitud.
        self.lbl_col_a = ttk.Label(header, text="a (dist.)", width=12)  # [V.1.3.1.1] Encabezado a.
        self.lbl_col_a.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Ubica encabezado a.
        self.lbl_col_b = ttk.Label(header, text="b (ancho)", width=12)  # [V.1.3.1.1] Encabezado b.
        self.lbl_col_b.grid(row=0, column=4, padx=2)  # [V.1.3.1.1] Ubica encabezado b.

        self.cargas_inner = ttk.Frame(self.cargas_tab)  # [V.1.3.1.1] Contenedor de filas de sobrecargas.
        self.cargas_inner.pack(side="top", fill="both", expand=True)  # [V.1.3.1.1] Expande contenedor.

    def _carga_normal_click(self, event, row_data):  # [V.1.3.1.1] Guarda último índice seleccionado.
        try:  # [V.1.3.1.1] Busca índice en lista.
            self.last_carga_idx = self.cargas_rows.index(row_data)  # [V.1.3.1.1] Actualiza índice.
        except ValueError:  # [V.1.3.1.1] Ignora si no está.
            pass  # [V.1.3.1.1] Continúa.

    def _carga_shift_click(self, event, row_data):  # [V.1.3.1.1] Selecciona rango de sobrecargas con Shift+Clic.
        try:  # [V.1.3.1.1] Intenta seleccionar rango.
            idx = self.cargas_rows.index(row_data)  # [V.1.3.1.1] Índice actual.
            if self.last_carga_idx is not None and self.last_carga_idx < len(self.cargas_rows):  # [V.1.3.1.1]
                start, end = min(self.last_carga_idx, idx), max(self.last_carga_idx, idx)  # [V.1.3.1.1] Límites.
                for i in range(start, end + 1):  # [V.1.3.1.1] Marca filas del rango.
                    self.cargas_rows[i]['sel'].set(True)  # [V.1.3.1.1] Activa check.
            else:  # [V.1.3.1.1] Alterna fila única si no hay ancla previa.
                row_data['sel'].set(not row_data['sel'].get())  # [V.1.3.1.1] Invierte check.
            self.last_carga_idx = idx  # [V.1.3.1.1] Actualiza ancla.
            return "break"  # [V.1.3.1.1] Evita comportamiento duplicado.
        except ValueError:  # [V.1.3.1.1] Ignora si no pertenece.
            pass  # [V.1.3.1.1] Continúa.

    def _agregar_carga(self, tipo='franja', mag=150.0, a=0.0, b=2.0):  # [V.1.3.1.1] Crea fila de sobrecarga y oculta a/b cuando no aplican.
        row_frame = ttk.Frame(self.cargas_inner)  # [V.1.3.1.1] Contenedor de fila.
        row_frame.pack(fill='x', pady=2)  # [V.1.3.1.1] Empaqueta fila.

        var_sel = tk.BooleanVar(value=False)  # [V.1.3.1.1] Check selección.
        chk_sel = ttk.Checkbutton(row_frame, variable=var_sel)  # [V.1.3.1.1] Widget check.
        chk_sel.grid(row=0, column=0, padx=2)  # [V.1.3.1.1] Ubica check.

        var_tipo = tk.StringVar(value=tipo)  # [V.1.3.1.1] Tipo de carga.
        cb_tipo = ttk.Combobox(row_frame, textvariable=var_tipo, values=['uniforme', 'puntual', 'lineal', 'franja'], state='readonly', width=13)  # [V.1.3.1.1]
        cb_tipo.grid(row=0, column=1, padx=2)  # [V.1.3.1.1] Ubica combo tipo.

        var_mag = tk.StringVar(value=str(mag))  # [V.1.3.1.1] Magnitud de carga.
        ent_mag = ttk.Entry(row_frame, textvariable=var_mag, width=12)  # [V.1.3.1.1] Entrada magnitud.
        ent_mag.grid(row=0, column=2, padx=2)  # [V.1.3.1.1] Ubica magnitud.

        var_a = tk.StringVar(value=str(a))  # [V.1.3.1.1] Distancia a.
        ent_a = ttk.Entry(row_frame, textvariable=var_a, width=12)  # [V.1.3.1.1] Entrada a.
        ent_a.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Ubica a.

        var_b = tk.StringVar(value=str(b))  # [V.1.3.1.1] Ancho b.
        ent_b = ttk.Entry(row_frame, textvariable=var_b, width=12)  # [V.1.3.1.1] Entrada b.
        ent_b.grid(row=0, column=4, padx=2)  # [V.1.3.1.1] Ubica b.

        def _aplicar_math(evt, variable):  # [V.1.3.1.1] Evalúa fórmula al salir o presionar Enter.
            variable.set(f"{self._eval_math(variable.get()):.3f}")  # [V.1.3.1.1] Formatea valor.

        ent_mag.bind('<Return>', lambda e: _aplicar_math(e, var_mag))  # [V.1.3.1.1] Enter en magnitud.
        ent_mag.bind('<FocusOut>', lambda e: _aplicar_math(e, var_mag))  # [V.1.3.1.1] FocusOut en magnitud.
        ent_a.bind('<Return>', lambda e: _aplicar_math(e, var_a))  # [V.1.3.1.1] Enter en a.
        ent_a.bind('<FocusOut>', lambda e: _aplicar_math(e, var_a))  # [V.1.3.1.1] FocusOut en a.
        ent_b.bind('<Return>', lambda e: _aplicar_math(e, var_b))  # [V.1.3.1.1] Enter en b.
        ent_b.bind('<FocusOut>', lambda e: _aplicar_math(e, var_b))  # [V.1.3.1.1] FocusOut en b.

        row_data = {'frame': row_frame, 'sel': var_sel, 'tipo': var_tipo, 'mag': var_mag, 'a': var_a, 'b': var_b, 'ent_a': ent_a, 'ent_b': ent_b}  # [V.1.3.1.1]
        self.cargas_rows.append(row_data)  # [V.1.3.1.1] Registra fila.

        chk_sel.bind("<Button-1>", lambda e, r=row_data: self._carga_normal_click(e, r))  # [V.1.3.1.1] Clic normal.
        chk_sel.bind("<Shift-Button-1>", lambda e, r=row_data: self._carga_shift_click(e, r))  # [V.1.3.1.1] Shift+Clic.

        def _update_state(*args):  # [V.1.3.1.1] Oculta o muestra a y b según el tipo de carga seleccionado.
            t = var_tipo.get()  # [V.1.3.1.1] Tipo activo.
            if t == 'uniforme':  # [V.1.3.1.1] En carga uniforme no aplican ni a ni b: se ocultan por completo.
                var_a.set('0.0')  # [V.1.3.1.1] Valor limpio interno.
                var_b.set('0.0')  # [V.1.3.1.1] Valor limpio interno.
                ent_a.grid_remove()  # [V.1.3.1.1] Oculta campo a.
                ent_b.grid_remove()  # [V.1.3.1.1] Oculta campo b.
            elif t in ['puntual', 'lineal']:  # [V.1.3.1.1] En puntual o lineal solo aplica distancia a; se oculta b.
                if not var_a.get():  # [V.1.3.1.1] Inicializa a si está vacío.
                    var_a.set('0.0')  # [V.1.3.1.1] Asigna 0.0.
                var_b.set('0.0')  # [V.1.3.1.1] Valor limpio interno.
                ent_a.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Muestra campo a.
                ent_b.grid_remove()  # [V.1.3.1.1] Oculta campo b.
            else:  # [V.1.3.1.1] En franja aplican tanto a como b.
                if not var_a.get():  # [V.1.3.1.1] Inicializa a si está vacío.
                    var_a.set('0.0')  # [V.1.3.1.1] Asigna 0.0.
                if not var_b.get() or self._eval_math(var_b.get()) <= 0:  # [V.1.3.1.1] Inicializa b si está vacío.
                    var_b.set('1.0')  # [V.1.3.1.1] Asigna 1.0.
                ent_a.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Muestra campo a.
                ent_b.grid(row=0, column=4, padx=2)  # [V.1.3.1.1] Muestra campo b.
            self._refrescar_cabecera_cargas()  # [V.1.3.1.1] Ajusta encabezados a y b.
            self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

        var_tipo.trace_add('write', _update_state)  # [V.1.3.1.1] Reacciona al cambio de tipo.
        var_mag.trace_add('write', lambda *args: self._actualizar_grafico_muro())  # [V.1.3.1.1] Redibuja al cambiar magnitud.
        var_a.trace_add('write', lambda *args: self._actualizar_grafico_muro())  # [V.1.3.1.1] Redibuja al cambiar a.
        var_b.trace_add('write', lambda *args: self._actualizar_grafico_muro())  # [V.1.3.1.1] Redibuja al cambiar b.
        _update_state()  # [V.1.3.1.1] Aplica estado inicial.

    def _refrescar_cabecera_cargas(self):  # [V.1.3.1.1] Oculta encabezados a y b si ninguna sobrecarga activa los utiliza.
        if not hasattr(self, 'lbl_col_a') or not hasattr(self, 'lbl_col_b'):  # [V.1.3.1.1] Verifica encabezados.
            return  # [V.1.3.1.1] Sale.
        usa_a = any(r['tipo'].get() in ('puntual', 'lineal', 'franja') for r in self.cargas_rows)  # [V.1.3.1.1]
        usa_b = any(r['tipo'].get() == 'franja' for r in self.cargas_rows)  # [V.1.3.1.1]
        if usa_a:  # [V.1.3.1.1] Muestra encabezado a.
            self.lbl_col_a.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Ubica a.
        else:  # [V.1.3.1.1] Oculta encabezado a cuando todas son uniformes o no hay filas.
            self.lbl_col_a.grid_remove()  # [V.1.3.1.1] Oculta a.
        if usa_b:  # [V.1.3.1.1] Muestra encabezado b.
            self.lbl_col_b.grid(row=0, column=4, padx=2)  # [V.1.3.1.1] Ubica b.
        else:  # [V.1.3.1.1] Oculta encabezado b cuando no hay franjas.
            self.lbl_col_b.grid_remove()  # [V.1.3.1.1] Oculta b.

    def _eliminar_carga(self):  # [V.1.3.1.1] Elimina filas de sobrecarga marcadas.
        for r in list(self.cargas_rows):  # [V.1.3.1.1] Copia lista.
            if r['sel'].get():  # [V.1.3.1.1] Si está marcada, elimina widget y registro.
                r['frame'].destroy()  # [V.1.3.1.1] Destruye fila.
                self.cargas_rows.remove(r)  # [V.1.3.1.1] Quita de lista.
        self.last_carga_idx = None  # [V.1.3.1.1] Reinicia selección.
        self._refrescar_cabecera_cargas()  # [V.1.3.1.1] Actualiza encabezados.
        self._actualizar_grafico_muro()  # [V.1.3.1.1] Redibuja perfil.

    def _estabilidad(self):  # [V.2.3.1] Construye pestaña de Estabilidad tomando la geometría desde Datos generales.
        f_suelo = ttk.LabelFrame(self.estab_tab, text='1. Suelo de Cimentación y Criterios Normativos', padding=15)  # [V.2.3.1]
        f_suelo.pack(fill='x', pady=5)  # [V.2.3.1]

        self.phi_base, _, _ = self._entry(f_suelo, 0, 'Ángulo fricción base φ (°)', 30.0, column=0)  # [V.2.3.1] Fricción base.
        self.c_base, _, _ = self._entry(f_suelo, 0, 'Cohesión base c (kPa)', 0.0, column=2)  # [V.2.3.1] Cohesión base.
        self.k1_base, _, _ = self._entry(f_suelo, 1, 'Factor fricción (k1)', 0.67, column=0)  # [V.2.3.1] Factor k1.
        self.k2_base, _, _ = self._entry(f_suelo, 1, 'Factor adhesión (k2)', 0.67, column=2)  # [V.2.3.1] Factor k2.
        self.df_base, _, _ = self._entry(f_suelo, 2, 'Desplante Df (m)', 1.00, column=0)  # [V.2.3.1] Profundidad de desplante.
        self.pp_desliz_val, _, _ = self._entry(f_suelo, 2, 'Empuje pasivo Pp (kN/m)', 0.0, column=2)  # [V.2.3.1] Pasivo frontal/dentellón.
        self.fs_min_v, _, _ = self._entry(f_suelo, 3, 'FS mín. Volteo', 2.00, column=0)  # [V.2.3.1] FS mínimo volteo configurable.
        self.fs_min_d, _, _ = self._entry(f_suelo, 3, 'FS mín. Desliz.', 1.50, column=2)  # [V.2.3.1] FS mínimo deslizamiento configurable.
        self.fs_min_c, _, _ = self._entry(f_suelo, 4, 'FS mín. Capacidad', 3.00, column=0)  # [V.2.3.1] FS mínimo capacidad de carga.
        self.incluir_pasivo_desliz = tk.BooleanVar(value=False)  # [V.2.3.1] Incluir pasivo en deslizamiento opcionalmente.
        ttk.Checkbutton(f_suelo, text='Considerar empuje pasivo en deslizamiento', variable=self.incluir_pasivo_desliz).grid(row=4, column=2, columnspan=2, padx=6, pady=4, sticky='w')  # [V.2.3.1]

        f_cargas_v = ttk.LabelFrame(self.estab_tab, text='2. Cargas Verticales Estabilizantes (Peso de concreto, suelo sobre zapata, etc.)', padding=15)  # [V.1.3.1.1]
        f_cargas_v.pack(fill='both', expand=True, pady=5)  # [V.1.3.1.1] Expande cargas verticales.

        botones_v = ttk.Frame(f_cargas_v)  # [V.1.3.1.1] Botonera cargas verticales.
        botones_v.pack(side='top', fill='x', pady=(0, 5))  # [V.1.3.1.1] Empaqueta botonera.
        ttk.Button(botones_v, text='+ Agregar Carga Vertical', command=self._agregar_carga_v).pack(side='left', padx=3)  # [V.2.1.0]
        ttk.Button(botones_v, text='Eliminar seleccionadas', command=self._eliminar_carga_v).pack(side='left', padx=3)  # [V.2.1.0]
        ttk.Button(botones_v, text='Autogenerar desde geometría', command=self._autogenerar_bloques_muro).pack(side='left', padx=3)  # [V.2.1.0]

        header_v = ttk.Frame(f_cargas_v)  # [V.1.3.1.1] Encabezado cargas verticales.
        header_v.pack(side='top', fill='x', pady=(5, 2))  # [V.1.3.1.1] Empaqueta encabezado.
        ttk.Label(header_v, text="Sel", width=4).grid(row=0, column=0, padx=2)  # [V.1.3.1.1] Columna sel.
        ttk.Label(header_v, text="Descripción del bloque", width=25).grid(row=0, column=1, padx=2)  # [V.1.3.1.1] Descripción.
        ttk.Label(header_v, text="Peso V (kN/m)", width=15).grid(row=0, column=2, padx=2)  # [V.1.3.1.1] Peso.
        ttk.Label(header_v, text="Brazo X desde la punta (m)", width=25).grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Brazo X.

        self.cargas_v_inner = ttk.Frame(f_cargas_v)  # [V.1.3.1.1] Filas verticales.
        self.cargas_v_inner.pack(side="top", fill="both", expand=True)  # [V.1.3.1.1] Expande filas.
        self.fuerzas_v_rows = []  # [V.1.3.1.1] Lista de bloques verticales.

        f_res_est = ttk.LabelFrame(self.estab_tab, text='3. Resultados de Verificación de Estabilidad', padding=15)  # [V.1.3.1.1]
        f_res_est.pack(fill='x', pady=5)  # [V.1.3.1.1] Empaqueta resumen estabilidad.

        self.lbl_fs_volteo = ttk.Label(f_res_est, text="FS Volteo: ---", font=('Segoe UI', 11, 'bold'), foreground='#1b365d')  # [V.1.3.1.1]
        self.lbl_fs_volteo.grid(row=0, column=0, padx=20, pady=5, sticky='w')  # [V.1.3.1.1] Ubica FS volteo.
        self.lbl_fs_desliz = ttk.Label(f_res_est, text="FS Deslizamiento: ---", font=('Segoe UI', 11, 'bold'), foreground='#1b365d')  # [V.1.3.1.1]
        self.lbl_fs_desliz.grid(row=0, column=1, padx=20, pady=5, sticky='w')  # [V.1.3.1.1] Ubica FS deslizamiento.
        self.lbl_qmax = ttk.Label(f_res_est, text="q_max (Punta): ---", font=('Segoe UI', 11, 'bold'), foreground='#1b365d')  # [V.1.3.1.1]
        self.lbl_qmax.grid(row=1, column=0, padx=20, pady=5, sticky='w')  # [V.1.3.1.1] Ubica q_max.
        self.lbl_qmin = ttk.Label(f_res_est, text="q_min (Talón): ---", font=('Segoe UI', 11, 'bold'), foreground='#1b365d')  # [V.1.3.1.1]
        self.lbl_qmin.grid(row=1, column=1, padx=20, pady=5, sticky='w')  # [V.1.3.1.1] Ubica q_min.
        self.lbl_estado_est = ttk.Label(f_res_est, text="Agregue cargas verticales y calcule para verificar.", foreground='#555555')  # [V.1.3.1.1]
        self.lbl_estado_est.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky='w')  # [V.1.3.1.1] Ubica estado.

    def _agregar_carga_v(self, desc="Bloque", peso=50.0, brazo=2.0):  # [V.1.3.1.1] Agrega fila de carga vertical.
        row_frame = ttk.Frame(self.cargas_v_inner)  # [V.1.3.1.1] Contenedor de fila.
        row_frame.pack(fill='x', pady=2)  # [V.1.3.1.1] Empaqueta fila.

        var_sel = tk.BooleanVar(value=False)  # [V.1.3.1.1] Check selección.
        ttk.Checkbutton(row_frame, variable=var_sel).grid(row=0, column=0, padx=2)  # [V.1.3.1.1] Ubica check.

        var_desc = tk.StringVar(value=desc)  # [V.1.3.1.1] Descripción.
        ttk.Entry(row_frame, textvariable=var_desc, width=25).grid(row=0, column=1, padx=2)  # [V.1.3.1.1] Ubica descripción.

        var_peso = tk.StringVar(value=str(peso))  # [V.1.3.1.1] Peso.
        ent_peso = ttk.Entry(row_frame, textvariable=var_peso, width=15)  # [V.1.3.1.1] Entrada peso.
        ent_peso.grid(row=0, column=2, padx=2)  # [V.1.3.1.1] Ubica peso.

        var_brazo = tk.StringVar(value=str(brazo))  # [V.1.3.1.1] Brazo X.
        ent_brazo = ttk.Entry(row_frame, textvariable=var_brazo, width=20)  # [V.1.3.1.1] Entrada brazo.
        ent_brazo.grid(row=0, column=3, padx=2)  # [V.1.3.1.1] Ubica brazo.

        def _aplicar_math(evt, variable):  # [V.1.3.1.1] Evalúa fórmula al editar.
            variable.set(f"{self._eval_math(variable.get()):.3f}")  # [V.1.3.1.1] Actualiza valor.

        ent_peso.bind('<Return>', lambda e: _aplicar_math(e, var_peso))  # [V.1.3.1.1] Enter peso.
        ent_peso.bind('<FocusOut>', lambda e: _aplicar_math(e, var_peso))  # [V.1.3.1.1] FocusOut peso.
        ent_brazo.bind('<Return>', lambda e: _aplicar_math(e, var_brazo))  # [V.1.3.1.1] Enter brazo.
        ent_brazo.bind('<FocusOut>', lambda e: _aplicar_math(e, var_brazo))  # [V.1.3.1.1] FocusOut brazo.

        self.fuerzas_v_rows.append({'frame': row_frame, 'sel': var_sel, 'desc': var_desc, 'peso': var_peso, 'brazo': var_brazo})  # [V.1.3.1.1]

    def _autogenerar_bloques_muro(self):  # [V.2.1.0] Calcula pesos y brazos X desde la geometría configurada del muro.
        from estabilidad import generar_bloques_geometria_muro  # [V.2.1.0]
        fl, fF = self.map_L[self.uni_L.get()], self.map_F[self.uni_F.get()]  # [V.2.1.0]
        fpe = self.map_Gamma[self.uni_Gamma.get()]  # [V.2.1.0]
        h_si = self._float(self.altura) * fl  # [V.2.1.0]
        bp_si = self._float(self.b_puntera) * fl  # [V.2.1.0]
        ec_si = self._float(self.e_pantalla) * fl  # [V.2.1.0]
        eb_si = self._float(self.b_base) * fl  # [V.2.1.0]
        bt_si = self._float(self.b_talon) * fl  # [V.2.1.0]
        hz_si = self._float(self.h_zapata) * fl  # [V.2.1.0]
        hd_si = self._float(self.h_dentellon) * fl  # [V.2.1.0]
        bd_si = self._float(self.b_dentellon) * fl  # [V.2.1.0]
        gamma_c_si = 24.0 * fpe  # [V.2.1.0] Concreto 24 kN/m³ en SI.
        gamma_s_si = 18.0 * fpe  # [V.2.1.0] Suelo de relleno de referencia.
        for item_id in self.tabla_e.get_children():  # [V.2.1.0] Usa γ del primer estrato si existe.
            vals = self.tabla_e.item(item_id, 'values')  # [V.2.1.0]
            if len(vals) > 2:  # [V.2.1.0]
                gamma_s_si = self._eval_math(vals[2]) * fpe  # [V.2.1.0]
                break  # [V.2.1.0]
        bloques_si = generar_bloques_geometria_muro(
            h_si, bp_si, ec_si, eb_si, bt_si, hz_si, gamma_c_si, gamma_s_si, hd_si, bd_si
        )  # [V.2.1.0]
        for r in list(self.fuerzas_v_rows):  # [V.2.1.0] Limpia bloques anteriores.
            r['frame'].destroy()  # [V.2.1.0]
        self.fuerzas_v_rows.clear()  # [V.2.1.0]
        for bq in bloques_si:  # [V.2.1.0] Inserta bloques convertidos a unidades activas.
            peso_ui = bq.peso / (fF / fl)  # [V.2.1.0]
            brazo_ui = bq.brazo_x / fl  # [V.2.1.0]
            self._agregar_carga_v(desc=bq.nombre, peso=round(peso_ui, 3), brazo=round(brazo_ui, 3))  # [V.2.1.0]

    def _eliminar_carga_v(self):  # [V.1.3.1.1] Elimina cargas verticales marcadas.
        for r in list(self.fuerzas_v_rows):  # [V.1.3.1.1] Copia lista.
            if r['sel'].get():  # [V.1.3.1.1] Borra si está marcada.
                r['frame'].destroy()  # [V.1.3.1.1] Destruye fila.
                self.fuerzas_v_rows.remove(r)  # [V.1.3.1.1] Quita fila.

    def _salida(self):  # [V.1.3.1.1] Construye pestaña de Resultados con selector de grieta en tiempo real.
        arriba = ttk.Frame(self.salida)  # [V.1.3.1.1] Barra superior de resumen y controles.
        arriba.pack(side='top', fill='x')  # [V.1.3.1.1] Empaqueta arriba.
        self.resumen = ttk.Label(arriba, text='Calcula el caso para ver resultados.', style='Head.TLabel')  # [V.1.3.1.1]
        self.resumen.pack(side='left')  # [V.1.3.1.1] Ubica resumen.

        controles_res = ttk.Frame(self.salida)  # [V.1.3.1.1] Segunda fila de controles en Resultados.
        controles_res.pack(side='top', fill='x', pady=(6, 2))  # [V.1.3.1.1] Empaqueta fila de controles.

        ttk.Label(controles_res, text="Unidad salida:").pack(side='left', padx=(0, 3))  # [V.1.3.1.1] Etiqueta unidad presión.
        self.cb_unidad_res = ttk.Combobox(controles_res, values=['Misma que entrada'] + list(self.map_P.keys()), state='readonly', width=15)  # [V.1.3.1.1]
        self.cb_unidad_res.set('Misma que entrada')  # [V.1.3.1.1] Valor por defecto.
        self.cb_unidad_res.pack(side='left', padx=(0, 10))  # [V.1.3.1.1] Ubica combo unidad.
        self.cb_unidad_res.bind('<<ComboboxSelected>>', lambda e: self._actualizar_resultados_por_unidad())  # [V.1.3.1.1]

        self.lbl_vista_grieta = ttk.Label(controles_res, text="Grieta:")  # [V.1.3.1.3] Etiqueta del selector de grieta.
        self.vista_grieta = tk.StringVar(value='Sin grieta (base)')  # [V.1.3.1.3] Vista base por defecto.
        self.cb_vista_grieta = ttk.Combobox(
            controles_res,
            textvariable=self.vista_grieta,
            values=['Sin grieta (base)', 'Con grieta (tracción anulada)', 'Con grieta + agua en grieta zc'],
            state='readonly',
            width=29
        )  # [V.1.3.1.3] Combo de opciones de grieta.
        self.cb_vista_grieta.bind('<<ComboboxSelected>>', lambda e: self._cambiar_vista_grieta())  # [V.1.3.1.3]

        ttk.Button(controles_res, text='Ver Resolución Paso a Paso', command=self._ver_paso_a_paso).pack(side='right')  # [V.1.3.1.1]

        self.componentes = ttk.Treeview(self.salida, columns=['Componente', 'P', 'y base'], show='headings', height=8)  # [V.1.3.1.1]
        self.componentes.heading('Componente', text='Área Desglosada')  # [V.1.3.1.1]
        self.componentes.heading('P', text='Fuerza P')  # [V.1.3.1.1]
        self.componentes.heading('y base', text='Brazo y')  # [V.1.3.1.1]
        self.componentes.column('Componente', width=220, anchor='w')  # [V.1.3.1.1]
        self.componentes.column('P', width=120, anchor='center')  # [V.1.3.1.1]
        self.componentes.column('y base', width=120, anchor='center')  # [V.1.3.1.1]
        self.componentes.pack(side='top', fill='x', pady=8)  # [V.1.3.1.1]

        self.nota = ttk.Label(self.salida, text='', wraplength=680)  # [V.1.3.1.1]
        self.nota.pack(side='bottom', fill='x', pady=6)  # [V.1.3.1.1]

        frame_tabla = ttk.Frame(self.salida)  # [V.1.3.1.1]
        frame_tabla.pack(side='top', fill='both', expand=True)  # [V.1.3.1.1]
        self.tabla_r = ttk.Treeview(frame_tabla, columns=['z', 'Estrato', 'σ′v', 'K', 'Suelo', 'Agua', 'Carga', 'Sismo', 'Total'], show='headings')  # [V.1.3.1.1]
        for c in self.tabla_r['columns']:  # [V.1.3.1.1]
            self.tabla_r.heading(c, text=c)  # [V.1.3.1.1]
            self.tabla_r.column(c, width=82, anchor='center')  # [V.1.3.1.1]
        s = ttk.Scrollbar(frame_tabla, orient='vertical', command=self.tabla_r.yview)  # [V.1.3.1.1]
        self.tabla_r.configure(yscroll=s.set)  # [V.1.3.1.1]
        self.tabla_r.pack(side='left', fill='both', expand=True)  # [V.1.3.1.1]
        s.pack(side='right', fill='y')  # [V.1.3.1.1]

    def _actualizar_visibilidad_grieta(self):  # [V.1.3.1.3] Muestra selector de Grieta solo si condición es 'activa' y c' > 0.
        if not hasattr(self, 'cb_vista_grieta') or not hasattr(self, 'lbl_vista_grieta'):  # [V.1.3.1.3]
            return  # [V.1.3.1.3]
        aplica_grieta = False  # [V.1.3.1.3]
        if self.resultado_base is not None:  # [V.1.3.1.3]
            caso_act = self.resultado_base.caso  # [V.1.3.1.3]
            hay_cohesion = any(est.cohesion > 1e-9 for est in caso_act.estratos)  # [V.1.3.1.3]
            aplica_grieta = (caso_act.condicion == 'activa' and hay_cohesion)  # [V.1.3.1.3]
        if aplica_grieta:  # [V.1.3.1.3]
            if not self.lbl_vista_grieta.winfo_ismapped():  # [V.1.3.1.3]
                self.lbl_vista_grieta.pack(side='left', padx=(0, 3))  # [V.1.3.1.3]
            if not self.cb_vista_grieta.winfo_ismapped():  # [V.1.3.1.3]
                self.cb_vista_grieta.pack(side='left')  # [V.1.3.1.3]
        else:  # [V.1.3.1.3]
            self.vista_grieta.set('Sin grieta (base)')  # [V.1.3.1.3]
            if self.cb_vista_grieta.winfo_ismapped():  # [V.1.3.1.3]
                self.cb_vista_grieta.pack_forget()  # [V.1.3.1.3]
            if self.lbl_vista_grieta.winfo_ismapped():  # [V.1.3.1.3]
                self.lbl_vista_grieta.pack_forget()  # [V.1.3.1.3]

    def _cambiar_vista_grieta(self):  # [V.1.3.1.2] Calcula y muestra el escenario de grieta elegido directamente en Resultados.
        if self.resultado_base is None:  # [V.1.3.1.2]
            return  # [V.1.3.1.2]
        from dataclasses import replace  # [V.1.3.1.2]
        modo = self.vista_grieta.get()  # [V.1.3.1.2]
        if modo == 'Sin grieta (base)':  # [V.1.3.1.2]
            self.resultado = self.resultado_base  # [V.1.3.1.2]
        elif modo == 'Con grieta (tracción anulada)':  # [V.1.3.1.2]
            caso_g = replace(self.resultado_base.caso, ignorar_grieta=False, agua_en_grieta=False)  # [V.1.3.1.2]
            self.resultado = resolver(caso_g)  # [V.1.3.1.2]
        else:  # [V.1.3.1.2]
            caso_gw = replace(self.resultado_base.caso, ignorar_grieta=False, agua_en_grieta=True)  # [V.1.3.1.2]
            self.resultado = resolver(caso_gw)  # [V.1.3.1.2]

        c = self.resultado.componentes  # [V.1.3.1.2]
        v_suelo = abs(c['Suelo'][0]) > 1e-5  # [V.1.3.1.2]
        self.vis_suelo.set(v_suelo)  # [V.1.3.1.2]
        self.chk_suelo.configure(state='normal' if v_suelo else 'disabled')  # [V.1.3.1.2]
        v_agua = abs(c['Agua'][0]) > 1e-5  # [V.1.3.1.2]
        self.vis_agua.set(v_agua)  # [V.1.3.1.2]
        self.chk_agua.configure(state='normal' if v_agua else 'disabled')  # [V.1.3.1.2]
        self.nota.configure(text='\n'.join(self.resultado.notas))  # [V.1.3.1.2]
        self._actualizar_resultados_por_unidad()  # [V.1.3.1.2]

    def _config_unidades(self):  # [V.1.3.1.1] Ventana modal para elegir unidades de entrada.
        dlg = tk.Toplevel(self)  # [V.1.3.1.1]
        dlg.title("Unidades de Entrada")  # [V.1.3.1.1]
        dlg.geometry("380x380")  # [V.1.3.1.1]
        dlg.transient(self)  # [V.1.3.1.1]
        dlg.grab_set()  # [V.1.3.1.1]

        ttk.Label(dlg, text="1. Longitud:", font=('Segoe UI', 9, 'bold')).pack(pady=(10, 2))  # [V.1.3.1.1]
        cb_L = ttk.Combobox(dlg, textvariable=self.uni_L, values=list(self.map_L.keys()), state='readonly')  # [V.1.3.1.1]
        cb_L.pack()  # [V.1.3.1.1]

        ttk.Label(dlg, text="2. Fuerza:", font=('Segoe UI', 9, 'bold')).pack(pady=(10, 2))  # [V.1.3.1.1]
        cb_F = ttk.Combobox(dlg, textvariable=self.uni_F, values=list(self.map_F.keys()), state='readonly')  # [V.1.3.1.1]
        cb_F.pack()  # [V.1.3.1.1]

        ttk.Label(dlg, text="3. Presión / Esfuerzo (c', q, gráfica):", font=('Segoe UI', 9, 'bold')).pack(pady=(10, 2))  # [V.1.3.1.1]
        cb_P = ttk.Combobox(dlg, textvariable=self.uni_P, values=list(self.map_P.keys()), state='readonly')  # [V.1.3.1.1]
        cb_P.pack()  # [V.1.3.1.1]

        ttk.Label(dlg, text="4. Peso Específico (γ):", font=('Segoe UI', 9, 'bold')).pack(pady=(10, 2))  # [V.1.3.1.1]
        cb_Gamma = ttk.Combobox(dlg, textvariable=self.uni_Gamma, values=list(self.map_Gamma.keys()), state='readonly')  # [V.1.3.1.1]
        cb_Gamma.pack()  # [V.1.3.1.1]

        def _sugerir_unidades(event):  # [V.1.3.1.1]
            L, F = self.uni_L.get(), self.uni_F.get()  # [V.1.3.1.1]
            p_sug, g_sug = f"{F}/{L}²", f"{F}/{L}³"  # [V.1.3.1.1]
            if p_sug == "kN/m²": p_sug = "kPa"  # [V.1.3.1.1]
            elif p_sug == "MN/m²": p_sug = "MPa"  # [V.1.3.1.1]
            elif p_sug == "N/m²": p_sug = "Pa"  # [V.1.3.1.1]
            if p_sug in self.map_P: self.uni_P.set(p_sug)  # [V.1.3.1.1]
            if g_sug in self.map_Gamma: self.uni_Gamma.set(g_sug)  # [V.1.3.1.1]

        cb_L.bind('<<ComboboxSelected>>', _sugerir_unidades)  # [V.1.3.1.1]
        cb_F.bind('<<ComboboxSelected>>', _sugerir_unidades)  # [V.1.3.1.1]

        def guardar():  # [V.1.3.1.1]
            fpe = self.map_Gamma[self.uni_Gamma.get()]  # [V.1.3.1.1]
            self.gamma_agua.set(f"{9.80665 / fpe:.4f}".rstrip('0').rstrip('.'))  # [V.1.3.1.1]
            self._actualizar_textos_unidades()  # [V.1.3.1.1]
            dlg.destroy()  # [V.1.3.1.1]

        ttk.Button(dlg, text="Aplicar y actualizar tablas", command=guardar).pack(pady=20)  # [V.1.3.1.1]

    def _actualizar_textos_unidades(self):  # [V.2.3.4] Actualiza etiquetas de unidades y conserva visibilidad de campos.
        L, F = self.uni_L.get(), self.uni_F.get()  # [V.1.3.1.1]
        P, Gamma = self.uni_P.get(), self.uni_Gamma.get()  # [V.1.3.1.1]

        self.lbl_unidades_sub.config(text=f'Sistema Activo: L [{L}] | F [{F}] | Esf. [{P}] | γ [{Gamma}]')  # [V.1.3.1.1]
        self.lbl_b.config(text=f'Ancho base pantalla ({L})')  # [V.2.3.4]
        self.lbl_e.config(text=f'Espesor corona ({L})')  # [V.2.3.4]
        self.lbl_punt.config(text=f'Puntera frente ({L})')  # [V.2.3.4]
        self.lbl_tal.config(text=f'Talón relleno ({L})')  # [V.2.3.4]
        self.lbl_hzap.config(text=f'Peralte zapata ({L})')  # [V.2.3.4]
        self.lbl_hdent.config(text=f'Dentellón alto ({L})')  # [V.2.3.4]
        self.lbl_bdent.config(text=f'Dentellón ancho ({L})')  # [V.2.3.4]
        self.lbl_altura.config(text=f'Altura total H ({L})')  # [V.1.3.1.1]
        self.lbl_nf.config(text=f'NF ({L})')  # [V.1.3.1.1]
        self.lbl_g_agua.config(text=f'γagua ({Gamma})')  # [V.1.3.1.1]

        self.tabla_e.heading('h', text=f'h ({L})')  # [V.1.3.1.1]
        self.tabla_e.heading('γ', text=f'γ ({Gamma})')  # [V.1.3.1.1]
        self.tabla_e.heading('γsat', text=f'γsat ({Gamma})')  # [V.1.3.1.1]
        self.tabla_e.heading('c′', text=f'c′ ({P})')  # [V.1.3.1.1]

        if hasattr(self, 'lbl_col_a'):  # [V.1.3.1.1]
            self.lbl_col_a.config(text=f"a ({L})")  # [V.1.3.1.1]
            self.lbl_col_b.config(text=f"b ({L})")  # [V.1.3.1.1]

        self._toggle_campos_muro()  # [V.2.3.4]
        self._actualizar_resultados_por_unidad()  # [V.1.3.1.1]

    def _actualizar_resultados_por_unidad(self):  # [V.1.3.1.1] Actualiza tablas y gráfica de presiones.
        if not self.resultado:  # [V.1.3.1.1]
            return  # [V.1.3.1.1]
        r = self.resultado  # [V.1.3.1.1]

        L, F = self.uni_L.get(), self.uni_F.get()  # [V.1.3.1.1]
        fl, fF = self.map_L[L], self.map_F[F]  # [V.1.3.1.1]

        out_p_sel = self.cb_unidad_res.get()  # [V.1.3.1.1]
        if out_p_sel == 'Misma que entrada':  # [V.1.3.1.1]
            fp_out = self.map_P[self.uni_P.get()]  # [V.1.3.1.1]
            lbl_p = self.uni_P.get()  # [V.1.3.1.1]
        else:  # [V.1.3.1.1]
            fp_out = self.map_P[out_p_sel]  # [V.1.3.1.1]
            lbl_p = out_p_sel  # [V.1.3.1.1]

        lbl_F_L = f"{F}/{L}"  # [V.1.3.1.1]
        lbl_M = f"{F}·{L}/{L}"  # [V.1.3.1.1]

        scale_z = 1.0 / fl  # [V.1.3.1.1]
        scale_p = 1.0 / fp_out  # [V.1.3.1.1]
        scale_P_lineal = 1.0 / (fF / fl)  # [V.1.3.1.1]

        self.resumen.configure(
            text=f'E = {r.total * scale_P_lineal:.3f} {lbl_F_L}    |    M = {r.momento * (1.0 / fF):.3f} {lbl_M}    |    y = {r.y * scale_z:.3f} {L}'
        )  # [V.1.3.1.1]

        for item_id in self.componentes.get_children():  # [V.1.3.1.1]
            self.componentes.delete(item_id)  # [V.1.3.1.1]
        self.componentes.heading('P', text=f'Fuerza P ({lbl_F_L})')  # [V.1.3.1.1]
        self.componentes.heading('y base', text=f'Brazo y ({L})')  # [V.1.3.1.1]

        for d in r.detalles:  # [V.1.3.1.1]
            if abs(d.fuerza * scale_P_lineal) > 0.005:  # [V.1.3.1.1]
                F_val = d.fuerza * scale_P_lineal  # [V.1.3.1.1]
                y_val = d.y_base * scale_z  # [V.1.3.1.1]
                self.componentes.insert('', 'end', values=[f" ({d.id}) {d.componente} ({d.forma})", f'{F_val:.3f}', f'{y_val:.3f}'])  # [V.1.3.1.1]

        self.componentes.insert('', 'end', values=['---------------------------------------', '---------', '---------'])  # [V.1.3.1.1]

        for nombre, vals in [*r.componentes.items(), ('GRAN TOTAL', (r.total, r.momento, r.y))]:  # [V.1.3.1.1]
            if abs(vals[0] * scale_P_lineal) > 0.005:  # [V.1.3.1.1]
                self.componentes.insert('', 'end', values=[f"∑ {nombre.upper()}", f'{vals[0] * scale_P_lineal:.3f}', f'{vals[2] * scale_z:.3f}'])  # [V.1.3.1.1]

        if getattr(r, 'comparativa_sismo', None):  # [V.1.3.1.1]
            self.componentes.insert('', 'end', values=['=== COMPARATIVA SÍSMICA ===', '---------', '---------'])  # [V.1.3.1.1]
            for m_nom, m_vals in r.comparativa_sismo.items():  # [V.1.3.1.1]
                self.componentes.insert('', 'end', values=[f" {m_nom} (K={m_vals[0]:.3f})", f"{m_vals[1] * scale_P_lineal:.3f}", f"{m_vals[3] * scale_z:.3f}"])  # [V.1.3.1.1]

        for item_id in self.tabla_r.get_children():  # [V.1.3.1.1]
            self.tabla_r.delete(item_id)  # [V.1.3.1.1]
        self.tabla_r.heading('z', text=f'z ({L})')  # [V.1.3.1.1]
        self.tabla_r.heading('σ′v', text=f'σ′v ({lbl_p})')  # [V.1.3.1.1]
        self.tabla_r.heading('Suelo', text=f'Suelo ({lbl_p})')  # [V.1.3.1.1]
        self.tabla_r.heading('Agua', text=f'Agua ({lbl_p})')  # [V.1.3.1.1]
        self.tabla_r.heading('Carga', text=f'Carga ({lbl_p})')  # [V.1.3.1.1]
        self.tabla_r.heading('Sismo', text=f'Sismo ({lbl_p})')  # [V.1.3.1.1]
        self.tabla_r.heading('Total', text=f'Total ({lbl_p})')  # [V.1.3.1.1]

        paso = max(1, len(r.filas) // 500)  # [V.1.3.1.1]
        for a in r.filas[::paso]:  # [V.1.3.1.1]
            self.tabla_r.insert('', 'end', values=[  # [V.1.3.1.1]
                f'{a.z * scale_z:.2f}', a.estrato,  # [V.1.3.1.1]
                f'{a.sigma_v * scale_p:.2f}', f'{a.k:.3f}',  # [V.1.3.1.1]
                f'{a.suelo * scale_p:.2f}', f'{a.agua * scale_p:.2f}',  # [V.1.3.1.1]
                f'{a.carga * scale_p:.2f}', f'{a.sismo * scale_p:.2f}', f'{a.total * scale_p:.2f}'  # [V.1.3.1.1]
            ])  # [V.1.3.1.1]

        visibles = {  # [V.1.3.1.1]
            'Suelo': self.vis_suelo.get(),  # [V.1.3.1.1]
            'Agua': self.vis_agua.get(),  # [V.1.3.1.1]
            'Sobrecarga': self.vis_carga.get(),  # [V.1.3.1.1]
            'Sismo': self.vis_sismo.get(),  # [V.1.3.1.1]
            'Vectores': self.vis_vectores.get()  # [V.1.3.1.1]
        }  # [V.1.3.1.1]
        if hasattr(self, 'ax_resul') and self.ax_resul:  # [V.1.3.1.1]
            renderizar_presiones(self.ax_resul, r, scale_z, scale_p, lbl_p, L, scale_P_lineal, lbl_F_L, visibles)  # [V.1.3.1.1]
            self.canvas_resul.draw()  # [V.2.3.3]

    def _actualizar_grafico_muro(self, *args):  # [V.2.3.7] Dibuja perfil geométrico del muro y estratos.
        if not hasattr(self, 'canvas_perfil') or self.canvas_perfil is None:  # [V.1.3.1.1]
            return  # [V.1.3.1.1]
        try:  # [V.1.3.1.1]
            beta_val = self._float(self.beta)  # [V.1.3.1.1]
            if self.modo_muro.get() == 'Genérico' and self.tipo_muro.get() == 'Trapezoidal' and beta_val >= 90:  # [V.2.3.7]
                def corregir_angulo():  # [V.1.3.1.1]
                    self.beta.set('89')  # [V.1.3.1.1]
                    messagebox.showwarning("Dato inválido", "El ángulo β para muro trapezoidal debe ser < 90°.")  # [V.1.3.1.1]
                self.after_idle(corregir_angulo)  # [V.1.3.1.1]
                return  # [V.1.3.1.1]

            estratos = []  # [V.1.3.1.1]
            for item_id in self.tabla_e.get_children():  # [V.1.3.1.1]
                vals = self.tabla_e.item(item_id, 'values')  # [V.1.3.1.1]
                estratos.append(Estrato(  # [V.1.3.1.1]
                    self._eval_math(vals[1]), self._eval_math(vals[2]), self._eval_math(vals[3]),  # [V.1.3.1.1]
                    self._eval_math(vals[4]), self._eval_math(vals[5]), self._eval_math(vals[6]),  # [V.1.3.1.1]
                    self._eval_math(vals[7]) if len(vals) > 7 else 1.0,  # [V.1.3.1.1]
                    str(vals[8]) if len(vals) > 8 else "Arena media"  # [V.1.3.1.1]
                ))  # [V.1.3.1.1]

            cargas_data = []  # [V.1.3.1.1]
            for r in self.cargas_rows:  # [V.1.3.1.1]
                cargas_data.append((r['tipo'].get(), self._eval_math(r['mag'].get()), self._eval_math(r['a'].get()), self._eval_math(r['b'].get())))  # [V.1.3.1.1]

            panes = [str(p) for p in self.top_pw_h.panes()]  # [V.1.3.1.1]
            if self.resultado is None:  # [V.1.3.1.1]
                if str(self.frame_graf_resul) in panes:  # [V.1.3.1.1]
                    self.top_pw_h.forget(self.frame_graf_resul)  # [V.1.3.1.1]
            else:  # [V.1.3.1.1]
                if str(self.frame_graf_resul) not in panes:  # [V.1.3.1.1]
                    self.top_pw_h.add(self.frame_graf_resul, weight=1)  # [V.1.3.1.1]
                    self.update_idletasks()  # [V.1.3.1.1]
                    self.top_pw_h.sashpos(0, int(self.top_pw_h.winfo_width() * 0.55))  # [V.1.3.1.1]

            renderizar_perfil(
                self.ax_perfil, self._float(self.altura), estratos, cargas_data,
                self._float(self.nf) if self.agua.get() else None, self._float(self.alpha), beta_val,
                self.tipo_muro.get(), self.modo_muro.get(), self._float(self.b_base),
                self._float(self.e_pantalla), self.uni_L.get(),
                b_puntera=self._float(self.b_puntera), b_talon=self._float(self.b_talon),
                h_zapata=self._float(self.h_zapata), e_corona=self._float(self.e_pantalla),
                h_dentellon=self._float(self.h_dentellon), b_dentellon=self._float(self.b_dentellon),
                relleno_a_la_izquierda=(self.orientacion_relleno.get() == 'Izquierda')
            )  # [V.2.3.7]
            self.canvas_perfil.draw()  # [V.2.3.3]

            if self.resultado is not None:  # [V.1.3.1.1]
                self._actualizar_resultados_por_unidad()  # [V.1.3.1.1]
        except Exception as exc_g:  # [V.2.3.2]
            print(f"[Aviso gráfico perfil] {exc_g}")  # [V.2.3.2]

    def _calcular(self):  # [V.1.3.1.1] Resuelve empujes laterales (y estabilidad si está activada).
        try:  # [V.1.3.1.1]
            fl, fF = self.map_L[self.uni_L.get()], self.map_F[self.uni_F.get()]  # [V.1.3.1.1]
            fp = self.map_P[self.uni_P.get()]  # [V.1.3.1.1]
            fpe = self.map_Gamma[self.uni_Gamma.get()]  # [V.1.3.1.1]

            estratos_si = []  # [V.1.3.1.1]
            for item_id in self.tabla_e.get_children():  # [V.1.3.1.1]
                v = self.tabla_e.item(item_id, 'values')  # [V.1.3.1.1]
                estratos_si.append(Estrato(  # [V.1.3.1.1]
                    self._eval_math(v[1]) * fl, self._eval_math(v[2]) * fpe, self._eval_math(v[3]) * fpe,  # [V.1.3.1.1]
                    self._eval_math(v[4]), self._eval_math(v[5]) * fp, self._eval_math(v[6]),  # [V.1.3.1.1]
                    self._eval_math(v[7]) if len(v) > 7 else 1.0,  # [V.1.3.1.1]
                    str(v[8]) if len(v) > 8 else "Arena media"  # [V.1.3.1.1]
                ))  # [V.1.3.1.1]

            if not estratos_si:  # [V.2.3.2]
                h_def = max(0.5, self._float(self.altura))  # [V.2.3.2]
                estratos_si.append(Estrato(h_def, 18.0 * fpe, 20.0 * fpe, 30.0, 0.0, 0.0, 1.0, "Arena media"))  # [V.2.3.2]

            cargas_si = []  # [V.1.3.1.1]
            for r in self.cargas_rows:  # [V.1.3.1.1]
                tipo, mag = r['tipo'].get(), self._eval_math(r['mag'].get())  # [V.1.3.1.1]
                if tipo in ['uniforme', 'franja']:  # [V.1.3.1.1]
                    mag_si = mag * fp  # [V.1.3.1.1]
                elif tipo == 'lineal':  # [V.1.3.1.1]
                    mag_si = mag * (fF / fl)  # [V.1.3.1.1]
                else:  # [V.1.3.1.1]
                    mag_si = mag * fF  # [V.1.3.1.1]
                cargas_si.append(Carga(tipo, mag_si, self._eval_math(r['a'].get()) * fl, self._eval_math(r['b'].get()) * fl))  # [V.1.3.1.1]

            metodo_limpio = 'Jaky' if self.cond.get() == 'reposo' else self.metodo.get()  # [V.1.3.1.1]
            caso_si = Caso(  # [V.1.3.1.2]
                self._float(self.altura) * fl, estratos_si, self.cond.get(), metodo_limpio,  # [V.1.3.1.2]
                self._float(self.nf) * fl if self.agua.get() else None, self._float(self.gamma_agua) * fpe,  # [V.1.3.1.2]
                self._float(self.alpha), self._float(self.beta), self._float(self.kh), self._float(self.kv), cargas_si,  # [V.1.3.1.2]
                ignorar_grieta=True, agua_en_grieta=False,  # [V.1.3.1.2]
                ponderar_reposo=0.0  # [V.1.3.1.4]
            )  # [V.1.3.1.2]

            self.resultado_base = resolver(caso_si)  # [V.1.3.1.2]
            self.resultado_grieta_alt = None  # [V.1.3.1.2]
            self.vista_grieta.set('Sin grieta (base)')  # [V.1.3.1.3]
            self.resultado = self.resultado_base  # [V.1.3.1.3]
            self._actualizar_visibilidad_grieta()  # [V.1.3.1.3]

            c = self.resultado.componentes  # [V.1.3.1.1]
            v_suelo = abs(c['Suelo'][0]) > 1e-5  # [V.1.3.1.1]
            self.vis_suelo.set(v_suelo)  # [V.1.3.1.1]
            self.chk_suelo.configure(state='normal' if v_suelo else 'disabled')  # [V.1.3.1.1]
            v_agua = abs(c['Agua'][0]) > 1e-5  # [V.1.3.1.1]
            self.vis_agua.set(v_agua)  # [V.1.3.1.1]
            self.chk_agua.configure(state='normal' if v_agua else 'disabled')  # [V.1.3.1.1]
            v_carga = abs(c['Sobrecarga'][0]) > 1e-5  # [V.1.3.1.1]
            self.vis_carga.set(v_carga)  # [V.1.3.1.1]
            self.chk_carga.configure(state='normal' if v_carga else 'disabled')  # [V.1.3.1.1]
            v_sismo = abs(c['Incremento sísmico'][0]) > 1e-5  # [V.1.3.1.1]
            self.vis_sismo.set(v_sismo)  # [V.1.3.1.1]
            self.chk_sismo.configure(state='normal' if v_sismo else 'disabled')  # [V.1.3.1.1]
            self.vis_vectores.set(True)  # [V.1.3.1.1]
            self.chk_vectores.configure(state='normal')  # [V.1.3.1.1]
        except Exception as exc:  # [V.1.3.1.1]
            return messagebox.showerror('Revisar los datos', str(exc))  # [V.1.3.1.1]

        if self.incluir_estabilidad.get():  # [V.1.3.1.1]
            try:  # [V.1.3.1.1]
                from estabilidad import evaluar_estabilidad  # [V.1.3.1.1]
                from modelos import CargaVertical, SueloCimentacion  # [V.1.3.1.1]

                suelo_base = SueloCimentacion(  # [V.1.3.1.1]
                    phi_base=self._float(self.phi_base),  # [V.1.3.1.1]
                    c_base=self._float(self.c_base),  # [V.1.3.1.1]
                    k1=self._float(self.k1_base),  # [V.1.3.1.1]
                    k2=self._float(self.k2_base)  # [V.1.3.1.1]
                )  # [V.1.3.1.1]

                fuerzas_verticales = []  # [V.1.3.1.1]
                for r in self.fuerzas_v_rows:  # [V.1.3.1.1]
                    f_peso = self._eval_math(r['peso'].get()) * (fF / fl)  # [V.1.3.1.1]
                    f_brazo = self._eval_math(r['brazo'].get()) * fl  # [V.1.3.1.1]
                    if f_peso > 0:  # [V.1.3.1.1]
                        fuerzas_verticales.append(CargaVertical(r['desc'].get(), f_peso, f_brazo))  # [V.1.3.1.1]

                if fuerzas_verticales:  # [V.1.3.1.1]
                    b_zap_auto = self._float(self.b_puntera) + self._float(self.b_base) + self._float(self.b_talon)  # [V.2.1.0]
                    b_zap_si = (b_zap_auto if b_zap_auto > 0.1 else max(0.5, self._float(self.b_base))) * fl  # [V.2.3.1]
                    res_est = evaluar_estabilidad(  # [V.2.1.0]
                        empuje_horizontal=self.resultado.total,  # [V.2.1.0]
                        momento_empuje=self.resultado.momento,  # [V.2.1.0]
                        fuerzas_verticales=fuerzas_verticales,  # [V.2.1.0]
                        ancho_base=b_zap_si,  # [V.2.1.0]
                        suelo_base=suelo_base,  # [V.2.1.0]
                        incluir_pasivo=self.incluir_pasivo_desliz.get(),  # [V.2.1.0]
                        empuje_pasivo_base=self._float(self.pp_desliz_val) * (fF / fl),  # [V.2.1.0]
                        profundidad_desplante=self._float(self.df_base) * fl,  # [V.2.1.0]
                        fs_min_volteo=max(1.0, self._float(self.fs_min_v)),  # [V.2.1.0]
                        fs_min_desliz=max(1.0, self._float(self.fs_min_d)),  # [V.2.1.0]
                        fs_min_capacidad=max(1.0, self._float(self.fs_min_c))  # [V.2.1.0]
                    )  # [V.2.1.0]

                    self.lbl_fs_volteo.config(text=f"FS Volteo: {res_est['fs_volteo']:.2f}", foreground='green' if res_est['fs_volteo'] >= 1.5 else 'red')  # [V.1.3.1.1]
                    self.lbl_fs_desliz.config(text=f"FS Deslizamiento: {res_est['fs_deslizamiento']:.2f}", foreground='green' if res_est['fs_deslizamiento'] >= 1.5 else 'red')  # [V.1.3.1.1]
                    qmax_ui = res_est['q_max'] * (1.0 / fp)  # [V.1.3.1.1]
                    qmin_ui = res_est['q_min'] * (1.0 / fp)  # [V.1.3.1.1]
                    self.lbl_qmax.config(text=f"q_max (Punta): {qmax_ui:.2f} {self.uni_P.get()}")  # [V.1.3.1.1]
                    self.lbl_qmin.config(text=f"q_min (Talón): {qmin_ui:.2f} {self.uni_P.get()}")  # [V.1.3.1.1]
                    color_estado = 'green' if 'Conforme' in res_est['estado'] else 'red'  # [V.1.3.1.1]
                    self.lbl_estado_est.config(text=f"Estado: {res_est['estado']}", foreground=color_estado)  # [V.1.3.1.1]
                    self.resultado_estabilidad = res_est  # [V.1.3.1.1]
                else:  # [V.1.3.1.1]
                    self.lbl_estado_est.config(text="⚠️ Agregue los bloques de peso del muro en la tabla para evaluar la estabilidad.", foreground='#cc8800')  # [V.1.3.1.1]
                    self.resultado_estabilidad = None  # [V.1.3.1.1]
            except ImportError:  # [V.1.3.1.1]
                self.lbl_estado_est.config(text="⚠️ Error: Falta archivo 'estabilidad.py'", foreground='red')  # [V.1.3.1.1]
            except Exception as e:  # [V.1.3.1.1]
                self.lbl_estado_est.config(text=f"Error al calcular estabilidad: {str(e)}", foreground='red')  # [V.1.3.1.1]
        else:  # [V.1.3.1.1]
            self.resultado_estabilidad = None  # [V.1.3.1.1]

        panes = [str(p) for p in self.top_pw_h.panes()]  # [V.1.3.1.1]
        if str(self.frame_graf_resul) not in panes:  # [V.1.3.1.1]
            self.top_pw_h.add(self.frame_graf_resul, weight=1)  # [V.1.3.1.1]
            self.update_idletasks()  # [V.1.3.1.1]
            self.top_pw_h.sashpos(0, int(self.top_pw_h.winfo_width() * 0.55))  # [V.1.3.1.1]

        self.nota.configure(text='\n'.join(self.resultado.notas))  # [V.1.3.1.1]
        self.tabs.select(self.salida)  # [V.1.3.1.1]
        self.btn_exportar.configure(state='normal')  # [V.1.3.1.1]
        self._actualizar_grafico_muro()  # [V.1.3.1.1]

    def _exportar(self):  # [V.1.3.1.1] Exporta CSV y Memoria de Cálculo PDF.
        if self.resultado is None:  # [V.1.3.1.1]
            return messagebox.showinfo('Aviso', 'Calcule primero.')  # [V.1.3.1.1]
        path = filedialog.asksaveasfilename(title='Nombre base para CSV y PDF', defaultextension='.csv', filetypes=[('CSV', '*.csv')])  # [V.1.3.1.1]
        if path:  # [V.1.3.1.1]
            try:  # [V.1.3.1.1]
                L, F = self.uni_L.get(), self.uni_F.get()  # [V.1.3.1.1]
                fl, fF = self.map_L[L], self.map_F[F]  # [V.1.3.1.1]

                out_p_sel = self.cb_unidad_res.get()  # [V.1.3.1.1]
                fp_out = self.map_P[self.uni_P.get()] if out_p_sel == 'Misma que entrada' else self.map_P[out_p_sel]  # [V.1.3.1.1]
                lbl_p = self.uni_P.get() if out_p_sel == 'Misma que entrada' else out_p_sel  # [V.1.3.1.1]

                scale_z = 1.0 / fl  # [V.1.3.1.1]
                scale_p = 1.0 / fp_out  # [V.1.3.1.1]
                scale_P_lineal = 1.0 / (fF / fl)  # [V.1.3.1.1]
                lbl_F_L = f"{F}/{L}"  # [V.1.3.1.1]

                scale_gamma = 1.0 / self.map_Gamma[self.uni_Gamma.get()]  # [V.1.3.1.1]
                lbl_gamma = self.uni_Gamma.get()  # [V.1.3.1.1]

                rutas_png = {}  # [V.1.3.1.1]
                png_main = path.replace('.csv', '.png')  # [V.1.3.1.1]
                self.fig_resul.savefig(png_main, dpi=200, bbox_inches='tight')  # [V.1.3.1.1]
                rutas_png['principal'] = png_main  # [V.1.3.1.1]

                c_res = self.resultado.componentes  # [V.1.3.1.1]
                capas = [  # [V.1.3.1.1]
                    ('Suelo', 'Suelo', c_res['Suelo'][0], 'Esfuerzos Analíticos - Aislado: Suelo'),  # [V.1.3.1.1]
                    ('Agua', 'Agua', c_res['Agua'][0], 'Esfuerzos Analíticos - Aislado: Agua'),  # [V.1.3.1.1]
                    ('Sobrecarga', 'Sobrecarga', c_res['Sobrecarga'][0], 'Esfuerzos Analíticos - Aislado: Sobrecargas'),  # [V.1.3.1.1]
                    ('Sismo', 'Incremento sísmico', c_res['Incremento sísmico'][0], 'Esfuerzos Analíticos - Aislado: Sismo')  # [V.1.3.1.1]
                ]  # [V.1.3.1.1]

                for clave_vis, clave_comp, magnitud, titulo in capas:  # [V.1.3.1.1]
                    if abs(magnitud * scale_P_lineal) > 1e-5:  # [V.1.3.1.1]
                        fig_tmp = Figure(figsize=(5, 4), dpi=200, tight_layout=True)  # [V.1.3.1.1]
                        FigureCanvasAgg(fig_tmp)  # [V.1.3.1.1]
                        ax_tmp = fig_tmp.add_subplot(111)  # [V.1.3.1.1]
                        vis_aislado = {'Suelo': False, 'Agua': False, 'Sobrecarga': False, 'Sismo': False, 'Vectores': True}  # [V.1.3.1.1]
                        vis_aislado[clave_vis] = True  # [V.1.3.1.1]
                        renderizar_presiones(ax_tmp, self.resultado, scale_z, scale_p, lbl_p, L, scale_P_lineal, lbl_F_L, vis_aislado, titulo)  # [V.1.3.1.1]
                        path_aislado = path.replace('.csv', f'_{clave_vis.lower()}.png')  # [V.1.3.1.1]
                        fig_tmp.savefig(path_aislado, bbox_inches='tight')  # [V.1.3.1.1]
                        rutas_png[clave_vis.lower()] = path_aislado  # [V.1.3.1.1]

                archivos = exportar(self.resultado, path, rutas_png, scale_z, scale_p, scale_gamma, L, lbl_p, lbl_gamma)  # [V.1.3.1.1]
                messagebox.showinfo('Reporte Generado', '\n'.join(map(str, archivos)))  # [V.1.3.1.1]
            except Exception as exc:  # [V.1.3.1.1]
                messagebox.showerror('Error al exportar', str(exc))  # [V.1.3.1.1]

    def _limpiar(self):  # [V.1.3.1.1] Restablece todos los campos a valores por defecto.
        self.tipo_muro.set('Rectangular')  # [V.1.3.1.1]
        if hasattr(self, 'orientacion_relleno'): self.orientacion_relleno.set('Derecha')  # [V.2.3.0]
        self.modo_muro.set('Genérico')  # [V.1.3.1.1]
        self._toggle_campos_muro()  # [V.1.3.1.1]
        for v, x in ((self.altura, 5.0), (self.beta, 90), (self.alpha, 0), (self.kh, 0), (self.kv, 0), (self.nf, 0), (self.b_base, 0.5), (self.e_pantalla, 0.4), (self.b_puntera, 0.5), (self.b_talon, 1.5), (self.h_zapata, 0.5), (self.h_dentellon, 0.0), (self.b_dentellon, 0.0)):  # [V.1.3.1.1]
            v.set(str(x))  # [V.1.3.1.1]
        self.incluir_estabilidad.set(False)  # [V.1.3.1.1]
        self._toggle_pestana_estabilidad()  # [V.1.3.1.1]
        if hasattr(self, 'vista_grieta'):  # [V.1.3.1.3]
            self.vista_grieta.set('Sin grieta (base)')  # [V.1.3.1.3]
            self._actualizar_visibilidad_grieta()  # [V.1.3.1.3]

        self.uni_L.set('m')  # [V.1.3.1.1]
        self.uni_F.set('kN')  # [V.1.3.1.1]
        self.uni_P.set('kPa')  # [V.1.3.1.1]
        self.uni_Gamma.set('kN/m³')  # [V.1.3.1.1]
        fpe = self.map_Gamma[self.uni_Gamma.get()]  # [V.1.3.1.1]
        self.gamma_agua.set(f"{9.80665 / fpe:.4f}".rstrip('0').rstrip('.'))  # [V.1.3.1.1]

        self.cond.set('activa')  # [V.1.3.1.1]
        self._cambio_condicion()  # [V.1.3.1.1]
        self.agua.set(False)  # [V.1.3.1.1]
        for item_id in self.tabla_e.get_children():  # [V.1.3.1.1]
            self.tabla_e.delete(item_id)  # [V.1.3.1.1]

        for r in list(self.cargas_rows):  # [V.1.3.1.1]
            r['frame'].destroy()  # [V.1.3.1.1]
        self.cargas_rows.clear()  # [V.1.3.1.1]
        self._refrescar_cabecera_cargas()  # [V.1.3.1.1]

        for r in list(self.fuerzas_v_rows):  # [V.1.3.1.1]
            r['frame'].destroy()  # [V.1.3.1.1]
        self.fuerzas_v_rows.clear()  # [V.1.3.1.1]

        if hasattr(self, 'phi_base'):  # [V.2.3.1]
            self.phi_base.set('30.0')  # [V.1.3.1.1]
            self.c_base.set('0.0')  # [V.1.3.1.1]
            self.k1_base.set('0.67')  # [V.1.3.1.1]
            self.k2_base.set('0.67')  # [V.1.3.1.1]
            self.lbl_fs_volteo.config(text="FS Volteo: ---", foreground='#1b365d')  # [V.1.3.1.1]
            self.lbl_fs_desliz.config(text="FS Deslizamiento: ---", foreground='#1b365d')  # [V.1.3.1.1]
            self.lbl_qmax.config(text="q_max (Punta): ---", foreground='#1b365d')  # [V.1.3.1.1]
            self.lbl_qmin.config(text="q_min (Talón): ---", foreground='#1b365d')  # [V.1.3.1.1]
            self.lbl_estado_est.config(text="Agregue cargas verticales y calcule para verificar.", foreground='#555555')  # [V.1.3.1.1]

        self.vis_suelo.set(True)  # [V.1.3.1.1]
        self.vis_agua.set(True)  # [V.1.3.1.1]
        self.vis_carga.set(True)  # [V.1.3.1.1]
        self.vis_sismo.set(True)  # [V.1.3.1.1]
        self.vis_vectores.set(True)  # [V.1.3.1.1]
        if hasattr(self, 'chk_suelo'):  # [V.1.3.1.1]
            self.chk_suelo.configure(state='normal')  # [V.1.3.1.1]
            self.chk_agua.configure(state='normal')  # [V.1.3.1.1]
            self.chk_carga.configure(state='normal')  # [V.1.3.1.1]
            self.chk_sismo.configure(state='normal')  # [V.1.3.1.1]
            self.chk_vectores.configure(state='normal')  # [V.1.3.1.1]

        self.last_carga_idx = None  # [V.1.3.1.1]
        if hasattr(self, 'btn_exportar'):  # [V.1.3.1.1]
            self.btn_exportar.configure(state='disabled')  # [V.1.3.1.1]
        self.resultado = None  # [V.1.3.1.1]
        self.resultado_base = None  # [V.1.3.1.1]
        self.resultado_grieta_alt = None  # [V.1.3.1.3]
        self.resultado_estabilidad = None  # [V.1.3.1.3]
        self._toggle_campos_muro()  # [V.2.3.4]
        self._recalcular_estratos()  # [V.1.3.1.1]
        self.tabs.select(self.general)  # [V.1.3.1.1]

    def _guardar_proyecto(self):  # [V.1.3.1.1] Guarda estado del proyecto en JSON.
        datos = {  # [V.1.3.1.1]
            "unidades": {"L": self.uni_L.get(), "F": self.uni_F.get(), "P": self.uni_P.get(), "Gamma": self.uni_Gamma.get(), "out_P": self.cb_unidad_res.get()},  # [V.1.3.1.1]
            "general": {  # [V.1.3.1.1]
                "tipo_muro": self.tipo_muro.get(), "modo_muro": self.modo_muro.get(),  # [V.1.3.1.1]
                "orientacion_relleno": self.orientacion_relleno.get(),  # [V.2.3.4]
                "b_base": self.b_base.get(), "e_pantalla": self.e_pantalla.get(),  # [V.1.3.1.1]
                "b_puntera": self.b_puntera.get(), "b_talon": self.b_talon.get(),  # [V.2.3.4]
                "h_zapata": self.h_zapata.get(), "h_dentellon": self.h_dentellon.get(), "b_dentellon": self.b_dentellon.get(),  # [V.2.3.4]
                "altura": self.altura.get(), "beta": self.beta.get(), "alpha": self.alpha.get(),  # [V.1.3.1.1]
                "cond": self.cond.get(), "metodo": self.metodo.get(),  # [V.1.3.1.1]
                "kh": self.kh.get(), "kv": self.kv.get(),  # [V.1.3.1.1]
                "incluir_estabilidad": self.incluir_estabilidad.get()  # [V.1.3.1.1]
            },  # [V.1.3.1.1]
            "agua": {"considerar": self.agua.get(), "nf": self.nf.get(), "gamma_agua": self.gamma_agua.get()},  # [V.1.3.1.1]
            "estratos": [self.tabla_e.item(item_id, 'values') for item_id in self.tabla_e.get_children()],  # [V.1.3.1.1]
            "cargas": [[r['tipo'].get(), r['mag'].get(), r['a'].get(), r['b'].get()] for r in self.cargas_rows],  # [V.1.3.1.1]
            "estabilidad": {  # [V.1.3.1.1]
                "phi": self.phi_base.get(), "c": self.c_base.get(), "k1": self.k1_base.get(), "k2": self.k2_base.get()  # [V.1.3.1.1]
            },  # [V.1.3.1.1]
            "bloques_v": [[r['desc'].get(), r['peso'].get(), r['brazo'].get()] for r in self.fuerzas_v_rows]  # [V.1.3.1.1]
        }  # [V.1.3.1.1]
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Archivos JSON", "*.json")])  # [V.1.3.1.1]
        if path:  # [V.1.3.1.1]
            with open(path, 'w', encoding='utf-8') as f:  # [V.1.3.1.1]
                json.dump(datos, f, indent=4)  # [V.1.3.1.1]

    def _abrir_proyecto(self):  # [V.1.3.1.1] Carga proyecto desde archivo JSON.
        path = filedialog.askopenfilename(filetypes=[("Archivos JSON", "*.json")])  # [V.1.3.1.1]
        if path:  # [V.1.3.1.1]
            with open(path, 'r', encoding='utf-8') as f:  # [V.1.3.1.1]
                datos = json.load(f)  # [V.1.3.1.1]

            uni = datos.get("unidades", {})  # [V.1.3.1.1]
            self.uni_L.set(uni.get("L", "m"))  # [V.1.3.1.1]
            self.uni_F.set(uni.get("F", "kN"))  # [V.1.3.1.1]
            self.uni_P.set(uni.get("P", "kPa"))  # [V.1.3.1.1]
            self.uni_Gamma.set(uni.get("Gamma", "kN/m³"))  # [V.1.3.1.1]
            self._actualizar_textos_unidades()  # [V.1.3.1.1]
            self.cb_unidad_res.set(uni.get("out_P", "Misma que entrada"))  # [V.1.3.1.1]

            gen = datos.get("general", {})  # [V.1.3.1.1]
            self.tipo_muro.set(gen.get("tipo_muro", "Rectangular"))  # [V.1.3.1.1]
            self.modo_muro.set(gen.get("modo_muro", "Genérico"))  # [V.1.3.1.1]
            self.orientacion_relleno.set(gen.get("orientacion_relleno", "Derecha"))  # [V.2.3.4]
            self.b_base.set(gen.get("b_base", "0.5"))  # [V.1.3.1.1]
            self.e_pantalla.set(gen.get("e_pantalla", "0.4"))  # [V.1.3.1.1]
            self.b_puntera.set(gen.get("b_puntera", "0.5"))  # [V.2.3.4]
            self.b_talon.set(gen.get("b_talon", "1.5"))  # [V.2.3.4]
            self.h_zapata.set(gen.get("h_zapata", "0.5"))  # [V.2.3.4]
            self.h_dentellon.set(gen.get("h_dentellon", "0.0"))  # [V.2.3.4]
            self.b_dentellon.set(gen.get("b_dentellon", "0.0"))  # [V.2.3.4]
            self._toggle_campos_muro()  # [V.2.3.4]
            self.altura.set(gen.get("altura", "5.00"))  # [V.1.3.1.1]
            self.beta.set(gen.get("beta", "90"))  # [V.1.3.1.1]
            self.alpha.set(gen.get("alpha", "0"))  # [V.1.3.1.1]
            self.cond.set(gen.get("cond", "activa"))  # [V.1.3.1.1]
            self._cambio_condicion()  # [V.1.3.1.1]
            self.metodo.set(gen.get("metodo", "Rankine"))  # [V.1.3.1.1]
            self._toggle_metodo()  # [V.1.3.1.1]
            self.kh.set(gen.get("kh", "0"))  # [V.1.3.1.1]
            self.kv.set(gen.get("kv", "0"))  # [V.1.3.1.1]
            self.incluir_estabilidad.set(gen.get("incluir_estabilidad", False))  # [V.1.3.1.1]
            self._toggle_pestana_estabilidad()  # [V.1.3.1.1]

            ag = datos.get("agua", {})  # [V.1.3.1.1]
            self.agua.set(ag.get("considerar", False))  # [V.1.3.1.1]
            self.nf.set(ag.get("nf", "0.0"))  # [V.1.3.1.1]
            self.gamma_agua.set(ag.get("gamma_agua", "9.81"))  # [V.1.3.1.1]

            estb = datos.get("estabilidad", {})  # [V.1.3.1.1]
            self.phi_base.set(estb.get("phi", "30.0"))  # [V.1.3.1.1]
            self.c_base.set(estb.get("c", "0.0"))  # [V.1.3.1.1]
            self.k1_base.set(estb.get("k1", "0.67"))  # [V.1.3.1.1]
            self.k2_base.set(estb.get("k2", "0.67"))  # [V.1.3.1.1]

            for item_id in self.tabla_e.get_children():  # [V.1.3.1.1]
                self.tabla_e.delete(item_id)  # [V.1.3.1.1]
            for est in datos.get("estratos", []):  # [V.1.3.1.1]
                vals = list(est)  # [V.1.3.1.1]
                while len(vals) < 8: vals.append("1.0")  # [V.1.3.1.1]
                if len(vals) < 9: vals.append("Arena media")  # [V.1.3.1.1]
                self.tabla_e.insert('', 'end', values=vals, tags=('locked',))  # [V.1.3.1.1]

            for r in list(self.cargas_rows):  # [V.1.3.1.1]
                r['frame'].destroy()  # [V.1.3.1.1]
            self.cargas_rows.clear()  # [V.1.3.1.1]
            for car in datos.get("cargas", []):  # [V.1.3.1.1]
                self._agregar_carga(tipo=car[0], mag=car[1], a=car[2], b=car[3])  # [V.1.3.1.1]
            self._refrescar_cabecera_cargas()  # [V.1.3.1.1]

            for r in list(self.fuerzas_v_rows):  # [V.1.3.1.1]
                r['frame'].destroy()  # [V.1.3.1.1]
            self.fuerzas_v_rows.clear()  # [V.1.3.1.1]
            for bv in datos.get("bloques_v", []):  # [V.1.3.1.1]
                self._agregar_carga_v(desc=bv[0], peso=bv[1], brazo=bv[2])  # [V.1.3.1.1]

            self.resultado = None  # [V.1.3.1.1]
            self.resultado_base = None  # [V.1.3.1.1]
            self.resultado_grieta_alt = None  # [V.1.3.1.3]
            self.resultado_estabilidad = None  # [V.1.3.1.3]
            self._actualizar_visibilidad_grieta()  # [V.1.3.1.3]
            self.btn_exportar.configure(state='disabled')  # [V.1.3.1.1]
            self._recalcular_estratos()  # [V.1.3.1.1]

    def _ver_paso_a_paso(self):  # [V.1.3.1.1] Muestra resolución algebraica paso a paso en una ventana.
        if not self.resultado:  # [V.1.3.1.1]
            return messagebox.showinfo('Aviso', 'Presione «Calcular» primero.')  # [V.1.3.1.1]
        from paso_a_paso import generar_memoria_paso_a_paso, formatear_expresion_matematica  # [V.1.3.1.4]
        L, F = self.uni_L.get(), self.uni_F.get()  # [V.1.3.1.1]
        fl, fF = self.map_L[L], self.map_F[F]  # [V.1.3.1.1]
        out_p_sel = self.cb_unidad_res.get()  # [V.1.3.1.1]
        fp_out = self.map_P[self.uni_P.get()] if out_p_sel == 'Misma que entrada' else self.map_P[out_p_sel]  # [V.1.3.1.1]
        lbl_p = self.uni_P.get() if out_p_sel == 'Misma que entrada' else out_p_sel  # [V.1.3.1.1]
        scale_z = 1.0 / fl  # [V.1.3.1.1]
        scale_p = 1.0 / fp_out  # [V.1.3.1.1]
        scale_gamma = 1.0 / self.map_Gamma[self.uni_Gamma.get()]  # [V.1.3.1.1]
        lbl_gamma = self.uni_Gamma.get()  # [V.1.3.1.1]
        bloques = generar_memoria_paso_a_paso(self.resultado, scale_z, scale_p, scale_gamma, L, lbl_p, lbl_gamma)  # [V.1.3.1.1]

        dlg = tk.Toplevel(self)  # [V.1.3.1.1]
        dlg.title("Resolución Algebraica Paso a Paso — Unidad 1")  # [V.1.3.1.1]
        dlg.geometry("820x620")  # [V.1.3.1.1]
        dlg.transient(self)  # [V.1.3.1.1]

        top_bar = ttk.Frame(dlg, padding=10)  # [V.1.3.1.1]
        top_bar.pack(fill='x')  # [V.1.3.1.1]
        ttk.Label(top_bar, text="Desglose Aritmético Progresivo (Incluido en Memoria PDF)", style='Head.TLabel').pack(side='left')  # [V.1.3.1.1]

        frame_txt = ttk.Frame(dlg, padding=(10, 0, 10, 10))  # [V.1.3.1.1]
        frame_txt.pack(fill='both', expand=True)  # [V.1.3.1.1]
        scroll_y = ttk.Scrollbar(frame_txt, orient='vertical')  # [V.1.3.1.1]
        txt = tk.Text(frame_txt, wrap='word', font=('Cambria Math', 11), bg='#ffffff', fg='#1a1a1a', padx=14, pady=12, yscrollcommand=scroll_y.set)  # [V.1.3.1.4]
        scroll_y.config(command=txt.yview)  # [V.1.3.1.1]
        scroll_y.pack(side='right', fill='y')  # [V.1.3.1.1]
        txt.pack(side='left', fill='both', expand=True)  # [V.1.3.1.1]

        txt.tag_configure('sec', font=('Segoe UI', 12, 'bold'), foreground='#1b365d', spacing1=12, spacing3=4)  # [V.1.3.1.4]
        txt.tag_configure('sub', font=('Segoe UI', 10, 'bold'), foreground='#2b5797', spacing1=8, spacing2=2)  # [V.1.3.1.4]
        txt.tag_configure('form', font=('Cambria Math', 11, 'italic'), foreground='#333333', lmargin1=24, lmargin2=24, spacing3=3)  # [V.1.3.1.4]
        txt.tag_configure('paso', font=('Cambria Math', 10), foreground='#222222', lmargin1=32, lmargin2=32, spacing2=1)  # [V.1.3.1.4]
        txt.tag_configure('final', font=('Cambria Math', 11, 'bold'), foreground='#0b5394', lmargin1=32, lmargin2=32, spacing3=8)  # [V.1.3.1.4]

        for titulo_sec, items in bloques:  # [V.1.3.1.4]
            if not items: continue  # [V.1.3.1.4]
            txt.insert('end', f"{titulo_sec}\n", 'sec')  # [V.1.3.1.4]
            for subtitulo, formula_simb, lista_pasos in items:  # [V.1.3.1.4]
                txt.insert('end', f"• {subtitulo}\n", 'sub')  # [V.1.3.1.4]
                txt.insert('end', f"  {formatear_expresion_matematica(formula_simb)}\n", 'form')  # [V.1.3.1.4]
                for idx_p, linea_p in enumerate(lista_pasos):  # [V.1.3.1.4]
                    tag_usar = 'final' if idx_p == len(lista_pasos) - 1 else 'paso'  # [V.1.3.1.4]
                    txt.insert('end', f"    = {formatear_expresion_matematica(linea_p)}\n", tag_usar)  # [V.1.3.1.4]

        txt.configure(state='disabled')  # [V.1.3.1.1]


if __name__ == '__main__':  # [V.1.3.1.1] Punto de entrada de la aplicación.
    app = Aplicacion()  # [V.1.3.1.1] Instancia aplicación.
    app.mainloop()  # [V.1.3.1.1] Inicia bucle de eventos.