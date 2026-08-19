export type UserRole = 'Learner' | 'Instructor' | 'Accessibility Trainer' | 'Administrator';

export type LearningLevel = 'Beginner' | 'Intermediate' | 'Advanced' | 'Professional';

export type CameraLightingMode = 'standard' | 'low_light_boost' | 'high_contrast' | 'infrared_simulation' | 'anti_glare';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  avatar_url?: string;
  is_active: boolean;
  created_at: string;
}

export interface LearnerSpecificSettings {
  daily_goal_minutes: number;
  mirror_camera: boolean;
  audio_feedback: 'spoken_chime' | 'chime_only' | 'silent';
  overlay_mode: 'detailed_mesh' | 'fingertips_only' | 'minimal';
  lighting_mode: CameraLightingMode;
}

export interface InstructorSpecificSettings {
  department: string;
  office_hours: string;
  grading_rigor: 'standard' | 'strict' | 'gentle';
  auto_flag_threshold: number;
  auto_approve_high_scores: boolean;
  notification_frequency: 'instant' | 'daily_digest' | 'weekly_summary';
}

export interface TrainerSpecificSettings {
  specialization: string;
  motion_smoothing: 'low' | 'moderate' | 'high';
  hold_duration_seconds: number;
  unilateral_mirroring: boolean;
  visual_fatigue_protection: boolean;
  struggle_alert_enabled: boolean;
}

export interface AdminSpecificSettings {
  security_level: 'standard' | 'high_2fa' | 'enterprise_strict';
  session_timeout_minutes: number;
  ai_engine_mode: 'gemini_multipass' | 'edge_mediapipe';
  auto_issue_certificates: boolean;
  audit_logging_level: 'verbose' | 'security_only';
  maintenance_mode: boolean;
}

export interface RoleSettings {
  learner?: LearnerSpecificSettings;
  instructor?: InstructorSpecificSettings;
  trainer?: TrainerSpecificSettings;
  admin?: AdminSpecificSettings;
}

export interface LearnerProfile {
  id: number;
  user_id: number;
  learning_level: LearningLevel;
  preferred_language: string;
  streak_days: number;
  last_practice_date?: string;
  total_practice_minutes: number;
  overall_performance_score: number;
  bio?: string;
  accessibility_needs?: string;
  role_settings?: RoleSettings;
}

export interface Sign {
  id: number;
  lesson_id?: number;
  name: string;
  category: string;
  description: string;
  hand_shape_guide: string;
  motion_guide: string;
  position_guide: string;
  timing_guide?: string;
  difficulty: LearningLevel;
  video_url?: string;
  image_url?: string;
  order_index: number;
  reference_landmarks?: any;
}

export interface Lesson {
  id: number;
  module_id: number;
  title: string;
  description?: string;
  duration_minutes: number;
  order_index: number;
  signs: Sign[];
}

export interface Module {
  id: number;
  course_id: number;
  title: string;
  description?: string;
  order_index: number;
  lessons: Lesson[];
}

export interface Course {
  id: number;
  title: string;
  slug: string;
  description: string;
  category: string;
  level: LearningLevel;
  estimated_hours: number;
  icon: string;
  thumbnail_url?: string;
  modules: Module[];
}

export interface FeedbackItem {
  type: 'INCORRECT_HAND_SHAPE' | 'INCORRECT_MOTION' | 'INCORRECT_POSITION' | 'TIMING_ISSUES' | 'MISSING_COMPONENTS' | 'PERFECT_EXECUTION';
  severity: 'HIGH' | 'MEDIUM' | 'LOW';
  message: string;
  correction_suggestion: string;
}

export interface AssessmentMetrics {
  hand_shape_accuracy: number;
  motion_accuracy: number;
  gesture_timing: number;
  position_accuracy: number;
  overall_sign_accuracy: number;
}

export interface AssessmentResult {
  sign_id: number;
  sign_name: string;
  predicted_sign?: string;
  predicted_confidence?: number;
  metrics: AssessmentMetrics;
  feedback: FeedbackItem[];
  passed: boolean;
  timestamp: string;
}

export interface PerformanceScoreBreakdown {
  gesture_accuracy_score: number; // 40%
  assessment_performance_score: number; // 25%
  lesson_completion_score: number; // 15%
  practice_consistency_score: number; // 10%
  skill_improvement_rate_score: number; // 10%
  final_learning_performance_score: number;
  grade: string;
}

export interface Certification {
  id: number;
  title: string;
  level: LearningLevel;
  recipient_name?: string;
  recipient_email?: string;
  certificate_number: string;
  final_score: number;
  status: 'ACTIVE' | 'PENDING_EVALUATION' | 'EXPIRED';
  issue_date: string;
  verified_by: string;
  verification_hash: string;
  signs_tested?: string[];
  exam_breakdown?: {
    sign: string;
    score: number;
  }[];
}

export type NotificationType = 
  | 'PRACTICE_REMINDER' 
  | 'ASSESSMENT_ALERT' 
  | 'COURSE_COMPLETION' 
  | 'ACHIEVEMENT' 
  | 'ANNOUNCEMENT'
  | 'STUDENT_SUBMISSION'
  | 'ACCURACY_WARNING'
  | 'COACHING_REQUEST'
  | 'ADAPTATION_ALERT'
  | 'SYSTEM_AUDIT'
  | 'SECURITY_EVENT'
  | 'USER_REGISTRATION'
  | 'ASSIGNMENT';

export interface Notification {
  id: number;
  title: string;
  message: string;
  type: NotificationType;
  is_read: boolean;
  created_at: string;
  target_role?: UserRole | 'ALL';
  user_id?: number;
  action_link?: string;
  action_label?: string;
}

export interface GlobalAssignment {
  id: string;
  title: string;
  creatorRole: 'Instructor' | 'Accessibility Trainer';
  creatorName: string;
  targetLevel: string;
  category?: string;
  targetSigns: string[];
  targetAccuracy: number;
  dueDate: string;
  instructions?: string;
  status: 'Active' | 'Upcoming' | 'Completed' | 'Under Review';
  totalAssigned?: number;
  completedCount?: number;
  submittedCount?: number;
  assignedTo?: string;
  completedStudentIds?: number[];
  studentProgress?: Record<number, { completed: boolean; score: number; completedAt?: string }>;
}

export interface Recommendation {
  id: number;
  title: string;
  reason: string;
  target_type: 'SIGN' | 'LESSON' | 'MODULE';
  target_id?: number;
  priority: number;
}

export interface PracticeSessionRecord {
  id: string;
  sign_id: number;
  sign_name: string;
  accuracy: number;
  passed: boolean;
  timestamp: string;
  duration_minutes: number;
}


