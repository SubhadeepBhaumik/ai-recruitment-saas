-- ============================================================================
-- AI RECRUITMENT INTERVIEWER SAAS - DATABASE SCHEMA
-- Australian Privacy Act 1988 & DMA 2026 Compliant
-- ============================================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ============================================================================
-- CORE USERS & ORGANIZATIONS
-- ============================================================================

CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    country_code VARCHAR(2) DEFAULT 'AU',
    subscription_tier VARCHAR(50) DEFAULT 'starter', -- starter, professional, enterprise
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID,
    -- Compliance metadata
    privacy_policy_accepted_at TIMESTAMP,
    dma_2026_acknowledged_at TIMESTAMP,
    consent_version VARCHAR(10)
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL, -- admin, recruiter, hiring_manager, candidate, auditor
    is_active BOOLEAN DEFAULT TRUE,
    last_login_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID,
    -- Audit fields
    login_count INTEGER DEFAULT 0,
    failed_login_attempts INTEGER DEFAULT 0
);

CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    last_used_at TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

-- ============================================================================
-- JOBS & CANDIDATES
-- ============================================================================

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    requirements JSONB, -- {skills: [], experience: "", education: "", salary_range: {min, max}}
    location VARCHAR(255),
    employment_type VARCHAR(50), -- full-time, part-time, contract, permanent
    status VARCHAR(50) DEFAULT 'open', -- open, closed, archived, draft
    posted_at TIMESTAMP,
    closes_at TIMESTAMP,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by UUID,
    -- AI metadata
    requirements_embedding vector(1536), -- Claude embeddings for job matching
    processed_requirements JSONB -- {core_skills: [], soft_skills: [], experience_level: ""}
);

CREATE TABLE candidates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    location VARCHAR(255),
    linkedin_profile VARCHAR(500),
    resume_text TEXT,
    resume_parsed JSONB, -- {skills: [], experience: [], education: []}
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by UUID,
    -- Compliance: consent tracking per candidate
    consent_data_processing_at TIMESTAMP,
    consent_interview_recording_at TIMESTAMP,
    consent_automated_decision_at TIMESTAMP,
    -- Privacy: right to be forgotten marker
    deletion_requested_at TIMESTAMP,
    is_anonymized BOOLEAN DEFAULT FALSE
);

-- ============================================================================
-- APPLICATIONS & SCREENING
-- ============================================================================

CREATE TABLE applications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    status VARCHAR(50) DEFAULT 'applied', -- applied, screened, shortlisted, interview, rejected, withdrawn
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by UUID,
    -- Screening results
    screening_score DECIMAL(5,2),
    screening_notes TEXT,
    screened_at TIMESTAMP,
    screened_by UUID
);

CREATE TABLE screening_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    pass_fail VARCHAR(50), -- pass, fail, review_required
    skill_match_score DECIMAL(5,2),
    experience_match_score DECIMAL(5,2),
    education_match_score DECIMAL(5,2),
    overall_score DECIMAL(5,2),
    reasoning TEXT,
    -- Bias audit
    flagged_for_bias BOOLEAN DEFAULT FALSE,
    bias_flags JSONB, -- {protected_attributes: [], confidence: []}
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

-- ============================================================================
-- INTERVIEWS
-- ============================================================================

CREATE TABLE interviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    interview_type VARCHAR(50) DEFAULT 'ai_screener', -- ai_screener, ai_technical, ai_behavioral, human_followup
    status VARCHAR(50) DEFAULT 'scheduled', -- scheduled, in_progress, completed, cancelled
    scheduled_at TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_minutes INTEGER,
    -- Interview data
    interview_notes TEXT,
    transcript_raw TEXT,
    transcript_processed JSONB,
    recording_url VARCHAR(500),
    recording_transcribed_at TIMESTAMP,
    -- Candidate consent
    consent_recording_obtained BOOLEAN DEFAULT FALSE,
    consent_obtained_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by UUID
);

-- ============================================================================
-- INTERVIEW QUESTIONS & ADAPTIVE LOGIC
-- ============================================================================

CREATE TABLE interview_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    question_text TEXT NOT NULL,
    question_category VARCHAR(50), -- technical, behavioral, situational, cultural
    difficulty_level VARCHAR(20), -- easy, medium, hard
    expected_answer_outline TEXT,
    follow_up_questions JSONB, -- [{question: "", condition: ""}]
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

CREATE TABLE interview_responses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    question_id UUID REFERENCES interview_questions(id),
    candidate_response TEXT,
    response_score DECIMAL(5,2),
    feedback TEXT,
    -- Bias audit
    protected_attributes_detected JSONB,
    is_flagged_for_bias BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- ASSESSMENT RESULTS (Multi-Agent Analyzer Outputs)
-- ============================================================================

