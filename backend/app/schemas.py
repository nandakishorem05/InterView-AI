"""Pydantic schemas for API requests, responses, and structured LLM outputs."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Structured Resume & JD Schemas
# ---------------------------------------------------------------------------

class ProjectDetail(BaseModel):
    name: str = "Unnamed Project"
    problem_solved: str = ""
    technologies: List[str] = Field(default_factory=list)
    contribution: str = ""
    implementation_details: str = ""
    technical_concepts: List[str] = Field(default_factory=list)
    possible_limitations: List[str] = Field(default_factory=list)
    interviewer_questions: List[str] = Field(default_factory=list)


class WorkExperienceItem(BaseModel):
    role: str = ""
    company: str = ""
    duration: str = ""
    highlights: List[str] = Field(default_factory=list)
    is_internship: bool = False


class EducationItem(BaseModel):
    degree: str = ""
    institution: str = ""
    year_or_duration: str = ""
    details: str = ""


class ParsedResume(BaseModel):
    candidate_name: Optional[str] = None
    education: List[EducationItem] = Field(default_factory=list)
    work_experience: List[WorkExperienceItem] = Field(default_factory=list)
    internships: List[WorkExperienceItem] = Field(default_factory=list)
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    projects: List[ProjectDetail] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    experience_duration: Optional[str] = None
    summary: str = ""


class ParsedJobDescription(BaseModel):
    is_valid_job_description: bool = True
    rejection_reason: str = ""
    job_title: str = "Target Role"
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    experience_requirements: str = ""
    responsibilities: List[str] = Field(default_factory=list)
    technical_requirements: List[str] = Field(default_factory=list)
    education_requirements: str = ""
    tools_and_technologies: List[str] = Field(default_factory=list)
    role_level: str = "Entry/Mid"
    summary: str = ""


class CompatibilityAnalysis(BaseModel):
    match_percentage: float = 0.0
    matching_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    relevant_projects: List[str] = Field(default_factory=list)
    relevant_experience: List[str] = Field(default_factory=list)
    technical_knowledge_required: List[str] = Field(default_factory=list)
    struggle_areas: List[str] = Field(default_factory=list)
    private_interviewer_brief: str = ""


# ---------------------------------------------------------------------------
# Interview Configuration & Conversation Schemas
# ---------------------------------------------------------------------------

InterviewType = Literal["Technical", "HR", "Behavioural", "Mixed"]
DifficultyLevel = Literal["Beginner", "Intermediate", "Advanced"]
InterviewStyle = Literal["Friendly", "Professional", "Challenging"]


class InterviewConfigRequest(BaseModel):
    interview_type: InterviewType = "Mixed"
    difficulty: DifficultyLevel = "Intermediate"
    total_questions: Literal[5, 10, 15, 20] = 10
    duration_minutes: int = Field(default=20, ge=5, le=120)
    interview_style: InterviewStyle = "Professional"
    model_name: Optional[str] = None


class InterviewerLLMResponse(BaseModel):
    """Strict structured JSON schema expected from the local LLM interviewer."""

    interviewer_message: str = Field(..., min_length=5)
    question_type: str = "Technical"
    difficulty: str = "Intermediate"
    is_follow_up: bool = False
    evaluation_internal: Dict[str, Any] = Field(default_factory=dict)
    next_action: Literal[
        "ask_question", "follow_up", "clarify", "challenge", "wrap_up", "end_interview"
    ] = "ask_question"
    topic: str = "General"


class PublicTurnView(BaseModel):
    """Publicly visible turn payload (never exposes hidden evaluation reasoning)."""

    turn_index: int
    question_number: int
    interviewer_message: str
    question_type: str
    difficulty: str
    is_follow_up: bool
    topic: str
    next_action: str
    candidate_answer: Optional[str] = None
    answer_mode: str = "text"
    created_at: Optional[datetime] = None
    answered_at: Optional[datetime] = None


class SubmitAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=1, max_length=15000)
    answer_mode: Literal["text", "voice"] = "text"


class InterviewStateResponse(BaseModel):
    session_id: str
    status: str
    candidate_name: Optional[str] = None
    target_job_title: Optional[str] = None
    config: InterviewConfigRequest
    current_question_number: int
    total_questions: int
    elapsed_seconds: int
    turns: List[PublicTurnView] = Field(default_factory=list)
    is_completed: bool = False


# ---------------------------------------------------------------------------
# Evaluation & Final Report Schemas
# ---------------------------------------------------------------------------

class AnswerEvaluationOutput(BaseModel):
    score: float = Field(ge=0.0, le=10.0)
    technical_correctness: float = Field(ge=0.0, le=10.0)
    relevance: float = Field(ge=0.0, le=10.0)
    clarity: float = Field(ge=0.0, le=10.0)
    depth: float = Field(ge=0.0, le=10.0)
    practical_knowledge: float = Field(ge=0.0, le=10.0)
    communication: float = Field(ge=0.0, le=10.0)
    strengths: List[str] = Field(default_factory=list)
    missing_points: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    stronger_answer_example: str = ""
    concise_feedback: str = ""


class QuestionReportItem(BaseModel):
    question_number: int
    question: str
    question_type: str
    topic: str
    difficulty: str
    is_follow_up: bool
    candidate_answer: str
    score: float
    strengths: List[str]
    missing_points: List[str]
    improvements: List[str]
    suggested_improved_answer: str


class LearningResource(BaseModel):
    topic: str
    why_important: str
    recommended_resource: str


class FinalReportResponse(BaseModel):
    session_id: str
    disclaimer: str = (
        "AI-Generated Practice Assessment: This evaluation is generated by a local AI "
        "interview simulator for learning and practice purposes only. It is not a real "
        "employer hiring decision."
    )
    candidate_name: str
    target_job_title: str
    interview_date: str
    interview_duration: str
    total_questions: int
    questions_answered: int
    overall_score: float
    technical_knowledge_score: float
    communication_score: float
    problem_solving_score: float
    resume_project_score: float
    jd_relevance_score: float
    hr_behavioural_score: float
    question_evaluations: List[QuestionReportItem] = Field(default_factory=list)
    weak_technical_areas: List[str] = Field(default_factory=list)
    topics_to_study: List[str] = Field(default_factory=list)
    recommended_learning_resources: List[LearningResource] = Field(default_factory=list)
    final_interviewer_feedback: str = ""
    hiring_readiness_assessment: str = ""
    pdf_available: bool = False


# ---------------------------------------------------------------------------
# Health & Session Summary Schemas
# ---------------------------------------------------------------------------

class OllamaStatusResponse(BaseModel):
    ollama_reachable: bool
    base_url: str
    configured_model: str
    active_model: Optional[str] = None
    model_available: bool
    installed_models: List[str] = Field(default_factory=list)
    status_code: str
    message: str
    recovery_steps: List[str] = Field(default_factory=list)
    recommended_models: List[Dict[str, str]] = Field(default_factory=list)


class SessionSummaryItem(BaseModel):
    session_id: str
    status: str
    candidate_name: Optional[str] = None
    target_job_title: Optional[str] = None
    interview_type: str
    difficulty: str
    total_questions: int
    questions_answered: int
    overall_score: Optional[float] = None
    created_at: datetime
    has_report: bool = False
