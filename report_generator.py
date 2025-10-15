# in report_generator.py

import logging
from datetime import datetime
from typing import List, Dict, Any

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, HRFlowable, ListFlowable, ListItem
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import cm
from reportlab.lib import colors

# --- Logging setup ---
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

def generate_pdf_report(report_data: List[Dict[str, Any]], raw_keywords: List[str], cleaned_keywords: List[str], filename: str):
    """
    Generates a multi-page PDF report from the processed keyword data.
    """
    try:
        doc = SimpleDocTemplate(filename)
        styles = getSampleStyleSheet()

        # --- Custom Styles ---
        styles.add(ParagraphStyle(name='Title_Lg', parent=styles['h1'], fontSize=24, alignment=TA_CENTER, spaceAfter=20))
        styles.add(ParagraphStyle(name='Date_Sm', parent=styles['Normal'], alignment=TA_CENTER, spaceAfter=20))
        styles.add(ParagraphStyle(name='SubTitle', parent=styles['h2'], fontSize=16, spaceBefore=20, spaceAfter=10))
        styles.add(ParagraphStyle(name='SectionHeading', parent=styles['h3'], fontSize=14, spaceBefore=12, spaceAfter=6, textColor=colors.darkblue))
        styles.add(ParagraphStyle(name='CustomBullet', parent=styles['Normal'], leftIndent=20, bulletIndent=10, spaceAfter=5))

        story = []

        # --- 1. Cover Page ---
        story.append(Paragraph("Content Strategy Report", styles['Title_Lg']))
        current_date = datetime.now().strftime("%B %d, %Y")
        story.append(Paragraph(f"Generated on {current_date}", styles['Date_Sm']))
        story.append(Spacer(1, 1 * cm))
        story.append(HRFlowable(width="80%", thickness=1, color=colors.grey))
        story.append(Spacer(1, 1 * cm))
        story.append(Paragraph(
            f"This report summarizes the automated content strategy generation pipeline. "
            f"It includes raw keywords, cleaned lists, clustered groups, generated ideas, and outlines.",
            styles['Normal']
        ))
        story.append(PageBreak())

        # --- 2. Keyword Overview Section ---
        story.append(Paragraph("1. Keyword Overview", styles['SubTitle']))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))

        story.append(Paragraph("**Raw Keywords (Uploaded):**", styles['SectionHeading']))
        story.append(ListFlowable(
            [ListItem(Paragraph(k, styles['Normal'])) for k in raw_keywords],
            bulletType='bullet', leftIndent=20
        ))

        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph("**Cleaned Keywords (After Processing):**", styles['SectionHeading']))
        story.append(ListFlowable(
            [ListItem(Paragraph(k, styles['Normal'])) for k in cleaned_keywords],
            bulletType='bullet', leftIndent=20
        ))
        story.append(PageBreak())

        # --- 3. Cluster Details Section ---
        story.append(Paragraph("2. Keyword Clusters & Content Ideas", styles['SubTitle']))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        story.append(Spacer(1, 0.5 * cm))

        for item in report_data:
            story.append(Paragraph(item["cluster_title"], styles['SectionHeading']))
            story.append(Paragraph(f"<b>💡 Post Idea:</b> {item['post_idea']}", styles['Normal']))
            story.append(Spacer(1, 0.3 * cm))

            story.append(Paragraph("<b>Keywords:</b>", styles['Normal']))
            story.append(Paragraph(", ".join(item['keywords']), styles['CustomBullet']))
            story.append(Spacer(1, 0.3 * cm))

            story.append(Paragraph("<b>📝 Suggested Outline:</b>", styles['Normal']))
            story.append(ListFlowable(
                [ListItem(Paragraph(line, styles['Normal'])) for line in item['outline']],
                bulletType='bullet', leftIndent=20
            ))

            story.append(Spacer(1, 1 * cm))
            story.append(HRFlowable(width="80%", thickness=0.5, color=colors.lightgrey))
            story.append(Spacer(1, 0.5 * cm))

        # --- Summary Page ---
        story.append(PageBreak())
        story.append(Paragraph("3. Summary & Insights", styles['SubTitle']))
        story.append(Paragraph(
            f"In total, {len(raw_keywords)} keywords were analyzed and grouped into "
            f"{len(report_data)} content clusters.",
            styles['Normal']
        ))
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(
            "Each cluster represents a unique content opportunity derived from semantically related keywords. "
            "These can be directly used for content planning, SEO strategy, or idea generation.",
            styles['Normal']
        ))

        doc.build(story)
        logger.info(f" Successfully generated PDF report: {filename}")

    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}", exc_info=True)

