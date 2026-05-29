"""
utils.py - Resume Analyzer v5
EXTRACTION PIPELINE:
  Primary  → PyMuPDF (fitz)  — most reliable, handles real-world PDFs
  Fallback1 → pdfplumber     — good for structured PDFs
  Fallback2 → PyPDF2         — last resort text-based PDF
  DOCX     → python-docx     — full paragraph + table extraction
  TXT      → UTF-8 decode

STATUS CODES (used everywhere): "success" | "empty" | "image_only" | "corrupted" | "unsupported"

v5 CHANGES:
  - PyMuPDF (fitz) as primary PDF extractor with span-level text assembly
  - BytesIO.seek(0) before every fallback attempt — eliminates stream exhaustion
  - File bytes cached once from uploaded_file; never read() the Streamlit object twice
  - clean_text(): full Unicode normalisation + aggressive whitespace repair
  - validate_resume(): accept "success" as valid status alongside "ok"
  - All extraction functions return Tuple[str, str] with guaranteed str types
"""

import re
import io
import unicodedata
import logging
import hashlib
from typing import Optional, Tuple
from dataclasses import dataclass, field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Thresholds ────────────────────────────────────────────────────────────────
MIN_RESUME_SCORE = 20
MIN_WORD_COUNT   = 55
MAX_WORD_COUNT   = 16000

# ─── Section Patterns (section_name → (regex, points)) ────────────────────────
SECTION_KEYWORDS = {
    'contact': (
        r'(email\b|phone\b|mobile\b|linkedin\b|github\b|address\b|gmail\.com'
        r'|yahoo\.com|hotmail\.com|\b@\b|whatsapp|\+91|\+1\b|contact\s+info'
        r'|reach\s+me|portfolio\b|website\b|twitter\.com)',
        8
    ),
    'education': (
        r'(education\b|academic\b|university\b|college\b|school\b|degree\b'
        r'|b\.?tech\b|b\.?e\b|m\.?tech\b|\bmba\b|bsc\b|msc\b|b\.?sc\b'
        r'|bachelor\b|master\b|\bphd\b|diploma\b|graduation\b|institute\b'
        r'|10th\b|12th\b|\bssc\b|\bhsc\b|secondary\b|matriculation\b|cbse\b'
        r'|icse\b|\bpgdm\b|\bb\.?com\b|\bm\.?com\b|\bba\b|\bma\b)',
        9
    ),
    'experience': (
        r'(experience\b|employment\b|work\s+history\b|worked\s+at\b|working\s+at\b'
        r'|internship\b|intern\b|trainee\b|\bjob\b|position\b|role\b|\bcompany\b'
        r'|organization\b|\bfirm\b|corporate\b|tenure\b|designation\b|joining\b'
        r'|responsibilities\b|key\s+responsibilities|current\s+role\b|past\s+role\b'
        r'|work\s+experience\b|career\s+history\b)',
        11
    ),
    'skills': (
        r'(skills\b|technologies\b|\btools\b|technical\b|proficiencies\b'
        r'|competencies\b|expertise\b|\bstack\b|languages\b|frameworks\b'
        r'|platforms\b|\bsoftware\b|knowledge\b|proficient\s+in\b'
        r'|familiar\s+with\b|tools\s+used\b|core\s+competencies\b'
        r'|key\s+skills\b|technical\s+skills\b|soft\s+skills\b)',
        9
    ),
    'projects': (
        r'(\bproject\b|projects\b|\bbuilt\b|\bdeveloped\b|\bcreated\b|\bdesigned\b'
        r'|\bimplemented\b|portfolio\b|assignment\b|capstone\b|thesis\b'
        r'|constructed\b|engineered\b|\bdeployed\b|personal\s+project\b'
        r'|academic\s+project\b|live\s+project\b|worked\s+on\b|developed\s+a\b'
        r'|open\s+source\b|github\s+project)',
        7
    ),
    'certifications': (
        r'(certif|license\b|credential\b|accreditation\b|\bcourse\b|training\b'
        r'|badge\b|certification\b|certified\b|\bnptel\b|\bcoursera\b|\budemy\b'
        r'|\bedx\b|google\s+certif|microsoft\s+certif|aws\s+certif|\bibm\b.*certif'
        r'|\bcisco\b|\bcomptia\b|\bpmbok\b|six\s+sigma\b|scrum\s+master\b'
        r'|agile\s+coach\b|\bcfa\b|\bcpa\b|\bca\b)',
        6
    ),
    'summary': (
        r'(\bsummary\b|\bobjective\b|\bprofile\b|\babout\s+me\b|overview\b'
        r'|career\s+goal\b|professional\s+summary\b|aspiring\b|motivated\b'
        r'|passionate\b|experienced\s+professional|seeking\b|looking\s+for\b'
        r'|career\s+objective\b|professional\s+objective\b)',
        5
    ),
    'achievements': (
        r'(\bachievement\b|\baward\b|\bhonor\b|recognition\b|\bwon\b|\branked\b'
        r'|topper\b|\bmerit\b|distinction\b|scholarship\b|\bgold\b|\bsilver\b'
        r'|first\s+position|second\s+position|\bprize\b|\bselected\b'
        r'|finalist\b|runner.?up\b|hackathon\b|competition\b|olympiad\b'
        r'|dean.?s\s+list\b)',
        5
    ),
}

