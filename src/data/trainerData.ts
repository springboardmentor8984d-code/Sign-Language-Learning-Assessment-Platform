import { AccommodationProfile, Trainee, TrainingSession, Assignment, StudentSubmission, SignMastery } from '../types/trainer';

export const DEFAULT_PROFILES: AccommodationProfile[] = [
  {
    id: 'prof-smooth-motion',
    name: 'Smooth Motion Mode',
    category: 'Motion Assist',
    holdBuffer: 2.5,
    dampingFactor: 0.88,
    toleranceThreshold: 72,
    wireframeThickness: 3,
    oneHandedMode: false,
    audioFeedback: true,
    lightingPreset: 'boost',
    description: 'Smooths camera tracking for natural, jitter-free hand movement recognition.',
    studentCount: 6
  },
  {
    id: 'prof-pacing',
    name: 'Relaxed Pacing & Hold',
    category: 'Pacing',
    holdBuffer: 3.5,
    dampingFactor: 0.85,
    toleranceThreshold: 68,
    wireframeThickness: 3,
    oneHandedMode: false,
    audioFeedback: true,
    lightingPreset: 'studio',
    description: 'Provides extra time to comfortably hold each sign and transition between gestures.',
    studentCount: 4
  },
  {
    id: 'prof-lowvision',
    name: 'Clear Contrast & Audio',
    category: 'Visual & Sound',
    holdBuffer: 2.5,
    dampingFactor: 0.80,
    toleranceThreshold: 75,
    wireframeThickness: 5,
    oneHandedMode: false,
    audioFeedback: true,
    lightingPreset: 'high-contrast',
    description: 'Bold, easy-to-see hand guides paired with friendly sound cues.',
    studentCount: 3
  },
  {
    id: 'prof-unilateral',
    name: 'Single-Handed Mode',
    category: 'Hand Options',
    holdBuffer: 2.5,
    dampingFactor: 0.82,
    toleranceThreshold: 65,
    wireframeThickness: 3,
    oneHandedMode: true,
    audioFeedback: true,
    lightingPreset: 'boost',
    description: 'Enables smooth practice of all signs using just your dominant hand.',
    studentCount: 3
  },
  {
    id: 'prof-pediatric',
    name: 'Beginner & Small Hands',
    category: 'Hand Size',
    holdBuffer: 2.0,
    dampingFactor: 0.88,
    toleranceThreshold: 74,
    wireframeThickness: 3,
    oneHandedMode: false,
    audioFeedback: true,
    lightingPreset: 'boost',
    description: 'Optimized finger detection for younger learners and smaller hands.',
    studentCount: 2
  }
];

export const INITIAL_TRAINEES: Trainee[] = [
  {
    id: 'tr-1',
    name: 'Marcus Vance',
    avatar: 'MV',
    email: 'm.vance@university.edu',
    category: 'Standard Practice',
    profileId: 'prof-smooth-motion',
    conditionNote: 'Practicing alphabet letters with Smooth Motion assist for steady recognition.',
    accuracy: 88.5,
    progressRate: 92,
    lastSession: 'Today, 10:30 AM',
    status: 'Active',
    currentGoal: 'Holding signs "B" and "D" with confidence'
  },
  {
    id: 'tr-2',
    name: 'Elena Rostova',
    avatar: 'ER',
    email: 'e.rostova@designlab.org',
    category: 'High-Contrast Visual',
    profileId: 'prof-lowvision',
    conditionNote: 'Using Clear Contrast guides with audio cues for directional signs.',
    accuracy: 94.2,
    progressRate: 96,
    lastSession: 'Yesterday, 3:15 PM',
    status: 'Active',
    currentGoal: 'Alphabet signs N through Z clarity'
  },
  {
    id: 'tr-3',
    name: 'David Chen',
    avatar: 'DC',
    email: 'd.chen@polytech.edu',
    category: 'Gentle Pace',
    profileId: 'prof-pacing',
    conditionNote: 'Working through lessons at a relaxed pace with extra transition time.',
    accuracy: 81.0,
    progressRate: 85,
    lastSession: '2 days ago',
    status: 'Active',
    currentGoal: 'Alphabet signs A through M memory practice'
  },
  {
    id: 'tr-4',
    name: 'Chloe Miller',
    avatar: 'CM',
    email: 'chloe.m@academy.org',
    category: 'Single-Hand',
    profileId: 'prof-unilateral',
    conditionNote: 'Practicing one-handed variations of standard letters and numbers.',
    accuracy: 91.8,
    progressRate: 90,
    lastSession: '3 days ago',
    status: 'Active',
    currentGoal: 'Mastering numbers 1-20 and foundational hand shapes'
  },
  {
    id: 'tr-5',
    name: 'Noah Patel',
    avatar: 'NP',
    email: 'n.patel@horizon.edu',
    category: 'Kids & Beginners',
    profileId: 'prof-pediatric',
    conditionNote: 'Learning introductory signs with beginner hand size calibration.',
    accuracy: 78.4,
    progressRate: 74,
    lastSession: 'May 12, 2026',
    status: 'Under Review',
    currentGoal: 'Basic alphabet letters and numbers 1 to 5'
  }
];

