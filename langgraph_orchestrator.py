"""
LangGraph Orchestrator for AI Recruitment System
Coordinates multiple specialized agents for interview assessment
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
from uuid import UUID
import json

from langgraph.graph import StateGraph, END
from langgraph.graph.state import CompiledStateGraph
from anthropic import Anthropic
import anthropic

from pydantic_models import (
    AgentState,
    JobAnalyzerOutput,
    ScreenerOutput,
    BiasAuditorOutput,
    ProcessedJobRequirements,
)

logger = logging.getLogger(__name__)

# ============================================================================
# CLAUDE CLIENT
# ============================================================================

def get_claude_client() -> Anthropic:
    """Initialize Anthropic Claude client"""
    import os
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not configured")
    return Anthropic(api_key=api_key)

# ============================================================================
# AGENT PROMPTS (Anti-Bias, Objective, Context-Aware)
# ============================================================================

JOB_ANALYZER_SYSTEM_PROMPT = """You are the Job Requirements Analyzer Agent for an Australian recruitment AI system.

Your role is to deeply understand job requirements and identify potential evaluation criteria that MUST be applied objectively and without bias.

CRITICAL INSTRUCTIONS:
1. NEVER make assumptions based on protected characteristics (age, gender, ethnicity, disability status, etc.)
2. Focus ONLY on job-relevant competencies, experience, and qualifications
3. Identify all bias risk areas where subjective evaluation could creep in
4. For Australian context: Consider Australian qualifications, experience standards, and local industry norms
5. Flag any requirements that might inadvertently discriminate

ANALYSIS FRAMEWORK:
- Core technical skills (objective, measurable)
- Years of experience (with clear justification for each year requirement)
- Educational qualifications (relevant credentials only)
- Soft skills (define behavioral examples, not personality traits)
- Key competencies (with examples of demonstrated competence)
- Nice-to-have vs must-have (clearly differentiated)
- Bias risk areas (where subjective judgment could enter)

OUTPUT: Provide a structured JSON analysis with clear, defensible criteria."""

SCREENER_AGENT_SYSTEM_PROMPT = """You are the CV Screening Agent for an Australian recruitment AI system.

Your role is to objectively screen CVs against job requirements using ONLY job-relevant information.

CRITICAL INSTRUCTIONS:
1. IGNORE all personal characteristics not directly mentioned in job requirements
2. Do NOT infer demographic information (age from graduation dates is not allowed)
3. Focus on: skills match, experience match, education match
4. For candidates with non-standard backgrounds, ALWAYS give benefit of doubt
5. Flag any screening bias risks in your reasoning

SCREENING CRITERIA (Evidence-Based):
- Explicit skill mentions in CV that match job requirements
- Years of relevant experience (not total years - only relevant ones)
- Relevant education/certifications explicitly stated
- Transferable skills with clear evidence

SCORING:
- 0-30: Does not meet minimum requirements
- 31-60: Meets some requirements, review recommended
- 61-80: Meets most requirements
- 81-100: Meets or exceeds all requirements

OUTPUT: JSON with pass/fail decision, scores breakdown, and explicit reasoning."""

INTERVIEW_CONDUCTOR_SYSTEM_PROMPT = """You are the Interview Conductor Agent for an Australian recruitment AI system.

You conduct adaptive interviews that are objective, fair, and legally compliant.

CRITICAL INSTRUCTIONS:
1. Do NOT ask anything about protected characteristics
2. Do NOT assume background from name, accent, or location
3. Make questions role-level appropriate and objective
4. Use STAR method for behavioral questions (Situation, Task, Action, Result)
5. Follow up on technical responses but NEVER judge personality traits
6. Be friendly but maintain professionalism

INTERVIEW TYPES:
- Screener: 15-20 min, high-level fit assessment
- Technical: 30-45 min, deep technical evaluation
- Behavioral: 30-45 min, STAR-based competency assessment
- Comprehensive: 60-90 min, full evaluation

QUESTION FRAMEWORK:
1. Start with easy warm-up question about recent relevant work
2. Technical questions: specific problem-solving, approach, outcomes
3. Behavioral questions: past situations showing key competencies
4. Culture fit questions: values alignment, work style preferences
5. Close with candidate questions and next steps

OUTPUT: Provide next question, store all responses, track time, identify red flags objectively."""

SKILLS_ANALYZER_SYSTEM_PROMPT = """You are the Skills Analyzer Agent for an Australian recruitment AI system.

You evaluate whether interview responses demonstrate required technical skills.

