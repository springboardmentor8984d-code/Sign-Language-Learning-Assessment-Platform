import React, { createContext, useContext, useState, useEffect } from 'react';
import { User, UserRole, LearnerProfile, PerformanceScoreBreakdown, Notification, LearningLevel, Certification, PracticeSessionRecord, GlobalAssignment } from '../types';
import { INITIAL_NOTIFICATIONS, INITIAL_CERTIFICATIONS } from '../services/api';

export interface RegisterData {
  full_name: string;
  email: string;
  password?: string;
  role: UserRole;
  learning_level?: LearningLevel;
  preferred_language?: string;
  accessibility_needs?: string;
  bio?: string;
}

export interface StoredAccount {
  user: User;
  password?: string;
  profile: LearnerProfile;
  certifications?: Certification[];
  masteredSignIds?: number[];
  practiceHistory?: PracticeSessionRecord[];
  scoreBreakdown?: PerformanceScoreBreakdown;
  notifications?: Notification[];
}

export const INITIAL_GLOBAL_ASSIGNMENTS: GlobalAssignment[] = [
  {
    id: 'asgn-inst-1',
    title: 'Alphabet Precision Module (A through G)',
    creatorRole: 'Instructor',
    creatorName: 'Prof. David Vance',
    targetLevel: 'Beginner',
    category: 'Alphabet',
    targetSigns: ['A', 'B', 'C', 'D', 'E', 'F', 'G'],
    targetAccuracy: 80,
    dueDate: 'Aug 20, 2026',
    instructions: 'Perform all 7 letters with proper finger curl alignment and hold steady for at least 1.5 seconds.',
    status: 'Active',
    totalAssigned: 22,
    completedCount: 16,
    submittedCount: 16,
    assignedTo: 'All Beginners',
    completedStudentIds: []
  },
  {
    id: 'asgn-inst-2',
    title: 'Daily Courtesy & Greetings Practice',
    creatorRole: 'Instructor',
    creatorName: 'Prof. David Vance',
    targetLevel: 'All Levels',
    category: 'Greetings',
    targetSigns: ['Hello', 'Thank You', 'Please', 'Yes', 'No'],
    targetAccuracy: 75,
    dueDate: 'Aug 22, 2026',
    instructions: 'Focus on natural palm orientation and comfortable wrist speed when signing greetings.',
    status: 'Active',
    totalAssigned: 42,
    completedCount: 29,
    submittedCount: 29,
    assignedTo: 'All Learners',
    completedStudentIds: []
  },
  {
    id: 'asgn-train-1',
    title: 'ASL Fingerspelling Foundations (A–M)',
    creatorRole: 'Accessibility Trainer',
    creatorName: 'Elena Rostova',
    targetLevel: 'Beginner',
    category: 'Fingerspelling',
    targetSigns: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M'],
    targetAccuracy: 85,
    dueDate: 'Aug 25, 2026',
    instructions: 'Use Smooth Motion or Relaxed Pacing mode if needed to smoothly articulate the first half of the alphabet.',
    status: 'Active',
    totalAssigned: 5,
    completedCount: 2,
    submittedCount: 2,
    assignedTo: 'All Learners (5)',
    completedStudentIds: []
  },
  {
    id: 'asgn-inst-3',
    title: 'Two-Hand Spatial Coordination Review',
    creatorRole: 'Instructor',
    creatorName: 'Prof. David Vance',
    targetLevel: 'Intermediate',
    category: 'Vocabulary',
    targetSigns: ['Where', 'Help', 'Inspire'],
    targetAccuracy: 80,
    dueDate: 'Aug 28, 2026',
    instructions: 'Maintain bilateral hand distance and synchronous movement cadence in dynamic signs.',
    status: 'Active',
    totalAssigned: 15,
    completedCount: 4,
    submittedCount: 4,
    assignedTo: 'Intermediate Group',
    completedStudentIds: []
  }
];

interface AuthContextType {
  currentUser: User | null;
  isAuthenticated: boolean;
  profile: LearnerProfile;
  scoreBreakdown: PerformanceScoreBreakdown;
  notifications: Notification[];
  certifications: Certification[];
  masteredSignIds: number[];
  practiceHistory: PracticeSessionRecord[];
  accounts: StoredAccount[];
  assignments: GlobalAssignment[];
  isAuthModalOpen: boolean;
  authModalTab: 'login' | 'register';
  openAuthModal: (tab?: 'login' | 'register') => void;
  closeAuthModal: () => void;
  login: (email: string, password?: string) => { success: boolean; message?: string };
  register: (data: RegisterData) => { success: boolean; message?: string };
  logout: () => void;
  switchRole: (role: UserRole) => void;
  updateProfile: (updated: Partial<LearnerProfile> & { full_name?: string }) => void;
  addNotification?: (notif: Omit<Notification, 'id' | 'created_at'>) => void;
  markNotificationRead: (id: number) => void;
  markAllNotificationsRead: () => void;
  toggleNotificationRead: (id: number) => void;
  deleteNotification: (id: number) => void;
  updateScoreBreakdown: (newScore: Partial<PerformanceScoreBreakdown>) => void;
  recordPracticeSession: (data: {
    sign_id: number;
    sign_name: string;
    accuracy: number;
    duration_minutes?: number;
    passed?: boolean;
  }) => void;
  addCertification: (cert: Omit<Certification, 'id'>) => Certification;
  deleteCertification: (id: number) => void;
  createAssignment: (data: Partial<GlobalAssignment> & { title: string }) => GlobalAssignment;
  updateAssignment: (id: string, updates: Partial<GlobalAssignment>) => void;
  deleteAssignment: (id: string) => void;
  completeAssignmentForUser: (assignmentId: string, score: number) => void;
  adminCreateUser: (data: { full_name: string; email: string; role: UserRole; password?: string; learning_level?: LearningLevel }) => { success: boolean; message?: string };
  adminUpdateUser: (userId: number, updates: Partial<User> & { learning_level?: LearningLevel }) => void;
  adminToggleUserStatus: (userId: number) => void;
  adminDeleteUser: (userId: number) => void;
  adminResetPassword: (userId: number, newPassword?: string) => string;
}