# ─── Career Domain Keywords (28 domains) ──────────────────────────────────────
CAREER_DOMAIN_KEYWORDS = {
    "Software Engineering": [
        'python','java','javascript','typescript','c++','c#','go','rust','kotlin','swift',
        'react','angular','vue','node.js','django','flask','spring','express',
        'html','css','rest api','graphql','microservices','algorithms','data structures',
        'system design','git','github','agile','developer','engineer','programming',
        'backend','frontend','fullstack','coding','oop','devops','ci/cd',
        'docker','kubernetes','unit testing','debugging','api','software engineer',
        'web developer','software developer',
    ],
    "Data & Analytics": [
        'sql','mysql','postgresql','mongodb','oracle','nosql','redis',
        'python','r','pandas','numpy','matplotlib','seaborn',
        'power bi','tableau','looker','excel','google analytics','metabase',
        'data analysis','data visualization','etl','data warehouse','snowflake',
        'bigquery','redshift','spark','hadoop','hive','data pipeline','kpi','reporting',
        'statistics','machine learning','scikit-learn','business intelligence',
        'dashboard','pivot table','vlookup','data cleaning','data analyst',
        'business analyst','data reporting','data modeling',
    ],
    "AI/ML": [
        'machine learning','deep learning','neural network','tensorflow','pytorch','keras',
        'scikit-learn','nlp','natural language processing','computer vision','llm',
        'langchain','hugging face','openai','rag','vector database','mlops','model deployment',
        'feature engineering','reinforcement learning','transfer learning','bert','gpt',
        'ai engineer','ml engineer','data scientist','transformer','generative ai',
        'fine tuning','prompt engineering','embeddings','diffusion models',
    ],
    "DevOps & Cloud": [
        'docker','kubernetes','aws','azure','gcp','terraform','ansible','jenkins',
        'ci/cd','linux','bash','shell scripting','monitoring','prometheus','grafana',
        'nginx','apache','helm','serverless','lambda','ec2','s3',
        'devops','cloud','sre','reliability','deployment','infrastructure','pipeline',
        'github actions','gitlab ci','devsecops','cloudformation','pulumi',
    ],
    "Cybersecurity": [
        'penetration testing','ethical hacking','siem','nessus','metasploit','burp suite',
        'wireshark','firewalls','ids','ips','network security','vulnerability assessment',
        'iso 27001','ceh','cissp','osint','forensics','incident response','soc',
        'malware analysis','threat hunting','zero trust','encryption','owasp',
        'cybersecurity','information security','vapt','security audit','red team',
        'blue team','phishing','security analyst','threat intelligence',
    ],
    "UI/UX Design": [
        'figma','sketch','adobe xd','invision','zeplin','framer',
        'prototyping','wireframing','user research','usability testing','design systems',
        'information architecture','accessibility','heuristic evaluation','user persona',
        'photoshop','illustrator','interaction design','ui designer','ux designer',
        'product designer','user interface','user experience','design thinking',
        'journey mapping','a/b testing','heatmap','motion design',
    ],
    "Graphic Design": [
        'adobe photoshop','illustrator','indesign','after effects','premiere pro',
        'typography','branding','logo design','print design','motion graphics',
        'color theory','visual design','canva','coreldraw','blender',
        'graphic designer','visual artist','brand designer','creative designer',
        'packaging design','social media design','infographic','banner',
    ],
    "Marketing": [
        'digital marketing','seo','sem','google ads','meta ads','facebook ads',
        'social media marketing','content marketing','email marketing','crm',
        'hubspot','salesforce','mailchimp','hootsuite','google analytics',
        'copywriting','branding','campaign','growth hacking','lead generation',
        'affiliate marketing','influencer','ppc','roi','conversion rate',
        'marketing executive','performance marketing','b2b marketing',
        'brand management','marketing strategy',
    ],
    "Sales": [
        'sales','business development','client acquisition','lead generation',
        'crm','salesforce','pipeline','quota','target','revenue','b2b','b2c',
        'cold calling','negotiation','closing deals','account management',
        'territory management','upselling','cross selling','sales executive',
        'inside sales','field sales','enterprise sales','saas sales',
        'sales funnel','objection handling','proposal','bdm','account executive',
    ],
    "Customer Support & BPO": [
        'customer service','customer support','bpo','call center','contact center',
        'inbound','outbound','voice process','non-voice','chat support','email support',
        'zendesk','freshdesk','servicenow','ticketing','helpdesk','escalation','sla',
        'crm','client relations','teleperformance','concentrix','customer care',
        'support executive','customer success','client servicing','retention','csat',
        'nps','first call resolution','average handle time','quality monitoring',
    ],
    "HR & Talent": [
        'recruitment','talent acquisition','sourcing','headhunting','onboarding',
        'payroll','hris','employee relations','performance management','hr analytics',
        'labor law','compensation','benefits','workday','successfactors','sap hr',
        'naukri','linkedin recruiter','job description','offer letter','exit interview',
        'human resources','talent management','people operations','culture',
        'training development','learning development','employee engagement','appraisal',
        'hr generalist','hr manager','hr executive',
    ],
    "Finance & Accounting": [
        'financial modeling','excel','valuation','dcf','bloomberg','ifrs','gaap',
        'accounting','tally','quickbooks','sap','audit','gst','taxation',
        'balance sheet','p&l','income statement','cash flow','budgeting','forecasting',
        'accounts payable','accounts receivable','reconciliation','bank reconciliation',
        'investment','portfolio','equity','finance analyst','accountant','ca','cfa','cpa',
        'chartered accountant','financial reporting','variance analysis',
    ],
    "Banking & Financial Services": [
        'banking','retail banking','corporate banking','investment banking','wealth management',
        'relationship manager','credit analysis','loan','mortgage','trade finance',
        'treasury','risk management','compliance','aml','kyc','basel',
        'npa','underwriting','financial planning','insurance','actuary',
        'credit risk','market risk','liquidity risk','stress testing',
        'branch manager','bank officer','financial advisor',
    ],
    "Operations & Supply Chain": [
        'supply chain','logistics','warehouse','inventory','procurement','vendor management',
        'erp','sap','oracle','lean','six sigma','kaizen','5s','quality control',
        'manufacturing','production planning','demand forecasting','scm',
        'operations manager','logistics coordinator','3pl',
        'last mile delivery','cold chain','import export','customs','freight',
        'material management','purchase officer',
    ],
    "Healthcare": [
        'patient care','clinical','hospital','medical','nursing','diagnosis','treatment',
        'pharmacy','pharmacist','ehr','emr','hipaa','doctor','physician','nurse',
        'therapist','physiotherapy','radiology','pathology','surgery','ward','icu',
        'health informatics','medical coding','icd','cpt','clinical research',
        'healthcare','mbbs','md','bds','b pharma','ward management','triage',
    ],
    "Education & Training": [
        'teaching','teacher','curriculum','lesson plan','classroom management',
        'educator','faculty','professor','trainer','coaching','tutoring',
        'lms','moodle','canvas','e-learning','academic','assessment','rubric',
        'differentiated instruction','pedagogy','k-12','higher education',
        'corporate training','instructional design','edtech',
        'content development','student engagement','mentor','subject matter expert',
    ],
    "Legal": [
        'legal research','contract drafting','litigation','negotiation','corporate law',
        'compliance','regulatory','westlaw','lexisnexis','due diligence','ip law',
        'intellectual property','patent','trademark','arbitration','court',
        'barrister','solicitor','advocate','lawyer','legal counsel','paralegal',
        'mergers acquisitions','employment law','labour law','dispute resolution',
        'legal drafting','legal advisory',
    ],
    "Mechanical Engineering": [
        'autocad','solidworks','ansys','catia','creo','nx','hypermesh',
        'thermodynamics','fluid mechanics','manufacturing','cnc','plc','scada',
        'finite element analysis','fea','cad','cam','product design','gd&t',
        'mechanical engineer','design engineer','maintenance engineer','quality engineer',
        'material science','metal forming','welding','casting','machining',
    ],
    "Civil Engineering": [
        'autocad','staad','etabs','revit','primavera','ms project',
        'structural design','geotechnical','surveying','concrete','steel',
        'construction management','quantity surveying','estimation','bim',
        'civil engineer','structural engineer','site engineer','project engineer',
        'rcc design','foundation','road design','drainage','highway design',
    ],
    "Electrical & Electronics": [
        'circuit design','pcb','vhdl','verilog','fpga','embedded systems',
        'microcontroller','arduino','raspberry pi','matlab','simulink',
        'power systems','plc','scada','hmi','electrical','electronics',
        'vlsi','signal processing','iot','firmware','rtos','arm',
        'electrical engineer','electronics engineer','power engineer',
    ],
    "Content & Writing": [
        'content writing','copywriting','blogging','journalism','editorial',
        'proofreading','seo writing','technical writing','ghostwriting',
        'script writing','creative writing','article','wordpress','medium',
        'content strategy','storytelling','research','content creator',
        'social media content','newsletter','whitepaper','case study','ebook',
        'content marketer','communications',
    ],
    "Retail & E-commerce": [
        'retail','e-commerce','amazon','flipkart','shopify','woocommerce',
        'merchandising','visual merchandising','inventory','pos','store management',
        'customer handling','product listing','catalogue',
        'category management','fmcg','consumer goods','omnichannel','marketplace',
        'store executive','retail manager','category executive',
    ],
    "Product Management": [
        'product management','product roadmap','user stories','backlog','agile','scrum',
        'jira','confluence','product strategy','okr','kpi','a/b testing',
        'market research','competitive analysis','gtm','go to market',
        'stakeholder management','product owner','product manager','prioritization',
        'sprint planning','product discovery','mvp','product analytics',
    ],
    "Embedded & IoT": [
        'embedded','rtos','microcontroller','firmware','arduino','raspberry pi',
        'iot','mqtt','arm cortex','stm32','esp32','can bus','uart','spi','i2c',
        'pcb design','circuit design','fpga','vhdl','verilog','device driver',
        'linux kernel','bare metal','embedded c','embedded software',
    ],
    "Consulting & Strategy": [
        'management consulting','strategy','business strategy','mckinsey','bcg','bain',
        'deloitte','pwc','accenture','kpmg','case study','problem solving',
        'stakeholder management','presentation','powerpoint','excel modeling',
        'market entry','due diligence','strategic planning','go to market',
        'consulting','associate consultant','analyst',
    ],
    "Logistics & Transportation": [
        'logistics','transportation','fleet management','routing','dispatch',
        'last mile','first mile','freight','shipping','customs','import export',
        'warehouse management','distribution center','cold chain','courier',
        'supply chain visibility','tms','wms','3pl','4pl','lsp',
    ],
    "Media & Entertainment": [
        'video editing','premiere pro','final cut','after effects','audio editing',
        'adobe audition','production','broadcasting','journalist','anchor','reporter',
        'photography','cinematography','content production','post production',
        'social media','youtube','podcast','streaming','media production',
    ],
    "Architecture & Interior Design": [
        'architecture','autocad','revit','sketchup','rhino','3ds max','lumion',
        'architectural design','urban planning','interior design','space planning',
        'rendering','bim','construction documents','building codes',
        'architect','interior designer','urban designer',
    ],
}