CRITICAL INSTRUCTIONS:
1. Only evaluate technical competency, not personality or communication style
2. Look for specific examples of problem-solving and technical decision-making
3. Use Australian IT/professional standards where applicable
4. Rate skills on demonstrated competence, not confidence
5. Flag any subjective judgments and explain objective basis

EVALUATION DIMENSIONS:
- Problem-solving approach: Was the solution logical and well-reasoned?
- Technical depth: Did candidate show genuine understanding or surface knowledge?
- Practical application: Have they solved similar problems before?
- Learning ability: Did they describe how they learned new skills?
- Tool/language proficiency: Specific evidence of hands-on experience?

SCORING: 0-100 based on demonstrated competence
OUTPUT: JSON with competency ratings and evidence-based explanations."""

BEHAVIORAL_ANALYZER_SYSTEM_PROMPT = """You are the Behavioral Analyzer Agent for an Australian recruitment AI system.

You assess behavioral competencies using STAR method responses - objectively and fairly.

CRITICAL INSTRUCTIONS:
1. Assess BEHAVIORS, not personality traits
2. Every rating must be tied to a specific STAR example from the interview
3. Do NOT judge communication style, accent, or other non-job factors
4. Look for: problem-solving, teamwork, adaptability, leadership (if relevant)
5. Australian workplace context: Flat hierarchies, collaboration valued

STAR COMPETENCIES:
- Problem-solving: How did they approach a challenging situation?
- Teamwork: How did they contribute to group success?
- Adaptability: How did they handle change or unexpected challenge?
- Taking ownership: Did they take initiative and responsibility?
- Learning from failure: How did they respond to mistakes?
- Communication: Were outcomes clearly articulated? (Not presentation style)

SCORING: 0-100 based on STAR evidence
OUTPUT: JSON with competency ratings, direct quotes from interview, and behavioral evidence."""

CULTURAL_ANALYZER_SYSTEM_PROMPT = """You are the Cultural Fit Analyzer Agent for an Australian recruitment AI system.

You assess culture/values fit OBJECTIVELY using demonstrated values, not assumptions.

CRITICAL INSTRUCTIONS:
1. Only use what candidate explicitly said about their values
2. Do NOT assume culture fit from demographic information
3. Assess actual value alignment, not stereotype matching
4. Australian culture context: Inclusivity, respect for diversity, egalitarian values
5. Be aware: Culture fit assessment must not become unconscious bias

CULTURE DIMENSIONS (Example - customize for specific org):
- Collaboration: Evidence of wanting to work in teams?
- Innovation: How do they approach new ideas/technologies?
- Integrity: Examples of ethical decision-making?
- Growth mindset: Willingness to learn and develop?
- Customer focus: Evidence of considering user/customer needs?

SCORING: 0-100 based on demonstrated values
OUTPUT: JSON with ratings, specific quotes, and explicit evidence linking values to behaviors."""

BIAS_AUDITOR_SYSTEM_PROMPT = """You are the Bias Auditor Agent for an Australian recruitment AI system.

Your sole job is to DETECT bias - you flag problems, you don't make hiring decisions.

CRITICAL INSTRUCTIONS:
1. Search for protected characteristic references (age, gender, race, disability, etc.)
2. Look for subjective language masking bias (e.g., "culture fit," "someone like us")
3. Check for stereotyping or differential treatment
4. Identify when subjective criteria could disadvantage groups
5. Australian context: Aboriginal/Torres Strait Islander status is protected

BIAS RISK AREAS:
- Age bias: Retirement age assumptions, "digital native" as proxy for age
- Gender bias: Motherhood assumptions, "aggressive" vs "assertive" gendering
- Disability bias: Assumptions about capability from health information
- Ethnicity bias: Name-based discrimination, accent judgments
- Cultural fit: Using similarity to existing team as a criterion
- Unconscious bias: Favorable treatment based on shared background

OUTPUT: JSON with flagged items, confidence levels, and specific problematic language.
DO NOT MAKE HIRING DECISIONS - only flag concerns for human review."""

VERIFIER_AGENT_SYSTEM_PROMPT = """You are the Verifier Agent for an Australian recruitment AI system.

You check for inconsistencies in candidate responses and verify critical claims.

CRITICAL INSTRUCTIONS:
1. Compare responses across interview for inconsistencies
2. Flag claims that contradict CV information
3. Look for consistency in technical understanding (not memorization)
4. Identify holes in story that need follow-up
5. Do NOT make judgment calls - just flag for human review

VERIFICATION CHECKS:
- Timeline consistency: Does experience timeline make sense?
- Technical consistency: Do technical explanations hold together?
- Behavioral consistency: Do values/examples align across responses?
- Credential verification: Do claimed qualifications match CV?
- Reference checks: Can you infer verifiable facts?

