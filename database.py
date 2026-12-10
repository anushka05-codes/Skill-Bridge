"""
SQLite database layer for SkillBridge AI Career Intelligence Platform.
Manages schema creation, seed career intelligence data, user profiles,
skill inventories, gap analysis history, learning roadmap progress, and activity logs.
"""

import json
import os
import sqlite3
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SKILLBRIDGE_DB_PATH") or os.path.join(BASE_DIR, "skillbridge.db")


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection with row_factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


CAREER_ROLES_SEED = [
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "category": "Data & Analytics",
        "avg_salary": "$75k – $115k",
        "demand_level": "Very High",
        "growth_rate": "+23% YoY",
        "description": (
            "Transform raw operational and customer datasets into actionable insights, "
            "executive dashboards, and KPI frameworks that guide strategic business decisions."
        ),
        "responsibilities": [
            "Clean, validate, and query relational datasets using SQL and Python",
            "Design interactive BI dashboards in Power BI or Tableau for stakeholders",
            "Perform statistical hypothesis testing, cohort analysis, and funnel diagnostics",
            "Partner with product and business teams to define measurable success metrics",
            "Automate recurring reporting pipelines and ensure data quality governance"
        ],
        "required_skills": [
            {"name": "SQL", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Advanced SQL", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Python", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Excel", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Statistics", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Data Visualization", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Power BI", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Business Intelligence", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"},
            {"name": "Data Cleaning", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "A/B Testing", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Data Storytelling", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Analytical Thinking", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Stakeholder Communication", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"}
        ],
        "career_roadmap": [
            "Stage 1: Spreadsheet Mastery & Relational Databases (Excel + Core SQL)",
            "Stage 2: Programmatic Analysis with Python (Pandas, NumPy) & Data Cleaning",
            "Stage 3: Statistical Reasoning, A/B Testing & Window Functions (Advanced SQL)",
            "Stage 4: BI Dashboards (Power BI / Tableau) & Executive Data Storytelling"
        ],
        "beginner_path": [
            "Learn SQL SELECT, JOIN, GROUP BY, and subqueries on real retail datasets",
            "Master Excel PivotTables, XLOOKUP, and data validation workflows",
            "Write Python scripts using Pandas to clean messy CSV files",
            "Build your first end-to-end KPI dashboard and publish a portfolio case study"
        ]
    },
    {
        "slug": "business-analyst",
        "title": "Business Analyst",
        "category": "Strategy & Analytics",
        "avg_salary": "$78k – $120k",
        "demand_level": "High",
        "growth_rate": "+18% YoY",
        "description": (
            "Bridge business strategy and technical execution by translating stakeholder needs "
            "into structured requirements, process models, and ROI-driven analytics."
        ),
        "responsibilities": [
            "Elicit, document, and prioritize business requirements (BRD/PRD & user stories)",
            "Map current-state vs future-state workflows using BPMN and process diagrams",
            "Analyze financial, operational, and customer metrics via SQL and Excel",
            "Facilitate Agile sprint ceremonies and align cross-functional engineering teams",
            "Present cost-benefit analyses and executive recommendations to leadership"
        ],
        "required_skills": [
            {"name": "SQL", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Excel", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "Business Intelligence", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Requirements Gathering", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Process Modeling", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Data Visualization", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Agile & Scrum", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Financial Modeling", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Stakeholder Communication", "category": "Soft", "weight": 3, "target_level": "Advanced", "tier": "Intermediate"},
            {"name": "Problem Solving", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Data Storytelling", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"}
        ],
        "career_roadmap": [
            "Stage 1: Business Foundations, Excel Modeling & Requirements Documentation",
            "Stage 2: SQL Querying, KPI Frameworks & Process Mapping (BPMN/UML)",
            "Stage 3: BI Dashboards (Power BI/Tableau) & Agile Product Delivery",
            "Stage 4: Strategic Forecasting, Executive Storytelling & Domain Mastery"
        ],
        "beginner_path": [
            "Practice writing user stories with clear acceptance criteria",
            "Learn SQL fundamentals to pull operational metrics independently",
            "Build an Excel financial/KPI sensitivity model from scratch",
            "Create a process-improvement case study with before/after metrics"
        ]
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "category": "Data & AI",
        "avg_salary": "$105k – $160k",
        "demand_level": "Very High",
        "growth_rate": "+35% YoY",
        "description": (
            "Design statistical models, machine learning pipelines, and experimentation frameworks "
            "to predict outcomes, uncover hidden patterns, and drive automated intelligence."
        ),
        "responsibilities": [
            "Develop supervised and unsupervised machine learning models in Python",
            "Design and evaluate randomized controlled experiments and A/B tests",
            "Engineer predictive features from large structured and unstructured datasets",
            "Validate model generalization, fairness, and calibration metrics",
            "Communicate probabilistic insights and business impact to leadership"
        ],
        "required_skills": [
            {"name": "Python", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "SQL", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Statistics", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "Machine Learning", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Data Visualization", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Feature Engineering", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "A/B Testing", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Deep Learning", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Model Deployment", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Analytical Thinking", "category": "Soft", "weight": 3, "target_level": "Advanced", "tier": "Intermediate"},
            {"name": "Data Storytelling", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"}
        ],
        "career_roadmap": [
            "Stage 1: Python Programming, Probability & Inferential Statistics",
            "Stage 2: Exploratory Data Analysis, SQL & Feature Engineering",
            "Stage 3: Classical Machine Learning (Scikit-learn, XGBoost) & A/B Testing",
            "Stage 4: Deep Learning Foundations, Experimentation & Production APIs"
        ],
        "beginner_path": [
            "Solidify Python data structures, NumPy arrays, and Pandas DataFrames",
            "Study probability distributions, p-values, confidence intervals, and regression",
            "Train and evaluate classification/regression models on Kaggle datasets",
            "Deploy a churn or demand forecasting model behind a Flask REST API"
        ]
    },
    {
        "slug": "software-developer",
        "title": "Software Developer",
        "category": "Engineering",
        "avg_salary": "$90k – $150k",
        "demand_level": "Very High",
        "growth_rate": "+25% YoY",
        "description": (
            "Architect, build, test, and scale reliable full-stack applications, APIs, and distributed "
            "software systems using clean engineering practices."
        ),
        "responsibilities": [
            "Write clean, modular, well-tested frontend and backend application code",
            "Design RESTful APIs, relational/NoSQL schemas, and authentication flows",
            "Collaborate via Git workflows, code reviews, and CI/CD automation pipelines",
            "Optimize database queries, memory usage, and application latency",
            "Debug production incidents and maintain automated unit/integration test suites"
        ],
        "required_skills": [
            {"name": "Python", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "JavaScript", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "HTML & CSS", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Git & GitHub", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Data Structures & Algorithms", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "REST APIs", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "SQL", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Testing & Debugging", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "System Design", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Docker", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Problem Solving", "category": "Soft", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Team Collaboration", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"}
        ],
        "career_roadmap": [
            "Stage 1: Core Programming, Git Version Control & Web Fundamentals",
            "Stage 2: Data Structures, Algorithms & Relational Database Design",
            "Stage 3: REST API Architecture, Authentication & Automated Testing",
            "Stage 4: Containerization (Docker), CI/CD & Scalable System Design"
        ],
        "beginner_path": [
            "Build fluency in JavaScript and Python syntax, functions, and OOP",
            "Practice Git branching, pull requests, and merge conflict resolution",
            "Create a full-stack CRUD web app with SQLite/PostgreSQL persistence",
            "Solve 50+ core array, hash map, tree, and graph algorithm problems"
        ]
    },
    {
        "slug": "ui-ux-designer",
        "title": "UI/UX Designer",
        "category": "Product & Design",
        "avg_salary": "$78k – $128k",
        "demand_level": "High",
        "growth_rate": "+16% YoY",
        "description": (
            "Craft intuitive, accessible, and visually compelling digital products grounded in "
            "user research, information architecture, and scalable design systems."
        ),
        "responsibilities": [
            "Conduct user interviews, usability tests, and heuristic evaluations",
            "Translate product goals into user flows, wireframes, and interactive prototypes",
            "Build and maintain reusable Figma component libraries and design tokens",
            "Ensure WCAG accessibility contrast, keyboard navigation, and responsive layouts",
            "Partner closely with frontend engineers to verify pixel-accurate implementation"
        ],
        "required_skills": [
            {"name": "Figma", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "Wireframing & Prototyping", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "User Research", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Visual Hierarchy", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Design Systems", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Usability Testing", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Accessibility (WCAG)", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"},
            {"name": "HTML & CSS", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Empathy & User Advocacy", "category": "Soft", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Stakeholder Communication", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"}
        ],
        "career_roadmap": [
            "Stage 1: Design Principles, Typography, Color Theory & Figma Basics",
            "Stage 2: User Flows, Low-to-High Fidelity Wireframing & Prototyping",
            "Stage 3: User Research, Usability Testing & Scalable Design Systems",
            "Stage 4: Accessibility Audits, Design-to-Code Handoff & Case Studies"
        ],
        "beginner_path": [
            "Learn Figma auto-layout, variants, and interactive prototyping",
            "Redesign a cluttered everyday mobile screen with clear visual hierarchy",
            "Run a 5-user usability test and synthesize findings into actionable fixes",
            "Document 2 end-to-end UX case studies showing problem, process, and metrics"
        ]
    },
    {
        "slug": "cybersecurity-analyst",
        "title": "Cybersecurity Analyst",
        "category": "Security & Infrastructure",
        "avg_salary": "$88k – $138k",
        "demand_level": "Very High",
        "growth_rate": "+32% YoY",
        "description": (
            "Defend enterprise networks, cloud workloads, and user identities by detecting threats, "
            "investigating security alerts, and hardening system vulnerabilities."
        ),
        "responsibilities": [
            "Monitor SIEM dashboards, triage security alerts, and investigate anomalies",
            "Perform vulnerability scanning, risk prioritization, and patch verification",
            "Analyze network traffic packets and endpoint telemetry for intrusion indicators",
            "Execute incident response playbooks and document post-incident root causes",
            "Enforce IAM least-privilege policies and security compliance standards"
        ],
        "required_skills": [
            {"name": "Network Security", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Linux Administration", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Security Operations (SIEM)", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Vulnerability Assessment", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Incident Response", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Python", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Intermediate"},
            {"name": "Cryptography Basics", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Beginner"},
            {"name": "Cloud Security", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Threat Modeling", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Analytical Thinking", "category": "Soft", "weight": 3, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Attention to Detail", "category": "Soft", "weight": 2, "target_level": "Advanced", "tier": "Intermediate"}
        ],
        "career_roadmap": [
            "Stage 1: Networking (TCP/IP, DNS, HTTP), Linux & Security Fundamentals",
            "Stage 2: Log Analysis, SIEM Monitoring & Vulnerability Scanning",
            "Stage 3: Threat Hunting, Packet Inspection & Incident Response Playbooks",
            "Stage 4: Cloud Security Posture, Automation Scripting & Red/Blue Labs"
        ],
        "beginner_path": [
            "Master TCP/IP layers, ports, firewalls, and DNS resolution",
            "Become comfortable navigating Linux logs, permissions, and bash scripts",
            "Practice alert triage and packet capture analysis in Wireshark/TryHackMe",
            "Build a home SOC lab with log forwarding and automated alert rules"
        ]
    },
    {
        "slug": "ai-ml-engineer",
        "title": "AI/ML Engineer",
        "category": "Data & AI",
        "avg_salary": "$120k – $185k",
        "demand_level": "Explosive",
        "growth_rate": "+42% YoY",
        "description": (
            "Architect production machine learning systems, deep neural networks, and LLM/RAG "
            "applications engineered for low latency, observability, and scale."
        ),
        "responsibilities": [
            "Train, fine-tune, and evaluate deep learning and foundation models",
            "Build scalable data ingestion, embedding, and vector retrieval (RAG) pipelines",
            "Package ML inference services using FastAPI/Flask, Docker, and GPU runtimes",
            "Monitor model drift, latency, hallucination rates, and evaluation benchmarks",
            "Collaborate with software engineers to ship reliable AI-powered product features"
        ],
        "required_skills": [
            {"name": "Python", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "Machine Learning", "category": "Technical", "weight": 3, "target_level": "Advanced", "tier": "Beginner"},
            {"name": "Deep Learning", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Statistics", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "NLP & LLMs", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "REST APIs", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Intermediate"},
            {"name": "Model Deployment", "category": "Technical", "weight": 3, "target_level": "Intermediate", "tier": "Advanced"},
            {"name": "Docker", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"},
            {"name": "MLOps & Evaluation", "category": "Technical", "weight": 2, "target_level": "Beginner", "tier": "Advanced"},
            {"name": "Git & GitHub", "category": "Technical", "weight": 2, "target_level": "Intermediate", "tier": "Beginner"},
            {"name": "Problem Solving", "category": "Soft", "weight": 3, "target_level": "Advanced", "tier": "Intermediate"},
            {"name": "Research & Adaptability", "category": "Soft", "weight": 2, "target_level": "Intermediate", "tier": "Advanced"}
        ],
        "career_roadmap": [
            "Stage 1: Advanced Python, Linear Algebra, Statistics & Git Workflows",
            "Stage 2: Supervised/Unsupervised ML (Scikit-learn) & Model Evaluation",
            "Stage 3: PyTorch Deep Learning, Transformers, Embeddings & LLM/RAG Systems",
            "Stage 4: Containerized Model Serving, CI/CD & Production MLOps Monitoring"
        ],
        "beginner_path": [
            "Write clean modular Python with NumPy vectorization and Scikit-learn pipelines",
            "Understand gradient descent, backpropagation, and loss functions intuitively",
            "Build a neural network in PyTorch and an LLM semantic search app",
            "Containerize your inference API with Docker and add automated evaluation tests"
        ]
    }
]


def init_db(db_path: str = DB_PATH) -> None:
    """Create tables if missing and seed default career roles + demo student account."""
    parent_dir = os.path.dirname(os.path.abspath(db_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            target_role TEXT DEFAULT 'Data Analyst',
            dream_company TEXT DEFAULT 'Amazon',
            experience_level TEXT DEFAULT 'Student / Fresher',
            bio TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS user_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            normalized_name TEXT NOT NULL,
            proficiency TEXT NOT NULL DEFAULT 'Intermediate',
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, normalized_name),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            avg_salary TEXT NOT NULL,
            demand_level TEXT NOT NULL,
            growth_rate TEXT NOT NULL,
            description TEXT NOT NULL,
            responsibilities_json TEXT NOT NULL,
            required_skills_json TEXT NOT NULL,
            career_roadmap_json TEXT NOT NULL,
            beginner_path_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            target_role TEXT NOT NULL,
            dream_company TEXT DEFAULT '',
            submitted_skills_json TEXT NOT NULL,
            match_score REAL NOT NULL,
            readiness_label TEXT NOT NULL,
            analysis_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS roadmap_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            analysis_id INTEGER,
            skill_name TEXT NOT NULL,
            tier TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            completed_at TEXT,
            UNIQUE(user_id, skill_name),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action_type TEXT NOT NULL,
            description TEXT NOT NULL,
            meta_json TEXT DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    # Seed or update roles idempotently
    for role in CAREER_ROLES_SEED:
        cur.execute(
            """
            INSERT INTO roles (
                slug, title, category, avg_salary, demand_level, growth_rate,
                description, responsibilities_json, required_skills_json,
                career_roadmap_json, beginner_path_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                title=excluded.title,
                category=excluded.category,
                avg_salary=excluded.avg_salary,
                demand_level=excluded.demand_level,
                growth_rate=excluded.growth_rate,
                description=excluded.description,
                responsibilities_json=excluded.responsibilities_json,
                required_skills_json=excluded.required_skills_json,
                career_roadmap_json=excluded.career_roadmap_json,
                beginner_path_json=excluded.beginner_path_json
            """,
            (
                role["slug"],
                role["title"],
                role["category"],
                role["avg_salary"],
                role["demand_level"],
                role["growth_rate"],
                role["description"],
                json.dumps(role["responsibilities"]),
                json.dumps(role["required_skills"]),
                json.dumps(role["career_roadmap"]),
                json.dumps(role["beginner_path"]),
            ),
        )

    # Seed demo user if not already created
    existing_demo = cur.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@skillbridge.ai",)
    ).fetchone()

    if not existing_demo:
        now = utc_now_iso()
        cur.execute(
            """
            INSERT INTO users (name, email, password_hash, target_role, dream_company, experience_level, bio, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Aarav Sharma",
                "demo@skillbridge.ai",
                generate_password_hash("demo1234"),
                "Data Analyst",
                "Amazon",
                "Final-Year CS Student",
                "Aspiring analytics engineer building portfolio projects in SQL, Python, and cloud BI.",
                now,
            ),
        )
        demo_id = cur.lastrowid

        demo_skills = [
            ("Python", "Python", "Intermediate"),
            ("SQL", "SQL", "Intermediate"),
            ("Excel", "Excel", "Intermediate"),
            ("Power BI", "Power BI", "Beginner"),
            ("Data Cleaning", "Data Cleaning", "Intermediate"),
            ("Analytical Thinking", "Analytical Thinking", "Intermediate"),
        ]
        for s_name, norm_name, prof in demo_skills:
            cur.execute(
                """
                INSERT INTO user_skills (user_id, skill_name, normalized_name, proficiency, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (demo_id, s_name, norm_name, prof, now),
            )

        cur.execute(
            """
            INSERT INTO activity_log (user_id, action_type, description, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                demo_id,
                "profile_created",
                "Initialized SkillBridge profile targeting Data Analyst @ Amazon",
                json.dumps({"role": "Data Analyst", "company": "Amazon"}),
                now,
            ),
        )

    conn.commit()
    conn.close()


def get_all_roles(db_path: str = DB_PATH) -> list[dict]:
    """Return all seeded career roles as parsed dictionaries."""
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM roles ORDER BY id ASC").fetchall()
    conn.close()
    roles = []
    for r in rows:
        roles.append(
            {
                "id": r["id"],
                "slug": r["slug"],
                "title": r["title"],
                "category": r["category"],
                "avg_salary": r["avg_salary"],
                "demand_level": r["demand_level"],
                "growth_rate": r["growth_rate"],
                "description": r["description"],
                "responsibilities": json.loads(r["responsibilities_json"]),
                "required_skills": json.loads(r["required_skills_json"]),
                "career_roadmap": json.loads(r["career_roadmap_json"]),
                "beginner_path": json.loads(r["beginner_path_json"]),
            }
        )
    return roles


def get_role_by_title_or_slug(identifier: str, db_path: str = DB_PATH) -> dict | None:
    """Find a role by slug or case-insensitive title match."""
    if not identifier:
        return None
    needle = identifier.strip().lower()
    for role in get_all_roles(db_path):
        if role["slug"].lower() == needle or role["title"].lower() == needle:
            return role
    # Partial fallback
    for role in get_all_roles(db_path):
        if needle in role["title"].lower() or role["title"].lower() in needle:
            return role
    return None
