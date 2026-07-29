export interface User {
  id: number;
  full_name: string;
  email: string;
  role: string;
  current_streak: number;
  longest_streak: number;
  total_interviews: number;
}

export interface Resume {
  id: number;
  original_filename: string;
  skills: string[];
  education: Record<string, string>[];
  experience: Record<string, unknown>[];
  projects: Record<string, unknown>[];
  created_at: string;
}

export interface JobDescription {
  id: number;
  title: string;
  required_skills: string[];
  created_at: string;
}

export interface MatchResult {
  ats_score: number;
  matched_skills: string[];
  missing_skills: string[];
  semantic_similarity: number;
  suggested_question_focus: string[];
}

export type InterviewType = "hr" | "technical" | "behavioural" | "aptitude" | "coding";
export type Difficulty = "easy" | "medium" | "hard";

export interface Interview {
  id: number;
  interview_type: InterviewType;
  difficulty: Difficulty;
  planned_duration_minutes: number;
  status: "in_progress" | "completed" | "abandoned";
  overall_score: number | null;
  technical_score: number | null;
  communication_score: number | null;
  confidence_score: number | null;
  behaviour_score: number | null;
  coding_score: number | null;
  started_at: string;
  completed_at: string | null;
}

export interface QuestionOut {
  turn_id: number;
  interview_id: number;
  sequence: number;
  question_text: string;
  question_category: string;
  is_followup: boolean;
}

export interface TurnEvaluation {
  turn_id: number;
  correctness_score: number;
  clarity_score: number;
  completeness_score: number;
  relevance_score: number;
  strengths: string[];
  weaknesses: string[];
  ideal_answer: string;
  speaking_wpm?: number | null;
  filler_word_count?: number | null;
  fluency_score?: number | null;
  next_question: QuestionOut | null;
}

export interface TurnDetail {
  id: number;
  sequence: number;
  question_text: string;
  question_category: string;
  is_followup: boolean;
  answer_text: string | null;
  correctness_score: number | null;
  clarity_score: number | null;
  completeness_score: number | null;
  relevance_score: number | null;
  strengths: string[];
  weaknesses: string[];
  ideal_answer: string | null;
  speaking_wpm: number | null;
  filler_word_count: number | null;
  fluency_score: number | null;
  eye_contact_pct: number | null;
  looked_away_count: number | null;
}

export interface CodingProblem {
  id: number;
  title: string;
  prompt: string;
  difficulty: string;
  starter_code: string;
  tags: string[];
}

export interface CodeSubmitResult {
  passed_tests: number;
  total_tests: number;
  runtime_errors: string[];
  quality_notes: string[];
  time_complexity_estimate: string | null;
  score: number;
}

export interface DashboardData {
  total_interviews: number;
  average_overall_score: number | null;
  average_technical_score: number | null;
  average_communication_score: number | null;
  average_confidence_score: number | null;
  average_behaviour_score: number | null;
  average_coding_score: number | null;
  score_trend: { date: string; overall_score: number | null }[];
  current_streak: number;
  longest_streak: number;
  badges: string[];
}