CREATE TABLE assessment_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    assessment_type VARCHAR(50), -- skills, behavioral, cultural, overall
    analyzer_agent VARCHAR(100),
    score DECIMAL(5,2),
    confidence DECIMAL(5,2),
    detailed_feedback JSONB,
    -- Raw agent reasoning for explainability
    agent_reasoning TEXT,
    -- Bias audit trail
    bias_assessment JSONB,
    protected_attributes_referenced BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

-- ============================================================================
-- DECISION & CONSENSUS
-- ============================================================================

CREATE TABLE interview_decisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    overall_recommendation VARCHAR(50), -- strong_yes, yes, maybe, no, strong_no
    recommendation_score DECIMAL(5,2),
    -- Consensus from multiple agents
    skill_assessment_score DECIMAL(5,2),
    behavioral_assessment_score DECIMAL(5,2),
    cultural_assessment_score DECIMAL(5,2),
    verification_notes TEXT,
    -- Bias audit
    bias_issues_identified JSONB,
    requires_human_review BOOLEAN DEFAULT FALSE,
    human_review_reason TEXT,
    reviewed_by UUID REFERENCES users(id),
    review_notes TEXT,
    reviewed_at TIMESTAMP,
    -- Candidate can appeal
    appeal_requested_at TIMESTAMP,
    appeal_reason TEXT,
    appeal_reviewed_by UUID REFERENCES users(id),
    appeal_decision TEXT,
    appeal_reviewed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

-- ============================================================================
-- REPORTS & AUDIT TRAIL
-- ============================================================================

CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    report_type VARCHAR(50), -- hiring_report, bias_audit, compliance_report, decision_audit
    title VARCHAR(255),
    content JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    -- Who can access
    shared_with JSONB -- {users: [], roles: []}
);

-- Audit log for compliance (every action traceable)
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(255), -- e.g., "interview_started", "decision_made", "appeal_requested"
    entity_type VARCHAR(100), -- interview, application, candidate, decision
    entity_id UUID,
    changes JSONB, -- {before: {}, after: {}}
    ip_address VARCHAR(50),
    user_agent TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- DMA 2026: Link to decision explanations
    related_decision_id UUID
);

-- ============================================================================
-- CONSENT & PRIVACY TRACKING (Privacy Act 1988)
-- ============================================================================

CREATE TABLE consent_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    consent_type VARCHAR(100), -- data_processing, interview_recording, automated_decision, ai_assessment
    consent_given BOOLEAN DEFAULT FALSE,
    consent_timestamp TIMESTAMP,
    consent_text TEXT, -- Full text of notice given
    ip_address VARCHAR(50),
    consent_version VARCHAR(10),
    expires_at TIMESTAMP,
    withdrawn_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- DMA 2026: Automated Decision Transparency Log
CREATE TABLE automated_decision_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    decision_id UUID NOT NULL REFERENCES interview_decisions(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    decision_summary TEXT, -- "Candidate rejected based on skill assessment"
    -- Logic and inputs
    input_factors JSONB, -- {skills_match: 0.45, experience: 0.60, ...}
    decision_logic TEXT, -- Explanation of how decision was made
    -- Human involvement
    human_involved BOOLEAN DEFAULT FALSE,
    human_review_required BOOLEAN DEFAULT FALSE,
    -- Right to explanation
    explanation_provided_to_candidate BOOLEAN DEFAULT FALSE,
    explanation_timestamp TIMESTAMP,
    -- Right to appeal
    appeal_available BOOLEAN DEFAULT TRUE,
    appeal_submitted BOOLEAN DEFAULT FALSE,
    appeal_decision TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- BIAS & FAIRNESS AUDIT
-- ============================================================================

CREATE TABLE bias_audit_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    audit_period_start DATE,
    audit_period_end DATE,
    protected_characteristic VARCHAR(100), -- gender, age, ethnicity, disability
    total_applicants INTEGER,
    proceeding_count INTEGER,
    proceeding_rate DECIMAL(5,2),
    adverse_impact_ratio DECIMAL(5,2), -- "4/5 rule" check: ratio of minority to majority proceeding rates
    flagged_for_review BOOLEAN DEFAULT FALSE,
    reviewer_notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMP
);

-- ============================================================================
-- INTEGRATIONS & WEBHOOKS
-- ============================================================================

CREATE TABLE integration_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    service_name VARCHAR(100), -- seek, textkernel, assemblyai, twilio, stripe
    action VARCHAR(100),
    status VARCHAR(50), -- success, failed, pending, retry
    request_data JSONB,
    response_data JSONB,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    retry_count INTEGER DEFAULT 0
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE & COMPLIANCE
-- ============================================================================