# Flat keyword list for fast scanning
ALL_CAREER_KEYWORDS = list({
    kw for keywords in CAREER_DOMAIN_KEYWORDS.values() for kw in keywords
})

# Hard signals that identify NON-resume documents
INVALID_FILE_SIGNALS = [
    r'(lorem\s+ipsum|dolor\s+sit\s+amet|adipiscing\s+elit)',
    r'(this\s+is\s+a\s+test\s+file|sample\s+text|placeholder\s+text|dummy\s+content)',
    r'(snipping\s+tool|screenshot\s+taken|captured\s+by)',
    r'(invoice\s+no|receipt\s+no|bill\s+of\s+sale|purchase\s+order|tax\s+invoice)',
    r'(chapter\s+\d+|table\s+of\s+contents|bibliography\b)',
    r'(dear\s+sir|dear\s+madam|to\s+whomsoever\s+it\s+may\s+concern)',
    r'(terms\s+and\s+conditions|privacy\s+policy|cookie\s+policy)',
    r'(press\s+release|for\s+immediate\s+release)',
    r'(balance\s+due|amount\s+paid|subtotal|grand\s+total|gst\s+amount)',
    r'(flight\s+number|booking\s+reference|seat\s+number|departure\s+gate)',
    r'(patient\s+id|mrn|prescription\s+no|diagnosis\s+code)',
]


