"""
pdf_generator.py - Generate downloadable PDF report using fpdf2
"""

import io
import logging
from typing import Optional

logger = logging.getLogger(__name__)

def _safe(s, max_len=200):
    """
    Sanitise a string for fpdf2 Helvetica font (Latin-1 subset).
    Replaces common Unicode symbols with ASCII equivalents,
    then drops any remaining non-Latin-1 characters.
    """
    if s is None:
        return ""
    if not isinstance(s, str):
        try:
            s = str(s)
        except Exception:
            return ""
    if not s:
        return ""
    s = (s.replace('\u20b9', 'Rs.').replace('\u00a3', 'GBP ')
          .replace('\u20ac', 'EUR ').replace('\u2013', '-')
          .replace('\u2014', '--').replace('\u2019', "\'")
          .replace('\u2018', "\'").replace('\u201c', '"')
          .replace('\u201d', '"').replace('\u2022', '-')
          .replace('\u2026', '...').replace('\u00b0', ' deg')
          .replace('\u00ae', '(R)').replace('\u2122', 'TM')
          .replace('\u00a9', '(c)'))
    s = s.encode('latin-1', errors='ignore').decode('latin-1')
    return s[:max_len]




def generate_pdf_report(analysis: dict, candidate_name: str = "Candidate") -> Optional[bytes]:
    """Generate a professional PDF report from analysis results."""
    try:
        from fpdf import FPDF

        class ResumePDF(FPDF):
            def header(self):
                self.set_fill_color(15, 23, 42)
                self.rect(0, 0, 210, 25, 'F')
                self.set_font('Helvetica', 'B', 15)
                self.set_text_color(99, 179, 237)
                self.set_xy(10, 6)
                self.cell(0, 8, _safe('AI RESUME ANALYZER - PROFESSIONAL REPORT', 80), align='L')
                self.set_text_color(160, 160, 180)
                self.set_font('Helvetica', '', 9)
                self.set_xy(10, 16)
                self.cell(0, 6, _safe('Powered by Gemini AI + Advanced NLP', 60), align='L')
                self.ln(10)

            def footer(self):
                self.set_y(-15)
                self.set_font('Helvetica', 'I', 8)
                self.set_text_color(128, 128, 128)
                self.cell(0, 10, _safe(f'Page {self.page_no()} | AI Resume Analyzer | Confidential', 80), align='C')

        pdf = ResumePDF()
        pdf.set_auto_page_break(auto=True, margin=20)
        pdf.add_page()
        pdf.set_margins(15, 30, 15)

        def section_header(title: str):
            pdf.set_fill_color(20, 30, 55)
            pdf.set_text_color(99, 179, 237)
            pdf.set_font('Helvetica', 'B', 12)
            pdf.set_x(15)
            pdf.cell(180, 10, _safe(f'  {title}', 80), ln=True, fill=True)
            pdf.ln(2)

        def body_text(text: str, indent: int = 15):
            pdf.set_font('Helvetica', '', 10)
            pdf.set_text_color(40, 40, 60)
            pdf.set_x(indent)
            pdf.multi_cell(180 - (indent - 15), 6, _safe(str(text), 500))
            pdf.ln(1)

        def bullet_item(text: str, indent: int = 20):
            pdf.set_font('Helvetica', '', 10)
            pdf.set_text_color(40, 40, 60)
            pdf.set_x(indent)
            pdf.multi_cell(175 - (indent - 15), 6, f'- {_safe(str(text), 250)}')
            pdf.ln(1)

        # Candidate Header
        pdf.set_font('Helvetica', 'B', 20)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 12, _safe(candidate_name, 80), ln=True, align='C')

        career_field = analysis.get('career_field', 'Professional')
        exp_level = analysis.get('experience_level', 'mid').title()
        pdf.set_font('Helvetica', '', 11)
        pdf.set_text_color(80, 80, 100)
        pdf.cell(0, 8, _safe(f'{career_field}  |  {exp_level} Level', 80), ln=True, align='C')
        pdf.ln(5)

        # ATS Score
        ats_score = analysis.get('ats_score', 0)
        section_header('ATS SCORE ANALYSIS')
        if ats_score >= 75:
            score_color = (34, 197, 94)
            rating = 'STRONG'
        elif ats_score >= 60:
            score_color = (234, 179, 8)
            rating = 'AVERAGE'
        else:
            score_color = (239, 68, 68)
            rating = 'NEEDS IMPROVEMENT'

        pdf.set_fill_color(*score_color)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Helvetica', 'B', 28)
        pdf.set_x(15)
        pdf.cell(60, 18, _safe(f'{ats_score}/100', 20), align='C', fill=True)
        pdf.set_font('Helvetica', 'B', 14)
        pdf.set_x(80)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 18, _safe(f'Rating: {rating}', 30), align='L')
        pdf.ln(8)

        justification = analysis.get('resume_score_justification', '')
        if justification:
            body_text(_safe(justification, 500))
        pdf.ln(4)

        # Professional Summary
        section_header('PROFESSIONAL SUMMARY')
        summary = analysis.get('professional_summary', 'N/A')
        body_text(_safe(summary, 600))
        pdf.ln(4)

        # Top Role Matches
        section_header('TOP ROLE MATCHES')
        role_matches = analysis.get('role_matches', {})
        top_5 = list(role_matches.items())[:5]
        for role, score in top_5:
            pdf.set_font('Helvetica', 'B', 10)
            pdf.set_text_color(15, 23, 42)
            pdf.set_x(18)
            pdf.cell(80, 7, _safe(role, 40), align='L')
            pdf.set_text_color(99, 179, 237)
            pdf.cell(30, 7, _safe(f'{score}%', 10), align='R')
            pdf.ln(7)
        pdf.ln(4)

        # Strengths
        section_header('KEY STRENGTHS')
        for strength in analysis.get('strengths', []):
            bullet_item(_safe(str(strength), 200))
        pdf.ln(4)

        # Weaknesses
        section_header('AREAS FOR IMPROVEMENT')
        for weakness in analysis.get('weaknesses', []):
            bullet_item(_safe(str(weakness), 200))
        pdf.ln(4)

        # Missing Skills
        section_header('MISSING SKILLS ANALYSIS')
        missing_skills = analysis.get('missing_skills', {})
        for role, skills in missing_skills.items():
            pdf.set_font('Helvetica', 'B', 10)
            pdf.set_text_color(60, 60, 80)
            pdf.set_x(18)
            pdf.cell(0, 7, _safe(f'For {role}:', 60), ln=True)
            for skill in skills:
                bullet_item(_safe(str(skill), 100), indent=25)
        pdf.ln(4)

        # Recommendations
        section_header('ATS OPTIMIZATION RECOMMENDATIONS')
        for i, rec in enumerate(analysis.get('ats_recommendations', []), 1):
            pdf.set_font('Helvetica', 'B', 10)
            pdf.set_text_color(99, 179, 237)
            pdf.set_x(18)
            pdf.cell(10, 7, _safe(f'{i}.', 5), align='L')
            pdf.set_text_color(40, 40, 60)
            pdf.set_font('Helvetica', '', 10)
            pdf.multi_cell(165, 7, _safe(str(rec), 200))
            pdf.ln(1)
        pdf.ln(4)

        # Career Roadmap
        section_header('PERSONALIZED CAREER ROADMAP')
        roadmap = analysis.get('career_roadmap', {})
        phases = [
            ('30-Day Plan', roadmap.get('30_days', [])),
            ('90-Day Plan', roadmap.get('90_days', [])),
            ('6-Month Plan', roadmap.get('6_months', [])),
        ]
        for phase_name, actions in phases:
            pdf.set_font('Helvetica', 'B', 11)
            pdf.set_text_color(99, 179, 237)
            pdf.set_x(18)
            pdf.cell(0, 8, _safe(phase_name, 40), ln=True)
            for action in actions:
                bullet_item(_safe(str(action), 200), indent=25)
            pdf.ln(2)
        pdf.ln(2)

        # Salary
        # salary_data is the computed dict from ai_engine; salary_estimation is Gemini's dict.
        # Support both key schemas (old: min/max; new: inr_min/inr_max + inr_min_lpa/inr_max_lpa)
        section_header('SALARY ESTIMATION')
        salary_data       = analysis.get('salary_data', {})
        salary_estimation = analysis.get('salary_estimation', {})

        # Prefer computed salary_data (more reliable); fall back to Gemini estimation
        inr_range  = salary_data.get('inr_range', '')
        usd_range  = salary_data.get('usd_range', '')
        tier_label = salary_data.get('tier_label', '')
        inr_min    = salary_data.get('inr_min', salary_estimation.get('inr_min_lpa',
                      salary_estimation.get('min', 0)))
        inr_max    = salary_data.get('inr_max', salary_estimation.get('inr_max_lpa',
                      salary_estimation.get('max', 0)))
        sal_note   = salary_estimation.get('note', '')

        if inr_range or inr_min:
            pdf.set_font('Helvetica', 'B', 14)
            pdf.set_text_color(34, 197, 94)
            pdf.set_x(18)
            # Strip non-ASCII currency symbols for PDF compatibility
            safe_range = (inr_range if inr_range else f"INR {inr_min}L - {inr_max}L per annum")
            display_range = safe_range.replace('\u20b9', 'Rs.').replace('₹', 'Rs.')
            pdf.cell(0, 10, _safe(display_range, 80), ln=True)
            if usd_range:
                pdf.set_font('Helvetica', '', 11)
                pdf.set_text_color(100, 160, 100)
                pdf.set_x(18)
                pdf.cell(0, 8, _safe(usd_range, 60), ln=True)
            if tier_label:
                pdf.set_font('Helvetica', 'I', 10)
                pdf.set_text_color(80, 80, 100)
                pdf.set_x(18)
                pdf.cell(0, 7, _safe(str(tier_label), 60), ln=True)
            if sal_note:
                body_text(_safe(str(sal_note), 300))
        pdf.ln(4)

        # Interview Tips
        section_header('INTERVIEW PREPARATION TIPS')
        for tip in analysis.get('interview_tips', []):
            bullet_item(_safe(str(tip), 200))

        return bytes(pdf.output())

    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        return None
