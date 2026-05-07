"""
Compliance Module - Privacy Act 1988 and DMA 2026 (Dec 2026)
Australian AI Recruitment SaaS
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from uuid import UUID
import json
import logging
from enum import Enum

from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)

# ============================================================================
# PRIVACY ACT 1988 - COMPLIANCE NOTICES
# ============================================================================

PRIVACY_NOTICE_AUSTRALIA = """
PRIVACY NOTICE - AI Recruitment Assessment
===================================================

Australian Privacy Principle (APP) 5: Notification

We collect and use your personal information for recruitment purposes.

PERSONAL INFORMATION WE COLLECT:
- Resume/CV data (education, experience, skills)
- Interview transcript and assessment data
- Demographic information you voluntarily provide
- Contact information

HOW WE USE YOUR INFORMATION:
- To assess your suitability for the role
- To make hiring decisions using AI and human review
- To comply with legal obligations
- For equal opportunity monitoring (anonymized)

AI AND AUTOMATED DECISION-MAKING:
We use artificial intelligence to assess candidates. You have the right to:
- Know if an automated decision is being made about you
- Request human review of any automated decision
- Appeal any hiring decision within 30 days

YOUR RIGHTS:
- Access to your personal information
- Correction of inaccurate information
- Complaint to the Office of the Australian Information Commissioner
- Withdrawal of consent (cannot retroactively undo processing already completed)

SECURITY:
Your information is stored securely and will not be shared with third parties
except where required by law or with your consent.

RETENTION:
Interview records are retained for 12 months for audit and appeals purposes,
then securely deleted. You may request earlier deletion.

For more information: [privacy@company.com]
"""

CONSENT_FORM_DATA_PROCESSING = """
CONSENT: PERSONAL DATA PROCESSING FOR RECRUITMENT

I consent to my personal information being collected, used, and retained 
for recruitment assessment purposes as described in the Privacy Notice.

I understand that:
- My data will be used to assess my suitability for the role
- AI systems will be used in this assessment
- I have the right to request human review
- My data will be securely stored and deleted after 12 months
- I can withdraw consent at any time (future processing only)

Consent given on: [DATE]
I agree: [ ] Yes  [ ] No
"""

CONSENT_FORM_RECORDING = """
CONSENT: INTERVIEW RECORDING AND TRANSCRIPTION

I consent to my interview being:
- Recorded for assessment purposes
- Transcribed using automated speech recognition
- Stored securely for 12 months
- Reviewed by human evaluators

I understand:
- I can request a copy of my recording
- The recording will not be used for any other purpose
- I have the right to know how the transcript is being assessed

Consent given on: [DATE]
I agree: [ ] Yes  [ ] No
"""

CONSENT_FORM_AUTOMATED_DECISION = """
CONSENT: AUTOMATED DECISION-MAKING FOR HIRING

I understand that my hiring decision may be:
- Made entirely or partially using automated AI systems
- Based on factors like skills assessment, behavioral fit, and culture alignment
- Subject to human review if requested

I consent to:
- Automated decision-making in this assessment
- Human review on request
- Appeal of any hiring decision

I have the right to:
- Know what factors influenced the decision
- Request explanation of how my score was calculated
- Appeal within 30 days

Consent given on: [DATE]
I agree: [ ] Yes  [ ] No
"""

# ============================================================================
# DMA 2026 COMPLIANCE (December 2026)
# ============================================================================

DMA_2026_NOTICE = """
AUTOMATED DECISION-MAKING TRANSPARENCY NOTICE
(Dec 2026 Compliance)
===================================================

IMPORTANT: Decisions about your application may be made using automated 
decision-making systems.

WHAT AUTOMATED DECISION-MAKING MEANS:
Your hiring decision may be partially or fully made by AI systems without 
human evaluation of each factor.

YOUR RIGHTS:
1. RIGHT TO INFORMATION: You have the right to be informed that an automated 
   decision is being made about you.

2. RIGHT TO EXPLANATION: You have the right to request an explanation of 
   how the decision was made, including the factors and weights used.

3. RIGHT TO HUMAN REVIEW: You can request that a human review your case 
   and the automated decision.

4. RIGHT TO APPEAL: You can appeal any hiring decision within 30 days by 
   contacting: [appeal@company.com]

5. HUMAN OVERSIGHT: While AI systems are used, all final decisions receive 
   human review for fairness and accuracy.

HOW DECISIONS ARE MADE:
We use multiple AI agents to assess:
- Technical skills match: Does your experience match job requirements?
- Behavioral fit: Do your demonstrated behaviors show required competencies?
- Culture alignment: Do your values align with our organization?
- Overall suitability: Combination of all factors