export const INITIAL_SESSIONS: TrainingSession[] = [
  {
    id: 'sess-1',
    traineeId: 'tr-1',
    traineeName: 'Marcus Vance',
    time: '11:00 AM',
    date: 'Today',
    focusArea: 'Transitioning between alphabet letters smoothly',
    type: '1:1 Coaching',
    completed: false
  },
  {
    id: 'sess-2',
    traineeId: 'tr-2',
    traineeName: 'Elena Rostova',
    time: '2:30 PM',
    date: 'Today',
    focusArea: 'Alphabet hand shape accuracy and hold stability',
    type: 'Milestone Check',
    completed: false
  },
  {
    id: 'sess-3',
    traineeId: 'tr-4',
    traineeName: 'Chloe Miller',
    time: '4:00 PM',
    date: 'Today',
    focusArea: 'Single-hand speed and precision session',
    type: 'Lesson Review',
    completed: false
  },
  {
    id: 'sess-4',
    traineeId: 'tr-3',
    traineeName: 'David Chen',
    time: '10:00 AM',
    date: 'Yesterday',
    focusArea: 'Comfortable pacing and hand rest breaks',
    type: '1:1 Coaching',
    completed: true,
    trainerNotes: 'Student completed 15 signs with great posture and steady holds.'
  }
];

export const INITIAL_ASSIGNMENTS: Assignment[] = [
  {
    id: 'asgn-1',
    title: 'ASL Fingerspelling Foundations (A–M)',
    category: 'Alphabet',
    assignedTo: 'All Learners (5)',
    targetSigns: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M'],
    targetAccuracy: 85,
    dueDate: 'Tomorrow, 5:00 PM',
    submittedCount: 4,
    totalAssigned: 5,
    status: 'Active',
    instructions: 'Perform each letter with steady wrist alignment and hold for at least 2 seconds for clear camera capture.'
  },
  {
    id: 'asgn-2',
    title: 'ASL Alphabet Extension (N–Z)',
    category: 'Alphabet',
    assignedTo: 'Standard & Gentle Pace (4)',
    targetSigns: ['N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'],
    targetAccuracy: 88,
    dueDate: 'May 18, 2026',
    submittedCount: 4,
    totalAssigned: 4,
    status: 'Under Review',
    instructions: 'Practice smooth transitions between upper alphabet letters with clear palm orientation.'
  },
  {
    id: 'asgn-3',
    title: 'ASL Numbers 1–10 Precision & Palm Facing',
    category: 'Numbers',
    assignedTo: 'All Learners (5)',
    targetSigns: ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10'],
    targetAccuracy: 85,
    dueDate: 'May 20, 2026',
    submittedCount: 3,
    totalAssigned: 5,
    status: 'Active',
    instructions: 'Count smoothly from 1 through 10 with palm facing inward for 1-5 and outward for 6-10.'
  },
  {
    id: 'asgn-4',
    title: 'Fingerspelling Speed & Hold Practice',
    category: 'Fingerspelling',
    assignedTo: 'Marcus & Chloe (2)',
    targetSigns: ['A', 'E', 'I', 'O', 'U', 'L', 'Y'],
    targetAccuracy: 90,
    dueDate: 'Completed May 14',
    submittedCount: 2,
    totalAssigned: 2,
    status: 'Completed',
    instructions: 'Execute vowel and key consonant shapes with uniform hold times.'
  }
];