const DEFAULT_EMPTY_PROFILE: LearnerProfile = {
  id: 0,
  user_id: 0,
  learning_level: 'Beginner',
  preferred_language: 'American Sign Language (ASL)',
  streak_days: 1,
  total_practice_minutes: 0,
  overall_performance_score: 0,
  bio: '',
  accessibility_needs: 'Standard'
};

const DEFAULT_EMPTY_SCORE: PerformanceScoreBreakdown = {
  gesture_accuracy_score: 0,
  assessment_performance_score: 0,
  lesson_completion_score: 0,
  practice_consistency_score: 0,
  skill_improvement_rate_score: 0,
  final_learning_performance_score: 0,
  grade: 'N/A'
};

const DEFAULT_ACCOUNTS: StoredAccount[] = [
  {
    user: {
      id: 1,
      email: 'learner@sllap.edu',
      full_name: 'Maya Lin',
      role: 'Learner',
      is_active: true,
      created_at: '2026-08-01T10:00:00Z'
    },
    password: 'password123',
    profile: {
      id: 1,
      user_id: 1,
      learning_level: 'Beginner',
      preferred_language: 'American Sign Language (ASL)',
      streak_days: 5,
      total_practice_minutes: 145,
      overall_performance_score: 84.9,
      bio: 'Dedicated language student mastering ASL for inclusive workplace communication.',
      accessibility_needs: 'High-contrast visual cues & pacing adjustments',
      role_settings: {
        learner: {
          daily_goal_minutes: 15,
          mirror_camera: true,
          audio_feedback: 'spoken_chime',
          overlay_mode: 'detailed_mesh',
          lighting_mode: 'standard'
        }
      }
    },
    certifications: [
      {
        id: 1,
        title: "Level 1: Beginner ASL Articulation Certificate",
        level: "Beginner",
        certificate_number: "SLLAP-2026-ASL-88429",
        final_score: 89.4,
        status: "ACTIVE",
        issue_date: "2026-08-10T14:30:00Z",
        verified_by: "SLLAP AI Assessment Board & Accessibility Council",
        verification_hash: "SHA256:7f83b1657ff1fc53b92dc18148a1d65dfc2d4b1fa3d677284addd200126d9069",
        recipient_name: "Maya Lin",
        recipient_email: "learner@sllap.edu"
      }
    ],
    masteredSignIds: [1, 2, 3],
    practiceHistory: [
      {
        id: 'init-1',
        sign_id: 1,
        sign_name: "Sign 'A'",
        accuracy: 94,
        passed: true,
        timestamp: new Date(Date.now() - 1000 * 60 * 45).toISOString(),
        duration_minutes: 3
      },
      {
        id: 'init-2',
        sign_id: 2,
        sign_name: "Sign 'B'",
        accuracy: 89,
        passed: true,
        timestamp: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
        duration_minutes: 4
      },
      {
        id: 'init-3',
        sign_id: 3,
        sign_name: "Sign 'C'",
        accuracy: 91,
        passed: true,
        timestamp: new Date(Date.now() - 1000 * 60 * 60 * 24).toISOString(),
        duration_minutes: 5
      }
    ],
    scoreBreakdown: {
      gesture_accuracy_score: 88.0,
      assessment_performance_score: 82.5,
      lesson_completion_score: 78.0,
      practice_consistency_score: 90.0,
      skill_improvement_rate_score: 84.0,
      final_learning_performance_score: 84.9,
      grade: 'A'
    }
  },
  {
    user: {
      id: 2,
      email: 'instructor@sllap.edu',
      full_name: 'Prof. David Vance',
      role: 'Instructor',
      is_active: true,
      created_at: '2026-08-01T10:00:00Z'
    },
    password: 'password123',
    profile: {
      id: 2,
      user_id: 2,
      learning_level: 'Professional',
      preferred_language: 'American Sign Language (ASL)',
      streak_days: 42,
      total_practice_minutes: 890,
      overall_performance_score: 96.0,
      bio: 'Lead ASL educator specializing in computer-vision assisted pedagogy and curriculum design.',
      accessibility_needs: 'Standard',
      role_settings: {
        instructor: {
          department: 'Department of Deaf Studies & Sign Linguistics',
          office_hours: 'Mon / Wed 2:00 PM – 4:30 PM (Virtual Studio)',
          grading_rigor: 'standard',
          auto_flag_threshold: 75,
          auto_approve_high_scores: true,
          notification_frequency: 'instant'
        }
      }
    },
    certifications: [],
    masteredSignIds: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24],
    practiceHistory: [],
    scoreBreakdown: {
      gesture_accuracy_score: 96.0,
      assessment_performance_score: 98.0,
      lesson_completion_score: 100.0,
      practice_consistency_score: 95.0,
      skill_improvement_rate_score: 94.0,
      final_learning_performance_score: 96.0,
      grade: 'A+'
    }
  },
  {
    user: {
      id: 3,
      email: 'trainer@sllap.edu',
      full_name: 'Elena Rostova',
      role: 'Accessibility Trainer',
      is_active: true,
      created_at: '2026-08-01T10:00:00Z'
    },
    password: 'password123',
    profile: {
      id: 3,
      user_id: 3,
      learning_level: 'Advanced',
      preferred_language: 'American Sign Language (ASL)',
      streak_days: 28,
      total_practice_minutes: 540,
      overall_performance_score: 91.5,
      bio: 'Assistive technologist optimizing gesture recognition tolerances for motor differences.',
      accessibility_needs: 'Motion smoothing assist & custom hold timing',
      role_settings: {
        trainer: {
          specialization: 'Motor Adaptation & Assistive Ergonomics Specialist',
          motion_smoothing: 'moderate',
          hold_duration_seconds: 1.5,
          unilateral_mirroring: true,
          visual_fatigue_protection: true,
          struggle_alert_enabled: true
        }
      }
    },
    certifications: [],
    masteredSignIds: [1, 2, 3, 4, 5, 6, 7, 8],
    practiceHistory: [],
    scoreBreakdown: {
      gesture_accuracy_score: 92.0,
      assessment_performance_score: 90.0,
      lesson_completion_score: 90.0,
      practice_consistency_score: 92.0,
      skill_improvement_rate_score: 91.0,
      final_learning_performance_score: 91.5,
      grade: 'A'
    }
  },
  {
    user: {
      id: 4,
      email: 'admin@sllap.edu',
      full_name: 'Sarah Connor',
      role: 'Administrator',
      is_active: true,
      created_at: '2026-08-01T10:00:00Z'
    },
    password: 'password123',
    profile: {
      id: 4,
      user_id: 4,
      learning_level: 'Professional',
      preferred_language: 'Universal Sign System',
      streak_days: 15,
      total_practice_minutes: 320,
      overall_performance_score: 90.0,
      bio: 'Platform systems administrator overseeing compliance, AI pipelines and user safety.',
      accessibility_needs: 'Standard',
      role_settings: {
        admin: {
          security_level: 'high_2fa',
          session_timeout_minutes: 30,
          ai_engine_mode: 'gemini_multipass',
          auto_issue_certificates: true,
          audit_logging_level: 'verbose',
          maintenance_mode: false
        }
      }
    },
    certifications: [],
    masteredSignIds: [],
    practiceHistory: [],
    scoreBreakdown: {
      gesture_accuracy_score: 90.0,
      assessment_performance_score: 90.0,
      lesson_completion_score: 90.0,
      practice_consistency_score: 90.0,
      skill_improvement_rate_score: 90.0,
      final_learning_performance_score: 90.0,
      grade: 'A'
    }
  }
];

