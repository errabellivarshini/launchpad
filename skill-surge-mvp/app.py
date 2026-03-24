import os
import json
import uuid
import sqlite3
import random
import string
import requests
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, g
from flask_cors import CORS

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), 'db.sqlite')

# ──────────────────────────────────────────────
# DATABASE HELPERS
# ──────────────────────────────────────────────

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_db(exc):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT,
                degree TEXT,
                role TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT,
                company TEXT,
                location TEXT,
                type TEXT,
                description TEXT,
                skills TEXT,
                salary TEXT,
                posted_at TEXT,
                logo_color TEXT
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                degree TEXT,
                role TEXT,
                phase INTEGER DEFAULT 1,
                paths TEXT,
                matched_jobs TEXT,
                interview_jd TEXT,
                interview_history TEXT,
                interview_score INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                degree TEXT,
                skill TEXT
            );
        ''')
        db.commit()

# ──────────────────────────────────────────────
# MOCK AI DATA
# ──────────────────────────────────────────────

DEGREE_SKILL_MAP = {
    "btech_cse": {
        "label": "B.Tech Computer Science",
        "base_skills": ["Python", "Data Structures", "Algorithms", "Databases", "OOP"]
    },
    "btech_ece": {
        "label": "B.Tech Electronics",
        "base_skills": ["C/C++", "Embedded Systems", "Signal Processing", "VLSI", "IoT"]
    },
    "btech_mech": {
        "label": "B.Tech Mechanical",
        "base_skills": ["CAD/CAM", "Thermodynamics", "Manufacturing", "MATLAB", "Finite Elements"]
    },
    "bsc_cs": {
        "label": "B.Sc Computer Science",
        "base_skills": ["Python", "Web Basics", "Databases", "Linux", "Statistics"]
    },
    "bsc_math": {
        "label": "B.Sc Mathematics",
        "base_skills": ["Statistics", "Linear Algebra", "Python", "R", "Probability"]
    },
    "bca": {
        "label": "BCA",
        "base_skills": ["Java", "Web Development", "Databases", "PHP", "Networking"]
    },
    "mba": {
        "label": "MBA",
        "base_skills": ["Business Analysis", "Excel", "Project Management", "Communication", "Finance Basics"]
    },
    "mtech_cs": {
        "label": "M.Tech Computer Science",
        "base_skills": ["Advanced Algorithms", "ML/AI", "Cloud Computing", "Research Methods", "System Design"]
    }
}

ROLE_PATH_MAP = {
    "fullstack developer": [
        {"topic": "React & Modern JavaScript", "hours": 12, "description": "Master React hooks, state management (Redux/Zustand), and ES6+ features.", "why": "React is the dominant frontend framework used in 60%+ of fullstack job listings.", "resources": [{"name": "React Official Docs", "url": "https://react.dev", "type": "docs"}, {"name": "Full React Course - FCC", "url": "https://www.youtube.com/watch?v=bMknfKXIFA8", "type": "video"}], "difficulty": "Intermediate", "priority": 1},
        {"topic": "Node.js & Express APIs", "hours": 10, "description": "Build RESTful APIs, handle authentication (JWT), middleware patterns.", "why": "Backend knowledge is essential for fullstack roles; Node.js tops backend job requirements.", "resources": [{"name": "Node.js Crash Course", "url": "https://www.youtube.com/watch?v=fBNz5xF-Kx4", "type": "video"}, {"name": "Express Docs", "url": "https://expressjs.com", "type": "docs"}], "difficulty": "Intermediate", "priority": 2},
        {"topic": "PostgreSQL & Data Modeling", "hours": 8, "description": "Database design, SQL queries, joins, indexing, ORMs (Prisma/Sequelize).", "why": "Data persistence and modeling is a must-have fullstack competency.", "resources": [{"name": "PostgreSQL Tutorial", "url": "https://www.postgresqltutorial.com", "type": "course"}, {"name": "Prisma ORM Docs", "url": "https://www.prisma.io/docs", "type": "docs"}], "difficulty": "Beginner", "priority": 3},
        {"topic": "Docker & Deployment", "hours": 6, "description": "Containerize apps, CI/CD pipelines, deploy to cloud (Render/Railway/AWS).", "why": "DevOps skills differentiate senior fullstack candidates.", "resources": [{"name": "Docker for Beginners", "url": "https://docker-curriculum.com", "type": "article"}, {"name": "GitHub Actions Docs", "url": "https://docs.github.com/en/actions", "type": "docs"}], "difficulty": "Advanced", "priority": 4},
        {"topic": "System Design Fundamentals", "hours": 8, "description": "Load balancing, caching (Redis), microservices, API design patterns.", "why": "System design interviews are standard for fullstack roles above junior level.", "resources": [{"name": "System Design Primer", "url": "https://github.com/donnemartin/system-design-primer", "type": "article"}, {"name": "Grokking System Design", "url": "https://www.educative.io/courses/grokking-the-system-design-interview", "type": "course"}], "difficulty": "Advanced", "priority": 5}
    ],
    "data scientist": [
        {"topic": "Python for Data Science", "hours": 10, "description": "NumPy, Pandas, Matplotlib, Seaborn — the data science core toolkit.", "why": "Python is the lingua franca of data science used in 90% of ML/DS roles.", "resources": [{"name": "Pandas Docs", "url": "https://pandas.pydata.org/docs", "type": "docs"}, {"name": "Kaggle Python Course", "url": "https://www.kaggle.com/learn/python", "type": "course"}], "difficulty": "Beginner", "priority": 1},
        {"topic": "Machine Learning (Scikit-learn)", "hours": 14, "description": "Regression, classification, clustering, model evaluation, hyperparameter tuning.", "why": "ML is the core competency of data science roles.", "resources": [{"name": "Scikit-learn Tutorials", "url": "https://scikit-learn.org/stable/tutorial", "type": "docs"}, {"name": "ML Course - Andrew Ng", "url": "https://www.coursera.org/learn/machine-learning", "type": "course"}], "difficulty": "Intermediate", "priority": 2},
        {"topic": "Deep Learning & TensorFlow", "hours": 12, "description": "Neural networks, CNNs, RNNs, transfer learning, Keras API.", "why": "Deep learning skills unlock NLP and Computer Vision roles.", "resources": [{"name": "Deep Learning Specialization", "url": "https://www.coursera.org/specializations/deep-learning", "type": "course"}, {"name": "TensorFlow Tutorials", "url": "https://www.tensorflow.org/tutorials", "type": "docs"}], "difficulty": "Advanced", "priority": 3},
        {"topic": "SQL & Data Wrangling", "hours": 6, "description": "Advanced SQL, window functions, ETL pipelines, data cleaning strategies.", "why": "Data wrangling is 80% of a data scientist's daily work.", "resources": [{"name": "Mode SQL Tutorial", "url": "https://mode.com/sql-tutorial", "type": "course"}, {"name": "SQLZoo", "url": "https://sqlzoo.net", "type": "course"}], "difficulty": "Beginner", "priority": 4},
    ],
    "frontend developer": [
        {"topic": "Modern HTML & CSS Mastery", "hours": 8, "description": "CSS Grid, Flexbox, animations, CSS variables, responsive design.", "why": "Pixel-perfect UI skills are non-negotiable for frontend roles.", "resources": [{"name": "CSS-Tricks", "url": "https://css-tricks.com", "type": "article"}, {"name": "MDN Web Docs", "url": "https://developer.mozilla.org", "type": "docs"}], "difficulty": "Beginner", "priority": 1},
        {"topic": "React & Component Architecture", "hours": 12, "description": "React hooks, context, performance optimization, component design patterns.", "why": "React powers 40%+ of web frontends; essential skill for the role.", "resources": [{"name": "React Docs", "url": "https://react.dev", "type": "docs"}, {"name": "Epic React", "url": "https://epicreact.dev", "type": "course"}], "difficulty": "Intermediate", "priority": 2},
        {"topic": "TypeScript Fundamentals", "hours": 8, "description": "Types, interfaces, generics, type guards, React + TypeScript patterns.", "why": "TypeScript adoption is at 78% in enterprise frontend — it's now expected.", "resources": [{"name": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook", "type": "docs"}, {"name": "TypeScript Deep Dive", "url": "https://basarat.gitbook.io/typescript", "type": "article"}], "difficulty": "Intermediate", "priority": 3},
        {"topic": "Testing with Vitest & Playwright", "hours": 6, "description": "Unit tests, component tests, E2E browser automation.", "why": "Frontend testing is increasingly required for senior roles.", "resources": [{"name": "Vitest Docs", "url": "https://vitest.dev", "type": "docs"}, {"name": "Playwright Docs", "url": "https://playwright.dev", "type": "docs"}], "difficulty": "Advanced", "priority": 4},
    ],
    "devops engineer": [
        {"topic": "Linux & Shell Scripting", "hours": 8, "description": "Bash scripting, file systems, process management, cron jobs.", "why": "Linux is the foundation of all DevOps work — it's a baseline requirement.", "resources": [{"name": "Linux Journey", "url": "https://linuxjourney.com", "type": "course"}, {"name": "The Linux Command Line", "url": "https://linuxcommand.org/tlcl.php", "type": "article"}], "difficulty": "Beginner", "priority": 1},
        {"topic": "Docker & Kubernetes", "hours": 14, "description": "Containers, Dockerfile, K8s deployments, Helm charts, service meshes.", "why": "K8s is the de facto container orchestration standard in enterprise DevOps.", "resources": [{"name": "K8s Docs", "url": "https://kubernetes.io/docs", "type": "docs"}, {"name": "KodeKloud Labs", "url": "https://kodekloud.com", "type": "course"}], "difficulty": "Advanced", "priority": 2},
        {"topic": "CI/CD with GitHub Actions", "hours": 8, "description": "Pipelines, secrets management, automated testing, deployment strategies.", "why": "CI/CD automation is listed in 95% of DevOps job descriptions.", "resources": [{"name": "GitHub Actions Docs", "url": "https://docs.github.com/en/actions", "type": "docs"}, {"name": "CI/CD Tutorial", "url": "https://www.youtube.com/watch?v=R8_veQiYBjI", "type": "video"}], "difficulty": "Intermediate", "priority": 3},
        {"topic": "Terraform & Infrastructure as Code", "hours": 10, "description": "HCL syntax, providers, state management, modules, cloud provisioning.", "why": "IaC is critical for scalable, reproducible infrastructure.", "resources": [{"name": "Terraform Docs", "url": "https://developer.hashicorp.com/terraform/docs", "type": "docs"}, {"name": "freeCodeCamp Terraform", "url": "https://www.youtube.com/watch?v=SLB_c_ayRMo", "type": "video"}], "difficulty": "Advanced", "priority": 4},
    ],
    "machine learning engineer": [
        {"topic": "Python ML Stack (NumPy/Pandas/Sklearn)", "hours": 10, "description": "Data pipelines, feature engineering, model training and evaluation.", "why": "Python ML stack is the universal entry point for MLE roles.", "resources": [{"name": "Kaggle Learn", "url": "https://www.kaggle.com/learn", "type": "course"}, {"name": "Sklearn Docs", "url": "https://scikit-learn.org", "type": "docs"}], "difficulty": "Beginner", "priority": 1},
        {"topic": "Deep Learning & PyTorch", "hours": 14, "description": "Tensors, autograd, CNN/RNN/Transformers, model optimization.", "why": "PyTorch dominates MLE research and production at top tech companies.", "resources": [{"name": "PyTorch Tutorials", "url": "https://pytorch.org/tutorials", "type": "docs"}, {"name": "fast.ai", "url": "https://course.fast.ai", "type": "course"}], "difficulty": "Advanced", "priority": 2},
        {"topic": "MLOps & Model Deployment", "hours": 10, "description": "MLflow, model serving (FastAPI/Triton), monitoring, drift detection.", "why": "MLOps bridges the gap between data science and production engineering.", "resources": [{"name": "MLflow Docs", "url": "https://mlflow.org/docs/latest/index.html", "type": "docs"}, {"name": "Full Stack Deep Learning", "url": "https://fullstackdeeplearning.com", "type": "course"}], "difficulty": "Advanced", "priority": 3},
    ],
    "product manager": [
        {"topic": "Product Strategy & Roadmapping", "hours": 8, "description": "OKRs, PRDs, prioritization frameworks (RICE, MoSCoW), roadmap tools.", "why": "Strategic thinking is the #1 skill hiring managers look for in PMs.", "resources": [{"name": "Product School", "url": "https://productschool.com/resources", "type": "article"}, {"name": "Lenny's Newsletter", "url": "https://www.lennysnewsletter.com", "type": "article"}], "difficulty": "Intermediate", "priority": 1},
        {"topic": "User Research & UX Principles", "hours": 6, "description": "User interviews, usability testing, journey mapping, UX heuristics.", "why": "Customer empathy separates great PMs from average ones.", "resources": [{"name": "Nielsen Norman Group", "url": "https://www.nngroup.com/articles", "type": "article"}, {"name": "Just Enough Research", "url": "https://abookapart.com/products/just-enough-research", "type": "article"}], "difficulty": "Beginner", "priority": 2},
        {"topic": "Data Analytics for PMs", "hours": 8, "description": "SQL basics, A/B testing, metrics (DAU/MAU/LTV), analytics tools (Amplitude, Mixpanel).", "why": "Data-driven decision making is now table stakes for PM roles.", "resources": [{"name": "Mode Analytics SQL", "url": "https://mode.com/sql-tutorial", "type": "course"}, {"name": "Statsig Docs", "url": "https://docs.statsig.com", "type": "docs"}], "difficulty": "Intermediate", "priority": 3},
    ]
}

INTERVIEW_QUESTIONS = {
    "fullstack developer": [
        {"q": "Walk me through how you'd design the architecture for a real-time collaborative document editor.", "type": "technical", "category": "System Design"},
        {"q": "Explain the difference between useEffect and useLayoutEffect in React. When would you use each?", "type": "technical", "category": "React"},
        {"q": "How do you handle authentication and session management in a Node.js API? Walk me through your preferred approach.", "type": "technical", "category": "Backend"},
        {"q": "Tell me about a time you had to refactor legacy code under tight deadlines. How did you manage it?", "type": "behavioral", "category": "Problem Solving"},
        {"q": "What's your approach to optimizing a slow SQL query? Walk through a real example if possible.", "type": "technical", "category": "Database"},
    ],
    "data scientist": [
        {"q": "Explain the bias-variance tradeoff and how it impacts model selection.", "type": "technical", "category": "ML Theory"},
        {"q": "How would you handle a dataset with 40% missing values? Walk me through your strategy.", "type": "technical", "category": "Data Engineering"},
        {"q": "Describe a data science project where your initial hypothesis was proven wrong by the data. What did you do?", "type": "behavioral", "category": "Adaptability"},
        {"q": "When would you use Random Forest over XGBoost? What are the key trade-offs?", "type": "technical", "category": "Algorithms"},
        {"q": "How do you communicate complex model results to non-technical stakeholders?", "type": "behavioral", "category": "Communication"},
    ],
    "frontend developer": [
        {"q": "Explain the Virtual DOM and how React's reconciliation algorithm works.", "type": "technical", "category": "React Internals"},
        {"q": "How do you optimize a React app that's re-rendering too frequently? Show your debugging process.", "type": "technical", "category": "Performance"},
        {"q": "Describe your approach to accessibility (a11y) when building UI components.", "type": "technical", "category": "Accessibility"},
        {"q": "Tell me about a challenging UI bug you solved. Walk through your debugging process.", "type": "behavioral", "category": "Problem Solving"},
        {"q": "How would you implement infinite scroll efficiently? What are the performance considerations?", "type": "technical", "category": "Implementation"},
    ],
    "devops engineer": [
        {"q": "Walk me through debugging a production Kubernetes pod that's in CrashLoopBackOff.", "type": "technical", "category": "Kubernetes"},
        {"q": "How would you design a zero-downtime deployment strategy for a stateful service?", "type": "technical", "category": "Deployment"},
        {"q": "Explain the difference between horizontal and vertical pod autoscaling in K8s.", "type": "technical", "category": "Scaling"},
        {"q": "Tell me about a production incident you handled. Walk through your incident response process.", "type": "behavioral", "category": "Incident Management"},
        {"q": "How do you manage secrets securely across multiple environments and services?", "type": "technical", "category": "Security"},
    ],
    "machine learning engineer": [
        {"q": "Explain how you'd monitor a machine learning model in production for performance degradation.", "type": "technical", "category": "MLOps"},
        {"q": "Walk me through the transformer architecture. What makes attention mechanisms powerful?", "type": "technical", "category": "Deep Learning"},
        {"q": "How do you handle class imbalance in a binary classification problem?", "type": "technical", "category": "ML Theory"},
        {"q": "Describe a model you deployed to production. What was your evaluation strategy?", "type": "behavioral", "category": "Experience"},
        {"q": "What's the difference between fine-tuning and retrieval-augmented generation for LLMs?", "type": "technical", "category": "LLMs"},
    ],
    "product manager": [
        {"q": "How would you prioritize a backlog of 50 features with limited engineering bandwidth?", "type": "technical", "category": "Prioritization"},
        {"q": "Tell me about a product decision you made that turned out to be wrong. What did you learn?", "type": "behavioral", "category": "Growth Mindset"},
        {"q": "How would you increase daily active users by 20% for a social app? Walk me through your strategy.", "type": "technical", "category": "Growth Strategy"},
        {"q": "Describe how you've handled conflict between engineering and design teams on a product decision.", "type": "behavioral", "category": "Leadership"},
        {"q": "How do you measure the success of a newly launched feature?", "type": "technical", "category": "Analytics"},
    ]
}

MOCK_JOBS = [
    {"title": "Senior Fullstack Developer", "company": "TechNova", "location": "Bangalore, India • Remote", "type": "Full-time", "salary": "₹18-28 LPA", "description": "Build scalable web applications using React, Node.js, and PostgreSQL. Lead frontend architecture decisions, mentor junior engineers, and collaborate with product on roadmap planning. You'll work on a B2B SaaS platform serving 50,000+ users.", "skills": ["React", "Node.js", "PostgreSQL", "Docker", "TypeScript", "AWS"], "logo_color": "#7c3aed"},
    {"title": "Data Scientist - NLP", "company": "Quantify AI", "location": "Hyderabad, India • Hybrid", "type": "Full-time", "salary": "₹15-22 LPA", "description": "Build NLP models for document classification and information extraction pipelines. Work with large language models, design evaluation frameworks, and deploy models to production using MLflow and FastAPI.", "skills": ["Python", "NLP", "PyTorch", "SQL", "MLflow", "Transformers"], "logo_color": "#0ea5e9"},
    {"title": "Frontend Engineer - React", "company": "Designify", "location": "Mumbai, India • Remote", "type": "Full-time", "salary": "₹12-18 LPA", "description": "Join our design-forward team building the next generation of no-code tools. Own complex UI components, drive performance optimization, and work closely with our design system team.", "skills": ["React", "TypeScript", "CSS", "Figma", "Testing", "Performance"], "logo_color": "#ec4899"},
    {"title": "DevOps Engineer", "company": "CloudScale", "location": "Pune, India • On-site", "type": "Full-time", "salary": "₹14-20 LPA", "description": "Own our Kubernetes infrastructure serving millions of requests. Design CI/CD pipelines, implement security best practices, and lead our cloud cost optimization initiatives on AWS.", "skills": ["Kubernetes", "Terraform", "AWS", "Docker", "Python", "Monitoring"], "logo_color": "#f59e0b"},
    {"title": "Machine Learning Engineer", "company": "DeepMind Labs", "location": "Bangalore, India • Remote", "type": "Full-time", "salary": "₹20-35 LPA", "description": "Build and productionize ML models at scale. Partner with research scientists to bring models from prototype to production, implement model monitoring, and optimize inference latency.", "skills": ["PyTorch", "Python", "MLOps", "Kubernetes", "CUDA", "FastAPI"], "logo_color": "#10b981"},
    {"title": "Product Manager - Growth", "company": "GrowthOS", "location": "Delhi, India • Hybrid", "type": "Full-time", "salary": "₹16-24 LPA", "description": "Drive user acquisition and retention for our B2C fintech product. Work with data analytics, run A/B tests, define OKRs, and collaborate with cross-functional teams to ship impactful features.", "skills": ["Product Strategy", "SQL", "Analytics", "A/B Testing", "Communication", "Roadmapping"], "logo_color": "#6366f1"},
    {"title": "Backend Engineer - Python", "company": "Finstack", "location": "Chennai, India • Remote", "type": "Full-time", "salary": "₹13-19 LPA", "description": "Design and build high-performance microservices powering our payment infrastructure. Work with FastAPI, PostgreSQL, Redis, and design systems that handle millions of financial transactions.", "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Microservices", "Docker"], "logo_color": "#8b5cf6"},
    {"title": "Full Stack Intern → Junior Dev", "company": "StartupX", "location": "Remote, India", "type": "Full-time + Equity", "salary": "₹6-10 LPA", "description": "Perfect for fresh graduates! Build features end-to-end on our React + Node.js platform. Get mentorship from senior engineers, ship code on day 1, and grow fast in a small team.", "skills": ["React", "JavaScript", "Node.js", "MongoDB", "Git", "REST APIs"], "logo_color": "#ef4444"},
    {"title": "Data Engineer", "company": "DataHub India", "location": "Hyderabad, India • Hybrid", "type": "Full-time", "salary": "₹14-21 LPA", "description": "Build robust data pipelines that process 10TB+ daily. Design data warehouse schemas, optimize ETL processes, implement data quality monitoring, and enable self-serve analytics.", "skills": ["Python", "SQL", "Spark", "Airflow", "dbt", "AWS Redshift"], "logo_color": "#14b8a6"},
    {"title": "React Native Developer", "company": "Appify", "location": "Bangalore, India • Remote", "type": "Full-time", "salary": "₹11-17 LPA", "description": "Build cross-platform mobile apps used by 2M+ users. Own feature development, performance profiling, and integrate native modules. Collaborate with iOS/Android specialists on complex features.", "skills": ["React Native", "JavaScript", "TypeScript", "iOS", "Android", "Performance"], "logo_color": "#f97316"},
]

QUIZ_DATA = {
    "React & Modern JavaScript": [
        {"id": 1, "q": "What is the primary way to manage state in a React Functional Component?", "options": ["this.state", "useState hook", "Global variables", "Props"], "a": 1, "explanation": "The useState hook is the standard way to handle local state in functional components."},
        {"id": 2, "q": "Which of these is NOT an ES6+ feature?", "options": ["Arrow Functions", "Array.map()", "var keyword", "Destructuring"], "a": 2, "explanation": "The 'var' keyword has been part of JavaScript since the beginning; let and const are the ES6 updates."},
        {"id": 3, "q": "What does the Virtual DOM primarily help with?", "options": ["Security", "SEO only", "Performance by minimizing real DOM updates", "Styling components"], "a": 2, "explanation": "React uses the Virtual DOM to calculate the most efficient way to update the browser UI."}
    ],
    "Node.js & Express APIs": [
        {"id": 1, "q": "What is 'middleware' in Express?", "options": ["A database engine", "Functions that have access to the request and response objects", "A frontend framework", "A physical server"], "a": 1, "explanation": "Middleware functions can execute code, modify request/response objects, and end the request-response cycle."},
        {"id": 2, "q": "Which status code represents 'Created'?", "options": ["200", "404", "201", "500"], "a": 2, "explanation": "201 Created is the standard response for a successful POST request that creates a resource."}
    ],
    "PostgreSQL & Data Modeling": [
        {"id": 1, "q": "What is a 'Primary Key'?", "options": ["A key to unlock the server", "A unique identifier for a record in a table", "A password for the database", "The first column in every table"], "a": 1, "explanation": "A Primary Key uniquely identifies each row in a database table."}
    ]
}

# ──────────────────────────────────────────────
# HELPER FUNCTIONS
# ──────────────────────────────────────────────

def normalize_role(role: str) -> str:
    role = role.lower().strip()
    role_map = {
        "fullstack": "fullstack developer",
        "full stack": "fullstack developer",
        "full-stack": "fullstack developer",
        "frontend": "frontend developer",
        "front end": "frontend developer",
        "front-end": "frontend developer",
        "react developer": "frontend developer",
        "data science": "data scientist",
        "ml engineer": "machine learning engineer",
        "ml": "machine learning engineer",
        "devops": "devops engineer",
        "pm": "product manager",
        "product": "product manager",
        "backend": "fullstack developer",
        "backend developer": "fullstack developer",
    }
    for key, val in role_map.items():
        if key in role:
            return val
    # Exact match
    for canonical in ROLE_PATH_MAP.keys():
        if canonical in role:
            return canonical
    return "fullstack developer"  # Default fallback

def compute_match_score(job_skills: list, user_degree: str) -> int:
    base_skills = []
    if user_degree in DEGREE_SKILL_MAP:
        base_skills = [s.lower() for s in DEGREE_SKILL_MAP[user_degree]["base_skills"]]
    
    job_skills_lower = [s.lower() for s in job_skills]
    matches = sum(1 for js in job_skills_lower if any(bs in js or js in bs for bs in base_skills))
    base_score = int((matches / max(len(job_skills), 1)) * 60) + random.randint(20, 40)
    return min(base_score, 98)

def score_answer_mock(answer: str, question: dict) -> dict:
    answer = answer.strip().lower()
    length = len(answer.split())

    score = 0
    feedback_parts = []

    # Length scoring
    if length >= 100:
        score += 35
        feedback_parts.append("Detailed answer — great depth!")
    elif length >= 50:
        score += 25
        feedback_parts.append("Good length, could add more specifics.")
    elif length >= 20:
        score += 15
        feedback_parts.append("Answer is a bit short; elaborate more.")
    else:
        score += 5
        feedback_parts.append("Try to give a more comprehensive answer.")

    # Keyword checks per category
    keyword_map = {
        "React": ["component", "hook", "state", "props", "vdom", "effect", "render", "context"],
        "System Design": ["scale", "load", "cache", "database", "microservice", "api", "latency", "throughput"],
        "Backend": ["jwt", "token", "session", "oauth", "middleware", "endpoint", "rest", "auth"],
        "ML Theory": ["overfitting", "bias", "variance", "cross-validation", "regularization", "model", "training"],
        "Kubernetes": ["pod", "deployment", "service", "namespace", "log", "kubectl", "node", "cluster"],
        "Performance": ["memo", "usememo", "usecallback", "lazy", "suspense", "bundle", "profiler", "render"],
        "Prioritization": ["impact", "effort", "rice", "moscov", "stakeholder", "roadmap", "okr", "metric"],
        "Growth Strategy": ["user", "retention", "acquisition", "metric", "funnel", "abn", "experiment", "growth"],
        "MLOps": ["monitor", "drift", "mlflow", "experiment", "pipeline", "deploy", "production", "metric"],
        "LLMs": ["fine-tune", "rag", "embedding", "retrieval", "context", "prompt", "parameter", "generation"],
    }

    category = question.get("category", "")
    relevant_keywords = []
    for cat_key, kws in keyword_map.items():
        if cat_key.lower() in category.lower():
            relevant_keywords.extend(kws)

    if relevant_keywords:
        found = [kw for kw in relevant_keywords if kw in answer]
        ratio = len(found) / max(len(relevant_keywords), 1)
        keyword_score = int(ratio * 45)
        score += keyword_score
        if found:
            feedback_parts.append(f"Good use of technical terms: {', '.join(found[:3])}.")
        else:
            feedback_parts.append("Try to include relevant technical terms.")
    else:
        score += 20  # behavioral questions get baseline score

    # Structure check
    if any(w in answer for w in ["first", "then", "finally", "because", "however", "also", "additionally"]):
        score += 10
        feedback_parts.append("Structured reasoning — well communicated!")
    
    # Example check
    if any(w in answer for w in ["example", "project", "built", "implemented", "used", "worked on", "i've"]):
        score += 10
        feedback_parts.append("Great use of real examples — interviewers love this!")

    score = min(score, 100)
    
    grade = "Excellent 🌟" if score >= 80 else "Good 👍" if score >= 60 else "Average ⚠️" if score >= 40 else "Needs Work 📚"
    
    improvement = ""
    if score < 60:
        improvement = f" Consider adding specific examples and using more technical vocabulary relevant to {category}."
    
    return {
        "score": score,
        "grade": grade,
        "feedback": " ".join(feedback_parts) + improvement
    }

def score_answer_ollama(answer: str, question: dict) -> dict:
    url = "http://localhost:11434/api/generate"
    q_text = question.get('q', 'Tell me about yourself.')
    prompt = f"""You are an expert tech interviewer. Evaluate the candidate's answer to the question.
Question: {q_text}
Candidate Answer: {answer}

Return your evaluation EXACTLY as a JSON object with no markdown and no extra text.
The JSON must have the following keys:
- "score": an integer from 0 to 100
- "grade": a short string like "Excellent 🌟", "Good 👍", "Average ⚠️", or "Needs Work 📚"
- "feedback": 1 to 2 sentences of constructive feedback

JSON:
"""
    try:
        response = requests.post(url, json={
            "model": "llama3.2",  # Replace with 'mistral' or whatever ollama model you use if needed
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.3}
        }, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            result = json.loads(data.get('response', '{}'))
            
            # Validation
            if 'score' in result and 'grade' in result and 'feedback' in result:
                # Ensure emoji presence just to keep formatting nice
                grade = str(result['grade'])
                score_val = int(result['score'])
                if score_val >= 80 and "🌟" not in grade: grade += " 🌟"
                elif score_val >= 60 and "👍" not in grade: grade += " 👍"
                elif score_val >= 40 and "⚠️" not in grade: grade += " ⚠️"
                elif score_val < 40 and "📚" not in grade: grade += " 📚"
                
                return {
                    "score": score_val,
                    "grade": grade,
                    "feedback": str(result['feedback'])
                }
    except Exception as e:
        print(f"Ollama scoring failed: {e}")
        pass
        
    return score_answer_mock(answer, question)

def score_answer(answer: str, question: dict) -> dict:
    # Attempt Ollama first, fallback to mock
    return score_answer_ollama(answer, question)

# ──────────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.get_json(silent=True) or {}
    degree = data.get('degree', 'btech_cse')
    role = data.get('role', 'fullstack developer')

    normalized_role = normalize_role(role)
    degree_info = DEGREE_SKILL_MAP.get(degree, DEGREE_SKILL_MAP['btech_cse'])
    paths = ROLE_PATH_MAP.get(normalized_role, ROLE_PATH_MAP['fullstack developer'])

    # Gap analysis: which paths are "new" vs already covered
    base_skills = [s.lower() for s in degree_info['base_skills']]
    enriched_paths = []
    for p in paths:
        p_copy = dict(p)
        topic_lower = p['topic'].lower()
        gap_level = "New Skill" if not any(bs in topic_lower for bs in base_skills) else "Enhance Existing"
        p_copy['gap_level'] = gap_level
        enriched_paths.append(p_copy)

    total_hours = sum(p['hours'] for p in enriched_paths)
    
    # Persist session
    session_id = str(uuid.uuid4())
    db = get_db()
    db.execute(
        "INSERT INTO sessions (id, degree, role, phase, paths, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
        (session_id, degree, normalized_role, 1, json.dumps(enriched_paths), datetime.now().isoformat(), datetime.now().isoformat())
    )
    db.commit()

    return jsonify({
        "session_id": session_id,
        "degree": degree_info['label'],
        "role": normalized_role.title(),
        "base_skills": degree_info['base_skills'],
        "paths": enriched_paths,
        "total_hours": total_hours,
        "estimated_weeks": max(1, total_hours // 10),
        "message": f"Found {len(enriched_paths)} learning paths to bridge your {degree_info['label']} degree to a {normalized_role.title()} role."
    })


@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    degree = request.args.get('degree', 'btech_cse')
    role = request.args.get('role', '')

    db = get_db()
    rows = db.execute("SELECT * FROM jobs").fetchall()
    
    jobs = []
    if rows:
        for row in rows:
            job = dict(row)
            job['skills'] = json.loads(job['skills'])
            job['match_score'] = compute_match_score(job['skills'], degree)
            jobs.append(job)
    else:
        # Fallback to in-memory
        for j in MOCK_JOBS:
            job = dict(j)
            job['id'] = str(uuid.uuid4())
            job['match_score'] = compute_match_score(job['skills'], degree)
            jobs.append(job)

    # Sort by match score
    jobs.sort(key=lambda x: x['match_score'], reverse=True)
    return jsonify({"jobs": jobs, "total": len(jobs)})


@app.route('/api/interview', methods=['POST'])
def interview():
    data = request.get_json(silent=True) or {}
    role = data.get('role', 'fullstack developer')
    q_index = data.get('question_index', 0)
    user_answer = data.get('answer', '')
    session_id = data.get('session_id', '')

    normalized_role = normalize_role(role)
    questions = INTERVIEW_QUESTIONS.get(normalized_role, INTERVIEW_QUESTIONS['fullstack developer'])
    
    response = {}

    if user_answer and q_index > 0:
        # Score previous answer
        prev_q = questions[q_index - 1]
        evaluation = score_answer(user_answer, prev_q)
        response['evaluation'] = evaluation

    if q_index < len(questions):
        q = questions[q_index]
        response['question'] = q
        response['question_index'] = q_index
        response['total_questions'] = len(questions)
        response['is_last'] = (q_index == len(questions) - 1)
        response['progress'] = int((q_index / len(questions)) * 100)
    else:
        # Interview complete — compute final score from session
        response['completed'] = True
        response['message'] = "Interview complete! Great job making it through all the questions."

    return jsonify(response)


@app.route('/api/interview/score', methods=['POST'])
def interview_score():
    data = request.get_json(silent=True) or {}
    answers = data.get('answers', [])  # list of {answer, question}
    
    total_score = 0
    evaluations = []
    for item in answers:
        ev = score_answer(item.get('answer', ''), item.get('question', {}))
        evaluations.append(ev)
        total_score += ev['score']

    avg_score = int(total_score / len(answers)) if answers else 0
    
    if avg_score >= 80:
        badge = "🏆 Interview Ready"
        recommendation = "You're performing at a senior level. Apply with confidence!"
    elif avg_score >= 60:
        badge = "👍 Almost There"
        recommendation = "Good foundation! Practice system design answers with more examples."
    elif avg_score >= 40:
        badge = "📚 Keep Practicing"
        recommendation = "Focus on technical depth. Add real project examples to every answer."
    else:
        badge = "🚀 Early Stage"
        recommendation = "Build foundational knowledge first. Complete the Skill Bridge paths before interviewing."

    return jsonify({
        "average_score": avg_score,
        "badge": badge,
        "recommendation": recommendation,
        "evaluations": evaluations
    })


@app.route('/api/seed-jobs', methods=['GET', 'POST'])
def seed_jobs():
    db = get_db()
    db.execute("DELETE FROM jobs")
    for job in MOCK_JOBS:
        db.execute(
            "INSERT INTO jobs (id, title, company, location, type, description, skills, salary, posted_at, logo_color) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                str(uuid.uuid4()),
                job['title'],
                job['company'],
                job['location'],
                job['type'],
                job['description'],
                json.dumps(job['skills']),
                job['salary'],
                datetime.now().isoformat(),
                job['logo_color']
            )
        )
    db.commit()
    return jsonify({"message": f"Seeded {len(MOCK_JOBS)} jobs successfully!", "count": len(MOCK_JOBS)})


@app.route('/api/degrees', methods=['GET'])
def get_degrees():
    return jsonify({k: v['label'] for k, v in DEGREE_SKILL_MAP.items()})


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "version": "1.0.0", "app": "SkillSurge MVP"})


# ──────────────────────────────────────────────
# INIT
# ──────────────────────────────────────────────

@app.route('/api/quiz', methods=['GET', 'POST'])
def handle_quiz():
    if request.method == 'GET':
        topic = request.args.get('topic', '')
        # Simple lookup
        quiz = QUIZ_DATA.get(topic)
        if not quiz:
            # Try partial match or lowercase
            for k, v in QUIZ_DATA.items():
                if k.lower() in topic.lower() or topic.lower() in k.lower():
                    quiz = v
                    break
        
        if not quiz:
            return jsonify({"error": "Quiz not found for this topic"}), 404
        
        # Strip answers for GET
        safe_quiz = []
        for q in quiz:
            q_copy = dict(q)
            if 'a' in q_copy: del q_copy['a']
            if 'explanation' in q_copy: del q_copy['explanation']
            safe_quiz.append(q_copy)
            
        return jsonify({"quiz": safe_quiz})

    else:
        # POST - submit answers
        data = request.get_json(silent=True) or {}
        topic = data.get('topic', '')
        user_answers = data.get('answers', {}) # {q_id: choice_index}
        
        quiz = QUIZ_DATA.get(topic)
        # partial match fallback for POST too
        if not quiz:
            for k, v in QUIZ_DATA.items():
                if k.lower() in topic.lower() or topic.lower() in k.lower():
                    quiz = v
                    break

        if not quiz:
            return jsonify({"error": "Quiz not found"}), 404
            
        correct_count = 0
        results = []
        for q in quiz:
            user_choice = user_answers.get(str(q['id']))
            is_correct = (user_choice == q['a'])
            if is_correct: correct_count += 1
            results.append({
                "id": q['id'],
                "is_correct": is_correct,
                "correct_answer": q['options'][q['a']],
                "explanation": q['explanation']
            })
            
        score = int((correct_count / len(quiz)) * 100)
        return jsonify({
            "score": score,
            "correct_count": correct_count,
            "total_questions": len(quiz),
            "results": results,
            "message": "Assessment complete!" if score >= 70 else "Keep learning! You're almost there."
        })


        return jsonify({
            "score": score,
            "correct_count": correct_count,
            "total_questions": len(quiz),
            "results": results,
            "message": "Assessment complete!" if score >= 70 else "Keep learning! You're almost there."
        })


@app.route('/api/compile', methods=['POST'])
def compile_code():
    data = request.get_json(silent=True) or {}
    source_code = data.get('code', '')
    language = data.get('language', 'python')
    
    # Map friendly names to Piston identifiers
    lang_map = {
        "python": "python",
        "javascript": "javascript",
        "java": "java",
        "cpp": "cpp"
    }
    piston_val = lang_map.get(language.lower(), "python")
    # Python in Piston is usually 'python3'
    if piston_val == "python": piston_val = "python3"
    
    try:
        # Piston v2 API
        import requests
        resp = requests.post("https://emkc.org/api/v2/piston/execute", json={
            "language": piston_val,
            "version": "*",
            "files": [{"content": source_code}]
        }, timeout=10)
        
        if resp.ok:
            r_json = resp.json()
            run = r_json.get('run', {})
            return jsonify({
                "output": run.get('output', ''),
                "stdout": run.get('stdout', ''),
                "stderr": run.get('stderr', ''),
                "code": run.get('code', 0)
            })
        else:
            return jsonify({"error": "Compilation failed", "details": resp.text}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/generate-project', methods=['POST'])
def generate_project():
    data = request.get_json(silent=True) or {}
    role = data.get('role', 'Fullstack Developer')
    skills = data.get('skills', [])
    
    prompt = f"""
    Act as a Senior Architect. Suggest a high-impact 'Resume Project' for a candidate aiming to be a {role}.
    The candidate knows: {', '.join(skills)}.
    
    Output ONLY in JSON format:
    {{
      "title": "Project Title",
      "tagline": "A 1-sentence catchy description",
      "problem": "What problem does this solve?",
      "features": ["Feature 1", "Feature 2", "Feature 3"],
      "tech_stack": ["Tech A", "Tech B"],
      "difficulty": "Intermediate",
      "impact": "Why this looks good on a resume"
    }}
    """
    
    try:
        import requests
        resp = requests.post("http://localhost:11434/api/generate", json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }, timeout=30)
        
        if resp.ok:
            return jsonify(json.loads(resp.json()['response']))
        else:
            # Fallback
            return jsonify({
                "title": f"AI-Powered {role} Portal",
                "tagline": "A scalable solution for modern enterprise needs.",
                "problem": "Disconnected workflows and legacy data silos.",
                "features": ["Real-time Dashboard", "Secure Auth", "Cloud Integration"],
                "tech_stack": skills[:3] if skills else ["React", "Node.js"],
                "difficulty": "Advanced",
                "impact": "Demonstrates full-cycle development and architecture skills."
            })
    except Exception:
        return jsonify({
            "title": f"Next-Gen {role} App",
            "tagline": "Solving real-world problems with modern tech.",
            "problem": "Manual processes in professional workflows.",
            "features": ["Automated Data Entry", "User Analytics", "API Mesh"],
            "tech_stack": ["Modern Framework", "Cloud Native"],
            "difficulty": "Intermediate",
            "impact": "Shows ability to build production-ready tools."
        })


@app.route('/api/analyze-rejection', methods=['POST'])
def analyze_rejection():
    data = request.get_json(silent=True) or {}
    text = data.get('text', '')
    if not text:
        return jsonify({"error": "No rejection text provided"}), 400

    url = "http://localhost:11434/api/generate"
    prompt = f"""You are an AI Career Coach. Analyze the following rejection feedback from a company and provide a structural breakdown.
Rejection Text: "{text}"

Return your analysis EXACTLY as a JSON object with no markdown.
The JSON must have the following keys:
- "reason": A short string (e.g., "Technical Skill Gap", "Experience", "Culture Fit")
- "analysis": 1-2 sentences explaining why they likely rejected based on the text.
- "action_items": A list of 3 actionable steps to improve for the next time.
- "confidence": percentage 0-100

JSON:
"""
    try:
        response = requests.post(url, json={
            "model": "llama3.2",
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.3}
        }, timeout=15)
        
        if response.status_code == 200:
            res_data = response.json()
            result = json.loads(res_data.get('response', '{}'))
            return jsonify(result)
    except Exception as e:
        print(f"Ollama rejection analysis failed: {e}")
        pass

    # Fallback
    return jsonify({
        "reason": "Technical/General Gap",
        "analysis": "The feedback suggests a need for more direct experience in the specified role.",
        "action_items": [
            "Review core technical requirements for the role.",
            "Build a portfolio project targeting the mentioned technologies.",
            "Practice mock interviews focusing on behavioral alignment."
        ],
        "confidence": 70
    })


@app.route('/api/dashboard-stats', methods=['GET'])
def get_dashboard_stats():
    # Mock growth data
    growth_data = [
        {"day": "Mon", "score": 45},
        {"day": "Tue", "score": 52},
        {"day": "Wed", "score": 48},
        {"day": "Thu", "score": 65},
        {"day": "Fri", "score": 60},
        {"day": "Sat", "score": 75},
        {"day": "Sun", "score": 82}
    ]
    
    # Mock leaderboard
    leaderboard = [
        {"name": "Ananya Sharma", "rank": 1, "points": 1250},
        {"name": "Rahul Verma", "rank": 2, "points": 1180},
        {"name": "Sneha Gupta", "rank": 3, "points": 1120},
        {"name": "Arjun Nair", "rank": 4, "points": 1050},
        {"name": "Priyanka Das", "rank": 5, "points": 980}
    ]
    
    return jsonify({
        "growth": growth_data,
        "leaderboard": leaderboard,
        "karma": 450,
        "global_rank": 142
    })


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)

# Also init on module load (for gunicorn)
with app.app_context():
    init_db()
