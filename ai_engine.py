"""
ai_engine.py - AI Resume Engine v4
UPGRADES:
  - 44 roles (added 6 new niche roles)
  - Per-domain semantic TF-IDF weighting (bi-gram aware)
  - 8-factor ATS with skill-depth sub-score
  - Dynamic salary: 28 domain bands × 6 tiers × skill multipliers × cert boost
  - Context-injected Gemini prompts (profile-quality aware, India-context aware)
  - Strict weak-profile honest fallback
  - Confidence + authenticity scores
  - Radar data generation
"""

import re
import json
import logging
import hashlib
import numpy as np
from typing import Tuple, Optional

try:
    from google import genai
    NEW_SDK = True
except ImportError:
    try:
        import google.generativeai as genai_old
        NEW_SDK = False
    except ImportError:
        genai = None
        NEW_SDK = False

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from utils import (
    detect_sections, count_action_verbs, count_metrics, word_count,
    infer_experience_years, detect_career_domain, compute_authenticity_score,
    ResumeValidationResult, ALL_CAREER_KEYWORDS, CAREER_DOMAIN_KEYWORDS,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# SALARY BANDS  (INR Lakhs Per Annum)
# domain → experience_tier → (min_L, max_L)
# ══════════════════════════════════════════════════════════════════════════════
SALARY_BANDS_INR = {
    "Software Engineering":      {"fresher_weak":(2.0,3.5),"fresher_strong":(4.5,9.0),"junior":(6.0,12.0),"mid":(12.0,22.0),"senior":(22.0,45.0),"lead":(35.0,70.0)},
    "AI/ML":                     {"fresher_weak":(3.0,5.0),"fresher_strong":(6.0,12.0),"junior":(10.0,18.0),"mid":(18.0,35.0),"senior":(35.0,65.0),"lead":(55.0,100.0)},
    "Data & Analytics":          {"fresher_weak":(2.0,4.0),"fresher_strong":(4.0,8.5),"junior":(6.0,12.0),"mid":(12.0,22.0),"senior":(20.0,40.0),"lead":(35.0,65.0)},
    "DevOps & Cloud":            {"fresher_weak":(2.5,4.5),"fresher_strong":(5.0,10.0),"junior":(8.0,15.0),"mid":(15.0,28.0),"senior":(28.0,55.0),"lead":(45.0,80.0)},
    "Cybersecurity":             {"fresher_weak":(2.5,4.5),"fresher_strong":(5.0,10.0),"junior":(8.0,16.0),"mid":(15.0,30.0),"senior":(28.0,55.0),"lead":(50.0,90.0)},
    "UI/UX Design":              {"fresher_weak":(1.8,3.0),"fresher_strong":(3.5,7.0),"junior":(5.0,10.0),"mid":(10.0,20.0),"senior":(18.0,35.0),"lead":(30.0,55.0)},
    "Graphic Design":            {"fresher_weak":(1.5,2.5),"fresher_strong":(2.5,5.0),"junior":(3.5,7.0),"mid":(6.0,12.0),"senior":(10.0,20.0),"lead":(18.0,35.0)},
    "Marketing":                 {"fresher_weak":(1.8,3.0),"fresher_strong":(3.0,6.0),"junior":(4.0,9.0),"mid":(8.0,16.0),"senior":(15.0,30.0),"lead":(25.0,50.0)},
    "Sales":                     {"fresher_weak":(1.8,3.5),"fresher_strong":(3.0,6.0),"junior":(4.0,10.0),"mid":(8.0,18.0),"senior":(15.0,35.0),"lead":(25.0,60.0)},
    "Customer Support & BPO":    {"fresher_weak":(1.5,2.5),"fresher_strong":(2.0,3.5),"junior":(2.5,4.5),"mid":(4.0,8.0),"senior":(7.0,14.0),"lead":(12.0,22.0)},
    "HR & Talent":               {"fresher_weak":(1.8,3.0),"fresher_strong":(2.5,5.0),"junior":(3.5,7.0),"mid":(6.0,13.0),"senior":(12.0,25.0),"lead":(20.0,40.0)},
    "Finance & Accounting":      {"fresher_weak":(2.0,3.5),"fresher_strong":(3.5,7.0),"junior":(5.0,10.0),"mid":(9.0,18.0),"senior":(16.0,35.0),"lead":(30.0,60.0)},
    "Banking & Financial Services":{"fresher_weak":(2.5,4.0),"fresher_strong":(4.0,8.0),"junior":(6.0,12.0),"mid":(10.0,22.0),"senior":(20.0,45.0),"lead":(38.0,75.0)},
    "Healthcare":                {"fresher_weak":(2.0,3.5),"fresher_strong":(3.0,6.0),"junior":(4.0,9.0),"mid":(8.0,18.0),"senior":(15.0,35.0),"lead":(28.0,60.0)},
    "Education & Training":      {"fresher_weak":(1.5,2.5),"fresher_strong":(2.5,4.5),"junior":(3.0,6.0),"mid":(5.0,10.0),"senior":(9.0,18.0),"lead":(15.0,30.0)},
    "Legal":                     {"fresher_weak":(2.0,4.0),"fresher_strong":(4.0,8.0),"junior":(6.0,13.0),"mid":(12.0,25.0),"senior":(22.0,50.0),"lead":(40.0,80.0)},
    "Operations & Supply Chain": {"fresher_weak":(1.8,3.0),"fresher_strong":(2.8,5.5),"junior":(4.0,8.0),"mid":(7.0,15.0),"senior":(13.0,28.0),"lead":(22.0,45.0)},
    "Mechanical Engineering":    {"fresher_weak":(1.8,3.0),"fresher_strong":(3.0,6.0),"junior":(4.5,9.0),"mid":(8.0,16.0),"senior":(14.0,30.0),"lead":(25.0,50.0)},
    "Civil Engineering":         {"fresher_weak":(1.5,2.8),"fresher_strong":(2.5,5.5),"junior":(4.0,8.0),"mid":(7.0,15.0),"senior":(13.0,28.0),"lead":(22.0,45.0)},
    "Electrical & Electronics":  {"fresher_weak":(1.8,3.0),"fresher_strong":(3.0,6.0),"junior":(4.5,9.0),"mid":(8.0,16.0),"senior":(14.0,30.0),"lead":(24.0,48.0)},
    "Content & Writing":         {"fresher_weak":(1.2,2.5),"fresher_strong":(2.5,5.0),"junior":(3.5,7.0),"mid":(6.0,12.0),"senior":(10.0,20.0),"lead":(18.0,35.0)},
    "Product Management":        {"fresher_weak":(3.0,5.0),"fresher_strong":(5.0,10.0),"junior":(8.0,16.0),"mid":(15.0,30.0),"senior":(28.0,55.0),"lead":(45.0,90.0)},
    "Retail & E-commerce":       {"fresher_weak":(1.2,2.2),"fresher_strong":(2.0,4.0),"junior":(3.0,6.0),"mid":(5.0,10.0),"senior":(9.0,18.0),"lead":(15.0,30.0)},
    "Embedded & IoT":            {"fresher_weak":(2.0,3.5),"fresher_strong":(3.5,7.0),"junior":(5.5,10.0),"mid":(10.0,20.0),"senior":(18.0,35.0),"lead":(30.0,55.0)},
    "Consulting & Strategy":     {"fresher_weak":(3.0,5.0),"fresher_strong":(5.5,12.0),"junior":(9.0,18.0),"mid":(15.0,30.0),"senior":(28.0,60.0),"lead":(50.0,100.0)},
    "Logistics & Transportation":{"fresher_weak":(1.5,2.5),"fresher_strong":(2.5,5.0),"junior":(3.5,7.0),"mid":(6.0,12.0),"senior":(10.0,22.0),"lead":(18.0,35.0)},
    "Media & Entertainment":     {"fresher_weak":(1.2,2.2),"fresher_strong":(2.5,5.5),"junior":(3.5,8.0),"mid":(7.0,15.0),"senior":(12.0,25.0),"lead":(20.0,40.0)},
    "Architecture & Interior Design":{"fresher_weak":(1.5,2.8),"fresher_strong":(2.8,5.5),"junior":(4.0,8.0),"mid":(7.0,15.0),"senior":(13.0,28.0),"lead":(22.0,45.0)},
    "_default":                  {"fresher_weak":(1.5,3.0),"fresher_strong":(3.0,6.0),"junior":(4.0,9.0),"mid":(8.0,16.0),"senior":(14.0,28.0),"lead":(22.0,45.0)},
}


# ══════════════════════════════════════════════════════════════════════════════
# ROLE SKILL TAXONOMY (44 roles)
# ══════════════════════════════════════════════════════════════════════════════
ROLE_SKILLS = {
    # ── Software ──────────────────────────────────────────────────────────────
    "Software Engineer":        ["python","java","javascript","c++","c#","go","algorithms","data structures","system design","git","agile","rest api","microservices","docker","kubernetes","ci/cd","linux","sql","nosql","unit testing","oop","design patterns","debugging"],
    "Frontend Developer":       ["html","css","javascript","react","vue","angular","typescript","responsive design","sass","webpack","figma","tailwind","next.js","redux","accessibility","performance optimization","browser compatibility","jest","storybook"],
    "Backend Developer":        ["python","java","node.js","django","flask","fastapi","spring boot","express","rest api","graphql","sql","nosql","docker","aws","microservices","redis","kafka","postgresql","authentication","caching","message queues"],
    "Full Stack Developer":     ["html","css","javascript","react","node.js","python","sql","nosql","rest api","docker","git","aws","typescript","postgresql","mongodb","ci/cd","api design","deployment"],
    "Mobile Developer":         ["flutter","react native","kotlin","swift","android","ios","dart","xcode","android studio","firebase","push notifications","app store","mobile ui","state management","api integration"],
    "Data Analyst":             ["sql","excel","power bi","tableau","python","r","statistics","data visualization","pandas","numpy","etl","reporting","kpi","google analytics","looker","business intelligence","pivot tables"],
    "Data Scientist":           ["python","machine learning","deep learning","tensorflow","pytorch","scikit-learn","statistics","r","sql","nlp","computer vision","feature engineering","model deployment","spark","hadoop","jupyter"],
    "Data Engineer":            ["python","sql","spark","hadoop","airflow","kafka","etl","dbt","snowflake","aws","azure","bigquery","data pipeline","postgresql","data modeling","streaming","batch processing"],
    "Machine Learning Engineer":["python","tensorflow","pytorch","mlops","docker","kubernetes","scikit-learn","feature engineering","model deployment","aws sagemaker","spark","airflow","deep learning","nlp","model monitoring"],
    "AI Engineer":              ["python","llm","langchain","openai","hugging face","rag","vector databases","prompt engineering","mlops","deep learning","nlp","tensorflow","pytorch","fastapi","embeddings"],
    "DevOps Engineer":          ["docker","kubernetes","aws","azure","gcp","terraform","ansible","jenkins","ci/cd","linux","bash","python","monitoring","git","helm","prometheus","grafana","nginx","iac"],
    "Cloud Architect":          ["aws","azure","gcp","terraform","kubernetes","docker","microservices","security","networking","cost optimization","serverless","iac","devops","vpc","load balancing","cdn","high availability"],
    "Cybersecurity Analyst":    ["penetration testing","siem","nessus","metasploit","firewalls","network security","vulnerability assessment","iso 27001","ceh","cissp","osint","python","linux","incident response","threat analysis","soc","owasp"],
    "Embedded Systems Engineer":["c","c++","rtos","microcontroller","arduino","raspberry pi","arm","cortex","pcb","firmware","iot","can bus","uart","spi","i2c","debugging","oscilloscope"],
    # ── Design ────────────────────────────────────────────────────────────────
    "UI/UX Designer":           ["figma","sketch","adobe xd","prototyping","wireframing","user research","usability testing","design systems","information architecture","accessibility","illustrator","photoshop","heuristic evaluation","user persona"],
    "Graphic Designer":         ["adobe photoshop","illustrator","indesign","figma","typography","branding","logo design","print design","after effects","motion graphics","color theory","canva","coreldraw","visual design"],
    "Product Designer":         ["figma","user research","prototyping","design systems","usability testing","stakeholder management","accessibility","design thinking","wireframing","interaction design","cross-functional collaboration"],
    "Visual Designer":          ["figma","photoshop","illustrator","typography","brand identity","color theory","layout design","motion graphics","after effects","creative direction","visual communication"],
    # ── Business / Analytics ──────────────────────────────────────────────────
    "Product Manager":          ["agile","scrum","roadmapping","stakeholder management","jira","confluence","user stories","kpi","okr","market research","a/b testing","product strategy","sql","analytics","go-to-market","prioritization","sprint planning"],
    "Business Analyst":         ["requirements gathering","sql","excel","process mapping","bpmn","agile","jira","stakeholder management","data analysis","power bi","tableau","use cases","gap analysis","functional specification"],
    "Management Consultant":    ["strategy","business analysis","powerpoint","excel modeling","case study","problem solving","stakeholder management","market entry","due diligence","process improvement","change management"],
    # ── Marketing / Sales ─────────────────────────────────────────────────────
    "Digital Marketing Specialist":["seo","sem","google ads","meta ads","social media marketing","content marketing","email marketing","crm","google analytics","hubspot","copywriting","campaign management","roi","ppc","a/b testing"],
    "Sales Executive":          ["sales","business development","client acquisition","lead generation","crm","salesforce","pipeline management","negotiation","b2b","b2c","cold calling","account management","revenue targets","closing"],
    "Content Writer":           ["content writing","seo writing","copywriting","blogging","research","editorial","proofreading","wordpress","content strategy","keyword research","storytelling","technical writing","social media content"],
    # ── HR ────────────────────────────────────────────────────────────────────
    "HR Specialist":            ["recruitment","talent acquisition","onboarding","payroll","hris","employee relations","performance management","hr analytics","labor law","compensation","workday","successfactors","interviewing","job descriptions"],
    "Talent Acquisition Specialist":["sourcing","linkedin recruiter","naukri","boolean search","screening","interviewing","offer management","campus recruitment","employer branding","ats","vendor management","pipeline management"],
    # ── Finance ───────────────────────────────────────────────────────────────
    "Finance Analyst":          ["financial modeling","excel","valuation","dcf","bloomberg","ifrs","gaap","budgeting","forecasting","python","risk analysis","power bi","accounting","variance analysis","management reporting"],
    "Accountant":               ["gaap","ifrs","tally","quickbooks","sap","excel","tax","auditing","financial reporting","accounts payable","accounts receivable","reconciliation","gst","tds","balance sheet"],
    "Investment Analyst":       ["financial modeling","equity research","valuation","dcf","bloomberg","python","portfolio management","sector analysis","m&a","due diligence","cfa","financial statements","market research"],
    # ── Operations / Supply Chain ─────────────────────────────────────────────
    "Operations Manager":       ["supply chain","logistics","erp","sap","lean","six sigma","kpi","process improvement","vendor management","project management","budgeting","team leadership","inventory management"],
    "Supply Chain Analyst":     ["supply chain","logistics","inventory","demand forecasting","erp","sap","procurement","vendor management","excel","power bi","sql","scm","warehouse management","distribution"],
    # ── Support / BPO ─────────────────────────────────────────────────────────
    "Customer Support Executive":["customer service","zendesk","freshdesk","crm","ticketing","sla","voice process","inbound","outbound","escalation management","empathy","communication","problem solving","helpdesk","csat"],
    "BPO Process Associate":    ["bpo","call center","voice process","non-voice","data entry","crm","customer handling","chat support","email support","quality metrics","attendance","schedule adherence","kpi"],
    # ── Healthcare ────────────────────────────────────────────────────────────
    "Healthcare Professional":  ["patient care","clinical skills","emr","ehr","medical terminology","bls","acls","diagnosis","treatment planning","hipaa","pharmacology","wound care","vital signs","documentation","hospital"],
    # ── Education ─────────────────────────────────────────────────────────────
    "Teacher/Educator":         ["curriculum development","lesson planning","classroom management","lms","assessment","differentiated instruction","e-learning","communication","mentoring","subject expertise","student engagement","pedagogy"],
    # ── Legal ─────────────────────────────────────────────────────────────────
    "Legal Professional":       ["legal research","contract drafting","litigation","negotiation","corporate law","compliance","westlaw","lexisnexis","regulatory affairs","due diligence","ip law","employment law","drafting","dispute resolution"],
    # ── Engineering (non-software) ────────────────────────────────────────────
    "Mechanical Engineer":      ["autocad","solidworks","ansys","catia","fea","thermodynamics","fluid mechanics","manufacturing","cnc","matlab","project management","six sigma","product design","gd&t","material science"],
    "Civil Engineer":           ["autocad","staad","etabs","revit","primavera","structural design","geotechnical","concrete","construction management","quantity surveying","bim","estimation","site management","surveying"],
    "Electrical Engineer":      ["circuit design","pcb","plc","scada","matlab","simulink","power systems","hmi","electrical design","autocad electrical","control systems","protection relay","load flow"],
    # ── Retail / Media / New Roles ───────────────────────────────────────────
    "Retail Associate":         ["retail","pos","customer handling","inventory","visual merchandising","upselling","product knowledge","store operations","billing","stock management","sales targets","customer experience"],
    "Video/Media Producer":     ["video editing","premiere pro","final cut","after effects","audio editing","production","storytelling","social media","youtube","content creation","motion graphics","cinematography"],
    "Logistics Coordinator":    ["logistics","transportation","freight","customs","import export","warehouse","dispatch","routing","last mile","supply chain","documentation","vendor management"],
    "Embedded/IoT Engineer":    ["embedded c","rtos","microcontroller","firmware","arduino","raspberry pi","iot","mqtt","stm32","esp32","can bus","uart","spi","i2c","pcb design","arm cortex","device driver"],
    "Scrum Master / Agile Coach":["agile","scrum","sprint planning","retrospective","jira","confluence","kanban","velocity","burn down","daily standup","backlog refinement","stakeholder communication","team facilitation"],
}


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _get_seed(text: str) -> int:
    return int(hashlib.md5(text.encode()).hexdigest()[:8], 16)


def _experience_tier(years: float, ats_score: float) -> str:
    if years <= 0:
        return "fresher_strong" if ats_score >= 65 else "fresher_weak"
    elif years < 2:
        return "junior"
    elif years < 5:
        return "mid"
    elif years < 10:
        return "senior"
    else:
        return "lead"


def _compute_salary(domain: str, tier: str, resume_text: str) -> dict:
    bands = SALARY_BANDS_INR.get(domain, SALARY_BANDS_INR["_default"])
    inr_min, inr_max = bands.get(tier, bands.get("mid", (4.0, 10.0)))

    # Premium skill multiplier
    premium_skills = [
        'tensorflow','pytorch','kubernetes','aws','azure','gcp','spark','kafka',
        'blockchain','llm','openai','langchain','mlops','devops','microservices',
        'cfa','ca','cissp','ceh','pmp','six sigma','black belt','actuarial',
        'react','node.js','flutter','solidworks','ansys','catia','revit',
        'salesforce','sap','oracle','hyperion','snowflake','dbt','airflow',
        'terraform','ansible','prometheus','grafana',
    ]
    hit_count = sum(1 for s in premium_skills if s in resume_text.lower())
    skill_mult = 1.0 + min(hit_count * 0.04, 0.30)

    # Certification boost
    cert_patterns = [
        r'\bcertif', r'\bcourse\b', r'\bnptel\b', r'\bgoogle\b.*certif',
        r'\baws\b.*certif', r'\bmicrosoft\b.*certif', r'\budemy\b',
        r'\bcoursera\b', r'\bedx\b', r'\blinkedin\b.*learn',
    ]
    cert_count = sum(1 for p in cert_patterns if re.search(p, resume_text.lower()))
    cert_boost = 1.0 + min(cert_count * 0.03, 0.15)

    # Resume-unique micro-variation ±3% (deterministic)
    seed = _get_seed(resume_text + domain + tier)
    rng  = np.random.default_rng(seed)
    micro = rng.uniform(0.97, 1.03)

    inr_min = round(inr_min * skill_mult * cert_boost * micro, 1)
    inr_max = round(inr_max * skill_mult * cert_boost * micro, 1)
    usd_min = int(inr_min * 1200)
    usd_max = int(inr_max * 1200)

    return {"inr_min": inr_min, "inr_max": inr_max, "usd_min": usd_min, "usd_max": usd_max, "tier": tier}


# ══════════════════════════════════════════════════════════════════════════════
# MAIN ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class AIResumeEngine:

    def __init__(self, api_key: str):
        self.api_key = api_key
        if NEW_SDK:
            self.client = genai.Client(api_key=api_key)
        else:
            genai_old.configure(api_key=api_key)
            self.model_old = genai_old.GenerativeModel(model_name="gemini-2.0-flash")

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2), stop_words='english', max_features=10000,
            sublinear_tf=True,
        )

    # ── Gemini ────────────────────────────────────────────────────────────────

    def _call_gemini(self, prompt: str) -> str:
        try:
            if NEW_SDK:
                response = self.client.models.generate_content(
                    model="gemini-2.0-flash", contents=prompt,
                )
                return response.text.strip()
            else:
                response = self.model_old.generate_content(prompt)
                return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return ""

    def _parse_json(self, text: str) -> dict:
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except Exception:
                    pass
        return {}

    # ── ATS Scoring ───────────────────────────────────────────────────────────

    def compute_ats_score(self, resume_text: str) -> dict:
        """
        9-factor ATS scoring. Unique per resume (deterministic noise).
        Weak → 30–59 | Average → 60–74 | Strong → 75–95
        """
        rng       = np.random.default_rng(_get_seed(resume_text))
        sections  = detect_sections(resume_text)
        wc        = word_count(resume_text)
        av        = count_action_verbs(resume_text)
        metrics   = count_metrics(resume_text)
        years_exp = infer_experience_years(resume_text)

        # F1: Key sections 0–20
        key_secs  = ['education','experience','skills','contact']
        bonus_secs = ['projects','certifications','summary','achievements']
        key_f   = sum(1 for s in key_secs   if sections.get(s)) / len(key_secs)   * 20
        bonus_f = sum(1 for s in bonus_secs if sections.get(s)) / len(bonus_secs) * 10

        # F2: Content volume 0–15 (ideal 350–700 words)
        if wc < 150:     vol_f = wc / 150 * 5
        elif wc < 350:   vol_f = 5  + (wc - 150) / 200 * 5
        elif wc <= 700:  vol_f = 10 + (wc - 350) / 350 * 5
        else:            vol_f = max(15 - (wc - 700) / 600 * 3, 10)

        # F3: Action verbs 0–15
        verb_f = min(av / 12 * 15, 15)

        # F4: Quantified achievements 0–20
        metric_f = min(metrics / 6 * 20, 20)

        # F5: Experience depth 0–10
        exp_f = min(years_exp / 5 * 10, 10)

        # F6: Career keyword richness 0–10
        kw_hits = sum(
            1 for kw in ALL_CAREER_KEYWORDS
            if re.search(r'\b' + re.escape(kw) + r'\b', resume_text.lower())
        )
        kw_f = min(kw_hits / 30 * 10, 10)

        # F7: Skill depth signal (unique per resume)
        # Reward multi-line skill bullets & tool mentions
        tool_lines = len(re.findall(
            r'(python|java|react|sql|tableau|figma|excel|autocad|salesforce|sap|docker'
            r'|tensorflow|aws|azure|power bi|kubernetes|linux|node\.js)',
            resume_text.lower()
        ))
        skill_depth_f = min(tool_lines / 15 * 5, 5)

        raw = key_f + bonus_f + vol_f + verb_f + metric_f + exp_f + kw_f + skill_depth_f

        # Resume-unique noise ±2.5 pts
        noise = rng.uniform(-2.5, 2.5)
        final = round(float(min(max(raw + noise, 30), 97)), 1)

        breakdown = {
            "Section Completeness": round((key_f + bonus_f) / 30 * 100, 1),
            "Content Volume":       round(vol_f / 15 * 100, 1),
            "Action Verbs":         round(verb_f / 15 * 100, 1),
            "Quantified Impact":    round(metric_f / 20 * 100, 1),
            "Experience Depth":     round(exp_f / 10 * 100, 1),
            "Keyword Richness":     round(kw_f / 10 * 100, 1),
        }

        return {
            "score":            final,
            "breakdown":        breakdown,
            "word_count":       wc,
            "action_verbs":     av,
            "metrics_count":    metrics,
            "sections":         sections,
            "experience_years": round(years_exp, 1),
        }

    # ── Role Matching ─────────────────────────────────────────────────────────

    def compute_role_matches(self, resume_text: str) -> dict:
        """
        Hybrid: keyword overlap (55%) + TF-IDF cosine (45%).
        Sub-linear TF weighting. Unique per resume-role pair.
        """
        resume_lower = resume_text.lower()
        scores = {}

        for role, skills in ROLE_SKILLS.items():
            # Keyword overlap (weighted by importance)
            matched = sum(1 for sk in skills if sk in resume_lower)
            overlap = matched / len(skills)

            # TF-IDF cosine similarity
            try:
                role_doc = " ".join(skills)
                matrix   = self.vectorizer.fit_transform([resume_lower, role_doc])
                sim      = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
            except Exception:
                sim = 0.0

            combined = overlap * 0.55 + sim * 0.45

            # Deterministic per role-resume pair noise
            role_rng = np.random.default_rng(_get_seed(resume_text + role))
            noise    = role_rng.uniform(-0.032, 0.032)

            final = round(float(min(max(combined + noise, 0.0), 1.0)) * 100, 1)
            scores[role] = final

        return dict(sorted(scores.items(), key=lambda x: x[1], reverse=True))

    # ── Salary ────────────────────────────────────────────────────────────────

    def compute_salary(self, resume_text: str, domain: str, ats_score: float) -> dict:
        years = infer_experience_years(resume_text)
        tier  = _experience_tier(years, ats_score)
        sal   = _compute_salary(domain, tier, resume_text)

        def fmt_inr(val):
            if val >= 100:  return f"₹{val/100:.1f}Cr"
            elif val >= 10: return f"₹{val:.0f}L"
            else:           return f"₹{val:.1f}L"

        tier_labels = {
            "fresher_weak":   "Fresher — Limited skills/projects",
            "fresher_strong": "Fresher — Strong skills/projects",
            "junior":         "Junior Professional (1–2 yrs)",
            "mid":            "Mid-Level Professional (2–5 yrs)",
            "senior":         "Senior Professional (5–10 yrs)",
            "lead":           "Lead / Manager (10+ yrs)",
        }
        return {
            "inr_range":        f"{fmt_inr(sal['inr_min'])} – {fmt_inr(sal['inr_max'])} per annum",
            "usd_range":        f"${sal['usd_min']:,} – ${sal['usd_max']:,} USD/year",
            "inr_min":          sal["inr_min"],
            "inr_max":          sal["inr_max"],
            "usd_min":          sal["usd_min"],
            "usd_max":          sal["usd_max"],
            "tier_label":       tier_labels.get(tier, tier),
            "experience_years": round(years, 1),
            "domain":           domain,
        }

    # ── Full Analysis ─────────────────────────────────────────────────────────

    def generate_full_analysis(self, resume_text: str,
                                validation_result: Optional[ResumeValidationResult] = None) -> dict:

        role_matches     = self.compute_role_matches(resume_text)
        top_roles        = list(role_matches.items())[:6]
        top_role         = top_roles[0][0] if top_roles else "General Professional"
        ats_data         = self.compute_ats_score(resume_text)
        ats_score        = ats_data["score"]
        detected_domain, domain_scores = detect_career_domain(resume_text)
        top_domains      = list(domain_scores.items())[:3]
        salary_data      = self.compute_salary(resume_text, detected_domain, ats_score)

        profile_quality  = (
            "STRONG"  if ats_score >= 75 else
            "AVERAGE" if ats_score >= 60 else
            "WEAK"
        )

        confidence = {}
        if validation_result:
            confidence = compute_authenticity_score(resume_text, validation_result)

        prompt = self._build_prompt(
            resume_text, ats_data, ats_score, top_roles, top_role,
            detected_domain, top_domains, salary_data, profile_quality
        )
        raw      = self._call_gemini(prompt)
        analysis = self._parse_json(raw)

        if not analysis or not analysis.get("professional_summary"):
            analysis = self._fallback_analysis(
                resume_text, top_role, ats_score, detected_domain, profile_quality
            )

        analysis["ats_data"]        = ats_data
        analysis["role_matches"]    = role_matches
        analysis["top_role"]        = top_role
        analysis["ats_score"]       = ats_score
        analysis["salary_data"]     = salary_data
        analysis["career_domain"]   = detected_domain
        analysis["confidence"]      = confidence
        analysis["profile_quality"] = profile_quality
        analysis["domain_scores"]   = dict(top_domains)
        return analysis

    # ── Gemini Prompt ─────────────────────────────────────────────────────────

    def _build_prompt(self, resume_text, ats_data, ats_score, top_roles, top_role,
                      detected_domain, top_domains, salary_data, profile_quality) -> str:

        sections      = ats_data.get("sections", {})
        has_projects  = sections.get("projects", False)
        has_certs     = sections.get("certifications", False)
        metrics_count = ats_data.get("metrics_count", 0)
        av_count      = ats_data.get("action_verbs", 0)
        wc            = ats_data.get("word_count", 0)
        years         = ats_data.get("experience_years", 0)
        sal_min       = salary_data.get("inr_min", 0)
        sal_max       = salary_data.get("inr_max", 0)
        tier_label    = salary_data.get("tier_label", "Unknown")

        # Weakness flags for prompt context
        flags = []
        if not has_projects:
            flags.append("NO projects section detected — critical gap for most roles")
        if not has_certs:
            flags.append("NO certifications or courses detected — weakens ATS ranking")
        if metrics_count < 2:
            flags.append(f"Only {metrics_count} quantified achievement(s) — severely limits recruiter appeal")
        if av_count < 4:
            flags.append(f"Only {av_count} strong action verb(s) — professional language is weak")
        if wc < 250:
            flags.append(f"Only {wc} words total — very thin resume for competitive roles")
        if not sections.get('experience'):
            flags.append("NO work experience section found — entry-level profile or missing data")
        if not sections.get('skills'):
            flags.append("NO skills section found — poor ATS keyword coverage")

        weakness_block = ""
        if flags:
            weakness_block = "\nDETECTED WEAKNESS FLAGS (be explicit about these in analysis):\n" + \
                             "\n".join(f"  [!] {f}" for f in flags)

        # India context detection
        india_context = bool(re.search(
            r'(\bindia\b|\bindian\b|\binr\b|₹|\blakh\b|\bcrore\b|\bnaukri\b'
            r'|\bbangalore\b|\bmumbai\b|\bdelhi\b|\bhyderabad\b|\bpune\b'
            r'|\bchennai\b|\bkolkata\b|\b\.in\b)',
            resume_text.lower()
        ))
        geo_ctx = "India (INR)" if india_context else "likely Global / US"

        return f"""
You are an integrated expert system combining three roles:
1. Senior ATS Engine (Applicant Tracking System) — 15 years market data
2. HR Screening Specialist — hired for Fortune 500 and Indian unicorns
3. Domain-specialist AI Career Coach — brutally honest, never generic

Your task: BRUTALLY HONEST, HIGHLY PERSONALISED, DOMAIN-SPECIFIC analysis.

══════════════════════════════════════════
RESUME TEXT (read every word carefully):
══════════════════════════════════════════
{resume_text[:4800]}

══════════════════════════════════════════
PRE-COMPUTED INTELLIGENCE:
══════════════════════════════════════════
ATS Score:              {ats_score}/100  [{profile_quality} PROFILE]
Detected Domain:        {detected_domain}
Top Domain Signals:     {json.dumps(dict(top_domains))}
Top 6 Role Matches:     {json.dumps(dict(top_roles))}
Word Count:             {wc}
Inferred Experience:    {years} years
Action Verbs Count:     {av_count}
Quantified Metrics:     {metrics_count}
Salary Tier:            {tier_label}
Estimated Salary:       ₹{sal_min}L – ₹{sal_max}L per annum
Geographic Context:     {geo_ctx}
Sections Detected:      {json.dumps(sections)}
{weakness_block}

══════════════════════════════════════════
CRITICAL BEHAVIOUR RULES:
══════════════════════════════════════════
1. PROFILE_QUALITY = {profile_quality}
   WEAK    → Be brutally honest. Use: "lacks", "insufficient", "below market standard",
             "not competitive". Do NOT give fake positive feedback. Do NOT inflate.
   AVERAGE → Balanced. Acknowledge real strengths AND significant gaps with equal weight.
   STRONG  → Acknowledge specific achievements. Cite exact tools, companies, metrics from resume.

2. EVERY sentence in strengths/weaknesses MUST reference ACTUAL content from this resume.
   - Do NOT write "Strong technical skills" without naming the actual technology.
   - Do NOT write "Has experience" without referencing the actual role/company.
   - Generic statements = FAILURE.

3. missing_skills must be HYPER-SPECIFIC to {top_role} and {detected_domain}.
   Example for Data Analyst: NOT "technical skills" — YES "dbt, Snowflake, advanced SQL window functions"

4. Roadmap MUST reflect {detected_domain} career path. Not generic "build projects".
   Be specific: "Build a Kaggle Data Analysis portfolio using Python pandas + seaborn"

5. Salary estimation must reflect {detected_domain}, {tier_label}, and geographic context.
   Use INR if India-context, USD if global. Be REALISTIC — weak profiles get lower ranges.

6. interview_tips must be specific to {detected_domain} and {top_role}.
   NOT "prepare for interviews" — YES "Practice writing complex SQL JOINs on LeetCode"

7. Do NOT produce the same output you would give for a different domain or different profile.
   {detected_domain} interviews differ from Software Engineering. Reflect this.

══════════════════════════════════════════
RETURN ONLY VALID JSON — NO MARKDOWN, NO CODE BLOCKS:
══════════════════════════════════════════
{{
  "career_field": "exact detected field from this resume",
  "experience_level": "fresher/entry/junior/mid/senior/lead/executive",
  "professional_summary": "3-4 sentence brutally honest assessment of THIS candidate — cite actual tools/companies/achievements found in resume",
  "strengths": [
    "Specific strength WITH evidence from resume — cite tool/company/achievement/number",
    "Specific strength 2 with evidence",
    "Specific strength 3 with evidence"
  ],
  "weaknesses": [
    "Specific honest weakness — what is MISSING and WHY it matters for {top_role} in {detected_domain}",
    "Specific weakness 2",
    "Specific weakness 3"
  ],
  "key_skills_found": ["actual skill 1 from resume", "skill 2", "skill 3", "skill 4", "skill 5", "skill 6"],
  "missing_skills": {{
    "{top_role}": ["hyper-specific missing skill 1", "missing skill 2", "missing skill 3", "missing skill 4"],
    "{detected_domain}": ["domain-level missing competency 1", "missing competency 2"]
  }},
  "ats_recommendations": [
    "Specific ATS fix 1 based on THIS resume's actual gaps — actionable, not generic",
    "Specific ATS fix 2",
    "Specific ATS fix 3",
    "Specific ATS fix 4",
    "Specific ATS fix 5"
  ],
  "salary_estimation": {{
    "currency": "INR or USD",
    "inr_min_lpa": {sal_min},
    "inr_max_lpa": {sal_max},
    "note": "2-3 sentence explanation of salary range referencing THIS resume's skills, domain, and experience level"
  }},
  "career_roadmap": {{
    "30_days": [
      "Specific action 1 for {detected_domain} — cite specific tool/course/platform",
      "Specific action 2",
      "Specific action 3"
    ],
    "90_days": [
      "Specific milestone for {top_role} readiness — cite project type/platform",
      "Specific milestone 2",
      "Specific milestone 3"
    ],
    "6_months": [
      "Specific 6-month goal for {detected_domain} career progression",
      "Specific goal 2",
      "Specific goal 3"
    ]
  }},
  "interview_tips": [
    "Domain-specific technical tip for {detected_domain} interviews",
    "Role-specific behavioral tip for {top_role}",
    "Tip based on detected weaknesses in this specific resume"
  ],
  "resume_score_justification": "2-3 sentence explanation of exactly why this resume scored {ats_score}/100 — reference what IS present and what IS MISSING from the actual text"
}}
"""

    # ── Fallback ──────────────────────────────────────────────────────────────

    def _fallback_analysis(self, resume_text, top_role, ats_score,
                            domain, profile_quality) -> dict:
        sections = detect_sections(resume_text)
        metrics  = count_metrics(resume_text)
        av       = count_action_verbs(resume_text)
        years    = infer_experience_years(resume_text)

        if profile_quality == "WEAK":
            summary = (
                f"This resume currently shows limited evidence of specialization in {domain}. "
                f"The profile lacks sufficient depth in projects, measurable achievements, and "
                f"role-specific skills required for competitive {top_role} positions. "
                f"Significant improvements are needed before targeting specific roles."
            )
            strengths = [
                "Resume contains basic professional structure with some sections present.",
                f"Educational background provides a foundational entry point for {domain}.",
                "Contact information included, enabling recruiter outreach."
            ]
            weaknesses = [
                f"No quantifiable achievements detected — a critical gap for {top_role} ATS screening.",
                "Project portfolio is absent or minimal — recruiters require real-world work samples.",
                f"Role-specific technical skills for {domain} are below market-competitive threshold."
            ]
        elif profile_quality == "AVERAGE":
            summary = (
                f"Candidate shows foundational {domain} knowledge with some relevant experience. "
                f"The profile meets basic requirements but lacks depth and specificity "
                f"for premium {top_role} positions. Targeted improvements can significantly boost competitiveness."
            )
            strengths = [
                f"Core {domain} keywords and skills are present in the resume.",
                "Professional experience section provides career context to recruiters.",
                "Resume structure covers the major ATS-required sections."
            ]
            weaknesses = [
                "Quantified achievements are limited — every experience bullet needs a metric.",
                "Certifications or advanced training credentials are absent.",
                "Summary section lacks strong, role-targeted positioning language."
            ]
        else:
            summary = (
                f"Strong {domain} profile with evidence of practical experience and technical depth. "
                f"Well-structured resume with measurable achievements present. "
                f"Competitive candidate for {top_role} positions at target companies."
            )
            strengths = [
                f"Strong technical skill set aligned with current {domain} market demand.",
                "Quantified achievements demonstrate measurable business or technical impact.",
                "Professional sections are comprehensive and recruiter-ready."
            ]
            weaknesses = [
                "Resume could benefit from more precise ATS-targeted keyword density.",
                "Leadership or cross-functional collaboration evidence could be highlighted.",
                "Links to portfolio, GitHub, or published work would strengthen credibility."
            ]

        exp_label = ("fresher" if years <= 0 else "junior" if years < 2 else
                     "mid" if years < 5 else "senior")

        return {
            "career_field":      domain,
            "experience_level":  exp_label,
            "professional_summary": summary,
            "strengths":         strengths,
            "weaknesses":        weaknesses,
            "key_skills_found":  ["Refer to skills section of uploaded resume"],
            "missing_skills": {
                top_role: [
                    f"Advanced {domain} technical certifications",
                    "Quantified project impact statements",
                    "Role-specific tools and industry platforms",
                    "Cross-functional collaboration evidence"
                ]
            },
            "ats_recommendations": [
                "Add quantifiable metrics (%, numbers, time saved) to every experience bullet.",
                f"Include {domain}-specific keywords throughout skills and experience sections.",
                "Strengthen the professional summary with role-targeted language.",
                "Add a dedicated projects section with technologies used and business outcomes.",
                "Include certifications or completed online courses with dates."
            ],
            "salary_estimation": {
                "currency": "INR", "inr_min_lpa": 0, "inr_max_lpa": 0,
                "note": "See Salary tab for computed range based on detected domain and experience."
            },
            "career_roadmap": {
                "30_days": [
                    f"Extract key terms from 10 {top_role} job descriptions on LinkedIn/Naukri.",
                    "Rewrite all experience bullets using Action + Metric + Result format.",
                    f"Complete one free online course relevant to {domain} on Coursera or YouTube."
                ],
                "90_days": [
                    f"Build one portfolio project demonstrating {domain} skills with documented outcomes.",
                    f"Apply to 25+ {top_role} positions; track application conversion funnel.",
                    f"Attend one {domain} industry event, webinar, or community meetup."
                ],
                "6_months": [
                    f"Obtain one recognized certification in {domain} (Google, Microsoft, AWS, etc.).",
                    f"Complete 2–3 real-world projects showcasing {top_role} competencies.",
                    f"Target mid-level or specialist {top_role} positions with strengthened resume."
                ]
            },
            "interview_tips": [
                f"Prepare 5 STAR-format answers (Situation, Task, Action, Result) for {domain} scenarios.",
                f"Research the company's use of {domain} tools and technologies before each interview.",
                "Practice explaining your limited experience with a clear growth and learning narrative."
            ],
            "resume_score_justification": (
                f"Scored {ats_score}/100 based on section completeness, keyword density, "
                f"action verb usage ({av} found), quantified metrics ({metrics} found), "
                f"and overall {domain} alignment. "
                + ("Key gaps: projects, certifications, and measurable achievements are absent."
                   if profile_quality == "WEAK" else
                   "Main gaps: more metrics, deeper domain-specific skills evidence, and certifications needed.")
            )
        }

    # ── Radar Chart Data ──────────────────────────────────────────────────────

    def generate_radar_data(self, analysis: dict) -> dict:
        ats_data    = analysis.get('ats_data', {})
        breakdown   = ats_data.get('breakdown', {})
        role_matches = analysis.get('role_matches', {})
        top_match   = list(role_matches.values())[0] if role_matches else 50
        ats_score   = analysis.get('ats_score', 50)

        categories = [
            "ATS Optimization", "Content Quality", "Skills Depth",
            "Quantified Impact", "Experience Depth", "Industry Alignment"
        ]
        values = [
            min(ats_score, 100),
            breakdown.get('Content Volume', 50),
            breakdown.get('Keyword Richness', 50),
            breakdown.get('Quantified Impact', 50),
            breakdown.get('Experience Depth', 50),
            float(top_match),
        ]
        values = [round(min(max(v, 0), 100), 1) for v in values]
        return {"categories": categories, "values": values}