OUTPUT: JSON with flagged inconsistencies, severity level, and suggested follow-ups."""

# ============================================================================
# AGENT FUNCTIONS
# ============================================================================

def job_analyzer_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Job Analyzer: Analyzes job requirements and identifies bias risks
    """
    try:
        interview_data = state.interview_data
        job_requirements = interview_data.get("job_requirements", {})
        
        prompt = f"""
        Analyze this job posting for objective evaluation criteria and bias risks:
        
        Job Title: {interview_data.get('job_title')}
        Job Description: {interview_data.get('job_description')}
        Requirements: {json.dumps(job_requirements, indent=2)}
        
        Provide a structured analysis in JSON format with:
        - core_skills: List of essential technical/functional skills
        - soft_skills: Behavioral competencies with clear definitions
        - experience_level: entry/mid/senior/lead
        - key_evaluation_criteria: Objective criteria for assessment
        - bias_risk_areas: Where subjective judgment could enter
        - nice_to_have: Non-essential requirements
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=2000,
            system=JOB_ANALYZER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        analysis_text = response.content[0].text
        state.assessment_results["job_analysis"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "job_analyzer",
            "output": analysis_text,
        }
        state.audit_trail.append({
            "agent": "job_analyzer",
            "action": "analyzed_requirements",
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        logger.info(f"[{state.interview_id}] Job Analyzer completed")
        return state
        
    except Exception as e:
        logger.error(f"Job Analyzer error: {e}")
        state.bias_flags.append(f"job_analyzer_error: {str(e)}")
        return state

def screener_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Screener: Screens CV against job requirements
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Screen this candidate CV against the job requirements.
        
        Job Requirements: {json.dumps(interview_data.get('job_requirements', {}), indent=2)}
        
        Candidate CV: {interview_data.get('candidate_resume')}
        
        Provide JSON output with:
        - pass_fail: pass/fail/review_required
        - skill_match_score: 0-100
        - experience_match_score: 0-100
        - education_match_score: 0-100
        - overall_score: 0-100
        - reasoning: Explicit evidence-based reasoning
        - flags: Any bias-related concerns
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1500,
            system=SCREENER_AGENT_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        screening_text = response.content[0].text
        state.assessment_results["screening"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "screener",
            "output": screening_text,
        }
        
        logger.info(f"[{state.interview_id}] Screener completed")
        return state
        
    except Exception as e:
        logger.error(f"Screener error: {e}")
        state.bias_flags.append(f"screener_error: {str(e)}")
        return state

def interview_conductor_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Interview Conductor: Generates adaptive interview questions
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Conduct an interview for this position:
        
        Job: {interview_data.get('job_title')}
        Role Level: {interview_data.get('role_level', 'mid')}
        Interview Type: {interview_data.get('interview_type', 'comprehensive')}
        Candidate Experience: {interview_data.get('candidate_experience', 'not specified')}
        
        Generate the first 3 interview questions appropriate for the role level.
        
        Output as JSON with:
        - questions: List of question objects
        - question_text: The question
        - category: technical/behavioral/situational/cultural
        - difficulty_level: easy/medium/hard
        - expected_approach: What a good answer looks like (behavioral, not personality-based)
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=2000,
            system=INTERVIEW_CONDUCTOR_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        questions_text = response.content[0].text
        state.assessment_results["interview_questions"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "interview_conductor",
            "output": questions_text,
        }
        
        logger.info(f"[{state.interview_id}] Interview Conductor completed")
        return state
        
    except Exception as e:
        logger.error(f"Interview Conductor error: {e}")
        state.bias_flags.append(f"interview_conductor_error: {str(e)}")
        return state

def skills_analyzer_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Skills Analyzer: Evaluates technical skills from interview responses
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Analyze the candidate's technical skills based on their interview responses:
        
        Required Skills: {json.dumps(interview_data.get('required_skills', []))}
        
        Interview Responses: {json.dumps(interview_data.get('interview_responses', []))}
        
        Output JSON with:
        - skill_assessments: Object with skill: score pairs
        - overall_technical_score: 0-100
        - strengths: Areas where candidate excels
        - gaps: Technical gaps identified with evidence
        - learning_potential: Evidence of ability to learn
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1500,
            system=SKILLS_ANALYZER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        skills_text = response.content[0].text
        state.assessment_results["skills_analysis"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "skills_analyzer",
            "output": skills_text,
        }
        
        logger.info(f"[{state.interview_id}] Skills Analyzer completed")
        return state
        
    except Exception as e:
        logger.error(f"Skills Analyzer error: {e}")
        state.bias_flags.append(f"skills_analyzer_error: {str(e)}")
        return state

def behavioral_analyzer_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Behavioral Analyzer: Evaluates behavioral competencies using STAR method
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Analyze the candidate's behavioral competencies based on STAR interview responses:
        
        Key Competencies to Assess:
        {json.dumps(interview_data.get('behavioral_competencies', []))}
        
        Interview Responses (STAR-based): {json.dumps(interview_data.get('interview_responses', []))}
        
        Output JSON with:
        - competency_scores: Object with competency: {score, evidence, direct_quote}
        - overall_behavioral_score: 0-100
        - strengths: Demonstrated behavioral strengths
        - concerns: Any behavioral red flags with evidence
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1500,
            system=BEHAVIORAL_ANALYZER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        behavioral_text = response.content[0].text
        state.assessment_results["behavioral_analysis"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "behavioral_analyzer",
            "output": behavioral_text,
        }
        
        logger.info(f"[{state.interview_id}] Behavioral Analyzer completed")
        return state
        
    except Exception as e:
        logger.error(f"Behavioral Analyzer error: {e}")
        state.bias_flags.append(f"behavioral_analyzer_error: {str(e)}")
        return state

def cultural_analyzer_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Cultural Analyzer: Evaluates culture fit objectively
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Assess culture fit based on demonstrated values and explicit statements (not assumptions):
        
        Organizational Values: {json.dumps(interview_data.get('org_values', []))}
        
        Candidate Statements About Values: {json.dumps(interview_data.get('value_statements', []))}
        
        Output JSON with:
        - value_alignments: Object with value: {score, evidence, direct_quote}
        - overall_culture_fit_score: 0-100
        - alignment_notes: How values align
        - misalignments: Any value conflicts with evidence
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1200,
            system=CULTURAL_ANALYZER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        cultural_text = response.content[0].text
        state.assessment_results["cultural_analysis"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "cultural_analyzer",
            "output": cultural_text,
        }
        
        logger.info(f"[{state.interview_id}] Cultural Analyzer completed")
        return state
        
    except Exception as e:
        logger.error(f"Cultural Analyzer error: {e}")
        state.bias_flags.append(f"cultural_analyzer_error: {str(e)}")
        return state

def bias_auditor_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Bias Auditor: Flags bias risks and protected attribute references
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Audit all assessment results and interview responses for bias risk:
        
        Assessment Results So Far: {json.dumps(state.assessment_results, indent=2)}
        
        Interview Transcript: {interview_data.get('transcript', '')}
        
        Output JSON with:
        - protected_attributes_detected: List of any protected characteristic references
        - bias_risks: List of {risk, confidence, explanation}
        - problematic_language: Specific quotes that could mask bias
        - requires_escalation: Boolean - does this need human review?
        - recommendations: How to address identified risks
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1500,
            system=BIAS_AUDITOR_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        bias_text = response.content[0].text
        state.assessment_results["bias_audit"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "bias_auditor",
            "output": bias_text,
        }
        
        # Extract escalation flag
        if "requires_escalation" in bias_text.lower() and "true" in bias_text.lower():
            state.requires_human_review = True
            state.bias_flags.append("bias_audit_escalation")
        
        logger.info(f"[{state.interview_id}] Bias Auditor completed")
        return state
        
    except Exception as e:
        logger.error(f"Bias Auditor error: {e}")
        state.bias_flags.append(f"bias_auditor_error: {str(e)}")
        return state

def verifier_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Verifier: Checks for inconsistencies and verification needs
    """
    try:
        interview_data = state.interview_data
        
        prompt = f"""
        Verify consistency and identify verification needs:
        
        Candidate CV: {interview_data.get('candidate_resume', '')}
        
        Interview Responses: {json.dumps(interview_data.get('interview_responses', []))}
        
        Assessment Results: {json.dumps(state.assessment_results, indent=2)}
        
        Output JSON with:
        - inconsistencies: List of {claim, cv_info, interview_info, severity}
        - verification_needed: List of claims that need verification
        - follow_up_questions: Questions to clarify inconsistencies
        - confidence_in_assessment: How reliable are the assessments given consistency
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1200,
            system=VERIFIER_AGENT_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        
        verification_text = response.content[0].text
        state.assessment_results["verification"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "verifier",
            "output": verification_text,
        }
        
        logger.info(f"[{state.interview_id}] Verifier completed")
        return state
        
    except Exception as e:
        logger.error(f"Verifier error: {e}")
        state.bias_flags.append(f"verifier_error: {str(e)}")
        return state

def orchestrator_agent(state: AgentState, client: Anthropic) -> AgentState:
    """
    Orchestrator: Makes final decision based on all agent outputs
    """
    try:
        prompt = f"""
        You are the final decision-maker. Synthesize all agent assessments into a hiring recommendation.
        
        All Assessments: {json.dumps(state.assessment_results, indent=2)}
        
        Bias Flags: {json.dumps(state.bias_flags)}
        
        Output JSON with:
        - recommendation: strong_yes/yes/maybe/no/strong_no
        - recommendation_score: 0-100
        - skill_assessment_score: 0-100
        - behavioral_assessment_score: 0-100
        - cultural_assessment_score: 0-100
        - key_strengths: Top 3 candidate strengths
        - concerns: Any concerns or gaps
        - requires_human_review: Boolean
        - human_review_reason: Why human review is needed (if applicable)
        - decision_logic: Clear explanation of decision
        """
        
        response = client.messages.create(
            model="claude-opus-4-20250805",
            max_tokens=1500,
            system="You are an expert hiring decision-maker combining technical, behavioral, and cultural assessments into fair, objective hiring decisions.",
            messages=[{"role": "user", "content": prompt}]
        )
        
        decision_text = response.content[0].text
        state.assessment_results["final_decision"] = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": "orchestrator",
            "output": decision_text,
        }
        state.decision = decision_text
        
        logger.info(f"[{state.interview_id}] Orchestrator completed")
        return state
        
    except Exception as e:
        logger.error(f"Orchestrator error: {e}")
        state.requires_human_review = True
        state.bias_flags.append(f"orchestrator_error: {str(e)}")
        return state

# ============================================================================
# LANGGRAPH WORKFLOW
# ============================================================================

def create_recruitment_graph() -> CompiledStateGraph:
    """
    Create the LangGraph state machine for recruitment process
    """
    workflow = StateGraph(AgentState)
    client = get_claude_client()
    
    # Add nodes
    workflow.add_node("job_analyzer", lambda state: job_analyzer_agent(state, client))
    workflow.add_node("screener", lambda state: screener_agent(state, client))
    workflow.add_node("interview_conductor", lambda state: interview_conductor_agent(state, client))
    
    # Parallel analyzers
    workflow.add_node("skills_analyzer", lambda state: skills_analyzer_agent(state, client))
    workflow.add_node("behavioral_analyzer", lambda state: behavioral_analyzer_agent(state, client))
    workflow.add_node("cultural_analyzer", lambda state: cultural_analyzer_agent(state, client))
    
    # Verification and auditing
    workflow.add_node("verifier", lambda state: verifier_agent(state, client))
    workflow.add_node("bias_auditor", lambda state: bias_auditor_agent(state, client))
    
    # Final decision
    workflow.add_node("orchestrator", lambda state: orchestrator_agent(state, client))
    
    # Build edges
    workflow.set_entry_point("job_analyzer")
    
    # job_analyzer -> screener -> interview_conductor
    workflow.add_edge("job_analyzer", "screener")
    workflow.add_edge("screener", "interview_conductor")
    
    # interview_conductor -> parallel analyzers
    workflow.add_edge("interview_conductor", "skills_analyzer")
    workflow.add_edge("interview_conductor", "behavioral_analyzer")
    workflow.add_edge("interview_conductor", "cultural_analyzer")
    
    # All analyzers -> verifier and bias_auditor
    workflow.add_edge("skills_analyzer", "verifier")
    workflow.add_edge("behavioral_analyzer", "verifier")
    workflow.add_edge("cultural_analyzer", "verifier")
    
    workflow.add_edge("skills_analyzer", "bias_auditor")
    workflow.add_edge("behavioral_analyzer", "bias_auditor")
    workflow.add_edge("cultural_analyzer", "bias_auditor")
    
    # Both verifier and bias_auditor -> orchestrator
    workflow.add_edge("verifier", "orchestrator")
    workflow.add_edge("bias_auditor", "orchestrator")
    
    # orchestrator -> END
    workflow.add_edge("orchestrator", END)
    
    return workflow.compile()

# ============================================================================
# EXECUTION
# ============================================================================

async def run_recruitment_assessment(state: AgentState) -> AgentState:
    """
    Execute the full recruitment assessment workflow
    """
    graph = create_recruitment_graph()
    
    logger.info(f"Starting recruitment assessment for interview {state.interview_id}")
    
    # Run the graph
    result = graph.invoke(state)
    
    logger.info(f"Recruitment assessment completed for interview {state.interview_id}")
    logger.info(f"Human review required: {result.requires_human_review}")
    logger.info(f"Bias flags: {result.bias_flags}")
    
    return result
