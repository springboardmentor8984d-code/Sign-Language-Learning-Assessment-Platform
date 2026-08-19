import { CameraLightingMode } from '../context/LightingContext';

export interface AccommodationProfile {
  id: string;
  name: string;
  category: string;
  holdBuffer: number;
  dampingFactor: number;
  toleranceThreshold: number;
  wireframeThickness: number;
  oneHandedMode: boolean;
  audioFeedback: boolean;
  lightingPreset: CameraLightingMode;
  description: string;
  studentCount: number;
}

export interface Trainee {
  id: string;
  name: string;
  avatar: string;
  email: string;
  category: 'Standard Practice' | 'Gentle Pace' | 'High-Contrast Visual' | 'Single-Hand' | 'Kids & Beginners';
  profileId: string;
  conditionNote: string;
  accuracy: number;
  progressRate: number;
  lastSession: string;
  status: 'Active' | 'Under Review' | 'Graduated';
  currentGoal: string;
}

export interface TrainingSession {
  id: string;
  traineeId: string;
  traineeName: string;
  time: string;
  date: string;
  focusArea: string;
  type: '1:1 Coaching' | 'Lesson Review' | 'Milestone Check';
  completed: boolean;
  trainerNotes?: string;
}

export interface Assignment {
  id: string;
  title: string;
  category: 'Alphabet' | 'Numbers' | 'Fingerspelling' | 'Custom' | string;
  assignedTo: string;
  targetSigns: string[];
  targetAccuracy: number;
  dueDate: string;
  submittedCount: number;
  totalAssigned: number;
  status: 'Active' | 'Under Review' | 'Completed' | 'Upcoming';
  instructions: string;
  creatorRole?: 'Instructor' | 'Accessibility Trainer';
  creatorName?: string;
  targetLevel?: string;
  completedCount?: number;
  completedStudentIds?: number[];
}

export interface StudentSubmission {
  id: string;
  assignmentId: string;
  assignmentTitle: string;
  traineeId: string;
  traineeName: string;
  avatar: string;
  submittedAt: string;
  aiScore: number;
  signsBreakdown: { sign: string; accuracy: number; status: 'Mastered' | 'Good' | 'Needs Practice' }[];
  status: 'Pending Review' | 'Approved' | 'Needs Revision';
  trainerFeedback?: string;
  strengths: string[];
  growthArea: string;
  videoDuration: string;
}

export interface SignMastery {
  sign: string;
  category: string;
  mastery: number;
  attempts: number;
  status: 'Mastered' | 'Good' | 'Needs Practice';
}