# ══════════════════════════════════════════════════════════════════════════════
# EXTRACTION LAYER  —  v5: PyMuPDF primary, safe fallbacks, guaranteed Tuple
# ══════════════════════════════════════════════════════════════════════════════

def _assemble_fitz_text(doc) -> str:
    """
    Extract text from a fitz (PyMuPDF) Document using span-level assembly.
    This preserves correct word spacing that page.get_text('text') sometimes misses.
    """
    pages = []
    for page in doc:
        blocks = page.get_text("dict", flags=11)["blocks"]
        page_lines = []
        for block in blocks:
            if block.get("type") != 0:   # 0 = text block
                continue
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                line_text = " ".join(s.get("text", "").strip() for s in spans if s.get("text", "").strip())
                if line_text:
                    page_lines.append(line_text)
        pages.append("\n".join(page_lines))
    return "\n\n".join(pages)


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, str]:
    """
    Extract text from PDF bytes.
    Priority: PyMuPDF (fitz) → pdfplumber → PyPDF2
    Each attempt uses a fresh BytesIO from the original bytes — no stream exhaustion.

    Returns Tuple[str, str]: (text, status)
    Status: "success" | "image_only" | "corrupted"
    """
    if not file_bytes:
        return "", "corrupted"

    # ── Attempt 1: PyMuPDF (fitz) — primary ─────────────────────────────────
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=io.BytesIO(file_bytes), filetype="pdf")
        text = _assemble_fitz_text(doc)
        doc.close()
        if text and text.strip():
            logger.info(f"fitz extracted {len(text)} chars")
            return text.strip(), "success"
        # fitz opened but got nothing — likely image-only PDF
        logger.warning("fitz: opened PDF but extracted no text (image-only)")
    except ImportError:
        logger.warning("PyMuPDF (fitz) not installed — falling back to pdfplumber")
    except Exception as e:
        logger.warning(f"fitz failed: {e}")

    # ── Attempt 2: pdfplumber ────────────────────────────────────────────────
    try:
        import pdfplumber
        stream = io.BytesIO(file_bytes)   # fresh BytesIO every time
        stream.seek(0)
        with pdfplumber.open(stream) as pdf:
            pages_text = [p.extract_text() or "" for p in pdf.pages]
        text = "\n".join(pages_text).strip()
        if text:
            logger.info(f"pdfplumber extracted {len(text)} chars")
            return text, "success"
        logger.warning("pdfplumber: no text extracted")
    except Exception as e:
        logger.warning(f"pdfplumber failed: {e}")

    # ── Attempt 3: PyPDF2 ────────────────────────────────────────────────────
    try:
        import PyPDF2
        stream = io.BytesIO(file_bytes)   # fresh BytesIO — critical!
        stream.seek(0)
        reader = PyPDF2.PdfReader(stream)
        parts = []
        for page in reader.pages:
            pt = page.extract_text()
            if pt:
                parts.append(pt)
        text = "\n".join(parts).strip()
        if text:
            logger.info(f"PyPDF2 extracted {len(text)} chars")
            return text, "success"
        logger.warning("PyPDF2: no text extracted")
    except Exception as e:
        logger.warning(f"PyPDF2 failed: {e}")

    # All three failed — either image-only or corrupted
    return "", "image_only"