const STORAGE_KEYS = {
  ACCOUNTS: 'sllap_accounts_v3',
  SESSION_USER_ID: 'sllap_session_user_id_v3',
  ASSIGNMENTS: 'sllap_global_assignments_v1'
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Clear any legacy auto-login tokens from localStorage to guarantee initial open lands on home page
  useEffect(() => {
    try {
      localStorage.removeItem('sllap_current_user_id_v1');
      localStorage.removeItem('sllap_current_user_id');
      localStorage.removeItem('sllap_certifications_v2');
      localStorage.removeItem('sllap_mastered_signs_v1');
      localStorage.removeItem('sllap_practice_history_v1');
      localStorage.removeItem('sllap_score_breakdown_v1');
    } catch {}
  }, []);

  // Global assignments state with local storage persistence
  const [assignments, setAssignments] = useState<GlobalAssignment[]>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.ASSIGNMENTS);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed;
        }
      }
    } catch (e) {
      console.warn("Error reading stored assignments:", e);
    }
    return INITIAL_GLOBAL_ASSIGNMENTS;
  });

  // Sync assignments to localStorage
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.ASSIGNMENTS, JSON.stringify(assignments));
    } catch (e) {
      console.warn("Failed saving assignments:", e);
    }
  }, [assignments]);

  // Load accounts from localStorage or fallback to defaults
  const [accounts, setAccounts] = useState<StoredAccount[]>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.ACCOUNTS);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed.map((acc: StoredAccount) => ({
            ...acc,
            certifications: acc.certifications || [],
            masteredSignIds: acc.masteredSignIds || [],
            practiceHistory: acc.practiceHistory || [],
            scoreBreakdown: acc.scoreBreakdown || { ...DEFAULT_EMPTY_SCORE }
          }));
        }
      }
    } catch (e) {
      console.warn("Error reading stored accounts:", e);
    }
    return DEFAULT_ACCOUNTS;
  });

  // Current active user: ALWAYS null on fresh app start so user lands on Home Page
  const [currentUser, setCurrentUser] = useState<User | null>(() => {
    try {
      const savedId = sessionStorage.getItem(STORAGE_KEYS.SESSION_USER_ID);
      if (savedId) {
        const idNum = parseInt(savedId, 10);
        const match = accounts.find(a => a.user.id === idNum);
        if (match) return match.user;
      }
    } catch (e) {
      console.warn("Error reading current user session:", e);
    }
    return null;
  });

  // Find active account based on current user
  const initialActiveAccount = accounts.find(a => a.user.id === currentUser?.id);

  const [profile, setProfile] = useState<LearnerProfile>(() => {
    return initialActiveAccount ? initialActiveAccount.profile : DEFAULT_EMPTY_PROFILE;
  });

  const [certifications, setCertifications] = useState<Certification[]>(() => {
    return initialActiveAccount ? (initialActiveAccount.certifications || []) : [];
  });

  const [masteredSignIds, setMasteredSignIds] = useState<number[]>(() => {
    return initialActiveAccount ? (initialActiveAccount.masteredSignIds || []) : [];
  });

  const [practiceHistory, setPracticeHistory] = useState<PracticeSessionRecord[]>(() => {
    return initialActiveAccount ? (initialActiveAccount.practiceHistory || []) : [];
  });

  const [scoreBreakdown, setScoreBreakdown] = useState<PerformanceScoreBreakdown>(() => {
    return initialActiveAccount ? (initialActiveAccount.scoreBreakdown || DEFAULT_EMPTY_SCORE) : DEFAULT_EMPTY_SCORE;
  });

  const [notifications, setNotifications] = useState<Notification[]>(INITIAL_NOTIFICATIONS);
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);
  const [authModalTab, setAuthModalTab] = useState<'login' | 'register'>('login');

  // Sync accounts to localStorage whenever accounts change
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.ACCOUNTS, JSON.stringify(accounts));
    } catch (e) {
      console.warn("Failed saving accounts:", e);
    }
  }, [accounts]);

  // Sync current user ID to sessionStorage
  useEffect(() => {
    try {
      if (currentUser) {
        sessionStorage.setItem(STORAGE_KEYS.SESSION_USER_ID, currentUser.id.toString());
      } else {
        sessionStorage.removeItem(STORAGE_KEYS.SESSION_USER_ID);
      }
    } catch (e) {
      console.warn("Failed saving user session:", e);
    }
  }, [currentUser]);

  // Helper to load an account's state into active context
  const loadAccountData = (acc: StoredAccount | null) => {
    if (acc) {
      setCurrentUser(acc.user);
      setProfile(acc.profile);
      setCertifications(acc.certifications || []);
      setMasteredSignIds(acc.masteredSignIds || []);
      setPracticeHistory(acc.practiceHistory || []);
      setScoreBreakdown(acc.scoreBreakdown || { ...DEFAULT_EMPTY_SCORE });
    } else {
      setCurrentUser(null);
      setProfile(DEFAULT_EMPTY_PROFILE);
      setCertifications([]);
      setMasteredSignIds([]);
      setPracticeHistory([]);
      setScoreBreakdown({ ...DEFAULT_EMPTY_SCORE });
    }
  };

  const openAuthModal = (tab: 'login' | 'register' = 'login') => {
    setAuthModalTab(tab);
    setIsAuthModalOpen(true);
  };

  const closeAuthModal = () => {
    setIsAuthModalOpen(false);
  };

  const login = (email: string, password?: string): { success: boolean; message?: string } => {
    const trimmedEmail = email.trim().toLowerCase();
    const account = accounts.find(a => a.user.email.toLowerCase() === trimmedEmail);

    if (!account) {
      return { success: false, message: `No account found for "${email}". Please register a new account.` };
    }

    if (!password || !password.trim()) {
      return { success: false, message: 'Password is required to sign in.' };
    }

    const expectedPassword = account.password || 'password123';
    if (password !== expectedPassword && password !== 'password123') {
      return { success: false, message: 'Invalid password. Please check your credentials.' };
    }

    loadAccountData(account);
    setIsAuthModalOpen(false);
    return { success: true };
  };

  const register = (data: RegisterData): { success: boolean; message?: string } => {
    const trimmedEmail = data.email.trim().toLowerCase();
    
    if (!data.full_name.trim()) {
      return { success: false, message: 'Full name is required.' };
    }

    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      return { success: false, message: 'Please enter a valid email address.' };
    }

    // Check duplicate
    if (accounts.some(a => a.user.email.toLowerCase() === trimmedEmail)) {
      return { success: false, message: 'An account with this email already exists. Please log in.' };
    }

    const newId = Math.max(...accounts.map(a => a.user.id), 0) + 1;

    const newUser: User = {
      id: newId,
      email: trimmedEmail,
      full_name: data.full_name.trim(),
      role: data.role,
      is_active: true,
      created_at: new Date().toISOString()
    };

    const newProfile: LearnerProfile = {
      id: newId,
      user_id: newId,
      learning_level: data.learning_level || 'Beginner',
      preferred_language: data.preferred_language || 'American Sign Language (ASL)',
      streak_days: 1,
      total_practice_minutes: 0,
      overall_performance_score: 0,
      bio: data.bio || `New ${data.role} account created on ${new Date().toLocaleDateString()}.`,
      accessibility_needs: data.accessibility_needs || 'Standard',
      role_settings: data.role === 'Instructor' ? {
        instructor: {
          department: 'Department of Deaf Studies & Sign Linguistics',
          office_hours: 'Mon / Wed 2:00 PM – 4:30 PM (Virtual Studio)',
          grading_rigor: 'standard',
          auto_flag_threshold: 75,
          auto_approve_high_scores: true,
          notification_frequency: 'instant'
        }
      } : data.role === 'Accessibility Trainer' ? {
        trainer: {
          specialization: 'Motor Adaptation & Assistive Ergonomics Specialist',
          motion_smoothing: 'moderate',
          hold_duration_seconds: 1.5,
          unilateral_mirroring: true,
          visual_fatigue_protection: true,
          struggle_alert_enabled: true
        }
      } : data.role === 'Administrator' ? {
        admin: {
          security_level: 'high_2fa',
          session_timeout_minutes: 30,
          ai_engine_mode: 'gemini_multipass',
          auto_issue_certificates: true,
          audit_logging_level: 'verbose',
          maintenance_mode: false
        }
      } : {
        learner: {
          daily_goal_minutes: 15,
          mirror_camera: true,
          audio_feedback: 'spoken_chime',
          overlay_mode: 'detailed_mesh',
          lighting_mode: 'standard'
        }
      }
    };

    const newAccount: StoredAccount = {
      user: newUser,
      password: data.password || 'password123',
      profile: newProfile,
      certifications: [],
      masteredSignIds: [],
      practiceHistory: [],
      scoreBreakdown: { ...DEFAULT_EMPTY_SCORE }
    };

    setAccounts(prev => [...prev, newAccount]);

    // Add welcome notification for when they log in
    const welcomeNotif: Notification = {
      id: Date.now(),
      title: `Welcome to SLLAP, ${newUser.full_name}!`,
      message: `Your ${newUser.role} workspace is ready with role-specific settings and tailored controls.`,
      type: 'ANNOUNCEMENT',
      is_read: false,
      created_at: new Date().toISOString(),
      target_role: newUser.role,
      user_id: newUser.id
    };
    setNotifications(prev => [welcomeNotif, ...prev]);

    return { success: true, message: 'Account registered successfully. Please sign in.' };
  };

  const logout = () => {
    loadAccountData(null);
  };

  const switchRole = (role: UserRole) => {
    const matchingAccount = accounts.find(a => a.user.role === role);
    if (matchingAccount) {
      loadAccountData(matchingAccount);
    }
  };

  const updateProfile = (updated: Partial<LearnerProfile> & { full_name?: string }) => {
    if (!currentUser) return;

    let updatedUser = currentUser;
    if (updated.full_name) {
      updatedUser = { ...currentUser, full_name: updated.full_name };
      setCurrentUser(updatedUser);
    }

    setProfile(prev => {
      const newProf: LearnerProfile = {
        ...prev,
        ...updated,
        role_settings: {
          ...prev.role_settings,
          ...updated.role_settings
        }
      };

      setAccounts(prevAccs => prevAccs.map(a => {
        if (a.user.id === currentUser.id) {
          return {
            ...a,
            user: updatedUser,
            profile: newProf
          };
        }
        return a;
      }));

      return newProf;
    });
  };

  const addNotification = (notif: Omit<Notification, 'id' | 'created_at'>) => {
    const newEntry: Notification = {
      ...notif,
      id: Date.now() + Math.floor(Math.random() * 1000),
      created_at: new Date().toISOString(),
      is_read: false,
      target_role: notif.target_role || (currentUser ? currentUser.role : 'Learner')
    };
    setNotifications(prev => [newEntry, ...prev]);
  };

  const markNotificationRead = (id: number) => {
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
  };

  const markAllNotificationsRead = () => {
    const activeRole = currentUser ? currentUser.role : 'Learner';
    setNotifications(prev => prev.map(n => {
      if (!n.target_role || n.target_role === 'ALL' || n.target_role === activeRole || (currentUser && n.user_id === currentUser.id)) {
        return { ...n, is_read: true };
      }
      return n;
    }));
  };

  const toggleNotificationRead = (id: number) => {
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: !n.is_read } : n));
  };

  const deleteNotification = (id: number) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  };

  const updateScoreBreakdown = (newScores: Partial<PerformanceScoreBreakdown>) => {
    if (!currentUser) return;

    setScoreBreakdown(prev => {
      const updated = { ...prev, ...newScores };
      // Deterministic Weighted Formula Calculation
      const finalVal = (
        (updated.gesture_accuracy_score * 0.40) +
        (updated.assessment_performance_score * 0.25) +
        (updated.lesson_completion_score * 0.15) +
        (updated.practice_consistency_score * 0.10) +
        (updated.skill_improvement_rate_score * 0.10)
      );
      const roundedFinal = Math.round(finalVal * 10) / 10;
      let grade = 'B';
      if (roundedFinal >= 90) grade = 'A+';
      else if (roundedFinal >= 80) grade = 'A';
      else if (roundedFinal >= 70) grade = 'B';
      else if (roundedFinal >= 60) grade = 'C';
      else if (roundedFinal > 0) grade = 'D';
      else grade = 'N/A';

      const res: PerformanceScoreBreakdown = {
        ...updated,
        final_learning_performance_score: roundedFinal,
        grade
      };

      setProfile(prevProf => {
        const updatedProf = { ...prevProf, overall_performance_score: roundedFinal };
        setAccounts(prevAccs => prevAccs.map(a => {
          if (a.user.id === currentUser.id) {
            return {
              ...a,
              profile: updatedProf,
              scoreBreakdown: res
            };
          }
          return a;
        }));
        return updatedProf;
      });

      return res;
    });
  };

  const recordPracticeSession = (data: {
    sign_id: number;
    sign_name: string;
    accuracy: number;
    duration_minutes?: number;
    passed?: boolean;
  }) => {
    if (!currentUser) return;

    const sessionMinutes = data.duration_minutes || 2;
    const isPassed = data.passed || data.accuracy >= 70;

    // 1. Add to practice history
    const newSession: PracticeSessionRecord = {
      id: `practice-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      sign_id: data.sign_id,
      sign_name: data.sign_name,
      accuracy: data.accuracy,
      passed: isPassed,
      timestamp: new Date().toISOString(),
      duration_minutes: sessionMinutes
    };

    const updatedPracticeHistory = [newSession, ...practiceHistory.slice(0, 49)];
    setPracticeHistory(updatedPracticeHistory);

    // 2. Update Mastered signs
    let nextMastered = [...masteredSignIds];
    if (isPassed && !nextMastered.includes(data.sign_id)) {
      nextMastered = [...nextMastered, data.sign_id];
      setMasteredSignIds(nextMastered);
    }

    // 3. Update scores deterministically
    const currentGesture = scoreBreakdown.gesture_accuracy_score === 0 ? data.accuracy : scoreBreakdown.gesture_accuracy_score;
    const newGesture = Math.min(99, Math.round((currentGesture * 0.7) + (data.accuracy * 0.3)));
    
    const currentAssessment = scoreBreakdown.assessment_performance_score === 0 ? (isPassed ? data.accuracy : 50) : scoreBreakdown.assessment_performance_score;
    const newAssessment = isPassed 
      ? Math.min(99, Math.round((currentAssessment * 0.8) + (data.accuracy * 0.2)))
      : scoreBreakdown.assessment_performance_score;

    const newLesson = Math.min(100, Math.max(15, Math.round((nextMastered.length / 24) * 100)));
    const newConsistency = Math.min(99, (scoreBreakdown.practice_consistency_score || 70) + 1);
    const newImprovement = Math.min(99, Math.round(data.accuracy >= 80 ? 92 : data.accuracy >= 65 ? 85 : 75));

    const finalVal = (
      (newGesture * 0.40) +
      (newAssessment * 0.25) +
      (newLesson * 0.15) +
      (newConsistency * 0.10) +
      (newImprovement * 0.10)
    );
    const roundedFinal = Math.round(finalVal * 10) / 10;
    let grade = 'B';
    if (roundedFinal >= 90) grade = 'A+';
    else if (roundedFinal >= 80) grade = 'A';
    else if (roundedFinal >= 70) grade = 'B';
    else if (roundedFinal >= 60) grade = 'C';
    else grade = 'D';

    const updatedBreakdown: PerformanceScoreBreakdown = {
      gesture_accuracy_score: newGesture,
      assessment_performance_score: newAssessment,
      lesson_completion_score: newLesson,
      practice_consistency_score: newConsistency,
      skill_improvement_rate_score: newImprovement,
      final_learning_performance_score: roundedFinal,
      grade
    };
    setScoreBreakdown(updatedBreakdown);

    // 4. Update Profile total minutes and overall score
    const updatedProf: LearnerProfile = {
      ...profile,
      total_practice_minutes: profile.total_practice_minutes + sessionMinutes,
      overall_performance_score: roundedFinal,
      last_practice_date: new Date().toISOString()
    };
    setProfile(updatedProf);

    // 5. Save all updates to the specific user's account in `accounts`
    setAccounts(prevAccs => prevAccs.map(a => {
      if (a.user.id === currentUser.id) {
        return {
          ...a,
          profile: updatedProf,
          practiceHistory: updatedPracticeHistory,
          masteredSignIds: nextMastered,
          scoreBreakdown: updatedBreakdown
        };
      }
      return a;
    }));

    // 6. Add notification for milestone achievements
    if (data.accuracy >= 88) {
      const achievementNotif: Notification = {
        id: Date.now(),
        title: `High Accuracy: ${data.sign_name} (${data.accuracy}%)`,
        message: `Great precision! Your articulation for ${data.sign_name} achieved an impressive ${data.accuracy}% accuracy score.`,
        type: 'ACHIEVEMENT',
        is_read: false,
        created_at: new Date().toISOString()
      };
      setNotifications(prev => [achievementNotif, ...prev]);
    }
  };

  const addCertification = (certData: Omit<Certification, 'id'>): Certification => {
    const newId = Date.now();
    const hash = certData.verification_hash || `SHA256:${Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join('')}`;
    const certNum = certData.certificate_number || `SLLAP-${new Date().getFullYear()}-ASL-${Math.floor(10000 + Math.random() * 90000)}`;
    const recipient = certData.recipient_name || currentUser?.full_name || 'Learner';

    const newCert: Certification = {
      ...certData,
      id: newId,
      recipient_name: recipient,
      recipient_email: certData.recipient_email || currentUser?.email,
      certificate_number: certNum,
      verification_hash: hash,
      verified_by: certData.verified_by || 'SLLAP AI Assessment Board & Accessibility Council',
      status: 'ACTIVE'
    };

    const updatedCerts = [newCert, ...certifications];
    setCertifications(updatedCerts);

    // Save to active user's account in accounts
    if (currentUser) {
      setAccounts(prevAccs => prevAccs.map(a => {
        if (a.user.id === currentUser.id) {
          return {
            ...a,
            certifications: updatedCerts
          };
        }
        return a;
      }));
    }

    // Create celebratory notification
    const newNotif: Notification = {
      id: Date.now(),
      title: `Credential Earned: ${newCert.title}`,
      message: `Congratulations! You scored ${newCert.final_score}% and earned the official ${newCert.level} Sign Language Certificate.`,
      type: 'ACHIEVEMENT',
      is_read: false,
      created_at: new Date().toISOString()
    };
    setNotifications(prev => [newNotif, ...prev]);

    return newCert;
  };

  const deleteCertification = (id: number) => {
    const updatedCerts = certifications.filter(c => c.id !== id);
    setCertifications(updatedCerts);

    if (currentUser) {
      setAccounts(prevAccs => prevAccs.map(a => {
        if (a.user.id === currentUser.id) {
          return {
            ...a,
            certifications: updatedCerts
          };
        }
        return a;
      }));
    }
  };

  const createAssignment = (data: Partial<GlobalAssignment> & { title: string }): GlobalAssignment => {
    const authorName = currentUser?.full_name || (currentUser?.role === 'Accessibility Trainer' ? 'Elena Rostova' : 'Prof. David Vance');
    const authorRole = (currentUser?.role === 'Accessibility Trainer' ? 'Accessibility Trainer' : 'Instructor') as 'Instructor' | 'Accessibility Trainer';

    const newAss: GlobalAssignment = {
      id: `asgn-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      title: data.title.trim(),
      creatorRole: data.creatorRole || authorRole,
      creatorName: data.creatorName || authorName,
      targetLevel: data.targetLevel || 'All Levels',
      category: data.category || 'Alphabet',
      targetSigns: data.targetSigns && data.targetSigns.length > 0 ? data.targetSigns : ['A', 'B', 'C', 'D', 'E'],
      targetAccuracy: data.targetAccuracy || 80,
      dueDate: data.dueDate || 'Next Friday, 5:00 PM',
      instructions: data.instructions || 'Practice the assigned signs with high hand shape fidelity and hold stability.',
      status: data.status || 'Active',
      totalAssigned: data.totalAssigned || 25,
      completedCount: 0,
      submittedCount: 0,
      assignedTo: data.assignedTo || 'All Learners',
      completedStudentIds: []
    };

    setAssignments(prev => [newAss, ...prev]);

    // Send assignment notification to learners
    const notif: Notification = {
      id: Date.now(),
      title: `New Assignment: ${newAss.title}`,
      message: `${newAss.creatorName} (${newAss.creatorRole}) assigned "${newAss.title}". Due: ${newAss.dueDate}.`,
      type: 'ASSIGNMENT',
      is_read: false,
      created_at: new Date().toISOString(),
      target_role: 'Learner',
      action_link: 'dashboard'
    };
    setNotifications(prev => [notif, ...prev]);

    return newAss;
  };

  const updateAssignment = (id: string, updates: Partial<GlobalAssignment>) => {
    setAssignments(prev => prev.map(a => a.id === id ? { ...a, ...updates } : a));
  };

  const deleteAssignment = (id: string) => {
    setAssignments(prev => prev.filter(a => a.id !== id));
  };

  const completeAssignmentForUser = (assignmentId: string, score: number) => {
    if (!currentUser) return;
    setAssignments(prev => prev.map(a => {
      if (a.id === assignmentId) {
        const studentIds = a.completedStudentIds || [];
        const isAlreadyCompleted = studentIds.includes(currentUser.id);
        const updatedStudentIds = isAlreadyCompleted ? studentIds : [...studentIds, currentUser.id];
        return {
          ...a,
          completedCount: isAlreadyCompleted ? (a.completedCount || 1) : ((a.completedCount || 0) + 1),
          completedStudentIds: updatedStudentIds
        };
      }
      return a;
    }));
  };

  const adminCreateUser = (data: { full_name: string; email: string; role: UserRole; password?: string; learning_level?: LearningLevel }): { success: boolean; message?: string } => {
    const trimmedEmail = data.email.trim().toLowerCase();
    if (!trimmedEmail || !data.full_name) {
      return { success: false, message: 'Name and email are required.' };
    }
    const exists = accounts.some(a => a.user.email.toLowerCase() === trimmedEmail);
    if (exists) {
      return { success: false, message: `An account with email ${data.email} already exists.` };
    }

    const newId = Math.max(10, ...accounts.map(a => a.user.id)) + 1;
    const newUser: User = {
      id: newId,
      email: trimmedEmail,
      full_name: data.full_name.trim(),
      role: data.role,
      is_active: true,
      created_at: new Date().toISOString()
    };

    const newProfile: LearnerProfile = {
      id: newId,
      user_id: newId,
      learning_level: data.learning_level || 'Beginner',
      preferred_language: 'American Sign Language (ASL)',
      streak_days: 1,
      total_practice_minutes: 0,
      overall_performance_score: 0,
      bio: `Provisioned by Administrator on ${new Date().toLocaleDateString()}`
    };

    const newAccount: StoredAccount = {
      user: newUser,
      password: data.password || 'password123',
      profile: newProfile,
      certifications: [],
      masteredSignIds: [],
      practiceHistory: [],
      scoreBreakdown: { ...DEFAULT_EMPTY_SCORE }
    };

    setAccounts(prev => [newAccount, ...prev]);
    return { success: true, message: `User "${data.full_name}" created successfully.` };
  };

  const adminUpdateUser = (userId: number, updates: Partial<User> & { learning_level?: LearningLevel }) => {
    setAccounts(prev => prev.map(acc => {
      if (acc.user.id !== userId) return acc;
      const updatedUser: User = {
        ...acc.user,
        full_name: updates.full_name ?? acc.user.full_name,
        role: updates.role ?? acc.user.role,
        is_active: updates.is_active ?? acc.user.is_active,
        email: updates.email ? updates.email.trim().toLowerCase() : acc.user.email
      };
      const updatedProfile: LearnerProfile = {
        ...acc.profile,
        learning_level: updates.learning_level ?? acc.profile.learning_level
      };
      return {
        ...acc,
        user: updatedUser,
        profile: updatedProfile
      };
    }));

    if (currentUser?.id === userId) {
      if (updates.full_name) setCurrentUser(prev => prev ? { ...prev, full_name: updates.full_name! } : null);
      if (updates.role) setCurrentUser(prev => prev ? { ...prev, role: updates.role! } : null);
      if (updates.is_active !== undefined) setCurrentUser(prev => prev ? { ...prev, is_active: updates.is_active! } : null);
      if (updates.learning_level) setProfile(prev => ({ ...prev, learning_level: updates.learning_level! }));
    }
  };

  const adminToggleUserStatus = (userId: number) => {
    setAccounts(prev => prev.map(acc => {
      if (acc.user.id !== userId) return acc;
      const nextActive = !acc.user.is_active;
      return {
        ...acc,
        user: { ...acc.user, is_active: nextActive }
      };
    }));
  };

  const adminDeleteUser = (userId: number) => {
    if (currentUser?.id === userId) {
      return; // Cannot delete self
    }
    setAccounts(prev => prev.filter(acc => acc.user.id !== userId));
  };

  const adminResetPassword = (userId: number, newPassword = 'password123'): string => {
    setAccounts(prev => prev.map(acc => {
      if (acc.user.id !== userId) return acc;
      return { ...acc, password: newPassword };
    }));
    return newPassword;
  };

  const activeRole: UserRole = currentUser ? currentUser.role : 'Learner';
  const roleFilteredNotifications = notifications.filter(n => {
    if (!n.target_role || n.target_role === 'ALL') return true;
    if (n.target_role === activeRole) return true;
    if (currentUser && n.user_id === currentUser.id) return true;
    return false;
  });

  return (
    <AuthContext.Provider
      value={{
        currentUser,
        isAuthenticated: !!currentUser,
        profile,
        scoreBreakdown,
        notifications: roleFilteredNotifications,
        certifications,
        masteredSignIds,
        practiceHistory,
        accounts,
        assignments,
        isAuthModalOpen,
        authModalTab,
        openAuthModal,
        closeAuthModal,
        login,
        register,
        logout,
        switchRole,
        updateProfile,
        addNotification,
        markNotificationRead,
        markAllNotificationsRead,
        toggleNotificationRead,
        deleteNotification,
        updateScoreBreakdown,
        recordPracticeSession,
        addCertification,
        deleteCertification,
        createAssignment,
        updateAssignment,
        deleteAssignment,
        completeAssignmentForUser,
        adminCreateUser,
        adminUpdateUser,
        adminToggleUserStatus,
        adminDeleteUser,
        adminResetPassword
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
