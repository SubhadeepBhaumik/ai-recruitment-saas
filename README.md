# AI Recruitment Interviewer SaaS
## Production-Grade Recruitment AI with Privacy Act 1988 & DMA 2026 Compliance

**Status**: Ready for Monday Demo on Cloud Hosting  
**Tech Stack**: Python 3.12 | FastAPI | PostgreSQL | LangGraph | Claude AI | Next.js 15  
**Compliance**: Australian Privacy Act 1988 | Dec 2026 Automated Decision-Making Transparency  

---

## 🚀 Quick Start (Cloud Deployment for Monday Demo)

### Deploy on Render.com (Recommended for quick demo)

1. **Create Render account**: [render.com](https://render.com)

2. **Create PostgreSQL database**:
   - New → PostgreSQL
   - Name: `ai-recruit-db`
   - Plan: Free tier (sufficient for demo)
   - Note: Get the `Internal Database URL`

3. **Deploy Backend**:
   ```bash
   # Connect your GitHub repo or upload directly
   New → Web Service
   ```
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port 8000`
   - **Environment Variables**:
     ```
     DATABASE_URL=<PostgreSQL Internal URL from above>
     ANTHROPIC_API_KEY=<your-key>
     SECRET_KEY=<generate-random-string>
     ENVIRONMENT=production
     ```

4. **Initialize Database**:
   ```bash
   # SSH into Render PostgreSQL
   psql $DATABASE_URL < database_schema.sql
   ```

5. **Deploy Frontend** (Next.js):
   - New → Web Service
   - **Build Command**: `npm install && npm run build`
   - **Start Command**: `npm run start`
   - **Environment Variables**:
     ```
     NEXT_PUBLIC_API_URL=<backend-url-from-render>
     NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=<if-using>
     ```

6. **Your URLs**:
   - Backend: `https://ai-recruit-backend-xxx.onrender.com`
   - Frontend: `https://ai-recruit-frontend-xxx.onrender.com`

---

## 📋 Local Development Setup

### Prerequisites
- Docker & Docker Compose
- Python 3.12
- Node.js 18+
- PostgreSQL 16 (if not using Docker)
- Anthropic API Key

### Quick Start

```bash
# Clone/Setup
git clone <repo>
cd ai-recruitment-saas
cp .env.example .env

# Edit .env with your API keys
nano .env

# Start all services
docker-compose up -d

# Initialize database
docker exec ai_recruit_backend alembic upgrade head
docker exec ai_recruit_backend python scripts/init_db.py

# Verify
curl http://localhost:8000/health
# Open http://localhost:3000
```

### Environment Variables (.env)

```bash
# Database
DATABASE_URL=postgresql://recruit_user:password@postgres:5432/ai_recruitment

# API Keys
ANTHROPIC_API_KEY=sk-ant-xxx
STRIPE_API_KEY=sk_test_xxx
SENDGRID_API_KEY=SG.xxx
ASSEMBLYAI_API_KEY=xxx
TEXTKERNEL_API_KEY=xxx
SEEK_API_KEY=xxx

# Security
SECRET_KEY=generate-with-openssl rand -hex 32
ENVIRONMENT=development

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_xxx

# Twilio (optional)
TWILIO_ACCOUNT_SID=xxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_PHONE_NUMBER=+1xxx
```

---

## 📁 Project Structure

```
ai-recruitment-saas/
├── backend/
│   ├── main.py                      # FastAPI app
│   ├── pydantic_models.py          # All data schemas
│   ├── langgraph_orchestrator.py   # Multi-agent system
│   ├── compliance_module.py         # Privacy Act & DMA compliance
│   ├── routes/
│   │   ├── auth.py                 # Authentication
│   │   ├── jobs.py                 # Job management
│   │   ├── applications.py         # Application handling
│   │   ├── interviews.py           # Interview orchestration
│   │   ├── decisions.py            # Hiring decisions
│   │   ├── compliance.py           # Compliance endpoints
│   │   └── reports.py              # Reports & analytics
│   ├── database_schema.sql         # PostgreSQL schema
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── pages/
│   │   ├── recruiter/              # Recruiter portal
│   │   ├── candidate/              # Candidate portal
│   │   ├── compliance/             # Compliance pages
│   │   └── reports/                # Reports dashboard
│   ├── components/
│   ├── styles/
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔐 Compliance Features

### Privacy Act 1988 (APP)
- ✅ Privacy notices at every stage
- ✅ Explicit consent collection & tracking
- ✅ Right to access personal information
- ✅ Right to be forgotten (data deletion)
- ✅ Secure data handling with encryption
- ✅ Data retention policies (12 months)
- ✅ Audit logging of all access

### DMA 2026 - Automated Decision-Making Transparency
- ✅ Disclosures when AI makes decisions
- ✅ Right to human review (no full automation)
- ✅ Right to explanation (decision factors & logic)
- ✅ Right to appeal (within 30 days)
- ✅ Explanations in plain language
- ✅ Appeal handler workflow

### Bias Prevention & Fairness
- ✅ Bias Auditor Agent (real-time detection)
- ✅ Protected attribute filtering
- ✅ Quarterly adverse impact reports ("4/5 rule")
- ✅ Anonymization where possible
- ✅ Decision explainability with evidence
- ✅ Human review escalation triggers

---

## 🤖 Multi-Agent System Architecture

The system uses **LangGraph** to coordinate specialized agents:

```
Job Analyzer
    ↓
Screener (CV matching)
    ↓
Interview Conductor (Adaptive Q&A)
    ├→ Skills Analyzer
    ├→ Behavioral Analyzer
    ├→ Cultural Analyzer
    ├→ Verifier Agent
    └→ Bias Auditor
    ↓
Orchestrator (Final Decision)
```

### Each Agent's Role

| Agent | Purpose | Anti-Bias Features |
|-------|---------|-------------------|
| **Job Analyzer** | Extract objective job criteria | No subjective requirements |
| **Screener** | Initial CV filtering | No demographic inference |
| **Interview Conductor** | Ask adaptive questions | No personal/protected questions |
| **Skills Analyzer** | Technical competency | Evidence-based only |
| **Behavioral Analyzer** | STAR-based competencies | Behavioral not personality |
| **Cultural Analyzer** | Values alignment | From explicit statements only |
| **Verifier** | Consistency checking | Flags inconsistencies |
| **Bias Auditor** | Red flag detector | Finds all bias risks |
| **Orchestrator** | Synthesis & decision | Human review if needed |

---

## 🔄 Workflows

### Interview Flow
1. **Candidate applies** → Gets privacy notice + consent forms
2. **CV screening** → Screener agent assesses fit
3. **Interview scheduled** → Recording consent obtained
4. **Interview conducted** → Adaptive questions based on role
5. **Assessment** → 5 parallel analyzer agents evaluate
6. **Verification** → Check consistency
7. **Bias audit** → Flag any issues
8. **Decision** → Orchestrator synthesizes recommendation
9. **Human review** → Always reviewed by human
10. **Candidate notification** → Explanation + appeal rights

### Appeal Process
1. Candidate receives decision + full explanation
2. Can request appeal within 30 days
3. Human reviewer (independent) reviews case
4. Candidate gets new decision + explanation
5. All logged for audit

---

## 📊 API Endpoints

### Authentication
```
POST /api/auth/register          # Create account
POST /api/auth/login             # Login
POST /api/auth/logout            # Logout
GET  /api/auth/profile           # Current user
```

### Jobs
```
POST   /api/jobs                 # Create job posting
GET    /api/jobs                 # List jobs
GET    /api/jobs/{id}            # Job details
PUT    /api/jobs/{id}            # Update job
DELETE /api/jobs/{id}            # Archive job
```

### Applications
```
POST   /api/applications         # Apply for job
GET    /api/applications         # List applications
GET    /api/applications/{id}    # Application details
PUT    /api/applications/{id}/status  # Update status
```

### Interviews
```
POST   /api/interviews           # Schedule interview
GET    /api/interviews/{id}      # Interview details
POST   /api/interviews/{id}/start # Begin interview
POST   /api/interviews/{id}/respond # Record response
POST   /api/interviews/{id}/complete # Finish interview
```

### Decisions
```
GET    /api/decisions/{id}       # View decision
POST   /api/decisions/{id}/explain # Get explanation
POST   /api/decisions/{id}/appeal # Submit appeal
```

### Compliance
```
POST   /api/compliance/consent   # Record consent
GET    /api/compliance/privacy-notice  # Get notice
POST   /api/compliance/data-access # Request data export
POST   /api/compliance/deletion   # Request deletion
GET    /api/compliance/audit-log  # View audit trail
```

### Reports
```
GET    /api/reports/hiring-funnel     # Hiring pipeline
GET    /api/reports/bias-audit        # Quarterly bias report
GET    /api/reports/decisions         # Decision analytics
GET    /api/reports/compliance        # Compliance summary
```

---

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=.

# Integration tests
pytest tests/integration/ -v

# Load testing
locust -f tests/locustfile.py --host=http://localhost:8000
```

---

## 📝 Key Files Explained

| File | Purpose |
|------|---------|
| `main.py` | FastAPI application + middleware + error handling |
| `database_schema.sql` | PostgreSQL schema with 20+ tables |
| `pydantic_models.py` | All 30+ Pydantic schemas for type safety |
| `langgraph_orchestrator.py` | 9-agent multi-agent system |
| `compliance_module.py` | Privacy Act + DMA 2026 implementation |
| `docker-compose.yml` | Full stack in Docker (dev & prod configs) |

---

## 🚨 Important Notes for Demo

### What's Already Built:
✅ Database schema (PostgreSQL)  
✅ All Pydantic models  
✅ LangGraph orchestrator (9 agents)  
✅ Compliance module (Privacy Act + DMA)  
✅ FastAPI foundation  
✅ Docker Compose setup  
✅ Security middleware  
✅ Audit logging system  

### What You Need to Build:
- [ ] API routes (auth, jobs, interviews, etc.) - ~2-3 hours
- [ ] Frontend pages (React/Next.js) - ~4-6 hours
- [ ] Integration stubs (SEEK, Textkernel, etc.) - ~2-3 hours
- [ ] Tests - ~2 hours

### For Monday Demo:
1. Use the cloud deployment (Render) - no local setup needed
2. Focus on showing:
   - ✅ Database schema & audit logs
   - ✅ LangGraph agent flow (diagrams)
   - ✅ Compliance features (privacy notices, consent records)
   - ✅ Bias auditor in action
   - ✅ Decision explanation & appeal flow

---

## 🔧 Troubleshooting

### Database Connection Failed
```bash
# Check PostgreSQL is running
docker logs ai_recruit_db

# Verify connection string
psql $DATABASE_URL -c "SELECT 1"

# Reinitialize
docker exec ai_recruit_backend python scripts/init_db.py
```

### Claude API Errors
```bash
# Check API key
echo $ANTHROPIC_API_KEY

# Test connection
python -c "from anthropic import Anthropic; print(Anthropic().messages.create(model='claude-opus-4-20250805', messages=[{'role': 'user', 'content': 'hello'}]))"
```

### Port Already in Use
```bash
# Kill process on port 8000
lsof -i :8000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Or change port in docker-compose.yml
```

---

## 📞 Support

- **Privacy concerns**: compliance@company.com
- **Technical support**: support@company.com
- **Bug reports**: GitHub Issues
- **API documentation**: /api/docs (when running)

---

## 📜 License

Proprietary - All rights reserved

---

## ✨ Key Differentiators

1. **Zero-Loophole Compliance**: Privacy Act 1988 + DMA 2026 built into every layer
2. **Multi-Agent Architecture**: 9 specialized agents each checking different aspects
3. **Bias Monitoring**: Real-time detection + quarterly audit reports
4. **Australian Context**: Designed specifically for Australian privacy + employment law
5. **Explainability**: Every decision has full audit trail + explanation generation
6. **Appeal Rights**: Built-in appeal workflow with independent review
7. **Anonymization**: Automatic PII anonymization where compliant
8. **Audit Everything**: Full audit logs of all actions for regulatory inspection

---

**Ready for Monday! 🚀**
# ai-recruitment-saas