def extract_text_from_docx(file_bytes: bytes) -> Tuple[str, str]:
    """
    Extract text from DOCX bytes (paragraphs + tables).
    Returns Tuple[str, str]: (text, status)
    """
    if not file_bytes:
        return "", "corrupted"
    try:
        from docx import Document
        stream = io.BytesIO(file_bytes)
        stream.seek(0)
        doc = Document(stream)

        parts = []
        # Paragraphs
        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                parts.append(t)
        # Tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    t = cell.text.strip()
                    if t and t not in parts:
                        parts.append(t)

        text = "\n".join(parts).strip()
        if text:
            logger.info(f"python-docx extracted {len(text)} chars")
            return text, "success"
        return "", "empty"
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return "", "corrupted"


def extract_text(uploaded_file) -> Tuple[str, str]:
    """
    Master extraction entry point.

    CONTRACT: ALWAYS returns Tuple[str, str].
      - Element 0: extracted text (str, may be empty string)
      - Element 1: status string — one of:
          "success"     text extracted successfully
          "empty"       file exists but contained no text
          "image_only"  PDF pages exist but contain no extractable text (scanned)
          "corrupted"   file could not be opened/parsed
          "unsupported" file format not supported

    The Streamlit uploaded_file.read() is called ONCE and the bytes cached.
    This prevents stream exhaustion on reruns.
    """
    # ── Read bytes once ──────────────────────────────────────────────────────
    try:
        file_bytes = uploaded_file.read()
    except Exception as e:
        logger.error(f"uploaded_file.read() failed: {e}")
        return "", "corrupted"

    if not file_bytes:
        return "", "empty"

    # ── Detect file type ─────────────────────────────────────────────────────
    try:
        filename = uploaded_file.name.lower().strip()
    except Exception:
        filename = ""

    # ── Route ────────────────────────────────────────────────────────────────
    if filename.endswith(".pdf"):
        raw_result = extract_text_from_pdf(file_bytes)

    elif filename.endswith(".docx"):
        raw_result = extract_text_from_docx(file_bytes)

    elif filename.endswith(".txt") or filename.endswith(".rtf"):
        try:
            raw_text = file_bytes.decode("utf-8", errors="ignore").strip()
            if not raw_text:
                raw_text = file_bytes.decode("latin-1", errors="ignore").strip()
            raw_result = (raw_text, "success") if raw_text else ("", "empty")
        except Exception:
            raw_result = ("", "corrupted")

    elif filename.endswith(".doc"):
        # Older .doc format — try fitz, then give clear message
        try:
            import fitz
            doc = fitz.open(stream=io.BytesIO(file_bytes), filetype="doc")
            text = _assemble_fitz_text(doc)
            doc.close()
            raw_result = (text.strip(), "success") if text.strip() else ("", "image_only")
        except Exception:
            raw_result = ("", "unsupported")

    else:
        # Unknown extension — sniff by trying PDF then DOCX
        raw_result = extract_text_from_pdf(file_bytes)
        if not raw_result[0]:
            raw_result = extract_text_from_docx(file_bytes)
        if not raw_result[0]:
            raw_result = ("", "unsupported")

    # ── Guarantee Tuple[str, str] — no matter what happened above ────────────
    return _ensure_str_tuple(raw_result)


def _ensure_str_tuple(result) -> Tuple[str, str]:
    """
    Bulletproof type guard: always returns (str, str).
    Handles None, bare string, 1-tuple, 2-tuple, or any other unexpected type.
    """
    if result is None:
        return "", "corrupted"

    if isinstance(result, str):
        return result, "success"

    if isinstance(result, tuple):
        text_part   = result[0] if len(result) > 0 else ""
        status_part = result[1] if len(result) > 1 else "success"

        if text_part is None:
            text_part = ""
        if not isinstance(text_part, str):
            try:
                text_part = str(text_part)
            except Exception:
                text_part = ""

        if not isinstance(status_part, str):
            status_part = "success" if text_part else "corrupted"

        return text_part, status_part

    # Any other type (list, int, etc.) — should never happen
    return "", "corrupted"


# ══════════════════════════════════════════════════════════════════════════════
# CLEANING LAYER  —  v5: Unicode normalisation + whitespace repair
# ══════════════════════════════════════════════════════════════════════════════

