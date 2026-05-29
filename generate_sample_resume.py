"""
Generates sample_resume.pdf for testing the AI Resume Analyzer.
Run: python generate_sample_resume.py
"""
from fpdf import FPDF, XPos, YPos

def s(t):
    """Encode text safely for Helvetica (latin-1)."""
    return t.encode("latin-1", errors="replace").decode("latin-1")

def generate():
    pdf = FPDF(format="A4")
    pdf.add_page()
    pdf.set_margins(18, 18, 18)
    W = 174

    def section(title):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(37, 99, 235)
        pdf.cell(W, 7, s(title.upper()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_draw_color(37, 99, 235)
        pdf.set_line_width(0.4)
        pdf.line(18, pdf.get_y(), 192, pdf.get_y())
        pdf.ln(2)

    def body(text, indent=0):
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        pdf.set_x(18 + indent)
        pdf.multi_cell(W - indent, 5, s(text))

    def bullet(text):
        body(f"- {text}", indent=4)

    # Header
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(W, 10, "Alex Morgan", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(W, 6,
             "alex.morgan@email.com  |  +1 (555) 234-5678  |  linkedin.com/in/alexmorgan",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.ln(5)

    # Summary
    section("Professional Summary")
    body("Results-driven Data Analyst with 3+ years of experience transforming complex "
         "datasets into actionable business insights. Proficient in Python, SQL, and "
         "Tableau with a strong foundation in statistical modeling and machine learning. "
         "Adept at collaborating with cross-functional teams to drive data-informed "
         "decisions and improve operational efficiency by up to 35%.")
    pdf.ln(4)

    # Experience
    section("Work Experience")

    for title, company, period, bullets in [
        ("Data Analyst", "TechCorp Solutions Inc.", "Jun 2022 - Present", [
            "Designed 15+ automated ETL pipelines in Python and Apache Airflow, reducing manual reporting time by 60%.",
            "Built Tableau dashboards adopted by 5 business units tracking a $12M revenue pipeline.",
            "Performed A/B testing and statistical analysis to optimize marketing campaigns yielding 22% uplift in CTR.",
            "Collaborated with ML engineers to deploy a customer churn model (XGBoost, 87% AUC) into production.",
        ]),
        ("Junior Data Analyst", "DataDriven Agency", "Aug 2021 - May 2022", [
            "Cleaned 500K+ record datasets using pandas and NumPy; documented data quality standards.",
            "Created weekly KPI reports using SQL (PostgreSQL) for non-technical stakeholders.",
            "Automated recurring Excel reports with Python scripts, saving ~8 hours per week.",
        ]),
        ("Data Science Intern", "FinTech Startup", "Jan 2021 - Jul 2021", [
            "Built a recommendation engine using collaborative filtering; improved click-through rate by 18%.",
            "Conducted exploratory data analysis on user behaviour logs using seaborn and matplotlib.",
        ]),
    ]:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(W*0.65, 6, s(f"{title}, {company}"), new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(W*0.35, 6, period, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
        pdf.ln(1)
        for b in bullets:
            bullet(b)
        pdf.ln(3)

    # Skills
    section("Technical Skills")
    skills = {
        "Languages":     "Python (pandas, NumPy, scikit-learn, matplotlib, seaborn), SQL, R",
        "Visualization": "Tableau, Power BI, Plotly, Looker Studio",
        "Databases":     "PostgreSQL, MySQL, BigQuery, MongoDB",
        "ML / AI":       "scikit-learn, XGBoost, Regression, Clustering, NLP basics",
        "Tools":         "Git, Docker, Apache Airflow, AWS S3, Google Cloud Platform",
        "Soft Skills":   "Communication, Problem-solving, Stakeholder management, Agile/Scrum",
    }
    for k, v in skills.items():
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(15, 23, 42)
        pdf.set_x(18)
        pdf.cell(32, 5, s(k + ":"), new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(W - 32, 5, s(v))
    pdf.ln(4)

    # Education
    section("Education")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(W*0.7, 6, "B.S. Computer Science, Minor in Statistics", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(W*0.3, 6, "2017 - 2021", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
    pdf.set_font("Helvetica", "I", 9.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(W, 5, "State University of New York  |  GPA: 3.7 / 4.0", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    # Certifications
    section("Certifications")
    for c in [
        "Google Data Analytics Professional Certificate, Coursera (2022)",
        "AWS Certified Cloud Practitioner, Amazon Web Services (2023)",
        "Tableau Desktop Specialist, Tableau (2022)",
    ]:
        bullet(c)
    pdf.ln(4)

    # Projects
    section("Projects")
    for title, desc in [
        ("Customer Churn Prediction Dashboard",
         "End-to-end ML pipeline: data ingestion, feature engineering, XGBoost model, Streamlit dashboard. 87% accuracy on hold-out set."),
        ("Real-Time Sales Analytics Pipeline",
         "Streaming pipeline with Apache Kafka and Python feeding a live Tableau dashboard tracking $2M weekly sales."),
    ]:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(W, 6, s(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        body(desc, indent=4)
        pdf.ln(2)

    pdf.output("sample_resume.pdf")
    print("  Sample resume saved -> sample_resume.pdf")

if __name__ == "__main__":
    generate()
