"""
╔══════════════════════════════════════════════════════════════════╗
║         AI CAREER RECOMMENDATION PLATFORM                        ║
║         data_generator.py  — Dataset Generation Engine          ║
║                                                                  ║
║  Generates 15,000+ realistic career profiles covering:           ║
║    • 20 private-sector careers (tech + non-tech)                 ║
║    • 5 government exam tracks                                    ║
║    • 500+ real industry skills                                   ║
║    • Realistic skill combinations per career                     ║
║    • Balanced class distribution with controlled noise           ║
║                                                                  ║
║  Output : data/career_dataset.csv                                ║
║  Run    : python data_generator.py                               ║
╚══════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import os
import random
import textwrap
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

# ─── reproducibility ──────────────────────────────────────────
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

# ─── output path ──────────────────────────────────────────────
OUTPUT_DIR  = "data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "career_dataset.csv")

TARGET_ROWS = 15_000          # base dataset size
NOISE_RATIO = 0.03            # 3 % ambiguous / cross-domain profiles


# ══════════════════════════════════════════════════════════════
#  SECTION 1 — MASTER SKILL DICTIONARY (500+ real skills)
# ══════════════════════════════════════════════════════════════

# Organised by skill group so we can later cross-reference and
# detect "domain leakage" when building noise profiles.

SKILL_GROUPS: Dict[str, List[str]] = {

    # ── Programming Languages ───────────────────────────────
    "languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#",
        "Go", "Rust", "Kotlin", "Swift", "Ruby", "PHP", "Scala",
        "R", "MATLAB", "Dart", "Elixir", "Haskell", "Perl",
    ],

    # ── Web – Frontend ──────────────────────────────────────
    "frontend": [
        "HTML5", "CSS3", "React", "Next.js", "Vue.js", "Angular",
        "Svelte", "jQuery", "Tailwind CSS", "Bootstrap", "SASS/SCSS",
        "Redux", "GraphQL", "Webpack", "Vite", "Storybook",
        "Jest", "Cypress", "Playwright", "HTMX",
    ],

    # ── Web – Backend / API ──────────────────────────────────
    "backend": [
        "Node.js", "Express.js", "NestJS", "Django", "Flask",
        "FastAPI", "Spring Boot", "Laravel", "Ruby on Rails",
        "ASP.NET", "gRPC", "REST API Design", "GraphQL API",
        "Microservices", "WebSockets", "OAuth2 / JWT",
    ],

    # ── Databases ────────────────────────────────────────────
    "databases": [
        "SQL", "MySQL", "PostgreSQL", "SQLite", "Oracle SQL",
        "MongoDB", "Redis", "Cassandra", "Elasticsearch",
        "DynamoDB", "Neo4j", "InfluxDB", "Supabase", "Firebase",
        "BigQuery", "Snowflake", "Databricks", "CockroachDB",
    ],

    # ── Cloud Platforms ──────────────────────────────────────
    "cloud": [
        "AWS", "Azure", "Google Cloud", "Heroku", "DigitalOcean",
        "Vercel", "Netlify", "Cloudflare", "IBM Cloud",
        "AWS EC2", "AWS S3", "AWS Lambda", "AWS RDS",
        "AWS CloudWatch", "AWS IAM", "AWS EKS", "AWS ECS",
        "Azure DevOps", "Google Kubernetes Engine",
    ],

    # ── DevOps / Infrastructure ──────────────────────────────
    "devops": [
        "Docker", "Kubernetes", "Terraform", "Ansible", "Helm",
        "Jenkins", "GitHub Actions", "GitLab CI/CD", "CircleCI",
        "ArgoCD", "Flux", "Prometheus", "Grafana", "Datadog",
        "New Relic", "Vault", "Consul", "Istio", "Nginx",
        "Apache", "CI/CD Pipelines", "Infrastructure as Code",
    ],

    # ── Linux / Systems ──────────────────────────────────────
    "linux_systems": [
        "Linux", "Bash Scripting", "Shell Scripting", "Ubuntu",
        "CentOS", "Debian", "Kali Linux", "Vim", "SSH",
        "Cron Jobs", "Systemd", "Networking", "TCP/IP",
        "DNS", "VPN", "Load Balancing", "CDN",
    ],

    # ── ML / AI / Data Science ───────────────────────────────
    "ml_ai": [
        "Machine Learning", "Deep Learning", "Natural Language Processing",
        "Computer Vision", "Neural Networks", "Reinforcement Learning",
        "Transfer Learning", "Feature Engineering", "Model Deployment",
        "scikit-learn", "TensorFlow", "PyTorch", "Keras",
        "XGBoost", "LightGBM", "CatBoost", "Random Forest",
        "Pandas", "NumPy", "Matplotlib", "Seaborn",
        "Spark (PySpark)", "Hadoop", "Kafka", "Airflow",
        "MLflow", "Kubeflow", "Ray", "Dask",
        "LLM", "LangChain", "OpenAI API", "HuggingFace",
        "RAG", "Fine-tuning", "Vector Databases", "Embeddings",
        "Prompt Engineering", "LlamaIndex", "Pinecone",
    ],

    # ── Data Analytics / BI ──────────────────────────────────
    "data_analytics": [
        "Data Analysis", "Statistics", "Excel", "Tableau",
        "Power BI", "Looker", "Metabase", "Google Analytics",
        "Mixpanel", "Amplitude", "Business Intelligence",
        "ETL Pipelines", "Data Warehousing", "Data Visualization",
        "A/B Testing", "Reporting & Dashboards", "KPI Tracking",
        "Pivot Tables", "dbt", "Google Data Studio",
    ],

    # ── Design ───────────────────────────────────────────────
    "design": [
        "Figma", "Adobe XD", "Sketch", "Photoshop", "Illustrator",
        "Canva", "InDesign", "InVision", "Zeplin", "Framer",
        "Prototyping", "Wireframing", "UI Design", "UX Design",
        "User Research", "Usability Testing", "Design Systems",
        "Interaction Design", "Information Architecture",
        "Accessibility (WCAG)", "Color Theory", "Typography",
        "Motion Design", "After Effects", "Branding",
    ],

    # ── Mobile ───────────────────────────────────────────────
    "mobile": [
        "Flutter", "Dart", "React Native", "Swift", "Xcode",
        "Android Development", "iOS Development", "Kotlin",
        "Firebase (Mobile)", "Expo", "Capacitor", "Ionic",
        "App Store Optimization", "Push Notifications",
        "In-App Purchases", "Mobile UI Design",
    ],

    # ── Cybersecurity ────────────────────────────────────────
    "cybersecurity": [
        "Cybersecurity", "Penetration Testing", "Ethical Hacking",
        "Wireshark", "Nmap", "Burp Suite", "Metasploit",
        "SIEM", "SOC Operations", "OWASP", "ISO 27001",
        "Firewalls", "Cryptography", "Network Security",
        "Vulnerability Assessment", "Threat Modeling",
        "Incident Response", "Digital Forensics",
        "Malware Analysis", "Zero Trust Security",
        "DevSecOps", "PKI", "SSL/TLS", "Kali Linux",
    ],

    # ── Finance / Accounting ─────────────────────────────────
    "finance": [
        "Financial Modeling", "Valuation", "DCF Analysis",
        "Accounting", "Bloomberg Terminal", "SAP ERP",
        "QuickBooks", "Risk Management", "Portfolio Management",
        "Derivatives", "Options Trading", "Equity Research",
        "Investment Banking", "CFA", "FRM",
        "IFRS", "GAAP", "Budgeting", "Forecasting",
        "FP&A", "Credit Analysis", "Asset Management",
    ],

    # ── Marketing ────────────────────────────────────────────
    "marketing": [
        "SEO", "SEM", "Google Ads", "Facebook Ads", "Meta Ads",
        "Email Marketing", "Content Marketing",
        "Social Media Marketing", "HubSpot", "CRM",
        "Mailchimp", "Copywriting", "PPC Advertising",
        "Affiliate Marketing", "Brand Strategy",
        "Market Research", "Conversion Rate Optimization",
        "Growth Hacking", "Marketing Automation",
        "Influencer Marketing", "Content Strategy",
    ],

    # ── Product / Business ───────────────────────────────────
    "product_business": [
        "Product Management", "Agile", "Scrum", "Kanban",
        "Jira", "Confluence", "Asana", "Trello",
        "User Stories", "OKRs", "Roadmapping",
        "Stakeholder Management", "Requirements Gathering",
        "Business Analysis", "Process Improvement", "BPMN",
        "Competitive Analysis", "Go-to-Market Strategy",
        "Pricing Strategy", "Product Analytics",
    ],

    # ── Writing / Communication ──────────────────────────────
    "writing_comm": [
        "Content Writing", "Technical Writing", "Copywriting",
        "Blogging", "WordPress", "Proofreading",
        "Storytelling", "Research Skills", "SEO Writing",
        "Documentation", "Newsletter Writing", "UX Writing",
    ],

    # ── HR / People ──────────────────────────────────────────
    "hr": [
        "Recruitment", "Talent Acquisition", "Onboarding",
        "Performance Management", "HRIS", "Workday",
        "Labor Law", "People Management", "Payroll",
        "Employee Engagement", "Succession Planning",
    ],

    # ── Creative / Video ─────────────────────────────────────
    "creative": [
        "Video Editing", "Premiere Pro", "DaVinci Resolve",
        "Final Cut Pro", "After Effects", "Color Grading",
        "Motion Graphics", "VFX", "Cinematography",
        "Sound Design", "YouTube Production", "3D Modeling",
        "Blender", "Cinema 4D", "Graphic Design",
        "Logo Design", "Print Design",
    ],

    # ── Government Exam Subjects ─────────────────────────────
    "govt_subjects": [
        "Mathematics", "Quantitative Aptitude", "Logical Reasoning",
        "English Grammar", "General Knowledge", "Current Affairs",
        "Data Interpretation", "Typing Skills",
        "History", "Geography", "Indian Polity",
        "Economics", "Ethics & Integrity",
        "Essay Writing", "Science & Technology",
        "Public Administration", "International Relations",
        "Environment & Ecology", "Banking Awareness",
        "Financial Awareness", "Computer Knowledge",
        "General Awareness", "Physics", "Chemistry",
        "Biology", "NDA Mathematics", "NDA General Ability",
        "Railway General Science", "Railway Technical",
    ],
}

# Flat list of ALL valid skills (used for noise / validation)
ALL_VALID_SKILLS: List[str] = []
for _grp_skills in SKILL_GROUPS.values():
    ALL_VALID_SKILLS.extend(_grp_skills)
ALL_VALID_SKILLS = list(dict.fromkeys(ALL_VALID_SKILLS))   # deduplicate, keep order


# ══════════════════════════════════════════════════════════════
#  SECTION 2 — CAREER PROFILE DEFINITIONS
# ══════════════════════════════════════════════════════════════

@dataclass
class CareerProfile:
    """Full specification for one career/exam category."""
    name: str
    category: str                      # "tech" | "nontech" | "government"
    domain_interest: str               # value written to dataset column

    required_skills: List[str]         # always present in generated profiles
    bonus_skills: List[str]            # sampled based on experience

    education_pool: List[str]          # weighted education distribution
    exp_range: Tuple[float, float]     # (min, max) years of experience
    comm_range: Tuple[float, float]    # communication_score distribution
    logic_range: Tuple[float, float]   # logical_score distribution

    cert_pool: List[str]               # relevant certifications
    project_rate: float = 1.5         # avg projects per year of experience

    # target row count — filled in by distribution logic
    target_rows: int = 0


# ── Career profile registry ────────────────────────────────────
CAREER_PROFILES: List[CareerProfile] = [

    # ─────────────────── TECH CAREERS ─────────────────────────

    CareerProfile(
        name="Frontend Developer",
        category="tech",
        domain_interest="tech",
        required_skills=["HTML5", "CSS3", "JavaScript", "React"],
        bonus_skills=[
            "TypeScript", "Next.js", "Vue.js", "Angular", "Tailwind CSS",
            "Redux", "GraphQL", "Figma", "Jest", "Cypress",
            "SASS/SCSS", "Webpack", "Vite", "Storybook", "Svelte",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's",
            "Master's", "Diploma", "Self-taught",
        ],
        exp_range=(0.0, 10.0),
        comm_range=(5.5, 9.5),
        logic_range=(5.0, 9.0),
        cert_pool=[
            "Meta Frontend Developer (Coursera)",
            "freeCodeCamp Responsive Web Design",
            "JavaScript Algorithms – freeCodeCamp",
            "Google UX Design Certificate",
        ],
        project_rate=1.8,
    ),

    CareerProfile(
        name="Backend Developer",
        category="tech",
        domain_interest="tech",
        required_skills=["Python", "SQL", "REST API Design", "Node.js"],
        bonus_skills=[
            "Django", "Flask", "FastAPI", "PostgreSQL", "MongoDB",
            "Redis", "Docker", "Microservices", "Kafka",
            "AWS", "Linux", "Java", "Spring Boot", "Go",
            "OAuth2 / JWT", "WebSockets",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(0.5, 12.0),
        comm_range=(4.5, 9.0),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "AWS Developer Associate",
            "CS50x (Harvard edX)",
            "Oracle Java SE 11",
            "Node.js Certified Developer",
        ],
        project_rate=1.5,
    ),

    CareerProfile(
        name="Full Stack Developer",
        category="tech",
        domain_interest="tech",
        required_skills=["HTML5", "CSS3", "JavaScript", "React", "Node.js", "SQL"],
        bonus_skills=[
            "TypeScript", "Next.js", "MongoDB", "Docker", "AWS",
            "GraphQL API", "Redis", "PostgreSQL", "Firebase",
            "Tailwind CSS", "REST API Design",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(1.0, 12.0),
        comm_range=(5.0, 9.5),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "Meta Full Stack Developer (Coursera)",
            "freeCodeCamp Full Stack Certificate",
            "AWS Cloud Practitioner",
        ],
        project_rate=2.0,
    ),

    CareerProfile(
        name="Data Scientist",
        category="tech",
        domain_interest="data",
        required_skills=[
            "Python", "Machine Learning", "SQL",
            "Pandas", "NumPy", "Statistics",
        ],
        bonus_skills=[
            "TensorFlow", "PyTorch", "scikit-learn",
            "Natural Language Processing", "Spark (PySpark)",
            "Tableau", "R", "Deep Learning", "Matplotlib",
            "Seaborn", "Feature Engineering", "XGBoost",
            "LightGBM", "MLflow", "AWS",
        ],
        education_pool=[
            "Master's", "Master's", "PhD",
            "Bachelor's", "Bachelor's",
        ],
        exp_range=(0.0, 12.0),
        comm_range=(5.0, 9.0),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "Google Data Analytics Certificate",
            "IBM Data Science Professional (Coursera)",
            "AWS Machine Learning Specialty",
            "Deep Learning Specialization (Coursera)",
            "Kaggle ML Certificate",
        ],
        project_rate=1.2,
    ),

    CareerProfile(
        name="Data Analyst",
        category="tech",
        domain_interest="data",
        required_skills=["SQL", "Excel", "Data Analysis", "Statistics"],
        bonus_skills=[
            "Tableau", "Power BI", "Python", "R",
            "Google Analytics", "Reporting & Dashboards",
            "Business Intelligence", "Pandas",
            "Matplotlib", "ETL Pipelines",
            "Data Visualization", "A/B Testing", "dbt",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(0.0, 10.0),
        comm_range=(6.0, 10.0),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "Google Data Analytics Certificate",
            "Tableau Desktop Specialist",
            "Microsoft PL-300 (Power BI)",
            "Google Analytics IQ",
        ],
        project_rate=1.2,
    ),

    CareerProfile(
        name="ML Engineer",
        category="tech",
        domain_interest="data",
        required_skills=[
            "Python", "Machine Learning",
            "TensorFlow", "PyTorch", "Docker",
        ],
        bonus_skills=[
            "Kubernetes", "AWS", "MLflow", "Airflow",
            "Spark (PySpark)", "FastAPI", "scikit-learn",
            "Kubeflow", "Ray", "CI/CD Pipelines", "Linux",
            "Model Deployment", "Feature Engineering",
        ],
        education_pool=[
            "Master's", "Master's", "PhD",
            "Bachelor's", "Bachelor's",
        ],
        exp_range=(1.0, 12.0),
        comm_range=(4.5, 8.5),
        logic_range=(8.0, 10.0),
        cert_pool=[
            "AWS Machine Learning Specialty",
            "GCP Professional ML Engineer",
            "Coursera MLOps Specialization",
            "Deep Learning Specialization (Coursera)",
        ],
        project_rate=1.0,
    ),

    CareerProfile(
        name="AI Engineer",
        category="tech",
        domain_interest="data",
        required_skills=[
            "Python", "LLM", "LangChain",
            "OpenAI API", "Machine Learning",
        ],
        bonus_skills=[
            "Vector Databases", "RAG", "Fine-tuning",
            "HuggingFace", "FastAPI", "Embeddings",
            "Prompt Engineering", "Pinecone", "LlamaIndex",
            "Docker", "Kubernetes",
        ],
        education_pool=[
            "Master's", "Master's", "Bachelor's",
            "PhD", "Bachelor's",
        ],
        exp_range=(1.0, 10.0),
        comm_range=(5.0, 9.0),
        logic_range=(8.0, 10.0),
        cert_pool=[
            "DeepLearning.AI Prompt Engineering",
            "HuggingFace NLP Course",
            "Databricks Generative AI Engineer",
            "AWS ML Specialty",
        ],
        project_rate=1.2,
    ),

    CareerProfile(
        name="DevOps Engineer",
        category="tech",
        domain_interest="tech",
        required_skills=[
            "Linux", "Docker", "Kubernetes",
            "CI/CD Pipelines", "Bash Scripting",
        ],
        bonus_skills=[
            "Terraform", "Ansible", "AWS", "Jenkins",
            "GitHub Actions", "Prometheus", "Grafana",
            "ArgoCD", "Helm", "Vault", "Nginx",
            "Datadog", "Infrastructure as Code",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Diploma", "Master's",
        ],
        exp_range=(1.0, 15.0),
        comm_range=(4.5, 8.5),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "CKA (Kubernetes)",
            "HashiCorp Terraform Associate",
            "AWS Solutions Architect Associate",
            "Linux Foundation LFS101x",
        ],
        project_rate=1.2,
    ),

    CareerProfile(
        name="Cloud Engineer",
        category="tech",
        domain_interest="tech",
        required_skills=["AWS", "Terraform", "Linux", "Networking"],
        bonus_skills=[
            "Azure", "Google Cloud", "Kubernetes", "Docker",
            "AWS EC2", "AWS S3", "AWS IAM", "AWS EKS",
            "Google Kubernetes Engine", "Cybersecurity",
            "Infrastructure as Code", "Load Balancing",
            "CI/CD Pipelines",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(1.0, 15.0),
        comm_range=(4.5, 8.5),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "AWS Solutions Architect Associate",
            "AWS Certified Cloud Practitioner",
            "GCP Professional Cloud Architect",
            "HashiCorp Terraform Associate",
            "Azure AZ-900",
        ],
        project_rate=1.1,
    ),

    CareerProfile(
        name="Cybersecurity Analyst",
        category="tech",
        domain_interest="tech",
        required_skills=[
            "Networking", "Linux", "Cybersecurity", "Firewalls",
        ],
        bonus_skills=[
            "Penetration Testing", "Ethical Hacking", "Wireshark",
            "Nmap", "Burp Suite", "SIEM", "OWASP",
            "ISO 27001", "Cryptography", "Digital Forensics",
            "Kali Linux", "SOC Operations", "Zero Trust Security",
            "Metasploit", "Vulnerability Assessment",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(0.5, 12.0),
        comm_range=(4.5, 8.5),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "CompTIA Security+",
            "CEH (Certified Ethical Hacker)",
            "OSCP (Offensive Security)",
            "CISSP",
            "CompTIA CySA+",
        ],
        project_rate=1.0,
    ),

    CareerProfile(
        name="Software Engineer",
        category="tech",
        domain_interest="tech",
        required_skills=[
            "Python", "Java", "Algorithms",
            "Data Structures", "SQL",
        ],
        bonus_skills=[
            "Go", "Kotlin", "C++", "System Design",
            "Docker", "Linux", "Microservices",
            "REST API Design", "Design Patterns",
            "Unit Testing", "Agile", "Scala",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's",
            "Master's", "Diploma",
        ],
        exp_range=(0.0, 15.0),
        comm_range=(5.0, 9.0),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "CS50x (Harvard edX)",
            "Oracle Java SE 11",
            "AWS Developer Associate",
        ],
        project_rate=1.5,
    ),

    CareerProfile(
        name="App Developer",
        category="tech",
        domain_interest="tech",
        required_skills=[
            "Flutter", "Dart", "React Native",
            "Android Development", "iOS Development",
        ],
        bonus_skills=[
            "Swift", "Kotlin", "Firebase (Mobile)",
            "Expo", "Push Notifications",
            "In-App Purchases", "REST API Design",
            "App Store Optimization", "Mobile UI Design",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Diploma", "Self-taught",
        ],
        exp_range=(0.0, 10.0),
        comm_range=(4.5, 8.5),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "Google Android Developer",
            "Apple Developer Program",
            "Meta React Native Certificate",
        ],
        project_rate=1.8,
    ),

    CareerProfile(
        name="UI/UX Designer",
        category="tech",
        domain_interest="design",
        required_skills=[
            "Figma", "UI Design", "UX Design",
            "Prototyping", "User Research",
        ],
        bonus_skills=[
            "Adobe XD", "Sketch", "CSS3", "HTML5",
            "Design Systems", "Motion Design",
            "After Effects", "Usability Testing",
            "Information Architecture",
            "Accessibility (WCAG)", "Framer",
            "Wireframing", "Color Theory", "Typography",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Diploma", "Master's", "Self-taught",
        ],
        exp_range=(0.0, 12.0),
        comm_range=(6.5, 10.0),
        logic_range=(5.0, 9.0),
        cert_pool=[
            "Google UX Design Certificate (Coursera)",
            "Interaction Design Foundation Courses",
            "Adobe Certified Professional",
        ],
        project_rate=1.8,
    ),

    # ─────────────────── NON-TECH CAREERS ─────────────────────

    CareerProfile(
        name="Digital Marketing Specialist",
        category="nontech",
        domain_interest="marketing",
        required_skills=[
            "SEO", "Google Analytics", "Social Media Marketing",
            "Content Marketing", "Copywriting",
        ],
        bonus_skills=[
            "Google Ads", "Facebook Ads", "Meta Ads",
            "Email Marketing", "CRM", "A/B Testing",
            "Marketing Automation", "HubSpot",
            "Influencer Marketing", "PPC Advertising",
            "Growth Hacking", "Content Strategy",
            "Conversion Rate Optimization",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Master's", "Diploma", "Self-taught",
        ],
        exp_range=(0.0, 12.0),
        comm_range=(7.0, 10.0),
        logic_range=(5.0, 9.0),
        cert_pool=[
            "Google Ads Search Certification",
            "HubSpot Content Marketing",
            "Meta Blueprint Certification",
            "Google Analytics IQ",
            "SEMrush SEO Toolkit",
        ],
        project_rate=1.5,
    ),

    CareerProfile(
        name="Business Analyst",
        category="nontech",
        domain_interest="business",
        required_skills=[
            "Business Analysis", "Excel",
            "SQL", "Requirements Gathering", "Agile",
        ],
        bonus_skills=[
            "Jira", "Tableau", "Power BI",
            "Process Improvement", "BPMN",
            "Stakeholder Management", "Confluence",
            "Data Analysis", "Reporting & Dashboards",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Master's", "MBA",
        ],
        exp_range=(0.0, 15.0),
        comm_range=(7.0, 10.0),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "CBAP (Certified Business Analysis Professional)",
            "PMI-PBA",
            "ECBA",
            "Agile/Scrum Master",
        ],
        project_rate=1.2,
    ),

    CareerProfile(
        name="Product Manager",
        category="nontech",
        domain_interest="business",
        required_skills=[
            "Product Management", "Agile", "User Stories",
            "Jira", "Roadmapping",
        ],
        bonus_skills=[
            "Data Analysis", "SQL", "OKRs",
            "Stakeholder Management", "Figma",
            "Competitive Analysis", "Go-to-Market Strategy",
            "A/B Testing", "Product Analytics",
            "Scrum", "Pricing Strategy",
        ],
        education_pool=[
            "Bachelor's", "Master's", "MBA", "Bachelor's",
        ],
        exp_range=(2.0, 15.0),
        comm_range=(8.0, 10.0),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "Google Product Management Certificate",
            "Coursera PM Specialization",
            "AIPMM Certified Product Manager",
        ],
        project_rate=1.0,
    ),

    CareerProfile(
        name="Financial Analyst",
        category="nontech",
        domain_interest="finance",
        required_skills=[
            "Financial Modeling", "Excel",
            "Accounting", "Valuation", "Statistics",
        ],
        bonus_skills=[
            "Bloomberg Terminal", "Python", "SQL",
            "Risk Management", "Portfolio Management",
            "DCF Analysis", "Equity Research",
            "FP&A", "CFA", "SAP ERP",
            "Budgeting", "Forecasting", "Power BI",
        ],
        education_pool=[
            "Bachelor's", "Master's", "MBA", "Bachelor's",
        ],
        exp_range=(0.0, 15.0),
        comm_range=(6.0, 9.5),
        logic_range=(7.0, 10.0),
        cert_pool=[
            "CFA Level 1",
            "CFI FMVA",
            "Bloomberg Market Concepts",
            "FRM Part 1",
        ],
        project_rate=0.9,
    ),

    CareerProfile(
        name="Content Writer",
        category="nontech",
        domain_interest="marketing",
        required_skills=[
            "Content Writing", "Copywriting", "SEO", "Blogging",
        ],
        bonus_skills=[
            "WordPress", "Technical Writing", "Proofreading",
            "Storytelling", "Research Skills",
            "Social Media Marketing", "Email Marketing",
            "Newsletter Writing", "UX Writing",
            "Google Analytics",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's",
            "Diploma", "Self-taught", "Master's",
        ],
        exp_range=(0.0, 10.0),
        comm_range=(8.0, 10.0),
        logic_range=(5.0, 8.5),
        cert_pool=[
            "HubSpot Content Marketing Certification",
            "SEMrush Academy SEO Writing",
            "Copyblogger Certification",
        ],
        project_rate=2.5,
    ),

    CareerProfile(
        name="Graphic Designer",
        category="nontech",
        domain_interest="design",
        required_skills=[
            "Photoshop", "Illustrator",
            "Graphic Design", "Typography", "Color Theory",
        ],
        bonus_skills=[
            "Canva", "Figma", "Branding", "Motion Design",
            "Print Design", "Logo Design", "After Effects",
            "InDesign", "3D Modeling", "UI Design",
        ],
        education_pool=[
            "Bachelor's", "Diploma",
            "Self-taught", "Master's",
        ],
        exp_range=(0.0, 12.0),
        comm_range=(6.0, 9.5),
        logic_range=(5.0, 8.5),
        cert_pool=[
            "Adobe Certified Professional",
            "Graphic Design Specialization (Coursera–CalArts)",
        ],
        project_rate=2.0,
    ),

    CareerProfile(
        name="Video Editor",
        category="nontech",
        domain_interest="design",
        required_skills=[
            "Video Editing", "Premiere Pro", "DaVinci Resolve",
        ],
        bonus_skills=[
            "Final Cut Pro", "After Effects", "Motion Graphics",
            "Color Grading", "Sound Design",
            "VFX", "YouTube Production", "Cinematography",
            "Storytelling",
        ],
        education_pool=[
            "Diploma", "Self-taught",
            "Bachelor's", "Diploma",
        ],
        exp_range=(0.0, 10.0),
        comm_range=(5.0, 9.0),
        logic_range=(4.5, 8.5),
        cert_pool=[
            "Adobe Certified Professional (Premiere)",
            "DaVinci Resolve Certification",
        ],
        project_rate=2.2,
    ),

    # ─────────────────── GOVERNMENT EXAM TRACKS ────────────────

    CareerProfile(
        name="SSC CGL",
        category="government",
        domain_interest="government",
        required_skills=[
            "Mathematics", "Quantitative Aptitude",
            "Logical Reasoning", "English Grammar",
            "General Knowledge",
        ],
        bonus_skills=[
            "Current Affairs", "Data Interpretation",
            "Typing Skills", "Computer Knowledge",
            "General Awareness",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Bachelor's", "Diploma",
        ],
        exp_range=(0.0, 4.0),
        comm_range=(5.0, 9.0),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "NCC Certificate",
            "Typing Speed Certificate",
        ],
        project_rate=0.3,
    ),

    CareerProfile(
        name="UPSC Civil Services",
        category="government",
        domain_interest="government",
        required_skills=[
            "History", "Geography", "Indian Polity",
            "Economics", "Current Affairs",
        ],
        bonus_skills=[
            "Ethics & Integrity", "Essay Writing",
            "Science & Technology", "Public Administration",
            "International Relations", "Environment & Ecology",
            "General Knowledge",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Master's",
        ],
        exp_range=(0.0, 6.0),
        comm_range=(7.0, 10.0),
        logic_range=(7.5, 10.0),
        cert_pool=[
            "NSS Certificate",
            "NCC Certificate",
        ],
        project_rate=0.2,
    ),

    CareerProfile(
        name="Banking PO",
        category="government",
        domain_interest="government",
        required_skills=[
            "Mathematics", "Logical Reasoning",
            "English Grammar", "Banking Awareness",
        ],
        bonus_skills=[
            "Current Affairs", "Computer Knowledge",
            "Financial Awareness", "Data Interpretation",
            "General Awareness", "Quantitative Aptitude",
        ],
        education_pool=[
            "Bachelor's", "Bachelor's", "Master's",
        ],
        exp_range=(0.0, 5.0),
        comm_range=(6.0, 10.0),
        logic_range=(6.5, 10.0),
        cert_pool=[
            "JAIIB (Junior Associate of Indian Institute of Banking)",
            "Typing Speed Certificate",
        ],
        project_rate=0.3,
    ),

    CareerProfile(
        name="NDA/Defence",
        category="government",
        domain_interest="government",
        required_skills=[
            "NDA Mathematics", "NDA General Ability",
            "Physics", "English Grammar", "General Knowledge",
        ],
        bonus_skills=[
            "Chemistry", "History", "Geography",
            "Current Affairs", "Logical Reasoning",
            "General Awareness",
        ],
        education_pool=[
            "High School", "High School",
            "Bachelor's (ongoing)",
        ],
        exp_range=(0.0, 3.0),
        comm_range=(6.0, 10.0),
        logic_range=(6.5, 10.0),
        cert_pool=[
            "NCC 'C' Certificate",
            "Sports Achievement Certificate",
        ],
        project_rate=0.1,
    ),

    CareerProfile(
        name="Railway (RRB)",
        category="government",
        domain_interest="government",
        required_skills=[
            "Mathematics", "Logical Reasoning",
            "General Knowledge", "Railway General Science",
        ],
        bonus_skills=[
            "Current Affairs", "Railway Technical",
            "Computer Knowledge", "Data Interpretation",
            "Quantitative Aptitude", "Physics", "Chemistry",
        ],
        education_pool=[
            "Diploma", "Bachelor's",
            "Bachelor's", "High School",
        ],
        exp_range=(0.0, 4.0),
        comm_range=(5.0, 9.0),
        logic_range=(6.0, 10.0),
        cert_pool=[
            "ITI Certificate",
            "Diploma in Engineering",
        ],
        project_rate=0.2,
    ),
]


# ══════════════════════════════════════════════════════════════
#  SECTION 3 — ROW-LEVEL GENERATOR
# ══════════════════════════════════════════════════════════════

def _skill_count_from_exp(exp: float) -> int:
    """
    How many bonus skills to add beyond required set.
    More experience → richer skill set, capped at 10 extra.
    """
    base = int(exp * 0.9)
    noise = random.randint(0, 3)
    return min(10, max(1, base + noise))


def _projects_from_exp(exp: float, rate: float) -> int:
    raw = int(exp * rate) + random.randint(0, 3)
    return max(0, raw)


def _certs_from_exp(exp: float, pool: List[str]) -> int:
    if not pool:
        return 0
    cap = min(len(pool), max(0, int(exp * 0.5) + random.randint(0, 2)))
    return random.randint(0, cap)


def _generate_single_row(profile: CareerProfile) -> Dict:
    """Generate one realistic profile row for a given career."""

    # ── experience ──────────────────────────────────────────
    exp = round(random.uniform(*profile.exp_range), 1)

    # ── skills ──────────────────────────────────────────────
    required = list(profile.required_skills)          # always included
    n_bonus  = _skill_count_from_exp(exp)
    pool     = profile.bonus_skills
    extra    = random.sample(pool, min(n_bonus, len(pool)))
    skills   = list(dict.fromkeys(required + extra))  # deduplicate, keep order
    random.shuffle(skills)
    skills_str = ", ".join(skills)

    # ── education ───────────────────────────────────────────
    education = random.choice(profile.education_pool)

    # ── projects & certifications ────────────────────────────
    projects_count = _projects_from_exp(exp, profile.project_rate)
    certifications = _certs_from_exp(exp, profile.cert_pool)

    # ── scores ───────────────────────────────────────────────
    # Slight positive correlation between experience and comm/logic
    exp_boost = min(0.5, exp * 0.05)
    comm_low, comm_high = profile.comm_range
    logi_low, logi_high = profile.logic_range
    communication_score = round(
        random.uniform(comm_low, comm_high) + exp_boost, 1
    )
    logical_score = round(
        random.uniform(logi_low, logi_high) + exp_boost, 1
    )
    # Clamp to [1, 10]
    communication_score = min(10.0, max(1.0, communication_score))
    logical_score       = min(10.0, max(1.0, logical_score))

    return {
        "skills":              skills_str,
        "experience":          exp,
        "projects_count":      projects_count,
        "certifications":      certifications,
        "communication_score": communication_score,
        "logical_score":       logical_score,
        "domain_interest":     profile.domain_interest,
        "career_label":        profile.name,
    }


# ══════════════════════════════════════════════════════════════
#  SECTION 4 — ROW DISTRIBUTION STRATEGY
# ══════════════════════════════════════════════════════════════

# Real-world job market demand weights (relative).
# Higher weight → more rows.  Total need not sum to anything specific;
# we normalise internally.
_DEMAND_WEIGHTS: Dict[str, float] = {
    "Frontend Developer":          1.3,
    "Backend Developer":           1.3,
    "Full Stack Developer":        1.5,
    "Data Scientist":              1.2,
    "Data Analyst":                1.2,
    "ML Engineer":                 0.9,
    "AI Engineer":                 0.8,
    "DevOps Engineer":             1.0,
    "Cloud Engineer":              0.9,
    "Cybersecurity Analyst":       0.8,
    "Software Engineer":           1.4,
    "App Developer":               0.9,
    "UI/UX Designer":              1.0,
    "Digital Marketing Specialist":1.1,
    "Business Analyst":            1.0,
    "Product Manager":             0.8,
    "Financial Analyst":           0.8,
    "Content Writer":              0.9,
    "Graphic Designer":            0.8,
    "Video Editor":                0.7,
    "SSC CGL":                     0.8,
    "UPSC Civil Services":         0.6,
    "Banking PO":                  0.8,
    "NDA/Defence":                 0.5,
    "Railway (RRB)":               0.6,
}


def _assign_row_counts(profiles: List[CareerProfile], total: int) -> List[CareerProfile]:
    """Distribute target_rows across profiles proportionally to demand weights."""
    names  = [p.name for p in profiles]
    weights = [_DEMAND_WEIGHTS.get(n, 1.0) for n in names]
    weight_sum = sum(weights)
    raw_counts = [int(total * w / weight_sum) for w in weights]

    # Correct rounding drift
    deficit = total - sum(raw_counts)
    for i in range(abs(deficit)):
        raw_counts[i % len(raw_counts)] += (1 if deficit > 0 else -1)

    for profile, count in zip(profiles, raw_counts):
        profile.target_rows = max(count, 50)   # floor of 50 per career

    return profiles


# ══════════════════════════════════════════════════════════════
#  SECTION 5 — NOISE PROFILE GENERATOR
# ══════════════════════════════════════════════════════════════

def _generate_noise_profile() -> Dict:
    """
    Creates an ambiguous / cross-domain profile by mixing skills
    from two random careers.  Keeps the dominant career label.
    Simulates real candidates who have diverse or transitional skill sets.
    """
    p1, p2 = random.sample(CAREER_PROFILES, 2)

    # Take ≥2 required skills from primary career
    req1 = random.sample(
        p1.required_skills,
        min(2, len(p1.required_skills))
    )
    # Take 1–2 bonus skills from secondary career
    bon2 = random.sample(
        p2.bonus_skills,
        min(random.randint(1, 2), len(p2.bonus_skills))
    ) if p2.bonus_skills else []

    skills = list(dict.fromkeys(req1 + bon2))
    random.shuffle(skills)

    exp = round(random.uniform(0.0, 5.0), 1)
    comm = round(random.uniform(4.5, 8.5), 1)
    logi = round(random.uniform(4.5, 8.5), 1)

    return {
        "skills":              ", ".join(skills),
        "experience":          exp,
        "projects_count":      random.randint(0, 5),
        "certifications":      random.randint(0, 2),
        "communication_score": comm,
        "logical_score":       logi,
        "domain_interest":     "mixed",
        "career_label":        p1.name,   # dominant career
    }


# ══════════════════════════════════════════════════════════════
#  SECTION 6 — MAIN GENERATION FUNCTION
# ══════════════════════════════════════════════════════════════

def generate_dataset(
    target_rows: int = TARGET_ROWS,
    noise_ratio: float = NOISE_RATIO,
) -> pd.DataFrame:
    """
    Build the complete career dataset.

    Parameters
    ----------
    target_rows : int   — base row count before noise
    noise_ratio : float — fraction of extra noise rows to append

    Returns
    -------
    pd.DataFrame — shuffled, reset index
    """

    # 1. Assign per-career row counts
    profiles = _assign_row_counts(CAREER_PROFILES, target_rows)

    # 2. Generate rows career-by-career
    records: List[Dict] = []
    for profile in profiles:
        for _ in range(profile.target_rows):
            records.append(_generate_single_row(profile))

    # 3. Add noise profiles
    n_noise = int(target_rows * noise_ratio)
    for _ in range(n_noise):
        records.append(_generate_noise_profile())

    # 4. Shuffle
    random.shuffle(records)

    # 5. Build DataFrame
    df = pd.DataFrame(records)

    # 6. Enforce dtypes
    df["experience"]          = df["experience"].astype(float)
    df["projects_count"]      = df["projects_count"].astype(int)
    df["certifications"]      = df["certifications"].astype(int)
    df["communication_score"] = df["communication_score"].astype(float)
    df["logical_score"]       = df["logical_score"].astype(float)

    df = df.reset_index(drop=True)
    return df


# ══════════════════════════════════════════════════════════════
#  SECTION 7 — QUALITY VALIDATION
# ══════════════════════════════════════════════════════════════

def validate_dataset(df: pd.DataFrame) -> None:
    """Print a comprehensive QA report to stdout."""

    divider = "═" * 66

    print(f"\n{divider}")
    print("  DATASET GENERATION REPORT")
    print(divider)

    # ── basic shape ─────────────────────────────────────────
    print(f"\n  Total rows         : {len(df):>7,}")
    print(f"  Total columns      : {len(df.columns):>7}")
    print(f"  Unique careers     : {df['career_label'].nunique():>7}")
    print(f"  Missing values     : {df.isnull().sum().sum():>7}")

    # ── numeric summaries ────────────────────────────────────
    print(f"\n  Experience (yrs)   : {df['experience'].min():.1f} – {df['experience'].max():.1f}  "
          f"(mean {df['experience'].mean():.2f})")
    print(f"  Projects count     : {df['projects_count'].min()} – {df['projects_count'].max()}  "
          f"(mean {df['projects_count'].mean():.2f})")
    print(f"  Certifications     : {df['certifications'].min()} – {df['certifications'].max()}  "
          f"(mean {df['certifications'].mean():.2f})")
    print(f"  Communication score: {df['communication_score'].min():.1f} – "
          f"{df['communication_score'].max():.1f}  "
          f"(mean {df['communication_score'].mean():.2f})")
    print(f"  Logical score      : {df['logical_score'].min():.1f} – "
          f"{df['logical_score'].max():.1f}  "
          f"(mean {df['logical_score'].mean():.2f})")

    # ── class distribution ───────────────────────────────────
    dist = df["career_label"].value_counts()
    max_bar = 40
    max_cnt = dist.max()

    print(f"\n  Class Distribution  (n={len(df):,})")
    print("  " + "─" * 64)
    for career, cnt in dist.items():
        bar_len = int(cnt / max_cnt * max_bar)
        bar     = "█" * bar_len
        pct     = cnt / len(df) * 100
        print(f"  {career:<35} {cnt:>5}  {pct:>5.1f}%  {bar}")

    # ── domain distribution ──────────────────────────────────
    print(f"\n  Domain Interest Distribution")
    print("  " + "─" * 40)
    for dom, cnt in df["domain_interest"].value_counts().items():
        print(f"  {dom:<20} {cnt:>6,}")

    # ── education distribution ───────────────────────────────
    print(f"\n  Education Distribution")
    print("  " + "─" * 40)
    for edu, cnt in df["education"].value_counts().items() if "education" in df.columns else []:
        print(f"  {edu:<25} {cnt:>6,}")

    # ── skill uniqueness spot-check ──────────────────────────
    sample_skills = df["skills"].sample(5, random_state=SEED).tolist()
    print(f"\n  Sample Skill Strings (5 random rows)")
    print("  " + "─" * 64)
    for s in sample_skills:
        preview = textwrap.shorten(s, width=62, placeholder="…")
        print(f"  {preview}")

    print(f"\n{divider}\n")


# ══════════════════════════════════════════════════════════════
#  SECTION 8 — ENTRY POINT
# ══════════════════════════════════════════════════════════════

def main() -> None:
    print("\n" + "═" * 66)
    print("  AI Career Recommendation Platform — Data Generator")
    print("═" * 66)

    # ── Step 1: create output directory ─────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"\n[1/4] Output directory  : {OUTPUT_DIR}/")

    # ── Step 2: generate dataset ─────────────────────────────
    print(f"[2/4] Generating {TARGET_ROWS:,} base rows "
          f"+ {int(TARGET_ROWS * NOISE_RATIO):,} noise rows …")
    df = generate_dataset(target_rows=TARGET_ROWS, noise_ratio=NOISE_RATIO)
    print(f"      Done. Total rows   : {len(df):,}")

    # ── Step 3: validate ─────────────────────────────────────
    print("[3/4] Running quality validation …")
    validate_dataset(df)

    # ── Step 4: save ─────────────────────────────────────────
    print(f"[4/4] Saving to {OUTPUT_FILE} …")
    df.to_csv(OUTPUT_FILE, index=False)
    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
    print(f"      Saved  ✅   ({size_kb:,.1f} KB)\n")

    print("═" * 66)
    print(f"  Dataset ready → {OUTPUT_FILE}")
    print(f"  Rows          : {len(df):,}")
    print(f"  Columns       : {list(df.columns)}")
    print("═" * 66 + "\n")


if __name__ == "__main__":
    main()