-- Primary access patterns
CREATE INDEX idx_users_organization ON users(organization_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_candidates_organization ON candidates(organization_id);
CREATE INDEX idx_jobs_organization ON jobs(organization_id);
CREATE INDEX idx_applications_job ON applications(job_id);
CREATE INDEX idx_applications_candidate ON applications(candidate_id);
CREATE INDEX idx_applications_status ON applications(status);
CREATE INDEX idx_interviews_application ON interviews(application_id);
CREATE INDEX idx_interviews_candidate ON interviews(candidate_id);
CREATE INDEX idx_interviews_status ON interviews(status);

-- Audit & compliance
CREATE INDEX idx_audit_logs_organization ON audit_logs(organization_id);
CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_logs_timestamp ON audit_logs(created_at DESC);

CREATE INDEX idx_consent_records_candidate ON consent_records(candidate_id);
CREATE INDEX idx_consent_records_organization ON consent_records(organization_id);

CREATE INDEX idx_automated_decision_logs_candidate ON automated_decision_logs(candidate_id);
CREATE INDEX idx_automated_decision_logs_organization ON automated_decision_logs(organization_id);

-- Search optimization
CREATE INDEX idx_candidates_email_trgm ON candidates USING gin(email gin_trgm_ops);
CREATE INDEX idx_candidates_full_name_trgm ON candidates USING gin(full_name gin_trgm_ops);
CREATE INDEX idx_jobs_title_trgm ON jobs USING gin(title gin_trgm_ops);

-- Vector search for embeddings
CREATE INDEX idx_jobs_requirements_embedding ON jobs USING ivfflat (requirements_embedding vector_cosine_ops) WITH (lists = 100);

-- Time-based queries
CREATE INDEX idx_interviews_scheduled_at ON interviews(scheduled_at);
CREATE INDEX idx_interviews_completed_at ON interviews(completed_at);

-- ============================================================================
-- VIEWS FOR REPORTING
-- ============================================================================

-- Hiring funnel view
CREATE VIEW hiring_funnel AS
SELECT 
    j.id as job_id,
    j.title,
    COUNT(DISTINCT a.id) FILTER (WHERE a.status = 'applied') as total_applied,
    COUNT(DISTINCT a.id) FILTER (WHERE a.status IN ('screened', 'shortlisted', 'interview')) as screened_through,
    COUNT(DISTINCT a.id) FILTER (WHERE a.status IN ('shortlisted', 'interview')) as shortlisted,
    COUNT(DISTINCT a.id) FILTER (WHERE a.status = 'interview') as interviewed,
    COUNT(DISTINCT a.id) FILTER (WHERE a.status = 'rejected') as rejected
FROM jobs j
LEFT JOIN applications a ON j.id = a.job_id
GROUP BY j.id, j.title;

-- Bias audit view
CREATE VIEW bias_metrics_summary AS
SELECT 
    bam.organization_id,
    bam.protected_characteristic,
    bam.audit_period_start,
    bam.audit_period_end,
    bam.total_applicants,
    bam.proceeding_count,
    bam.proceeding_rate,
    bam.adverse_impact_ratio,
    CASE 
        WHEN bam.adverse_impact_ratio < 0.8 THEN 'HIGH_RISK' 
        WHEN bam.adverse_impact_ratio < 0.95 THEN 'MEDIUM_RISK'
        ELSE 'LOW_RISK'
    END as risk_level
FROM bias_audit_metrics bam
ORDER BY bam.created_at DESC;

-- ============================================================================
-- TRIGGERS FOR AUDIT LOGGING
-- ============================================================================

CREATE OR REPLACE FUNCTION log_application_change()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_logs (
        organization_id, user_id, action, entity_type, entity_id,
        changes, created_at
    ) VALUES (
        NEW.organization_id,
        CURRENT_USER_ID(), -- Assumes session variable or JWT claim available
        CASE WHEN TG_OP = 'INSERT' THEN 'application_created'
             WHEN TG_OP = 'UPDATE' THEN 'application_updated'
             ELSE 'application_deleted' END,
        'application',
        NEW.id,
        jsonb_build_object('before', to_jsonb(OLD), 'after', to_jsonb(NEW)),
        CURRENT_TIMESTAMP
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER application_audit_trigger
AFTER INSERT OR UPDATE OR DELETE ON applications
FOR EACH ROW EXECUTE FUNCTION log_application_change();

-- Similar triggers for interviews, decisions, etc. can be added

-- ============================================================================
-- INITIALIZATION DATA (if needed)
-- ============================================================================

-- Insert seed organization for demo
INSERT INTO organizations (id, name, country_code, subscription_tier, consent_version)
VALUES (
    'f47ac10b-58cc-4372-a567-0e02b2c3d479'::uuid,
    'Demo Recruitment Agency',
    'AU',
    'professional',
    '1.0'
) ON CONFLICT DO NOTHING;
