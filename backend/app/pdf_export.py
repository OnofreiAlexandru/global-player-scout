import os
import io
import base64
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from .models import Player


def _setup_unicode_fonts() -> tuple[str, str]:
    """Înregistrează fonturile DejaVuSans pentru suport complet de diacritice (ă, â, î, ș, ț)."""
    regular_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    bold_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]

    reg_path = next((p for p in regular_paths if os.path.exists(p)), None)
    bold_path = next((p for p in bold_paths if os.path.exists(p)), None)

    if reg_path and bold_path:
        pdfmetrics.registerFont(TTFont("CustomSans", reg_path))
        pdfmetrics.registerFont(TTFont("CustomSans-Bold", bold_path))
        registerFontFamily("CustomSans", normal="CustomSans", bold="CustomSans-Bold")
        return "CustomSans", "CustomSans-Bold"

    return "Helvetica", "Helvetica-Bold"


def build_scouting_pdf(
    target: Player,
    tactical_fits: list[dict],
    top_matches: list[dict],
    radar_base64: str
) -> bytes:
    """Construiește un raport PDF complet de scouting cu suport UTF-8 pentru diacritice."""
    font_regular, font_bold = _setup_unicode_fonts()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()

    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontName=font_regular,
        fontSize=10,
    )
    title_style = ParagraphStyle(
        'ScoutTitle',
        parent=styles['Heading1'],
        fontName=font_bold,
        fontSize=18,
        textColor=colors.HexColor("#1e3a8a"),
        spaceAfter=6
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName=font_bold,
        fontSize=13,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=12,
        spaceAfter=6
    )

    elements = []

    # Titlu & Profil
    elements.append(Paragraph(f"RAPORT DE SCOUTING: {target.name.upper()}", title_style))
    elements.append(Paragraph(
        f"<b>Echipă:</b> {target.team.name} ({target.team.league}) &nbsp;|&nbsp; "
        f"<b>Poziție:</b> {target.position} &nbsp;|&nbsp; "
        f"<b>Vârstă:</b> {target.age} ani &nbsp;|&nbsp; "
        f"<b>Valoare piață:</b> €{target.market_value_eur_m}M",
        normal_style
    ))
    elements.append(Spacer(1, 12))

    # Tabel Categorii Principale
    elements.append(Paragraph("1. Profil Statistic (Medii pe Categorii)", section_style))
    cats = target.attributes.to_main_categories()
    cat_data = [list(cats.keys()), [str(v) for v in cats.values()]]
    cat_table = Table(cat_data, colWidths=[82] * 6)
    cat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('FONTNAME', (0, 1), (-1, -1), font_regular),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#eff6ff")),
    ]))
    elements.append(cat_table)
    elements.append(Spacer(1, 10))

    # Tabel Potrivire Tactică
    elements.append(Paragraph("2. Potrivire Tactică (Tactical Fit Score)", section_style))
    tac_rows = [["Sistem Tactic", "Scor Potrivire", "Descriere Profil"]]
    for tf in tactical_fits:
        tac_rows.append([tf["tactic_name"], f"{tf['fit_percent']}%", tf["description"][:65] + "..."])

    tac_table = Table(tac_rows, colWidths=[130, 85, 295])
    tac_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('FONTNAME', (0, 1), (-1, -1), font_regular),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
    ]))
    elements.append(tac_table)
    elements.append(Spacer(1, 10))

    # Top Jucători Similari
    elements.append(Paragraph("3. Alternative Recomandate (18D Z-Score Cosine Similarity)", section_style))
    match_rows = [["Jucător", "Echipă", "Poziție", "Valoare", "Similitudine"]]
    for m in top_matches[:4]:
        mp = m["player"]
        match_rows.append([
            mp.name, mp.team.name, mp.position, f"€{mp.market_value_eur_m}M", f"{m['similarity_percent']}%"
        ])

    match_table = Table(match_rows, colWidths=[135, 125, 65, 85, 100])
    match_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#065f46")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('FONTNAME', (0, 1), (-1, -1), font_regular),
        ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
    ]))
    elements.append(match_table)
    elements.append(Spacer(1, 14))

    # Grafic Radar
    if radar_base64:
        elements.append(Paragraph("4. Comparație Vizuală Radar", section_style))
        img_bytes = base64.b64decode(radar_base64)
        img_buf = io.BytesIO(img_bytes)
        elements.append(Image(img_buf, width=250, height=250))

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()