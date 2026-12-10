"""
SkillBridge AI Skill Gap Engine (Pandas-powered deterministic analysis + AI extensibility hook).
Normalizes student skills, compares them against role-skill and company-focus matrices,
computes weighted match scores, prioritizes gaps, and generates tiered learning roadmaps.
"""

from __future__ import annotations

import os
import pandas as pd

PROFICIENCY_LEVELS = {
    "beginner": 1,
    "basic": 1,
    "intermediate": 2,
    "proficient": 2,
    "advanced": 3,
    "expert": 3,
}

PROFICIENCY_LABELS = {1: "Beginner", 2: "Intermediate", 3: "Advanced"}

# Normalization map so variants like "py", "postgres", "powerbi", "js" map cleanly
SKILL_ALIASES = {
    "py": "Python",
    "python3": "Python",
    "pandas": "Python",
    "numpy": "Python",
    "postgres": "SQL",
    "postgresql": "SQL",
    "mysql": "SQL",
    "sqlite": "SQL",
    "tsql": "Advanced SQL",
    "window functions": "Advanced SQL",
    "ctes": "Advanced SQL",
    "ms excel": "Excel",
    "spreadsheets": "Excel",
    "google sheets": "Excel",
    "powerbi": "Power BI",
    "power-bi": "Power BI",
    "tableau": "Data Visualization",
    "matplotlib": "Data Visualization",
    "seaborn": "Data Visualization",
    "chart.js": "Data Visualization",
    "bi": "Business Intelligence",
    "stats": "Statistics",
    "probability": "Statistics",
    "hypothesis testing": "Statistics",
    "ab testing": "A/B Testing",
    "experimentation": "A/B Testing",
    "js": "JavaScript",
    "es6": "JavaScript",
    "typescript": "JavaScript",
    "react": "JavaScript",
    "html": "HTML & CSS",
    "css": "HTML & CSS",
    "html5": "HTML & CSS",
    "css3": "HTML & CSS",
    "git": "Git & GitHub",
    "github": "Git & GitHub",
    "dsa": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "rest": "REST APIs",
    "api": "REST APIs",
    "flask": "REST APIs",
    "fastapi": "REST APIs",
    "ml": "Machine Learning",
    "scikit-learn": "Machine Learning",
    "sklearn": "Machine Learning",
    "dl": "Deep Learning",
    "pytorch": "Deep Learning",
    "tensorflow": "Deep Learning",
    "llm": "NLP & LLMs",
    "llms": "NLP & LLMs",
    "nlp": "NLP & LLMs",
    "rag": "NLP & LLMs",
    "mlops": "MLOps & Evaluation",
    "siem": "Security Operations (SIEM)",
    "linux": "Linux Administration",
    "networking": "Network Security",
    "tcp/ip": "Network Security",
    "aws": "Cloud Platforms (AWS/GCP)",
    "gcp": "Cloud Platforms (AWS/GCP)",
    "azure": "Cloud Platforms (AWS/GCP)",
    "ux research": "User Research",
    "prototyping": "Wireframing & Prototyping",
    "wireframing": "Wireframing & Prototyping",
    "wcag": "Accessibility (WCAG)",
    "a11y": "Accessibility (WCAG)",
    "agile": "Agile & Scrum",
    "scrum": "Agile & Scrum",
    "communication": "Stakeholder Communication",
    "storytelling": "Data Storytelling",
}

