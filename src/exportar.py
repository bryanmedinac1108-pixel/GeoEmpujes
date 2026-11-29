# [V.1.3.1.1] Módulo de Exportación de Resultados (CSV y Memoria PDF).
# [V.1.3.1.1] Genera tabla de perfil, comparativa sísmica, estabilidad y desglose algebraico paso a paso.

import csv  # [V.1.3.1.1] Exportación tabular a CSV.
import os  # [V.1.3.1.1] Verificación de rutas y archivos gráficos.
import math  # [V.1.3.1.1] Cálculo de ángulo sísmico θ.
from calculo import calcular_K_dinamico, calcular_K_seed_whitman  # [V.1.3.1.1] Coeficientes dinámicos para memoria.


def exportar(resultado, ruta_csv, rutas_png, scale_z=1.0, scale_p=1.0, scale_gamma=1.0, lbl_z="m", lbl_p="kPa", lbl_gamma="kN/m³"):  # [V.1.3.1.1]
    archivos_generados = []  # [V.1.3.1.1] Lista de rutas generadas.

    if isinstance(rutas_png, str):  # [V.1.3.1.1] Normaliza si pasan una sola ruta string.
        rutas_png = {'principal': rutas_png}  # [V.1.3.1.1] Convierte a diccionario.

    # [V.1.3.1.1] 1. Exportación tabular en CSV delimitado por punto y coma.
    with open(ruta_csv, mode='w', newline='', encoding='utf-8') as f:  # [V.1.3.1.1] Abre CSV.
        writer = csv.writer(f, delimiter=';')  # [V.1.3.1.1] Escritor CSV.
        writer.writerow([  # [V.1.3.1.1] Cabecera principal del perfil vertical.
            f'z ({lbl_z})', 'Estrato', f'Sigma_v ({lbl_p})', 'K',  # [V.1.3.1.1]
            f'Suelo ({lbl_p})', f'Agua ({lbl_p})', f'Sobrecarga ({lbl_p})',  # [V.1.3.1.1]
            f'Sismo ({lbl_p})', f'Total ({lbl_p})'  # [V.1.3.1.1]
        ])  # [V.1.3.1.1]
        for fila in resultado.filas:  # [V.1.3.1.1] Escribe cada cota discretizada.
            writer.writerow([  # [V.1.3.1.1] Valores convertidos a unidades elegidas.
                f"{fila.z * scale_z:.4f}", fila.estrato, f"{fila.sigma_v * scale_p:.4f}",  # [V.1.3.1.1]
                f"{fila.k:.4f}", f"{fila.suelo * scale_p:.4f}", f"{fila.agua * scale_p:.4f}",  # [V.1.3.1.1]
                f"{fila.carga * scale_p:.4f}", f"{fila.sismo * scale_p:.4f}", f"{fila.total * scale_p:.4f}"  # [V.1.3.1.1]
            ])  # [V.1.3.1.1]

        if getattr(resultado, 'comparativa_sismo', None):  # [V.1.3.1.1] Anexo sísmico en CSV.
            writer.writerow([])  # [V.1.3.1.1] Línea en blanco.
            writer.writerow(['COMPARATIVA SÍSMICA (MONONOBE-OKABE VS SEED & WHITMAN)'])  # [V.1.3.1.1]
            writer.writerow(['Método', 'K_AE / K_PE', f'Empuje Total P_AE ({lbl_p}·{lbl_z})', f'Incremento ΔP_E ({lbl_p}·{lbl_z})', f'Punto Aplicación y_AE ({lbl_z})'])  # [V.1.3.1.1]
            for m_nombre, vals in resultado.comparativa_sismo.items():  # [V.1.3.1.1] Filas sísmicas.
                writer.writerow([m_nombre, f"{vals[0]:.5f}", f"{vals[1] * scale_p * scale_z:.3f}", f"{vals[2] * scale_p * scale_z:.3f}", f"{vals[3] * scale_z:.3f}"])  # [V.1.3.1.1]

        if getattr(resultado, 'estabilidad', None):  # [V.1.3.1.1] Anexo estabilidad en CSV.
            est = resultado.estabilidad  # [V.1.3.1.1] Resultado estabilidad.
            writer.writerow([])  # [V.1.3.1.1] Línea en blanco.
            writer.writerow(['VERIFICACIÓN DE ESTABILIDAD GEOTÉCNICA'])  # [V.1.3.1.1]
            writer.writerow(['Comprobación', 'Valor Calculado', 'Criterio Normativo', 'Estado'])  # [V.1.3.1.1]
            writer.writerow(['FS Volteo', f"{est.FS_volteo:.2f}", '>= 2.00', 'CUMPLE' if est.cumple_volteo else 'NO CUMPLE'])  # [V.1.3.1.1]
            writer.writerow(['FS Deslizamiento', f"{est.FS_deslizamiento:.2f}", '>= 1.50', 'CUMPLE' if est.cumple_deslizamiento else 'NO CUMPLE'])  # [V.1.3.1.1]
            writer.writerow(['Excentricidad e', f"{est.excentricidad:.3f} m", f"<= {est.e_max:.3f} m (B/6)", 'CUMPLE' if est.cumple_excentricidad else 'NO CUMPLE'])  # [V.1.3.1.1]
            writer.writerow(['Capacidad de Carga', f"{est.q_max:.2f} {lbl_p}", f"q_ult = {est.q_ult:.2f} {lbl_p}", 'CUMPLE' if est.cumple_capacidad else 'NO CUMPLE'])  # [V.1.3.1.1]

    archivos_generados.append(ruta_csv)  # [V.1.3.1.1] Registra CSV generado.

    # [V.1.3.1.1] 2. Generación de Memoria de Cálculo en PDF con ReportLab.
    from reportlab.lib.pagesizes import A4  # [V.1.3.1.1] Tamaño de página A4.
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak  # [V.1.3.1.1]
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # [V.1.3.1.1] Estilos de párrafo.
    from reportlab.lib import colors  # [V.1.3.1.1] Colores para tablas y textos.
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER  # [V.1.3.1.1] Alineación.

    ruta_pdf = ruta_csv.replace('.csv', '.pdf')  # [V.1.3.1.1] Ruta de salida del PDF.
    doc = SimpleDocTemplate(ruta_pdf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)  # [V.1.3.1.1]
    styles = getSampleStyleSheet()  # [V.1.3.1.1] Hoja de estilos base.

    st_title = ParagraphStyle('TitleCustom', parent=styles['Title'], fontSize=16, spaceAfter=6, textColor=colors.HexColor("#1b365d"))  # [V.1.3.1.1]
    st_subtitle = ParagraphStyle('SubtitleCustom', parent=styles['Normal'], fontSize=12, spaceAfter=20, alignment=TA_CENTER, textColor=colors.HexColor("#555555"))  # [V.1.3.1.1]
    st_h1 = ParagraphStyle('H1Custom', parent=styles['Heading1'], fontSize=13, spaceAfter=10, textColor=colors.HexColor("#2b5797"))  # [V.1.3.1.1]
    st_h2 = ParagraphStyle('H2Custom', parent=styles['Heading2'], fontSize=11, spaceAfter=8, textColor=colors.HexColor("#333333"))  # [V.1.3.1.1]
    st_body = ParagraphStyle('BodyCustom', parent=styles['Normal'], fontSize=10, spaceAfter=8, alignment=TA_JUSTIFY, leading=14)  # [V.1.3.1.1]
    st_formula = ParagraphStyle('FormulaCustom', parent=styles['Normal'], fontSize=10, spaceAfter=4, alignment=TA_CENTER, leading=14, textColor=colors.HexColor("#000000"))  # [V.1.3.1.1]
    st_indent = ParagraphStyle('Indented', parent=st_body, leftIndent=20, spaceAfter=4)  # [V.1.3.1.1]

    story = []  # [V.1.3.1.1] Elementos del PDF.
    c = resultado.caso  # [V.1.3.1.1] Caso calculado.
    lbl_F = f"{lbl_p}·{lbl_z}"  # [V.1.3.1.1] Unidad fuerza lineal.
    lbl_M = f"{lbl_p}·{lbl_z}²"  # [V.1.3.1.1] Unidad momento lineal.
    scale_F = scale_p * scale_z  # [V.1.3.1.1] Factor fuerza lineal.

    story.append(Paragraph("MEMORIA DE CÁLCULO GEOTÉCNICO", st_title))  # [V.1.3.1.1] Título PDF.
    story.append(Paragraph("Análisis de Empujes y Verificación de Estabilidad", st_subtitle))  # [V.1.3.1.1] Subtítulo PDF.
    story.append(Spacer(1, 15))  # [V.1.3.1.1] Espaciado.

    story.append(Paragraph("1. DATOS DE PARTIDA", st_h1))  # [V.1.3.1.1] Sección 1.
    story.append(Paragraph("1.1 Parámetros Generales y Geometría", st_h2))  # [V.1.3.1.1] Subsección 1.1.
    nf_txt = f"{c.z_agua * scale_z:.2f} {lbl_z}" if c.z_agua is not None else "No existe N.F."  # [V.1.3.1.1] Texto NF.
    peso_agua = c.gamma_agua * scale_gamma  # [V.1.3.1.1] γagua en unidades activas.
    datos_gen = [  # [V.1.3.1.1] Tabla de parámetros generales.
        ["Altura total del muro (H):", f"{c.altura * scale_z:.2f} {lbl_z}", "Inclinación del muro (β):", f"{c.beta}°"],  # [V.1.3.1.1]
        ["Condición física:", c.condicion.capitalize(), "Inclinación del relleno (α):", f"{c.alpha}°"],  # [V.1.3.1.1]
        ["Nivel Freático (NF):", nf_txt, "Peso específico del agua:", f"{peso_agua:.2f} {lbl_gamma}"],  # [V.1.3.1.1]
        ["Coef. Sísmico Horiz. (kh):", f"{c.kh}", "Coef. Sísmico Vert. (kv):", f"{c.kv}"]  # [V.1.3.1.1]
    ]  # [V.1.3.1.1]
    t_gen = Table(datos_gen, colWidths=[140, 100, 140, 100])  # [V.1.3.1.1] Tabla general.
    t_gen.setStyle(TableStyle([  # [V.1.3.1.1] Estilo tabla general.
        ('BACKGROUND', (0, 0), (-1, -1), colors.whitesmoke),  # [V.1.3.1.1]
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),  # [V.1.3.1.1]
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),  # [V.1.3.1.1]
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),  # [V.1.3.1.1]
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),  # [V.1.3.1.1]
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey)  # [V.1.3.1.1]
    ]))  # [V.1.3.1.1]
    story.append(t_gen)  # [V.1.3.1.1] Añade tabla general.
    story.append(Spacer(1, 10))  # [V.1.3.1.1] Espaciado.

    story.append(Paragraph("1.2 Perfil Estratigráfico", st_h2))  # [V.1.3.1.1] Subsección 1.2.
    datos_estratos = [["Estrato", f"Espesor h ({lbl_z})", f"γ natural\n({lbl_gamma})", f"γ sat.\n({lbl_gamma})", "φ' (°)", f"Cohesión c'\n({lbl_p})", "Fricción muro\nδ (°)", "OCR"]]  # [V.1.3.1.1]
    for i, est in enumerate(c.estratos):  # [V.1.3.1.1] Filas de estratos.
        datos_estratos.append([  # [V.1.3.1.1]
            f"Estrato {i + 1}", f"{est.h * scale_z:.2f}", f"{est.gamma * scale_gamma:.2f}",  # [V.1.3.1.1]
            f"{est.gamma_sat * scale_gamma:.2f}", f"{est.phi:.1f}", f"{est.cohesion * scale_p:.2f}", f"{est.delta:.1f}", f"{getattr(est, 'ocr', 1.0):.2f}"  # [V.1.3.1.1]
        ])  # [V.1.3.1.1]
    t_est = Table(datos_estratos, colWidths=[55, 65, 65, 65, 45, 65, 65, 45])  # [V.1.3.1.1] Tabla estratos.
    t_est.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2b5797")), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]))  # [V.1.3.1.1]
    story.append(t_est)  # [V.1.3.1.1] Añade tabla estratos.
    story.append(Spacer(1, 15))  # [V.1.3.1.1] Espaciado.

    story.append(Paragraph("2. CÁLCULO DE COEFICIENTES (K)", st_h1))  # [V.1.3.1.1] Sección 2.
    story.append(Paragraph(f"El análisis estático se realiza mediante <b>{c.metodo.upper()}</b> en condición <b>{c.condicion.upper()}</b>.", st_body))  # [V.1.3.1.1]

    hay_sismo = abs(c.kh) > 1e-12 or abs(c.kv) > 1e-12  # [V.1.3.1.1] Verifica sismo.
    if hay_sismo:  # [V.1.3.1.1] Nota sísmica.
        theta_s = math.degrees(math.atan2(c.kh, 1.0 - c.kv))  # [V.1.3.1.1] Ángulo θ.
        story.append(Paragraph(  # [V.1.3.1.1]
            f"Para la condición sísmica se emplean <b>Mononobe-Okabe</b> y <b>Seed & Whitman</b>, con θ = atan[kh/(1-kv)] = <b>{theta_s:.4f}°</b>. "  # [V.1.3.1.1]
            "La formulación se aplica al suelo granular (c'=0) y el agua se considera por separado.", st_body  # [V.1.3.1.1]
        ))  # [V.1.3.1.1]

    for i, est in enumerate(c.estratos):  # [V.1.3.1.1] Coeficientes por estrato.
        k_val = next((f.k for f in resultado.filas if f.estrato == i + 1), 0.0)  # [V.1.3.1.1] Valor K.
        ocr_val = getattr(est, 'ocr', 1.0)  # [V.1.3.1.1] Valor OCR.
        story.append(Paragraph(f"<b>Estrato {i + 1}</b> (φ' = {est.phi}°, δ = {est.delta}°, OCR = {ocr_val:.2f}):", st_body))  # [V.1.3.1.1]
        if c.condicion == 'reposo':  # [V.1.3.1.1] Reposo.
            if ocr_val > 1.0:  # [V.1.3.1.1] Mayne & Kulhawy.
                story.append(Paragraph(f"<b>Mayne & Kulhawy (1982):</b> K0 = (1 - sen({est.phi}°))·({ocr_val:.2f})^sen({est.phi}°) = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
            else:  # [V.1.3.1.1] Jaky.
                story.append(Paragraph(f"<b>Jaky (1944):</b> K0 = 1 - sen({est.phi}°) = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
        elif c.metodo == 'Coulomb' and c.condicion == 'activa':  # [V.1.3.1.1] Coulomb activo.
            story.append(Paragraph(f"<b>Coulomb activo:</b> Ka = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
        elif c.metodo == 'Coulomb' and c.condicion == 'pasiva':  # [V.1.3.1.1] Coulomb pasivo.
            story.append(Paragraph(f"<b>Coulomb pasivo:</b> Kp = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
        elif c.metodo == 'Rankine':  # [V.1.3.1.1] Rankine.
            if abs(c.beta - 90.0) > 1e-5 and c.condicion == 'activa':  # [V.1.3.1.1] Chu (1991).
                story.append(Paragraph(f"<b>Rankine generalizado (Chu, 1991):</b> Ka(β={c.beta}°, α={c.alpha}°) = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
            else:  # [V.1.3.1.1] Rankine estándar.
                story.append(Paragraph(f"<b>Rankine {c.condicion}:</b> K = <b>{k_val:.5f}</b>", st_formula))  # [V.1.3.1.1]
        if hay_sismo and c.condicion in ('activa', 'pasiva'):  # [V.1.3.1.1] Coeficientes dinámicos.
            ke = calcular_K_dinamico(est.phi, c.alpha, c.beta, est.delta, c.kh, c.kv, c.condicion)  # [V.1.3.1.1]
            ke_sw = calcular_K_seed_whitman(est.phi, c.alpha, c.beta, est.delta, c.kh, c.kv, c.condicion)  # [V.1.3.1.1]
            ke_eq = (1.0 - c.kv) * ke  # [V.1.3.1.1]
            nombre_ke = 'KAE' if c.condicion == 'activa' else 'KPE'  # [V.1.3.1.1]
            story.append(Paragraph(f"<b>Mononobe-Okabe:</b> {nombre_ke} = <b>{ke:.5f}</b>; (1-kv){nombre_ke} = <b>{ke_eq:.5f}</b> | <b>Seed & Whitman:</b> {nombre_ke} = <b>{ke_sw:.5f}</b>", st_formula))  # [V.1.3.1.1]
        story.append(Spacer(1, 10))  # [V.1.3.1.1]

    if getattr(resultado, 'comparativa_sismo', None):  # [V.1.3.1.1] Tabla comparativa sísmica.
        story.append(Paragraph("2.1 Comparativa Sísmica: Mononobe-Okabe vs. Seed & Whitman", st_h2))  # [V.1.3.1.1]
        datos_sismo = [["Método Pseudoestático", "Coeficiente K_AE", f"Empuje Total P_AE ({lbl_F})", f"Incremento ΔP_E ({lbl_F})", f"Altura y_AE ({lbl_z})"]]  # [V.1.3.1.1]
        for m_nombre, vals in resultado.comparativa_sismo.items():  # [V.1.3.1.1]
            datos_sismo.append([m_nombre, f"{vals[0]:.5f}", f"{vals[1] * scale_F:.3f}", f"{vals[2] * scale_F:.3f}", f"{vals[3] * scale_z:.3f}"])  # [V.1.3.1.1]
        t_sis = Table(datos_sismo, colWidths=[140, 85, 95, 95, 75])  # [V.1.3.1.1]
        t_sis.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8b0000")), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]))  # [V.1.3.1.1]
        story.append(t_sis)  # [V.1.3.1.1]
        story.append(Spacer(1, 10))  # [V.1.3.1.1]

    story.append(Paragraph("3. RESUMEN DE COMPONENTES", st_h1))  # [V.1.3.1.1] Sección 3.
    datos_res = [["Fuerza Agrupada", f"Fuerza P ({lbl_F})", f"Momento M ({lbl_M})", f"Brazo y ({lbl_z})"]]  # [V.1.3.1.1]
    for comp, vals in resultado.componentes.items():  # [V.1.3.1.1]
        if abs(vals[0] * scale_F) > 0.005:  # [V.1.3.1.1]
            datos_res.append([comp, f"{vals[0] * scale_F:.3f}", f"{vals[1] * scale_F * scale_z:.3f}", f"{vals[2] * scale_z:.3f}"])  # [V.1.3.1.1]
    datos_res.append(["SUMATORIA TOTAL", f"{resultado.total * scale_F:.3f}", f"{resultado.momento * scale_F * scale_z:.3f}", f"{resultado.y * scale_z:.3f}"])  # [V.1.3.1.1]
    t_res = Table(datos_res, colWidths=[140, 110, 120, 110])  # [V.1.3.1.1]
    t_res.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1b365d")), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#e0e0e0")), ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'), ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]))  # [V.1.3.1.1]
    story.append(t_res)  # [V.1.3.1.1]
    story.append(Spacer(1, 15))  # [V.1.3.1.1]

    if getattr(resultado, 'estabilidad', None):  # [V.1.3.1.1] Sección 4: Estabilidad si existe.
        est = resultado.estabilidad  # [V.1.3.1.1]
        story.append(Paragraph("4. VERIFICACIÓN DE ESTABILIDAD GEOTÉCNICA", st_h1))  # [V.1.3.1.1]
        def fmt_estado(cumple):  # [V.1.3.1.1]
            col = "#1b5e20" if cumple else "#b71c1c"  # [V.1.3.1.1]
            txt = "<b>CUMPLE</b>" if cumple else "<b>NO CUMPLE</b>"  # [V.1.3.1.1]
            return Paragraph(f"<font color='{col}'>{txt}</font>", st_body)  # [V.1.3.1.1]
        datos_estab = [  # [V.1.3.1.1]
            ["Comprobación Geotécnica", "Valor Calculado", "Criterio / Límite", "Evaluación"],  # [V.1.3.1.1]
            ["FS Volteo (FSv)", f"{est.FS_volteo:.2f}", "FSv ≥ 2.00", fmt_estado(est.cumple_volteo)],  # [V.1.3.1.1]
            ["FS Deslizamiento (FSd)", f"{est.FS_deslizamiento:.2f}", "FSd ≥ 1.50", fmt_estado(est.cumple_deslizamiento)],  # [V.1.3.1.1]
            ["Excentricidad (e)", f"{est.excentricidad:.3f} m", f"e ≤ {est.e_max:.3f} m (B/6)", fmt_estado(est.cumple_excentricidad)],  # [V.1.3.1.1]
            ["Presión Máxima (q_max)", f"{est.q_max:.2f} {lbl_p}", f"FS_cap = {est.FS_capacidad:.2f} (≥ 3.0)", fmt_estado(est.cumple_capacidad)],  # [V.1.3.1.1]
            ["Presión Mínima (q_min)", f"{est.q_min:.2f} {lbl_p}", "q_min ≥ 0 (Sin tracción)", fmt_estado(est.q_min >= 0)]  # [V.1.3.1.1]
        ]  # [V.1.3.1.1]
        t_estab = Table(datos_estab, colWidths=[170, 100, 110, 100])  # [V.1.3.1.1]
        t_estab.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1b365d")), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('BOTTOMPADDING', (0, 0), (-1, -1), 6), ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]))  # [V.1.3.1.1]
        story.append(t_estab)  # [V.1.3.1.1]

    story.append(PageBreak())  # [V.1.3.1.1] Salto a gráficos.
    story.append(Paragraph("5. DIAGRAMA DE ESFUERZOS HORIZONTALES", st_h1))  # [V.1.3.1.1]
    ruta_main = rutas_png.get('principal')  # [V.1.3.1.1]
    if ruta_main and os.path.exists(ruta_main):  # [V.1.3.1.1]
        story.append(RLImage(ruta_main, width=460, height=360))  # [V.1.3.1.1]
        archivos_generados.append(ruta_main)  # [V.1.3.1.1]

    aislados = [k for k in rutas_png.keys() if k != 'principal']  # [V.1.3.1.1]
    if aislados:  # [V.1.3.1.1]
        story.append(PageBreak())  # [V.1.3.1.1]
        story.append(Paragraph("6. DESGLOSE GRÁFICO POR COMPONENTES", st_h1))  # [V.1.3.1.1]
        for clave in aislados:  # [V.1.3.1.1]
            ruta_iso = rutas_png[clave]  # [V.1.3.1.1]
            if os.path.exists(ruta_iso):  # [V.1.3.1.1]
                story.append(Spacer(1, 10))  # [V.1.3.1.1]
                story.append(RLImage(ruta_iso, width=400, height=310))  # [V.1.3.1.1]
                archivos_generados.append(ruta_iso)  # [V.1.3.1.1]

    from paso_a_paso import generar_memoria_paso_a_paso  # [V.1.3.1.1]
    bloques_pasos = generar_memoria_paso_a_paso(resultado, scale_z, scale_p, scale_gamma, lbl_z, lbl_p, lbl_gamma)  # [V.1.3.1.1]
    if bloques_pasos:  # [V.1.3.1.1] Sección final: resolución algebraica paso a paso.
        story.append(PageBreak())  # [V.1.3.1.1]
        story.append(Paragraph("7. RESOLUCIÓN ALGEBRAICA PASO A PASO", st_h1))  # [V.1.3.1.1]
        st_paso = ParagraphStyle('PasoMono', parent=styles['Normal'], fontName='Courier', fontSize=9, leftIndent=28, spaceAfter=2, leading=12, textColor=colors.HexColor("#1a1a1a"))  # [V.1.3.1.1]
        st_paso_fin = ParagraphStyle('PasoMonoFin', parent=st_paso, fontName='Courier-Bold', textColor=colors.HexColor("#1b365d"), spaceAfter=6)  # [V.1.3.1.1]
        for titulo_sec, items in bloques_pasos:  # [V.1.3.1.1]
            if not items:  # [V.1.3.1.1]
                continue  # [V.1.3.1.1]
            story.append(Spacer(1, 6))  # [V.1.3.1.1]
            story.append(Paragraph(titulo_sec, st_h2))  # [V.1.3.1.1]
            for subtitulo, formula_simb, lista_pasos in items:  # [V.1.3.1.1]
                story.append(Paragraph(f"<b>• {subtitulo}:</b> <i>{formula_simb}</i>", st_indent))  # [V.1.3.1.1]
                for idx_p, linea_p in enumerate(lista_pasos):  # [V.1.3.1.1]
                    esc_p = str(linea_p).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # [V.1.3.1.1]
                    if idx_p == len(lista_pasos) - 1:  # [V.1.3.1.1]
                        story.append(Paragraph(f"= <b>{esc_p}</b>", st_paso_fin))  # [V.1.3.1.1]
                    else:  # [V.1.3.1.1]
                        story.append(Paragraph(f"= {esc_p}", st_paso))  # [V.1.3.1.1]

    doc.build(story)  # [V.1.3.1.1] Construye PDF final.
    archivos_generados.append(ruta_pdf)  # [V.1.3.1.1] Registra PDF generado.
    return archivos_generados  # [V.1.3.1.1] Retorna lista de archivos.
