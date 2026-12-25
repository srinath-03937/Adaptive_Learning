export interface UserSummary {
  id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  education_level?: string | null;
  learning_interests: string[];
  consent_ml_training: boolean;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserSummary;
  onboarding_completed: boolean;
}

export interface Profile {
  user_id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  education_level?: string | null;
  learning_interests: string[];
  consent_ml_training: boolean;
  selected_course_id?: string | null;
  skill_level: 'Beginner' | 'Intermediate' | 'Advanced';
  daily_study_minutes: number;
  target_completion_date?: string | null;
  learning_objective: string;
  preferred_format?: string | null;
  onboarding_completed: boolean;
  bio?: string | null;
}

export interface FeasibilityCheck {
  is_feasible: boolean;
  required_minutes: number;
  available_minutes: number;
  days_remaining: number;
  suggested_daily_minutes: number;
  suggested_completion_date: string;
  message: string;
}

export interface Subtopic {
  id: string;
  topic_id: string;
  title: string;
  description?: string | null;
  order_index: number;
  estimated_minutes: number;
}

export interface Topic {
  id: string;
  module_id: string;
  course_id: string;
  title: string;
  slug: string;
  description: string;
  difficulty: string;
  estimated_minutes: number;
  order_index: number;
  prerequisite_topic_ids: string[];
  keywords: string[];
  subtopics: Subtopic[];
}

export interface CourseModule {
  id: string;
  course_id: string;
  title: string;
  description?: string | null;
  order_index: number;
  estimated_minutes: number;
  topics: Topic[];
}

export interface CourseSummary {
  id: string;
  slug: string;
  title: string;
  domain: string;
  description: string;
  difficulty: string;
  supported_languages: string[];
  estimated_hours: number;
  requires_rag: boolean;
  rag_category_reason?: string | null;
  official_notes_status: 'not_required' | 'checking' | 'available' | 'unavailable';
  official_notes_message?: string | null;
  is_demo_data: boolean;
  module_count: number;
  topic_count: number;
}

export interface CourseDetail extends Omit<CourseSummary, 'module_count' | 'topic_count'> {
  llm_fallback_notes?: string | null;
  modules: CourseModule[];
}

export interface RoadmapTask {
  id: string;
  roadmap_id: string;
  topic_id: string;
  module_title?: string | null;
  subtopic_title?: string | null;
  title: string;
  description: string;
  task_type: string;
  estimated_minutes: number;
  difficulty: string;
  prerequisite_topic_ids: string[];
  recommended_resource_ids: string[];
  status: 'pending' | 'in_progress' | 'completed' | 'skipped' | 'overdue';
  priority: number;
  scheduled_date: string;
  completed_at?: string | null;
  order_index: number;
  adaptation_reason?: string | null;
}

export interface Roadmap {
  id: string;
  user_id: string;
  course_id: string;
  title: string;
  status: string;
  skill_level: string;
  preferred_language: string;
  daily_study_minutes: number;
  days_per_week: number;
  learning_objective?: string | null;
  goal_description?: string | null;
  start_date: string;
  target_completion_date?: string | null;
  estimated_completion_date: string;
  is_feasible: boolean;
  feasibility_message?: string | null;
  suggested_daily_minutes?: number | null;
  completion_percentage: number;
  last_adapted_at?: string | null;
  adaptation_notes: string[];
  tasks: RoadmapTask[];
}

export interface Resource {
  id: string;
  course_id?: string | null;
  topic_id?: string | null;
  external_id?: string | null;
  source: string;
  resource_type: string;
  title: string;
  channel_name?: string | null;
  description: string;
  url: string;
  thumbnail_url?: string | null;
  language: string;
  difficulty: string;
  duration_seconds?: number | null;
  tags: string[];
  is_demo_data: boolean;
}

export interface ResourceSearchResponse {
  items: Resource[];
  source_mode: string;
  notice?: string | null;
  total: number;
}

export interface RecommendationItem {
  resource: Resource;
  score: number;
  rank: number;
  strategy: string;
  explanations: string[];
}

