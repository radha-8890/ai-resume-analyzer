# 🧠 ResumeAI — Intelligent Career Analyzer

> **A production-grade AI resume analyzer built with Streamlit + Gemini AI.** Upload any PDF resume and receive a full ATS score, role match analysis, skills dashboard, 6-month career roadmap, and a downloadable PDF report — all in seconds.

---

## ✨ Features

| Feature | Description |
|--------|-------------|
| 📊 **ATS Score** | 0–100 score with animated gauge chart |
| 🔍 **AI Summary** | Professional 2-3 sentence candidate overview |
| ✅ **Strengths & Weaknesses** | Identified by Gemini 1.5 Flash |
| 🎯 **Role Matching** | Match % against 6 common job roles |
| 🔧 **Skills Dashboard** | Existing vs missing skills with radar & bar charts |
| 🗺️ **Career Roadmap** | Month-by-month 6-month learning plan |
| ✅ **Quality Checks** | ATS compat, formatting, action verbs, keyword density |
| 📥 **PDF Report** | Download a polished 2-page PDF summary |

---

## 🚀 Quick Start

### 1. Clone / download this folder

```bash
cd resume_analyzer
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Gemini API key

Copy `.env.example` → `.env` and paste your key:

```bash
cp .env.example .env
```

```
GEMINI_API_KEY=AIza_your_real_key_here
```

> Get a **free** Gemini API key at [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

### 5. (Optional) Generate the sample resume

```bash
python generate_sample_resume.py
```

This produces `sample_resume.pdf` — a realistic 1-page Data Analyst resume you can use for testing immediately.

### 6. Run the app

```bash
streamlit run app.py
```

Open your browser at **http://localhost:8501** 🎉

---

## 📁 Project Structure

```
resume_analyzer/
├── app.py                    # Main Streamlit application (all-in-one)
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── generate_sample_resume.py # Sample resume PDF generator
└── README.md                 # You are here
```

---

## 🎨 Tech Stack

| Layer | Technology |
|-------|-----------|
| UI Framework | Streamlit 1.32 |
| AI Model | Google Gemini 1.5 Flash |
| PDF Parsing | pdfplumber |
| Charts | Plotly |
| PDF Export | fpdf2 |
| Styling | Custom CSS (glassmorphism dark theme) |

---

## 🌐 Target Roles Supported

- Data Analyst
- Data Scientist
- Web Developer
- Software Engineer
- AI Engineer
- Business Analyst

---

## ⚙️ Configuration

All settings live in the **sidebar** at runtime:

| Setting | Description |
|---------|-------------|
| Gemini API Key | Paste your key (masked input) |
| Target Role | Select your desired job position |

You can also pre-load the key via the `.env` file so it appears automatically.

---

## 📊 Analysis Outputs

### Overview Tab
- Animated ATS gauge (0–100)
- AI-generated candidate summary
- Strengths & weaknesses chips
- Improvement suggestions

### Skills Dashboard Tab
- Existing technical & soft skills
- Missing skills highlighted in red
- Radar chart (5-axis profile)
- Horizontal bar chart comparison

### Role Match Tab
- Donut chart showing match %
- Readiness level badge
- Matched skills (green)
- Missing technologies (red)
- Top recruiter advice

### Career Roadmap Tab
- 3-phase 6-month timeline
- Skills to learn next
- Recommended tools
- Interview tips
- Best certifications

### Quality Checks Tab
- 5-metric bar chart
- Pass/fail checklist
- Recommended certifications & projects

---

## 🔒 Privacy

Your resume text is sent only to the **Gemini API** for analysis. It is **never stored** on any server. All session data lives in Streamlit's in-memory session state and is cleared when you close the browser tab.

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` inside your venv |
| `Invalid API key` | Check your key at [aistudio.google.com](https://aistudio.google.com/app/apikey) |
| `Empty analysis` | The PDF may be image-only (scanned). Use a text-based PDF |
| `JSON parse error` | Retry — occasionally Gemini adds extra markdown; the parser handles most cases |

---

## 📜 License

MIT — free for personal and commercial use.

---

*Built with ❤️ using Streamlit + Google Gemini*