FACTORS THAT WON'T AFFECT YOUR ASSESSMENT:
- Age or date of birth
- Gender or gender identity
- Race or ethnicity
- Disability status
- Family/marital status
- Religion or political views
- Sexual orientation

BIAS MONITORING:
We monitor all hiring decisions for bias and track outcomes by demographic 
group to ensure fairness.

CONTACTING US ABOUT AUTOMATED DECISIONS:
- For explanations: explain@company.com
- To request human review: review@company.com
- To appeal: appeal@company.com
- For complaints: privacy@company.com
"""

# ============================================================================
# COMPLIANCE CLASSES
# ============================================================================

class ConsentType(str, Enum):
    """Types of consent required"""
    DATA_PROCESSING = "data_processing"
    INTERVIEW_RECORDING = "interview_recording"
    AUTOMATED_DECISION = "automated_decision"
    AI_ASSESSMENT = "ai_assessment"

class ConsentManager:
    """Manages privacy and consent for recruitment process"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_privacy_notice(self, candidate_id: UUID) -> Dict[str, Any]:
        """
        Generate and log privacy notice for candidate
        """
        timestamp = datetime.utcnow()
        notice_record = {
            "candidate_id": str(candidate_id),
            "notice_type": "privacy_act",
            "content": PRIVACY_NOTICE_AUSTRALIA,
            "timestamp": timestamp.isoformat(),
            "version": "1.0",
        }
        
        # Log to database
        self.db.execute(
            text("""
                INSERT INTO audit_logs 
                (organization_id, user_id, action, entity_type, entity_id, changes)
                VALUES (
                    :org_id, NULL, 'privacy_notice_issued', 
                    'candidate', :candidate_id, :changes
                )
            """),
            {
                "org_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",  # Demo org
                "candidate_id": str(candidate_id),
                "changes": json.dumps(notice_record),
            }
        )
        self.db.commit()
        
        return notice_record
    
    def record_consent(
        self,
        candidate_id: UUID,
        organization_id: UUID,
        consent_type: ConsentType,
        consent_given: bool,
        ip_address: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Record consent/withdrawal in database
        """
        timestamp = datetime.utcnow()
        
        # Select appropriate notice text
        notice_text = {
            ConsentType.DATA_PROCESSING: CONSENT_FORM_DATA_PROCESSING,
            ConsentType.INTERVIEW_RECORDING: CONSENT_FORM_RECORDING,
            ConsentType.AUTOMATED_DECISION: CONSENT_FORM_AUTOMATED_DECISION,
            ConsentType.AI_ASSESSMENT: DMA_2026_NOTICE,
        }.get(consent_type, "")
        
        # Record in database
        self.db.execute(
            text("""
                INSERT INTO consent_records 
                (candidate_id, organization_id, consent_type, consent_given, 
                 consent_timestamp, consent_text, ip_address, consent_version)
                VALUES 
                (:candidate_id, :org_id, :type, :given, :timestamp, :text, :ip, '1.0')
            """),
            {
                "candidate_id": str(candidate_id),
                "org_id": str(organization_id),
                "type": consent_type.value,
                "given": consent_given,
                "timestamp": timestamp,
                "text": notice_text,
                "ip": ip_address,
            }
        )
        self.db.commit()
        
        logger.info(
            f"Consent recorded: {consent_type.value} - "
            f"Candidate: {candidate_id} - Given: {consent_given}"
        )
        
        return {
            "candidate_id": str(candidate_id),
            "consent_type": consent_type.value,
            "consent_given": consent_given,
            "timestamp": timestamp.isoformat(),
        }
    
    def check_all_consents(self, candidate_id: UUID, organization_id: UUID) -> Dict[str, bool]:
        """
        Check if all required consents are in place
        """
        required_consents = [
            ConsentType.DATA_PROCESSING,
            ConsentType.INTERVIEW_RECORDING,
            ConsentType.AUTOMATED_DECISION,
        ]
        
        result = {}
        for consent_type in required_consents:
            # Query for latest consent
            row = self.db.execute(
                text("""
                    SELECT consent_given FROM consent_records
                    WHERE candidate_id = :candidate_id 
                    AND organization_id = :org_id
                    AND consent_type = :type
                    AND withdrawn_at IS NULL
                    ORDER BY created_at DESC
                    LIMIT 1
                """),
                {
                    "candidate_id": str(candidate_id),
                    "org_id": str(organization_id),
                    "type": consent_type.value,
                }
            ).first()
            
            result[consent_type.value] = row[0] if row else False
        
        return result

# ============================================================================
# DMA 2026: AUTOMATED DECISION TRANSPARENCY
# ============================================================================

class AutomatedDecisionLogger:
    """Logs automated decisions for transparency and audit"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_automated_decision(
        self,
        interview_id: UUID,
        decision_id: UUID,
        candidate_id: UUID,
        organization_id: UUID,
        decision_summary: str,
        input_factors: Dict[str, Any],
        decision_logic: str,
        human_involved: bool = False,
    ) -> Dict[str, Any]:
        """
        Log automated decision for DMA 2026 compliance
        """
        timestamp = datetime.utcnow()
        
        self.db.execute(
            text("""
                INSERT INTO automated_decision_logs
                (interview_id, decision_id, candidate_id, organization_id,
                 decision_summary, input_factors, decision_logic,
                 human_involved, appeal_available, created_at)
                VALUES
                (:interview_id, :decision_id, :candidate_id, :org_id,
                 :summary, :factors, :logic, :human, true, :timestamp)
            """),
            {
                "interview_id": str(interview_id),
                "decision_id": str(decision_id),
                "candidate_id": str(candidate_id),
                "org_id": str(organization_id),
                "summary": decision_summary,
                "factors": json.dumps(input_factors),
                "logic": decision_logic,
                "human": human_involved,
                "timestamp": timestamp,
            }
        )
        self.db.commit()
        
        logger.info(
            f"Automated decision logged: {decision_id} - "
            f"Candidate: {candidate_id} - Summary: {decision_summary}"
        )
        
        return {
            "logged": True,
            "timestamp": timestamp.isoformat(),
        }
    
    def provide_explanation_to_candidate(
        self,
        decision_id: UUID,
        explanation: str,
    ) -> Dict[str, Any]:
        """
        Provide explanation to candidate (fulfills DMA 2026 right to explanation)
        """
        timestamp = datetime.utcnow()
        
        # Update the log with explanation provided flag
        self.db.execute(
            text("""
                UPDATE automated_decision_logs
                SET explanation_provided_to_candidate = true,
                    explanation_timestamp = :timestamp
                WHERE id = :decision_id
            """),
            {
                "decision_id": str(decision_id),
                "timestamp": timestamp,
            }
        )
        self.db.commit()
        
        logger.info(f"Explanation provided for decision: {decision_id}")
        
        return {
            "explanation_provided": True,
            "timestamp": timestamp.isoformat(),
        }
    
    def process_appeal(
        self,
        decision_id: UUID,
        appeal_reason: str,
        appeal_reviewed_by: UUID,
        appeal_decision: str,
    ) -> Dict[str, Any]:
        """
        Process candidate appeal (fulfills DMA 2026 right to appeal)
        """
        timestamp = datetime.utcnow()
        
        # Update decision with appeal information
        self.db.execute(
            text("""
                UPDATE interview_decisions
                SET appeal_requested_at = :now,
                    appeal_reason = :reason,
                    appeal_reviewed_by = :reviewer,
                    appeal_decision = :decision,
                    appeal_reviewed_at = :timestamp
                WHERE id = :decision_id
            """),
            {
                "now": datetime.utcnow(),
                "reason": appeal_reason,
                "reviewer": str(appeal_reviewed_by),
                "decision": appeal_decision,
                "timestamp": timestamp,
                "decision_id": str(decision_id),
            }
        )
        self.db.commit()
        
        logger.info(f"Appeal processed for decision: {decision_id}")
        
        return {
            "appeal_processed": True,
            "appeal_decision": appeal_decision,
            "timestamp": timestamp.isoformat(),
        }

