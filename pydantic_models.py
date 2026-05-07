"""
Pydantic models for AI Recruitment Interviewer SaaS.
Fully compliant with Privacy Act 1988 and DMA 2026.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID
import json

# ============================================================================
# CONFIG
# ============================================================================

class BaseSchema(BaseModel):
    """Base schema with common config"""
    model_config = ConfigDict(
        from_attributes=True,  # SQLAlchemy model support
        json_encoders={
            datetime: lambda v: v.isoformat() if v else None,
            date: lambda v: v.isoformat() if v else None,
            Decimal: lambda v: float(v) if v else None,
            UUID: lambda v: str(v) if v else None,
        }
    )

# ============================================================================
# ORGANIZATIONS & USERS
# ============================================================================

class OrganizationBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=255)
    country_code: str = Field(default='AU', pattern='^[A-Z]{2}$')
    subscription_tier: Literal['starter', 'professional', 'enterprise'] = 'starter'

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationUpdate(BaseSchema):
    name: Optional[str] = None
    subscription_tier: Optional[Literal['starter', 'professional', 'enterprise']] = None
    is_active: Optional[bool] = None
    privacy_policy_accepted_at: Optional[datetime] = None
    dma_2026_acknowledged_at: Optional[datetime] = None

class OrganizationResponse(OrganizationBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    privacy_policy_accepted_at: Optional[datetime] = None
    dma_2026_acknowledged_at: Optional[datetime] = None

class UserBase(BaseSchema):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    role: Literal['admin', 'recruiter', 'hiring_manager', 'candidate', 'auditor']

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)
    organization_id: UUID

class UserUpdate(BaseSchema):
    full_name: Optional[str] = None
    role: Optional[Literal['admin', 'recruiter', 'hiring_manager', 'candidate', 'auditor']] = None
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: UUID
    organization_id: UUID
    is_active: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    login_count: int

# ============================================================================
# JOBS
# ============================================================================

class JobRequirements(BaseSchema):
    """Structured job requirements for matching"""
    skills: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = None
    education: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    certification: Optional[str] = None
    languages: List[str] = Field(default_factory=list)

class ProcessedJobRequirements(BaseSchema):
    """AI-analyzed requirements"""
    core_skills: List[str]
    soft_skills: List[str]
    experience_level: Literal['entry', 'mid', 'senior', 'lead']
    key_competencies: List[str]
    nice_to_have: List[str]
    exclusion_factors: List[str]

class JobBase(BaseSchema):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    location: Optional[str] = None
    employment_type: Literal['full-time', 'part-time', 'contract', 'permanent'] = 'full-time'
    requirements: Optional[JobRequirements] = None

class JobCreate(JobBase):
    closes_at: Optional[datetime] = None

class JobUpdate(BaseSchema):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[Literal['full-time', 'part-time', 'contract', 'permanent']] = None
    requirements: Optional[JobRequirements] = None
    status: Optional[Literal['open', 'closed', 'archived', 'draft']] = None
    closes_at: Optional[datetime] = None

class JobResponse(JobBase):
    id: UUID
    organization_id: UUID
    status: str
    posted_at: Optional[datetime]
    closes_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    processed_requirements: Optional[ProcessedJobRequirements] = None

# ============================================================================
# CANDIDATES
# ============================================================================

class CandidateParsedResume(BaseSchema):
    """Structured resume data from Textkernel"""
    skills: List[str] = Field(default_factory=list)
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    summary: Optional[str] = None

class CandidateBase(BaseSchema):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_profile: Optional[str] = None

class CandidateCreate(CandidateBase):
    resume_text: Optional[str] = None

class CandidateUpdate(BaseSchema):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_profile: Optional[str] = None

class CandidateResponse(CandidateBase):
    id: UUID
    organization_id: UUID
    resume_parsed: Optional[CandidateParsedResume] = None
    created_at: datetime
    updated_at: datetime
    # Privacy
    consent_data_processing_at: Optional[datetime] = None
    consent_interview_recording_at: Optional[datetime] = None
    consent_automated_decision_at: Optional[datetime] = None
    is_anonymized: bool = False

# ============================================================================
# APPLICATIONS & SCREENING
# ============================================================================

class ApplicationBase(BaseSchema):
    job_id: UUID
    candidate_id: UUID

class ApplicationCreate(ApplicationBase):
    pass

class ScreeningResult(BaseSchema):
    """Screening result from Job Analyzer and Screener agents"""
    pass_fail: Literal['pass', 'fail', 'review_required']
    skill_match_score: Decimal = Field(..., ge=0, le=100)
    experience_match_score: Decimal = Field(..., ge=0, le=100)
    education_match_score: Decimal = Field(..., ge=0, le=100)
    overall_score: Decimal = Field(..., ge=0, le=100)
    reasoning: str
    flagged_for_bias: bool = False
    bias_flags: Optional[Dict[str, Any]] = None

class ApplicationResponse(ApplicationBase):
    id: UUID
    organization_id: UUID
    status: str
    applied_at: datetime
    updated_at: datetime
    screening_score: Optional[Decimal] = None
    screened_at: Optional[datetime] = None

# ============================================================================
# INTERVIEWS
# ============================================================================

class InterviewBase(BaseSchema):
    application_id: UUID
    interview_type: Literal['ai_screener', 'ai_technical', 'ai_behavioral', 'human_followup'] = 'ai_screener'
    scheduled_at: Optional[datetime] = None

class InterviewCreate(InterviewBase):
    pass

class InterviewQuestion(BaseSchema):
    id: Optional[UUID] = None
    question_text: str
    category: Literal['technical', 'behavioral', 'situational', 'cultural']
    difficulty_level: Literal['easy', 'medium', 'hard']
    expected_answer_outline: Optional[str] = None
    follow_up_questions: Optional[List[Dict[str, Any]]] = None

class InterviewResponse(BaseSchema):
    question_id: UUID
    candidate_response: str
    response_score: Optional[Decimal] = Field(None, ge=0, le=100)
    feedback: Optional[str] = None
    protected_attributes_detected: Optional[List[str]] = None
    is_flagged_for_bias: bool = False

class InterviewUpdate(BaseSchema):
    status: Optional[Literal['scheduled', 'in_progress', 'completed', 'cancelled']] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    interview_notes: Optional[str] = None
    consent_recording_obtained: Optional[bool] = None

class InterviewResponseFull(InterviewBase):
    id: UUID
    job_id: UUID
    candidate_id: UUID
    organization_id: UUID
    status: str
    scheduled_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_minutes: Optional[int]
    interview_notes: Optional[str]
    transcript_raw: Optional[str]
    recording_url: Optional[str]
    consent_recording_obtained: bool
    consent_obtained_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

# ============================================================================
# ASSESSMENT & DECISION
# ============================================================================

class AssessmentResultBase(BaseSchema):
    interview_id: UUID
    assessment_type: Literal['skills', 'behavioral', 'cultural', 'overall']
    analyzer_agent: str
    score: Decimal = Field(..., ge=0, le=100)
    confidence: Decimal = Field(..., ge=0, le=100)
    detailed_feedback: Dict[str, Any]
    agent_reasoning: Optional[str] = None
    bias_assessment: Optional[Dict[str, Any]] = None

class AssessmentResultResponse(AssessmentResultBase):
    id: UUID
    protected_attributes_referenced: bool = False
    created_at: datetime

class InterviewDecisionBase(BaseSchema):
    interview_id: UUID
    overall_recommendation: Literal['strong_yes', 'yes', 'maybe', 'no', 'strong_no']
    recommendation_score: Decimal = Field(..., ge=0, le=100)

class InterviewDecision(InterviewDecisionBase):
    skill_assessment_score: Optional[Decimal] = Field(None, ge=0, le=100)
    behavioral_assessment_score: Optional[Decimal] = Field(None, ge=0, le=100)
    cultural_assessment_score: Optional[Decimal] = Field(None, ge=0, le=100)
    verification_notes: Optional[str] = None
    bias_issues_identified: Optional[Dict[str, Any]] = None
    requires_human_review: bool = False
    human_review_reason: Optional[str] = None

class InterviewDecisionResponse(InterviewDecision):
    id: UUID
    application_id: UUID
    reviewed_by: Optional[UUID] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    appeal_requested_at: Optional[datetime] = None
    appeal_reviewed_by: Optional[UUID] = None
    appeal_decision: Optional[str] = None
    appeal_reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

# ============================================================================
# COMPLIANCE & AUDIT
# ============================================================================

class ConsentRecord(BaseSchema):
    """Privacy Act 1988 compliance: Consent tracking"""
    candidate_id: UUID
    consent_type: Literal['data_processing', 'interview_recording', 'automated_decision', 'ai_assessment']
    consent_given: bool
    consent_timestamp: Optional[datetime] = None
    consent_text: str
    consent_version: str

class AutomatedDecisionLog(BaseSchema):
    """DMA 2026: Automated Decision-Making Transparency"""
    interview_id: UUID
    decision_id: UUID
    candidate_id: UUID
    decision_summary: str
    input_factors: Dict[str, Any]
    decision_logic: str
    human_involved: bool = False
    human_review_required: bool = False
    explanation_provided_to_candidate: bool = False
    appeal_available: bool = True

class AuditLog(BaseSchema):
    """Complete audit trail for all actions"""
    organization_id: UUID
    user_id: Optional[UUID] = None
    action: str
    entity_type: str
    entity_id: UUID
    changes: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None

class AuditLogResponse(AuditLog):
    id: UUID
    created_at: datetime

# ============================================================================
# BIAS & FAIRNESS
# ============================================================================

class BiasAuditMetrics(BaseSchema):
    """Quarterly bias audit metrics"""
    organization_id: UUID
    audit_period_start: date
    audit_period_end: date
    protected_characteristic: str
    total_applicants: int
    proceeding_count: int
    proceeding_rate: Decimal = Field(..., ge=0, le=100)
    adverse_impact_ratio: Decimal  # "4/5 rule" check
    flagged_for_review: bool = False

# ============================================================================
# REPORTS
# ============================================================================

class ReportBase(BaseSchema):
    report_type: Literal['hiring_report', 'bias_audit', 'compliance_report', 'decision_audit']
    title: str
    content: Dict[str, Any]

class ReportCreate(ReportBase):
    job_id: Optional[UUID] = None

class ReportResponse(ReportBase):
    id: UUID
    organization_id: UUID
    created_at: datetime
    created_by: Optional[UUID] = None

# ============================================================================
# INTEGRATIONS
# ============================================================================

class IntegrationLog(BaseSchema):
    """Log all external API calls for audit trail"""
    service_name: str
    action: str
    status: Literal['success', 'failed', 'pending', 'retry']
    request_data: Optional[Dict[str, Any]] = None
    response_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    retry_count: int = 0

class IntegrationLogResponse(IntegrationLog):
    id: UUID
    organization_id: UUID
    created_at: datetime

# ============================================================================
# API REQUEST/RESPONSE WRAPPERS
# ============================================================================

class PaginatedResponse(BaseSchema):
    """Standard paginated response"""
    data: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int

class ErrorResponse(BaseSchema):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[UUID] = None

class SuccessResponse(BaseSchema):
    """Standard success response"""
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# ============================================================================
# LANGGRAPH AGENT SCHEMAS
# ============================================================================

class AgentState(BaseSchema):
    """Shared state across all LangGraph agents"""
    interview_id: UUID
    application_id: UUID
    candidate_id: UUID
    job_id: UUID
    organization_id: UUID
    interview_data: Dict[str, Any]
    assessment_results: Dict[str, Any] = Field(default_factory=dict)
    bias_flags: List[str] = Field(default_factory=list)
    decision: Optional[str] = None
    requires_human_review: bool = False
    audit_trail: List[Dict[str, Any]] = Field(default_factory=list)

class JobAnalyzerOutput(BaseSchema):
    """Output from Job Analyzer agent"""
    job_requirements: ProcessedJobRequirements
    key_evaluation_criteria: List[str]
    bias_risk_areas: List[str]
    estimated_role_difficulty: Literal['entry', 'mid', 'senior', 'lead']

class ScreenerOutput(BaseSchema):
    """Output from Screener agent"""
    pass_fail: Literal['pass', 'fail', 'review_required']
    scores: Dict[str, float]
    reasoning: str
    flags: List[str]

class InterviewConductorConfig(BaseSchema):
    """Configuration for Interview Conductor agent"""
    role_level: Literal['entry', 'mid', 'senior', 'lead']
    interview_type: Literal['screener', 'technical', 'behavioral', 'comprehensive']
    duration_minutes: int = 30
    adaptive_difficulty: bool = True
    tone: Literal['professional', 'conversational'] = 'professional'

class BiasAuditorOutput(BaseSchema):
    """Output from Bias Auditor agent"""
    protected_attributes_detected: List[Dict[str, Any]]
    bias_confidence_scores: Dict[str, float]
    recommendations: List[str]
    requires_human_escalation: bool