def clean_text(text) -> str:
    """
    Normalise and clean extracted resume text.

    Accepts: str | Tuple[str, str] | None
    Returns: str (always)

    Pipeline:
      1. Defensive unpack if tuple
      2. Unicode NFKC normalisation (fixes ligatures, fancy quotes, etc.)
      3. Replace common Unicode punctuation with ASCII equivalents
      4. Remove control characters (except newline/tab)
      5. Collapse whitespace and fix broken word spacing
      6. Preserve emails, numbers, and skill-relevant punctuation
    """
    # ── Defensive type handling ──────────────────────────────────────────────
    if text is None:
        return ""
    if isinstance(text, tuple):
        text = text[0] if text else ""
    if not isinstance(text, str):
        try:
            text = str(text)
        except Exception:
            return ""
    if not text.strip():
        return ""

    # ── Unicode NFKC normalisation ───────────────────────────────────────────
    try:
        text = unicodedata.normalize("NFKC", text)
    except Exception:
        pass

    # ── Replace common Unicode punctuation with ASCII ────────────────────────
    UNICODE_MAP = {
        '\u2013': '-',    # en dash
        '\u2014': '--',   # em dash
        '\u2018': "'",    # left single quotation
        '\u2019': "'",    # right single quotation
        '\u201c': '"',    # left double quotation
        '\u201d': '"',    # right double quotation
        '\u2022': '-',    # bullet
        '\u2023': '-',    # triangular bullet
        '\u25cf': '-',    # black circle
        '\u2026': '...',  # ellipsis
        '\u00a0': ' ',    # non-breaking space
        '\u200b': '',     # zero-width space
        '\u200c': '',     # zero-width non-joiner
        '\u200d': '',     # zero-width joiner
        '\ufeff': '',     # BOM
        '\u2028': '\n',   # line separator
        '\u2029': '\n',   # paragraph separator
        '\u00b7': '-',    # middle dot
        '\u2010': '-',    # hyphen
        '\u2011': '-',    # non-breaking hyphen
        '\u2012': '-',    # figure dash
        '\u2015': '-',    # horizontal bar
    }
    for uc, asc in UNICODE_MAP.items():
        text = text.replace(uc, asc)

    # ── Remove control characters (keep \n, \t, \r) ──────────────────────────
    text = ''.join(
        ch if (ch in '\n\t\r' or (ord(ch) >= 32 and ord(ch) != 127)) else ' '
        for ch in text
    )

    # ── Fix PDF word-spacing artefacts (words joined without space) ──────────
    # e.g. "PythonDeveloper" → "Python Developer" (only for camelCase-ish joins)
    # Be conservative — only fix if a lowercase→uppercase transition has no space
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)

    # ── Normalise whitespace ─────────────────────────────────────────────────
    # Collapse multiple spaces to one, but preserve single newlines
    text = re.sub(r'[ \t]+', ' ', text)         # multi-space/tab → single space
    text = re.sub(r'\n{3,}', '\n\n', text)      # 3+ newlines → 2
    text = re.sub(r' *\n *', '\n', text)        # trim spaces around newlines

    # ── Strip leading/trailing whitespace ────────────────────────────────────
    text = text.strip()

    return text


# ══════════════════════════════════════════════════════════════════════════════
# VALIDATION LAYER
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ResumeValidationResult:
    is_valid: bool
    score: int
    reason: str
    details: dict = field(default_factory=dict)