export interface LectureStatus {
  id: string;
  youtube_video_id: string;
  youtube_url: string;
  title: string;
  language: string;
  job_id?: string | null;
  status: string;
  progress_pct: number;
  extraction_method?: string | null;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Flashcard {
  id: string;
  note_id?: string | null;
  topic_id?: string | null;
  front_question: string;
  back_answer: string;
  difficulty: string;
  timestamp_seconds?: number | null;
  is_mastered: boolean;
  review_count: number;
}

export interface GeneratedNote {
  id: string;
  lecture_id?: string | null;
  course_id?: string | null;
  topic_id?: string | null;
  title: string;
  youtube_video_id?: string | null;
  content_markdown: string;
  structured_data: Record<string, unknown>;
  is_ai_generated: boolean;
  llm_model_used?: string | null;
  is_bookmarked: boolean;
  uncertainty_disclosure?: string | null;
  created_at: string;
  updated_at: string;
  flashcards: Flashcard[];
}

export interface QuizSummary {
  id: string;
  course_id?: string | null;
  topic_id?: string | null;
  title: string;
  description: string;
  difficulty: string;
  time_limit_minutes?: number | null;
  question_count: number;
  is_demo_data: boolean;
}

export interface QuizDetail extends Omit<QuizSummary, 'question_count'> {
  questions: {
    id: string;
    topic_id?: string | null;
    prompt: string;
    options: string[];
    difficulty: number;
    order_index: number;
  }[];
}

export interface QuizAttemptResult {
  attempt_id: string;
  quiz_id: string;
  quiz_title: string;
  topic_id?: string | null;
  correct_count: number;
  total_questions: number;
  score_percentage: number;
  time_spent_seconds: number;
  submitted_at: string;
  reviews: {
    question_id: string;
    prompt: string;
    selected_option_index: number;
    correct_option_index: number;
    is_correct: boolean;
    explanation: string;
  }[];
  updated_mastery?: number | null;
  mastery_status?: string | null;
  adaptive_actions: string[];
}

export interface AssessmentHistoryItem {
  id: string;
  quiz_id: string;
  quiz_title: string;
  correct_count: number;
  total_questions: number;
  score_percentage: number;
  submitted_at: string;
}

export interface TopicMastery {
  topic_id: string;
  topic_title: string;
  mastery_probability: number;
  status: 'mastered' | 'developing' | 'weak';
  revision_priority: number;
  attempt_count: number;
  correct_count: number;
  model_version: string;
}

export interface PerformancePrediction {
  available: boolean;
  status_message: string;
  predicted_score?: number | null;
  confidence_low?: number | null;
  confidence_high?: number | null;
  feature_importance: Record<string, number>;
  improvement_areas: string[];
  model_version?: string | null;
  is_demo_prediction: boolean;
  model_metrics: Record<string, number>;
}

export interface CompletionRisk {
  available: boolean;
  status_message: string;
  risk_probability?: number | null;
  risk_level?: 'low' | 'medium' | 'high' | null;
  contributing_factors: string[];
  corrective_actions: string[];
  model_version?: string | null;
  is_demo_prediction: boolean;
  model_metrics: Record<string, number>;
}

export interface Citation {
  document_id: string;
  document_title: string;
  source_name: string;
  chapter?: string | null;
  section?: string | null;
  page_number?: number | null;
  similarity_score: number;
  excerpt: string;
}

export interface RagAskResponse {
  conversation_id: string;
  question: string;
  direct_answer: string;
  detailed_explanation: string;
  important_concepts: string[];
  has_sufficient_evidence: boolean;
  top_similarity_score: number;
  citations: Citation[];
  llm_mode: string;
  notice?: string | null;
}

export interface RagDocument {
  id: string;
  domain: string;
  title: string;
  source_name: string;
  chapter?: string | null;
  file_name?: string | null;
  file_type: string;
  total_pages: number;
  chunk_count: number;
  embedding_model: string;
  status: string;
  is_shared: boolean;
  is_demo_data: boolean;
  created_at: string;
}

export interface Certification {
  id: string;
  course_id?: string | null;
  name: string;
  provider: string;
  description: string;
  skills_covered: string[];
  difficulty: string;
  career_goal?: string | null;
  official_url: string;
  eligibility?: string | null;
  eligibility_verified: boolean;
  deadline?: string | null;
  deadline_verified: boolean;
  cost_status: string;
  cost_verified: boolean;
  is_verified: boolean;
  is_saved: boolean;
}

export interface AnalyticsDashboard {
  overall_completion_pct: number;
  topics_completed: number;
  topics_pending: number;
  topics_overdue: number;
  total_study_minutes: number;
  weekly_study_minutes: number;
  average_quiz_score?: number | null;
  quizzes_taken: number;
  learning_consistency_pct: number;
  predicted_score?: number | null;
  prediction_available: boolean;
  completion_risk_level?: string | null;
  completion_risk_probability?: number | null;
  weak_topics: { topic_id: string; topic_title: string; mastery_pct: number; status: string }[];
  topic_mastery: { topic_id: string; topic_title: string; mastery_pct: number; status: string; attempts: number }[];
  upcoming_tasks: {
    id: string;
    topic_id: string;
    title: string;
    task_type: string;
    scheduled_date: string;
    estimated_minutes: number;
    status: string;
    priority: number;
  }[];
  recent_activity: { type: string; title: string; detail: string; timestamp: string }[];
  daily_activity: { date: string; minutes: number; sessions: number }[];
  recommended_next_action: string;
  has_demo_data: boolean;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  action_url?: string | null;
  is_read: boolean;
  created_at: string;
}
