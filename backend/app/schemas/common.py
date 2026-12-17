from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    fullName: str
    email: str
    password: str
    registrationNumber: Optional[str] = None
    departmentId: Optional[str] = None
    semesterId: Optional[str] = None
    batchId: Optional[str] = None
    section: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    fullName: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    newPassword: str


class QuestionCreateRequest(BaseModel):
    subjectId: str
    topic: Optional[str] = "General"
    questionType: str
    questionText: str
    options: Optional[List[str]] = []
    correctAnswer: Optional[Any] = None
    acceptedAnswers: Optional[List[str]] = []
    referenceAnswer: Optional[str] = ""
    rubric: Optional[List[str]] = []
    explanation: Optional[str] = ""
    difficulty: Optional[str] = "Medium"
    marks: Optional[float] = 1.0
    estimatedTime: Optional[int] = 60
    numericTolerance: Optional[float] = 0.0
    creationSource: Optional[str] = "manual"
    reviewStatus: Optional[str] = "Draft"


class AIQuestionGenRequest(BaseModel):
    subjectId: Optional[str] = None
    topic: Optional[str] = "General"
    questionType: Optional[str] = "mixed"
    count: Optional[int] = 5
    difficulty: Optional[str] = "Medium"
    marks: Optional[float] = 1.0
    text: str = ""


class AIApproveQuestionsRequest(BaseModel):
    questions: List[Dict[str, Any]]


class DifficultyPredictRequest(BaseModel):
    questionText: str
    questionType: Optional[str] = "single_mcq"
    marks: Optional[float] = 1.0
    estimatedTime: Optional[int] = 60
    options: Optional[List[Any]] = []


class EvaluateAnswerRequest(BaseModel):
    studentAnswer: Optional[str] = ""
    referenceAnswer: Optional[str] = ""
    acceptedAnswers: Optional[List[str]] = None
    requiredConcepts: Optional[List[str]] = None
    rubric: Optional[List[str]] = None
    maxMarks: Optional[float] = 5.0


class ValidateScoringRequest(BaseModel):
    examples: List[Dict[str, Any]] = []
    tolerance: Optional[float] = 0.5


class AnswerSaveRequest(BaseModel):
    answer: Optional[Any] = None
    markedForReview: Optional[bool] = False
    revision: Optional[int] = 1


class AttemptEventRequest(BaseModel):
    eventType: str
    metadata: Optional[Dict[str, Any]] = {}


class SubmitAttemptRequest(BaseModel):
    reason: Optional[str] = "manual_submission"


class PracticeStartRequest(BaseModel):
    subjectId: Optional[str] = None
    topic: Optional[str] = None


class PracticeAnswerRequest(BaseModel):
    questionId: str
    answer: Optional[Any] = None


class FeedbackCreateRequest(BaseModel):
    examinationId: Optional[str] = None
    questionId: Optional[str] = None
    category: Optional[str] = "feedback"
    message: str


class FeedbackStatusRequest(BaseModel):
    status: str = "Under Review"
    facultyResponse: Optional[str] = ""
    resultId: Optional[str] = None
    revisedMarks: Optional[float] = None