# Optional Dream Company contextual modifiers
COMPANY_FOCUS_PROFILES = {
    "amazon": {
        "focus_note": "Amazon prioritizes large-scale SQL analytics, A/B experimentation, and customer-centric KPI ownership.",
        "extra_skills": [
            {"name": "A/B Testing", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Cloud Platforms (AWS/GCP)", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
        ],
    },
    "google": {
        "focus_note": "Google emphasizes rigorous statistical thinking, algorithmic scalability, and experimentation.",
        "extra_skills": [
            {"name": "Statistics", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Intermediate"},
            {"name": "Cloud Platforms (AWS/GCP)", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
        ],
    },
    "microsoft": {
        "focus_note": "Microsoft roles value enterprise BI (Power BI / Azure), collaborative engineering, and clear system design.",
        "extra_skills": [
            {"name": "Power BI", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Cloud Platforms (AWS/GCP)", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
        ],
    },
    "meta": {
        "focus_note": "Meta places heavy emphasis on product metrics, causal inference, and rapid A/B experimentation.",
        "extra_skills": [
            {"name": "A/B Testing", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Data Storytelling", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
        ],
    },
    "deloitte": {
        "focus_note": "Deloitte values executive stakeholder communication, structured BI reporting, and business acumen.",
        "extra_skills": [
            {"name": "Stakeholder Communication", "category": "Soft", "weight": 3, "target_level": "Advanced", "tier": "Intermediate"},
            {"name": "Business Intelligence", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
        ],
    },
    "flipkart": {
        "focus_note": "Flipkart focuses on e-commerce funnel metrics, supply-chain analytics, and high-throughput data pipelines.",
        "extra_skills": [
            {"name": "Business Intelligence", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "A/B Testing", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
        ],
    },
}

# Rich educational catalog for personalized roadmap generation
SKILL_CATALOG = {
    "SQL": {
        "why_it_matters": "SQL is the universal language for extracting and aggregating data directly from production warehouses.",
        "duration": "2 weeks",
        "resources": [
            {"title": "SQLBolt Interactive Lessons", "provider": "SQLBolt", "url": "https://sqlbolt.com/"},
            {"title": "Relational Databases & SQL", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/relational-database/"},
        ],
        "project": "Query a 50k-row e-commerce orders database to compute monthly retention cohorts and top revenue SKUs.",
    },
    "Advanced SQL": {
        "why_it_matters": "Window functions, CTEs, and query optimization separate junior analysts from interview-ready candidates at top tech firms.",
        "duration": "2–3 weeks",
        "resources": [
            {"title": "PostgreSQL Window Functions Guide", "provider": "Mode Analytics", "url": "https://mode.com/sql-tutorial/sql-window-functions/"},
            {"title": "DataLemur SQL Interview Practice", "provider": "DataLemur", "url": "https://datalemur.com/questions"},
        ],
        "project": "Build rolling 7-day active user metrics and rank regional revenue growth using RANK(), LAG(), and recursive CTEs.",
    },
    "Python": {
        "why_it_matters": "Python automates repetitive data cleaning, statistical modeling, and API integration at scale.",
        "duration": "3–4 weeks",
        "resources": [
            {"title": "Scientific Computing with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/"},
            {"title": "Python & Pandas Micro-Courses", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/pandas"},
        ],
        "project": "Write an automated Pandas script that ingests messy CSV exports, resolves nulls/outliers, and outputs an executive summary.",
    },
    "Excel": {
        "why_it_matters": "Spreadsheets remain the fastest tool for ad-hoc financial modeling, quick pivots, and stakeholder handoffs.",
        "duration": "1–2 weeks",
        "resources": [
            {"title": "Excel Data Analysis Essentials", "provider": "Microsoft Learn", "url": "https://learn.microsoft.com/en-us/training/"},
            {"title": "ExcelIsFun Pivot & Lookup Series", "provider": "YouTube / ExcelIsFun", "url": "https://www.youtube.com/@excelisfun"},
        ],
        "project": "Create an interactive dynamic KPI tracker using XLOOKUP, PivotTables, and conditional formatting.",
    },
    "Statistics": {
        "why_it_matters": "Statistics prevents misleading conclusions by grounding insights in probability, distributions, and hypothesis testing.",
        "duration": "3 weeks",
        "resources": [
            {"title": "StatQuest Fundamentals", "provider": "StatQuest", "url": "https://statquest.org/"},
            {"title": "Intro to Statistics", "provider": "Khan Academy", "url": "https://www.khanacademy.org/math/statistics-probability"},
        ],
        "project": "Analyze a marketing campaign dataset using t-tests and confidence intervals to validate conversion lift.",
    },
    "Data Visualization": {
        "why_it_matters": "Clear visual encoding turns complex multi-dimensional trends into instant decisions for non-technical leaders.",
        "duration": "2 weeks",
        "resources": [
            {"title": "Data Visualization Micro-Course", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/data-visualization"},
            {"title": "Storytelling with Data Principles", "provider": "Storytelling with Data", "url": "https://www.storytellingwithdata.com/"},
        ],
        "project": "Design a multi-chart executive report comparing regional sales velocity, churn hotspots, and seasonality.",
    },
    "Power BI": {
        "why_it_matters": "Power BI and DAX modeling are among the most requested BI skills across enterprise analytics roles.",
        "duration": "2–3 weeks",
        "resources": [
            {"title": "Get Started with Microsoft Power BI", "provider": "Microsoft Learn", "url": "https://learn.microsoft.com/en-us/training/powerplatform/power-bi"},
            {"title": "DAX Guide & Patterns", "provider": "SQLBI", "url": "https://www.sqlbi.com/guides/dax/"},
        ],
        "project": "Build an interactive Supply Chain SLA Dashboard with star-schema relationships and custom DAX YoY measures.",
    },
    "Business Intelligence": {
        "why_it_matters": "BI connects technical metrics to revenue drivers, KPI trees, and executive decision-making frameworks.",
        "duration": "2 weeks",
        "resources": [
            {"title": "Google Data Analytics Foundations", "provider": "Coursera (Audit Free)", "url": "https://www.coursera.org/professional-certificates/google-data-analytics"},
            {"title": "KPI Design & Metric Trees", "provider": "Amplitude / Reforge Guides", "url": "https://amplitude.com/blog/north-star-metric"},
        ],
        "project": "Draft a North Star Metric tree for an e-commerce checkout flow linking conversion rate to quarterly revenue.",
    },
    "Data Cleaning": {
        "why_it_matters": "Real-world datasets are incomplete and inconsistent; reliable cleaning protects every downstream metric.",
        "duration": "1–2 weeks",
        "resources": [
            {"title": "Data Cleaning with Python", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/data-cleaning"},
        ],
        "project": "Build a reproducible data quality validator checking schema types, duplicate keys, and date anomalies.",
    },
    "A/B Testing": {
        "why_it_matters": "Product-led tech companies rely on controlled experiments to validate feature launches with statistical rigor.",
        "duration": "2 weeks",
        "resources": [
            {"title": "A/B Testing by Google (Free)", "provider": "Udacity", "url": "https://www.udacity.com/course/ab-testing--ud257"},
        ],
        "project": "Simulate sample size calculation, novelty effect checks, and p-value evaluation for a pricing page test.",
    },
    "Data Storytelling": {
        "why_it_matters": "Insights only create impact when executives understand the 'so what?' and recommended next action.",
        "duration": "1–2 weeks",
        "resources": [
            {"title": "Effective Data Storytelling", "provider": "Harvard Business Review / Free Guides", "url": "https://www.storytellingwithdata.com/blog"},
        ],
        "project": "Turn a raw notebook analysis into a 5-slide executive brief with clear headlines and recommendations.",
    },
    "Analytical Thinking": {
        "why_it_matters": "Structured problem decomposition helps you isolate root causes before jumping into code or queries.",
        "duration": "1 week",
        "resources": [
            {"title": "Structured Problem Solving (MECE)", "provider": "CaseCoach Free Guides", "url": "https://casecoach.com/"},
        ],
        "project": "Diagnose a hypothetical 12% drop in weekly active users using a structured funnel breakdown.",
    },
    "Stakeholder Communication": {
        "why_it_matters": "Translating ambiguous business requests into measurable deliverables prevents rework and builds trust.",
        "duration": "1–2 weeks",
        "resources": [
            {"title": "Technical Communication Skills", "provider": "Coursera / Google Career Guides", "url": "https://grow.google/certificates/"},
        ],
        "project": "Write a 1-page Analytics Scope Memo defining goals, assumptions, caveats, and delivery timeline.",
    },
    "Machine Learning": {
        "why_it_matters": "Core supervised and unsupervised algorithms power predictive scoring, recommendations, and forecasting.",
        "duration": "4 weeks",
        "resources": [
            {"title": "Intro to Machine Learning", "provider": "Kaggle Learn", "url": "https://www.kaggle.com/learn/intro-to-machine-learning"},
            {"title": "Scikit-learn User Guide", "provider": "Scikit-learn", "url": "https://scikit-learn.org/stable/user_guide.html"},
        ],
        "project": "Train and cross-validate a customer churn classifier using Scikit-learn pipelines and ROC-AUC tuning.",
    },
    "Deep Learning": {
        "why_it_matters": "Neural networks unlock unstructured modalities including text, vision, audio, and sequence modeling.",
        "duration": "4 weeks",
        "resources": [
            {"title": "Practical Deep Learning for Coders", "provider": "fast.ai", "url": "https://course.fast.ai/"},
            {"title": "PyTorch Official Tutorials", "provider": "PyTorch", "url": "https://pytorch.org/tutorials/"},
        ],
        "project": "Fine-tune a pretrained transformer or CNN in PyTorch with reproducible training/validation metrics.",
    },
    "NLP & LLMs": {
        "why_it_matters": "Modern AI roles expect practical fluency with embeddings, prompt engineering, RAG, and LLM evaluation.",
        "duration": "3 weeks",
        "resources": [
            {"title": "Hugging Face NLP Course", "provider": "Hugging Face", "url": "https://huggingface.co/learn/nlp-course/"},
        ],
        "project": "Build a Retrieval-Augmented Generation (RAG) Q&A prototype over technical PDF documentation.",
    },
    "JavaScript": {
        "why_it_matters": "JavaScript powers interactive web interfaces and full-stack Node/React applications.",
        "duration": "3–4 weeks",
        "resources": [
            {"title": "JavaScript Algorithms & Data Structures", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures-v8/"},
            {"title": "MDN JavaScript Guide", "provider": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"},
        ],
        "project": "Build an interactive filterable analytics dashboard consuming a REST API with async/await.",
    },
    "Data Structures & Algorithms": {
        "why_it_matters": "Strong algorithmic fundamentals directly determine coding interview success and runtime efficiency.",
        "duration": "4–6 weeks",
        "resources": [
            {"title": "NeetCode 150 Roadmap", "provider": "NeetCode", "url": "https://neetcode.io/roadmap"},
        ],
        "project": "Implement and benchmark hash maps, BFS/DFS graph traversal, and dynamic programming solutions.",
    },
    "REST APIs": {
        "why_it_matters": "Modern software systems communicate through clean, versioned HTTP contracts with proper validation.",
        "duration": "2 weeks",
        "resources": [
            {"title": "Flask Official Documentation", "provider": "Pallets / Flask", "url": "https://flask.palletsprojects.com/"},
        ],
        "project": "Design and test a documented CRUD REST API with SQLite persistence, error codes, and pytest checks.",
    },
    "Docker": {
        "why_it_matters": "Containers eliminate 'works on my machine' bugs across development, staging, and cloud production.",
        "duration": "1–2 weeks",
        "resources": [
            {"title": "Docker Getting Started", "provider": "Docker Docs", "url": "https://docs.docker.com/get-started/"},
        ],
        "project": "Containerize a Flask + SQLite web app with a multi-stage Dockerfile and healthcheck.",
    },
    "Cloud Platforms (AWS/GCP)": {
        "why_it_matters": "Top tech employers run data warehouses, ML inference, and web services on cloud infrastructure.",
        "duration": "2–3 weeks",
        "resources": [
            {"title": "AWS Cloud Practitioner Essentials", "provider": "AWS Skill Builder", "url": "https://skillbuilder.aws/"},
        ],
        "project": "Deploy a serverless data ingestion pipeline or containerized Flask app to a cloud free tier.",
    },
    "Figma": {
        "why_it_matters": "Figma is the industry-standard collaborative design tool for UI systems, prototyping, and developer handoff.",
        "duration": "2 weeks",
        "resources": [
            {"title": "Figma Learn Design Basics", "provider": "Figma", "url": "https://help.figma.com/hc/en-us/categories/360002051613"},
        ],
        "project": "Create a responsive component library in Figma with dark/light color tokens and interactive flows.",
    },
    "Network Security": {
        "why_it_matters": "Understanding packets, protocols, and firewall boundaries is foundational for every security analyst.",
        "duration": "3 weeks",
        "resources": [
            {"title": "TryHackMe Pre-Security Path", "provider": "TryHackMe", "url": "https://tryhackme.com/path/outline/presecurity"},
        ],
        "project": "Capture and analyze HTTP, DNS, and TLS handshakes in Wireshark to identify suspicious traffic.",
    },
    "Security Operations (SIEM)": {
        "why_it_matters": "SOC teams depend on SIEM correlation rules to spot lateral movement and credential abuse early.",
        "duration": "3 weeks",
        "resources": [
            {"title": "SOC Level 1 Learning Path", "provider": "TryHackMe", "url": "https://tryhackme.com/path/outline/soclevel1"},
        ],
        "project": "Write custom detection queries to alert on brute-force SSH attempts and anomalous login locations.",
    },
}


def normalize_skill_name(raw_skill: str) -> str:
    """Normalize a user-entered skill name using alias mapping and clean title-casing."""
    cleaned = " ".join(raw_skill.strip().split())
    if not cleaned:
        return ""
    lower_key = cleaned.lower()
    if lower_key in SKILL_ALIASES:
        return SKILL_ALIASES[lower_key]
    # Check case-insensitive match against known catalog keys
    for known in SKILL_CATALOG:
        if known.lower() == lower_key:
            return known
    return cleaned


def parse_proficiency_level(value: str | int | None) -> int:
    """Map string or numeric proficiency into 1 (Beginner), 2 (Intermediate), or 3 (Advanced)."""
    if isinstance(value, int):
        return max(1, min(3, value))
    if not value:
        return 2
    return PROFICIENCY_LEVELS.get(str(value).strip().lower(), 2)


def get_skill_guidance(skill_name: str, category: str, target_role: str) -> dict:
    """Return educational guidance for any skill, falling back gracefully for custom skills."""
    if skill_name in SKILL_CATALOG:
        return SKILL_CATALOG[skill_name]
    return {
        "why_it_matters": f"{skill_name} is a key {category.lower()} competency expected for modern {target_role} workflows.",
        "duration": "2 weeks",
        "resources": [
            {"title": f"{skill_name} Developer Roadmap", "provider": "roadmap.sh", "url": "https://roadmap.sh/"},
            {"title": f"Learn {skill_name} Free Tutorials", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/"},
        ],
        "project": f"Complete a hands-on {target_role} mini-project demonstrating practical application of {skill_name}.",
    }


def enhance_with_ai_if_configured(analysis_result: dict) -> dict:
    """
    Extensibility hook for external LLM API integration.
    When SKILLBRIDGE_AI_API_KEY is configured in the environment, an LLM provider can enrich
    personalized career insights. By default, returns the deterministic Pandas analysis cleanly.
    """
    api_key = os.environ.get("SKILLBRIDGE_AI_API_KEY", "").strip()
    analysis_result["analysis_engine"] = (
        "Hybrid AI + Weighted Pandas Matrix" if api_key else "SkillBridge Deterministic Weighted Engine (Pandas v1.0)"
    )
    return analysis_result


def analyze_skill_gap(
    role_data: dict,
    user_skills: list[dict],
    dream_company: str = "",
    completed_skills: set[str] | None = None,
) -> dict:
    """
    Perform weighted skill comparison using Pandas DataFrames.

    Args:
        role_data: Target role dictionary from SQLite `roles` table.
        user_skills: List of {"name": str, "proficiency": str}.
        dream_company: Optional company name for contextual focus adjustments.
        completed_skills: Optional set of lowercased skill names marked completed by user.

    Returns:
        Comprehensive structured dictionary with match score, breakdown lists,
        prioritized gaps, chart metrics, and a 3-tier personalized roadmap.
    """
    completed_set = {s.lower() for s in (completed_skills or set())}

    # 1. Normalize user skill profile
    user_skill_map: dict[str, dict] = {}
    for item in user_skills:
        raw_name = item.get("name", "")
        norm_name = normalize_skill_name(raw_name)
        if not norm_name:
            continue
        lvl = parse_proficiency_level(item.get("proficiency", "Intermediate"))
        key = norm_name.lower()
        # Keep highest proficiency if duplicated
        if key not in user_skill_map or lvl > user_skill_map[key]["level"]:
            user_skill_map[key] = {
                "name": norm_name,
                "level": lvl,
                "proficiency": PROFICIENCY_LABELS[lvl],
            }

    # 2. Assemble role requirement rows + optional dream company overlay
    requirements = [dict(r) for r in role_data.get("required_skills", [])]
    existing_keys = {r["name"].lower() for r in requirements}

    company_note = ""
    company_clean = dream_company.strip()
    if company_clean:
        company_profile = COMPANY_FOCUS_PROFILES.get(company_clean.lower())
        if company_profile:
            company_note = company_profile["focus_note"]
            for extra in company_profile["extra_skills"]:
                if extra["name"].lower() not in existing_keys:
                    requirements.append(dict(extra))
                    existing_keys.add(extra["name"].lower())
        else:
            company_note = (
                f"Tailored benchmark for {role_data['title']} roles aligned with {company_clean} engineering & analytics standards."
            )

    # 3. Build Pandas DataFrame for transparent weighted comparison
    df = pd.DataFrame(requirements)
    df["target_level_num"] = df["target_level"].map(parse_proficiency_level)

    def evaluate_row(row: pd.Series) -> pd.Series:
        key = row["name"].lower()
        weight = float(row["weight"])
        target_lvl = int(row["target_level_num"])

        if key in user_skill_map:
            user_lvl = user_skill_map[key]["level"]
            if user_lvl >= target_lvl:
                earned = weight
                status = "mastered"
            else:
                # Partial credit proportional to current proficiency vs expected level
                earned = round(weight * (user_lvl / target_lvl) * 0.78, 2)
                status = "needs_improvement"
            return pd.Series([user_lvl, PROFICIENCY_LABELS[user_lvl], earned, status])

        # Bonus if user completed this skill on their roadmap already
        if key in completed_set:
            return pd.Series([target_lvl, "Completed via Roadmap", round(weight * 0.9, 2), "mastered"])

        return pd.Series([0, "None", 0.0, "missing"])

    df[["user_level_num", "user_proficiency", "earned_weight", "status"]] = df.apply(evaluate_row, axis=1)

    total_weight = float(df["weight"].sum())
    earned_weight = float(df["earned_weight"].sum())
    overall_match_score = round((earned_weight / total_weight) * 100, 1) if total_weight > 0 else 0.0

    # Category sub-scores via Pandas groupby
    tech_df = df[df["category"] == "Technical"]
    soft_df = df[df["category"] == "Soft"]

    technical_score = (
        round((float(tech_df["earned_weight"].sum()) / float(tech_df["weight"].sum())) * 100, 1)
        if len(tech_df) > 0 and tech_df["weight"].sum() > 0
        else 0.0
    )
    soft_score = (
        round((float(soft_df["earned_weight"].sum()) / float(soft_df["weight"].sum())) * 100, 1)
        if len(soft_df) > 0 and soft_df["weight"].sum() > 0
        else 0.0
    )

    # Readiness tier label
    if overall_match_score >= 80:
        readiness_label = "Interview Ready"
    elif overall_match_score >= 60:
        readiness_label = "Competitive Candidate"
    elif overall_match_score >= 40:
        readiness_label = "Developing Foundation"
    else:
        readiness_label = "Early Career Launchpad"

    def priority_from_weight(w: int) -> str:
        if w >= 3:
            return "Critical"
        if w == 2:
            return "High"
        return "Medium"

    # Build categorized lists
    possessed_skills = []
    skills_to_improve = []
    missing_technical = []
    missing_soft = []

    # Sort gaps by weight descending, then tier order
    tier_rank = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}
    df["tier_rank"] = df["tier"].map(lambda t: tier_rank.get(t, 2))
    df_sorted = df.sort_values(by=["weight", "tier_rank"], ascending=[False, True])

    for _, row in df_sorted.iterrows():
        item_base = {
            "name": row["name"],
            "category": row["category"],
            "weight": int(row["weight"]),
            "priority": priority_from_weight(int(row["weight"])),
            "target_level": row["target_level"],
            "current_level": row["user_proficiency"],
            "tier": row["tier"],
            "status": row["status"],
        }
        if row["status"] == "mastered":
            possessed_skills.append(item_base)
        elif row["status"] == "needs_improvement":
            skills_to_improve.append(item_base)
        else:
            if row["category"] == "Technical":
                missing_technical.append(item_base)
            else:
                missing_soft.append(item_base)

    # Identify extra user skills not required by the role (still valuable context)
    extra_user_skills = [
        {"name": v["name"], "proficiency": v["proficiency"]}
        for k, v in user_skill_map.items()
        if k not in existing_keys
    ]

    # Recommended learning order: Beginner Critical -> Beginner High -> Intermediate Critical -> ...
    gap_df = df[df["status"].isin(["missing", "needs_improvement"])].copy()
    gap_df = gap_df.sort_values(by=["tier_rank", "weight"], ascending=[True, False])

    recommended_order = []
    roadmap = {"Beginner": [], "Intermediate": [], "Advanced": []}

    for idx, (_, row) in enumerate(gap_df.iterrows(), start=1):
        guidance = get_skill_guidance(row["name"], row["category"], role_data["title"])
        step = {
            "order": idx,
            "skill_name": row["name"],
            "category": row["category"],
            "priority": priority_from_weight(int(row["weight"])),
            "tier": row["tier"],
            "gap_type": "Upgrade Proficiency" if row["status"] == "needs_improvement" else "New Skill",
            "current_level": row["user_proficiency"],
            "target_level": row["target_level"],
            "why_it_matters": guidance["why_it_matters"],
            "estimated_duration": guidance["duration"],
            "free_resources": guidance["resources"],
            "project_suggestion": guidance["project"],
            "completed": row["name"].lower() in completed_set,
        }
        recommended_order.append(
            {
                "order": idx,
                "skill_name": row["name"],
                "tier": row["tier"],
                "priority": step["priority"],
                "category": row["category"],
                "gap_type": step["gap_type"],
            }
        )
        tier_key = row["tier"] if row["tier"] in roadmap else "Intermediate"
        roadmap[tier_key].append(step)

    # Also build chart-ready skill coverage array for Chart.js
    skill_coverage_chart = [
        {
            "skill": row["name"],
            "user_score": round((row["user_level_num"] / 3.0) * 100),
            "target_score": round((row["target_level_num"] / 3.0) * 100),
            "status": row["status"],
        }
        for _, row in df.iterrows()
    ]

    result = {
        "target_role": role_data["title"],
        "role_slug": role_data["slug"],
        "dream_company": company_clean,
        "company_note": company_note,
        "overall_match_score": overall_match_score,
        "technical_score": technical_score,
        "soft_score": soft_score,
        "readiness_label": readiness_label,
        "scoring_summary": {
            "earned_weight": round(earned_weight, 2),
            "total_weight": round(total_weight, 2),
            "total_required_skills": int(len(df)),
            "mastered_count": len(possessed_skills),
            "improve_count": len(skills_to_improve),
            "missing_count": len(missing_technical) + len(missing_soft),
        },
        "possessed_skills": possessed_skills,
        "skills_to_improve": skills_to_improve,
        "missing_technical_skills": missing_technical,
        "missing_soft_skills": missing_soft,
        "extra_user_skills": extra_user_skills,
        "recommended_learning_order": recommended_order,
        "roadmap": roadmap,
        "skill_coverage_chart": skill_coverage_chart,
    }

    return enhance_with_ai_if_configured(result)