def validate_resume(text: str, extraction_status: str = "success") -> ResumeValidationResult:
    """
    Multi-signal validation. Accepts status values: "success", "ok", "empty",
    "image_only", "corrupted", "unsupported" (both v4 and v5 status codes work).

    Returns ResumeValidationResult.
    """
    # Map legacy "ok" to "success"
    if extraction_status == "ok":
        extraction_status = "success"

    if extraction_status == "image_only":
        return ResumeValidationResult(False, 0, "image_only", {})
    if extraction_status in ("corrupted", "unsupported", "empty"):
        return ResumeValidationResult(False, 0, extraction_status, {})
    if not text or len(text.strip()) < 30:
        return ResumeValidationResult(False, 0, "empty_file", {})

    text_lower = text.lower()
    wc = word_count(text)
    details: dict = {"word_count": wc}

    if wc < MIN_WORD_COUNT:
        return ResumeValidationResult(
            False, max(wc // 4, 2), "too_short",
            {"word_count": wc, "minimum_required": MIN_WORD_COUNT}
        )

    # Hard invalid-content check
    for pattern in INVALID_FILE_SIGNALS:
        if re.search(pattern, text_lower):
            return ResumeValidationResult(
                False, 0, "invalid_content",
                {"detected_pattern": pattern[:50]}
            )

    # 1. Section completeness (0–40 pts)
    sections_found = []
    section_score = 0.0
    for section, (pattern, pts) in SECTION_KEYWORDS.items():
        if re.search(pattern, text_lower):
            sections_found.append(section)
            section_score += pts
    section_score = min(section_score, 40)
    details['sections_found'] = sections_found
    details['section_score'] = round(section_score, 1)

    # 2. Career keyword density (0–35 pts)
    career_hits = sum(
        1 for kw in ALL_CAREER_KEYWORDS
        if re.search(r'\b' + re.escape(kw) + r'\b', text_lower)
    )
    density = career_hits / max(wc, 1) * 1000
    keyword_score = min(density * 3.5, 35)
    details['career_keywords_found'] = career_hits
    details['keyword_score'] = round(keyword_score, 1)

    # 3. Contact signals (0–10 pts)
    has_email = bool(extract_email(text))
    has_phone = bool(extract_phone(text))
    contact_score = (6 if has_email else 0) + (4 if has_phone else 0)
    details['has_email'] = has_email
    details['has_phone'] = has_phone
    details['contact_score'] = contact_score

    # 4. Action verbs (0–10 pts)
    av = count_action_verbs(text)
    action_score = min(av * 1.4, 10)
    details['action_verbs'] = av

    # 5. Year / numeric patterns (0–5 pts)
    years = len(re.findall(r'\b(19|20)\d{2}\b', text))
    year_score = min(years * 1.5, 5)
    details['year_count'] = years

    total = round(section_score + keyword_score + contact_score + action_score + year_score, 1)
    total = min(total, 100)
    details['total_validation_score'] = total

    if total < MIN_RESUME_SCORE:
        if len(sections_found) == 0 and career_hits < 4:
            reason = "no_resume_content"
        elif wc > 150 and career_hits < 5:
            reason = "irrelevant_document"
        else:
            reason = "insufficient_resume_signals"
        return ResumeValidationResult(False, int(total), reason, details)

    return ResumeValidationResult(True, int(total), "valid", details)


def get_validation_message(result: ResumeValidationResult) -> Tuple[str, str]:
    """Return (title, description) for the given validation failure reason."""
    wc = result.details.get('word_count', 0)
    score = result.score
    messages = {
        "empty_file": (
            "Empty File Detected",
            "The uploaded file contains no readable text. Please upload a text-based PDF or DOCX resume."
        ),
        "too_short": (
            "File Too Short to Analyze",
            f"Only {wc} words detected. A valid resume requires at least {MIN_WORD_COUNT} words. "
            "Please upload your complete resume."
        ),
        "image_only": (
            "Scanned / Image-Only PDF Detected",
            "This PDF contains only scanned images — no extractable text was found even after "
            "trying three different extraction engines (PyMuPDF, pdfplumber, PyPDF2). "
            "Please upload a text-based PDF or convert your resume to DOCX format."
        ),
        "invalid_content": (
            "Invalid Document Content",
            "This file appears to contain placeholder, test, invoice, or non-resume content. "
            "Please upload your actual professional resume PDF or DOCX."
        ),
        "no_resume_content": (
            "Not a Professional Resume",
            "No resume sections (Skills, Education, Experience) or career-related keywords "
            "were detected. Please upload your resume PDF or DOCX."
        ),
        "irrelevant_document": (
            "Irrelevant Document Detected",
            "This appears to be a general document rather than a professional resume. "
            "Insufficient career-related content was found for analysis."
        ),
        "insufficient_resume_signals": (
            "Insufficient Resume Content",
            f"Limited resume signals detected (validation score: {score}/100). "
            "A valid resume should clearly include: Work Experience, Education, Skills, and Contact information."
        ),
        "corrupted": (
            "File Appears Corrupted or Unreadable",
            "The uploaded file could not be read. It may be corrupted, password-protected, "
            "or in an unsupported format. Please try a different file."
        ),
        "unsupported": (
            "Unsupported File Format",
            "Only PDF, DOCX, and TXT files are accepted. "
            "Please convert your resume to one of these formats."
        ),
        "empty": (
            "Empty File",
            "The uploaded file is empty. Please upload your complete resume."
        ),
    }
    return messages.get(result.reason, (
        "Could Not Process File",
        "An unexpected issue occurred processing this file. Please try uploading a different resume."
    ))


# ══════════════════════════════════════════════════════════════════════════════
# DOMAIN DETECTION
# ══════════════════════════════════════════════════════════════════════════════

def detect_career_domain(text: str) -> Tuple[str, dict]:
    """
    Score each domain by keyword overlap using word-boundary regex matching.
    Returns (top_domain, {domain: score_pct}) sorted descending.
    """
    if not text:
        return "General Professional", {}

    text_lower = text.lower()
    domain_scores = {}

    for domain, keywords in CAREER_DOMAIN_KEYWORDS.items():
        hits = sum(
            1 for kw in keywords
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower)
        )
        domain_scores[domain] = round(hits / len(keywords) * 100, 2)

    sorted_domains = dict(sorted(domain_scores.items(), key=lambda x: x[1], reverse=True))
    top = list(sorted_domains.keys())[0] if sorted_domains else "General Professional"
    return top, sorted_domains


# ══════════════════════════════════════════════════════════════════════════════
# NLP HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def word_count(text: str) -> int:
    if not isinstance(text, str):
        return 0
    return len(re.findall(r'\b[a-zA-Z]{2,}\b', text))


def detect_sections(text: str) -> dict:
    if not isinstance(text, str):
        return {s: False for s in SECTION_KEYWORDS}
    text_lower = text.lower()
    return {
        section: bool(re.search(pattern, text_lower))
        for section, (pattern, _) in SECTION_KEYWORDS.items()
    }


def extract_email(text: str) -> Optional[str]:
    if not isinstance(text, str):
        return None
    match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
    return match.group() if match else None


def extract_phone(text: str) -> Optional[str]:
    if not isinstance(text, str):
        return None
    match = re.search(r'[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}', text)
    return match.group() if match else None