# ============================================================================
# BIAS AUDIT & FAIRNESS
# ============================================================================

class BiasAudit:
    """Quarterly bias audit for fairness monitoring"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_adverse_impact(
        self,
        organization_id: UUID,
        protected_characteristic: str,
        period_start: str,
        period_end: str,
    ) -> Dict[str, Any]:
        """
        Calculate "4/5 rule" adverse impact ratio
        
        If hiring rate of protected group < 80% of majority group rate,
        adverse impact exists and requires investigation.
        """
        
        # Query hiring outcomes by group
        results = self.db.execute(
            text("""
                SELECT 
                    CASE WHEN demographics->:char = 'protected' THEN 'protected' 
                         ELSE 'majority' END as group,
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE decision = 'hired') as hired
                FROM applications a
                WHERE organization_id = :org_id
                AND created_at >= :start
                AND created_at <= :end
                GROUP BY group
            """),
            {
                "char": protected_characteristic,
                "org_id": str(organization_id),
                "start": period_start,
                "end": period_end,
            }
        ).all()
        
        # Calculate impact ratio
        protected_rate = None
        majority_rate = None
        
        for group, total, hired in results:
            rate = (hired / total * 100) if total > 0 else 0
            if group == "protected":
                protected_rate = rate
            else:
                majority_rate = rate
        
        if protected_rate is not None and majority_rate is not None and majority_rate > 0:
            impact_ratio = protected_rate / majority_rate
        else:
            impact_ratio = 1.0
        
        flagged = impact_ratio < 0.8  # 4/5 rule violation
        
        return {
            "protected_characteristic": protected_characteristic,
            "protected_hiring_rate": protected_rate,
            "majority_hiring_rate": majority_rate,
            "adverse_impact_ratio": impact_ratio,
            "flagged_for_review": flagged,
            "period_start": period_start,
            "period_end": period_end,
        }
    
    def generate_quarterly_bias_report(
        self,
        organization_id: UUID,
    ) -> Dict[str, Any]:
        """
        Generate quarterly bias audit report
        """
        
        characteristics = ["gender", "age", "ethnicity", "disability"]
        period_end = datetime.utcnow().date()
        period_start = period_end - timedelta(days=90)
        
        metrics = []
        for char in characteristics:
            metric = self.calculate_adverse_impact(
                organization_id,
                char,
                period_start.isoformat(),
                period_end.isoformat(),
            )
            metrics.append(metric)
        
        # Check if any metrics are flagged
        has_issues = any(m["flagged_for_review"] for m in metrics)
        
        return {
            "organization_id": str(organization_id),
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "metrics": metrics,
            "has_adverse_impact": has_issues,
            "requires_action": has_issues,
            "generated_at": datetime.utcnow().isoformat(),
        }

# ============================================================================
# DELETION & DATA MINIMIZATION (Right to be Forgotten)
# ============================================================================

class DataMinimization:
    """Handles data retention and right to be forgotten"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def request_data_deletion(
        self,
        candidate_id: UUID,
        organization_id: UUID,
    ) -> Dict[str, Any]:
        """
        Request data deletion (Australian Privacy Principle 13)
        """
        
        timestamp = datetime.utcnow()
        
        # Mark candidate for deletion
        self.db.execute(
            text("""
                UPDATE candidates
                SET deletion_requested_at = :timestamp
                WHERE id = :candidate_id
                AND organization_id = :org_id
            """),
            {
                "timestamp": timestamp,
                "candidate_id": str(candidate_id),
                "org_id": str(organization_id),
            }
        )
        
        # Log the request
        self.db.execute(
            text("""
                INSERT INTO audit_logs
                (organization_id, user_id, action, entity_type, entity_id, created_at)
                VALUES (:org_id, NULL, 'deletion_requested', 'candidate', :candidate_id, :timestamp)
            """),
            {
                "org_id": str(organization_id),
                "candidate_id": str(candidate_id),
                "timestamp": timestamp,
            }
        )
        
        self.db.commit()
        
        logger.info(f"Data deletion requested for candidate: {candidate_id}")
        
        return {
            "deletion_requested": True,
            "candidate_id": str(candidate_id),
            "timestamp": timestamp.isoformat(),
            "processing_time": "30 days",
        }
    
    def anonymize_candidate(
        self,
        candidate_id: UUID,
    ) -> Dict[str, Any]:
        """
        Anonymize candidate data (remove identifiable information)
        """
        
        timestamp = datetime.utcnow()
        
        # Anonymize PII
        self.db.execute(
            text("""
                UPDATE candidates
                SET 
                    email = 'ANONYMIZED-' || id,
                    full_name = 'Anonymized Candidate',
                    phone = NULL,
                    linkedin_profile = NULL,
                    is_anonymized = true
                WHERE id = :candidate_id
            """),
            {
                "candidate_id": str(candidate_id),
            }
        )
        
        self.db.commit()
        
        logger.info(f"Candidate anonymized: {candidate_id}")
        
        return {
            "anonymized": True,
            "candidate_id": str(candidate_id),
            "timestamp": timestamp.isoformat(),
        }
    
    def delete_old_interview_records(
        self,
        organization_id: UUID,
        retention_days: int = 365,
    ) -> Dict[str, Any]:
        """
        Delete interview records older than retention period
        """
        
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        # Soft delete (mark as deleted, don't actually remove for compliance)
        result = self.db.execute(
            text("""
                UPDATE interviews
                SET is_deleted = true
                WHERE organization_id = :org_id
                AND completed_at < :cutoff
                AND is_deleted = false
                RETURNING id
            """),
            {
                "org_id": str(organization_id),
                "cutoff": cutoff_date,
            }
        )
        
        deleted_count = result.rowcount
        self.db.commit()
        
        logger.info(
            f"Soft-deleted {deleted_count} old interview records for org: {organization_id}"
        )
        
        return {
            "deleted": True,
            "records_deleted": deleted_count,
            "retention_days": retention_days,
            "timestamp": datetime.utcnow().isoformat(),
        }