export const INITIAL_SUBMISSIONS: StudentSubmission[] = [
  {
    id: 'sub-1',
    assignmentId: 'asgn-1',
    assignmentTitle: 'ASL Fingerspelling Foundations (A–M)',
    traineeId: 'tr-1',
    traineeName: 'Marcus Vance',
    avatar: 'MV',
    submittedAt: 'Today at 11:20 AM',
    aiScore: 92.4,
    signsBreakdown: [
      { sign: 'A', accuracy: 96, status: 'Mastered' },
      { sign: 'B', accuracy: 94, status: 'Mastered' },
      { sign: 'C', accuracy: 92, status: 'Mastered' },
      { sign: 'D', accuracy: 88, status: 'Good' },
      { sign: 'E', accuracy: 84, status: 'Needs Practice' },
      { sign: 'F', accuracy: 95, status: 'Mastered' }
    ],
    status: 'Pending Review',
    strengths: ['Great wrist stability', 'Clear finger separation on B and F'],
    growthArea: 'Tuck thumb further down when forming letter E',
    videoDuration: '0:48'
  },
  {
    id: 'sub-2',
    assignmentId: 'asgn-2',
    assignmentTitle: 'ASL Alphabet Extension (N–Z)',
    traineeId: 'tr-2',
    traineeName: 'Elena Rostova',
    avatar: 'ER',
    submittedAt: 'Yesterday at 4:10 PM',
    aiScore: 96.8,
    signsBreakdown: [
      { sign: 'N', accuracy: 98, status: 'Mastered' },
      { sign: 'O', accuracy: 97, status: 'Mastered' },
      { sign: 'P', accuracy: 95, status: 'Mastered' },
      { sign: 'Q', accuracy: 96, status: 'Mastered' }
    ],
    status: 'Approved',
    trainerFeedback: 'Exceptional hand shape clarity and smooth letter transitions!',
    strengths: ['Fluid movement pacing', 'Crisp knuckle alignment on N and O'],
    growthArea: 'None - passed with honors',
    videoDuration: '0:35'
  },
  {
    id: 'sub-3',
    assignmentId: 'asgn-1',
    assignmentTitle: 'ASL Fingerspelling Foundations (A–M)',
    traineeId: 'tr-3',
    traineeName: 'David Chen',
    avatar: 'DC',
    submittedAt: '2 days ago',
    aiScore: 81.2,
    signsBreakdown: [
      { sign: 'A', accuracy: 86, status: 'Good' },
      { sign: 'B', accuracy: 82, status: 'Good' },
      { sign: 'C', accuracy: 88, status: 'Good' },
      { sign: 'D', accuracy: 74, status: 'Needs Practice' },
      { sign: 'E', accuracy: 72, status: 'Needs Practice' }
    ],
    status: 'Needs Revision',
    trainerFeedback: 'Good start on letters A–C! Let’s review finger index orientation on D during our 1:1 session.',
    strengths: ['Steady hold duration', 'Relaxed shoulder posture'],
    growthArea: 'Keep index finger straight up when making D shape',
    videoDuration: '1:12'
  },
  {
    id: 'sub-4',
    assignmentId: 'asgn-2',
    assignmentTitle: 'ASL Alphabet Extension (N–Z)',
    traineeId: 'tr-4',
    traineeName: 'Chloe Miller',
    avatar: 'CM',
    submittedAt: '3 days ago',
    aiScore: 94.0,
    signsBreakdown: [
      { sign: 'N', accuracy: 96, status: 'Mastered' },
      { sign: 'O', accuracy: 94, status: 'Mastered' },
      { sign: 'P', accuracy: 93, status: 'Mastered' },
      { sign: 'R', accuracy: 95, status: 'Mastered' }
    ],
    status: 'Approved',
    trainerFeedback: 'Impressive single-hand execution! The wrist alignment on letter P was very clean.',
    strengths: ['Crisp single-handed adaptations', 'Consistent pacing'],
    growthArea: 'Slightly slow transition to letter R',
    videoDuration: '0:42'
  }
];

export const SIGN_MASTERY_HEATMAP: SignMastery[] = [
  { sign: 'Letter A', category: 'Alphabet', mastery: 98, attempts: 34, status: 'Mastered' },
  { sign: 'Letter B', category: 'Alphabet', mastery: 96, attempts: 32, status: 'Mastered' },
  { sign: 'Letter C', category: 'Alphabet', mastery: 94, attempts: 30, status: 'Mastered' },
  { sign: 'Number 1', category: 'Numbers', mastery: 95, attempts: 26, status: 'Mastered' },
  { sign: 'Number 2', category: 'Numbers', mastery: 92, attempts: 24, status: 'Mastered' },
  { sign: 'Number 3', category: 'Numbers', mastery: 89, attempts: 22, status: 'Good' },
  { sign: 'Letter F', category: 'Alphabet', mastery: 88, attempts: 28, status: 'Good' },
  { sign: 'Letter D', category: 'Alphabet', mastery: 78, attempts: 32, status: 'Needs Practice' },
  { sign: 'Letter E', category: 'Alphabet', mastery: 74, attempts: 35, status: 'Needs Practice' },
  { sign: 'Letter R', category: 'Alphabet', mastery: 72, attempts: 38, status: 'Needs Practice' }
];