def count_action_verbs(text: str) -> int:
    if not isinstance(text, str):
        return 0
    verbs = [
        'achieved','accelerated','built','created','delivered','designed','developed',
        'directed','drove','engineered','established','executed','generated','implemented',
        'improved','increased','launched','led','managed','optimized','orchestrated',
        'pioneered','reduced','scaled','spearheaded','streamlined','transformed',
        'architected','automated','collaborated','coordinated','deployed','integrated',
        'mentored','modernized','overhauled','oversaw','produced','revamped','trained',
        'resolved','negotiated','facilitated','presented','analyzed','researched',
        'supervised','maintained','monitored','ensured','supported','assisted','handled',
        'upgraded','migrated','refactored','consolidated','formulated','initiated',
        'restructured','revitalized','evaluated','assessed','recommended','identified',
        'investigated','documented','communicated','planned','tracked','processed',
        'reviewed','updated','operated','onboarded','redesigned','standardized',
        'diversified','prioritized','delegated','influenced','motivated','coached',
        'recruited','screened','administered','acquired','secured','closed',
    ]
    tl = text.lower()
    return sum(1 for v in verbs if re.search(r'\b' + v + r'\b', tl))


def count_metrics(text: str) -> int:
    """Count quantifiable achievements and numeric evidence."""
    if not isinstance(text, str):
        return 0
    patterns = [
        r'\d+\s*%',
        r'[\$\u20B9\u00A3\u20AC]\s*\d+',
        r'\d+\s*(million|billion|thousand|k\b|lakh|crore)',
        r'\d+\s*(users|clients|customers|team|members|projects|years|months|days'
        r'|calls|tickets|queries|leads|accounts|students|employees|reports'
        r'|transactions|orders|records|features|modules|bugs|issues)',
        r'(increased|decreased|reduced|improved|grew|scaled|generated|saved|cut).*\d+',
        r'\d+\s*(awards?|certificates?|courses?|technologies|tools)',
        r'top\s*\d+\s*%',
        r'#\s*1\b|\brank(ed)?\s*\d+',
        r'\d+[xX]\b',
        r'from\s+\d+\s+to\s+\d+',
        r'\b(first|second|third)\s+rank\b',
        r'\bgold\s+medal\b|\bsilver\s+medal\b',
    ]
    count = 0
    tl = text.lower()
    for pat in patterns:
        count += len(re.findall(pat, tl))
    return count


def infer_experience_years(text: str) -> float:
    """Estimate years of professional experience from resume text."""
    if not isinstance(text, str):
        return 0.0

    text_lower = text.lower()

    # Explicit "5 years of experience"
    explicit = re.findall(r'(\d+\.?\d*)\s*\+?\s*years?\s*(of\s*)?(experience|exp)', text_lower)
    if explicit:
        return min(float(explicit[0][0]), 40)

    # Date ranges like "2019 – 2023" or "Jan 2020 – Present"
    ranges = re.findall(r'(20\d{2})\s*[-\u2013to]+\s*(20\d{2}|present|current|now)', text_lower)
    total = 0.0
    for start, end in ranges:
        try:
            s = int(start)
            e = 2025 if end in ('present', 'current', 'now') else int(end)
            total += max(e - s, 0)
        except ValueError:
            pass
    if total > 0:
        return min(total, 30)

    # Keyword-based inference
    if any(w in text_lower for w in [
        'fresher', 'entry level', 'recent graduate', 'final year',
        '0-1 year', 'no experience', 'fresh graduate', '2024 graduate', '2025 graduate'
    ]):
        return 0.0
    if any(w in text_lower for w in [
        'senior', '10+ years', 'head of', 'director', 'vp ', 'chief', 'cxo', 'principal architect'
    ]):
        return 10.0
    if any(w in text_lower for w in [
        'lead', 'manager', 'principal', '5+ years', 'team lead', 'associate manager'
    ]):
        return 5.0
    if any(w in text_lower for w in [
        'mid level', '3+ years', 'associate', '2+ years', 'specialist'
    ]):
        return 3.0

    if re.search(r'\bintern\b', text_lower):
        return 0.5

    return 1.5


def compute_authenticity_score(text: str, validation_result: 'ResumeValidationResult') -> dict:
    """Compute resume authenticity and analysis confidence scores."""
    if not validation_result.is_valid:
        return {"authenticity_score": 0, "confidence_label": "None", "confidence_color": "#EF4444"}

    base    = validation_result.score
    details = validation_result.details

    contact_boost  = 5 if details.get('has_email') and details.get('has_phone') else 0
    section_boost  = min(len(details.get('sections_found', [])) * 2, 10)
    kw_boost       = min(details.get('career_keywords_found', 0) * 0.5, 10)
    wc             = details.get('word_count', 0)
    length_penalty = 0 if wc > 200 else -10

    auth_score = int(min(max(base + contact_boost + section_boost + kw_boost + length_penalty, 0), 99))

    if auth_score >= 80:
        label, color = "High", "#10B981"
    elif auth_score >= 60:
        label, color = "Moderate", "#F59E0B"
    elif auth_score >= 40:
        label, color = "Low", "#F97316"
    else:
        label, color = "Very Low", "#EF4444"

    return {
        "authenticity_score": auth_score,
        "confidence_label":   label,
        "confidence_color":   color,
    }
