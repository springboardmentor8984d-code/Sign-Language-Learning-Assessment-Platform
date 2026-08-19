import { 
  User, Course, Sign, AssessmentResult, PerformanceScoreBreakdown, 
  Certification, Notification, Recommendation, FeedbackItem 
} from '../types';
import { 
  dist3D, 
  analyzeHandGeometry, 
  NormalizedLandmark, 
  HandGeometryAnalysis 
} from './handDetector';

const API_BASE = '/api/v1';

// Initial seed courses
export const INITIAL_COURSES: Course[] = [
  {
    id: 1,
    title: 'Beginner ASL Alphabet & Numbers',
    slug: 'beginner-asl-alphabet',
    category: 'Beginner Sign Language',
    level: 'Beginner',
    estimated_hours: 4.5,
    icon: 'Hand',
    description: 'Master static hand shapes for the 26 ASL alphabet letters and basic numerals 1-10.',
    modules: [
      {
        id: 101,
        course_id: 1,
        title: 'Module 1: Foundational Letters A - D',
        order_index: 0,
        lessons: [
          {
            id: 201,
            module_id: 101,
            title: 'Lesson 1.1: Static Vowels & Initial Consonants',
            duration_minutes: 15,
            order_index: 0,
            signs: [
              {
                id: 1,
                name: "Sign 'A'",
                category: "Alphabet",
                description: "Form a solid closed fist with your thumb resting upright against the outer edge of your curled index finger.",
                hand_shape_guide: "Closed fist with vertical thumb resting on outer index side.",
                motion_guide: "Static hold with zero lateral movement.",
                position_guide: "Centered at mid-chest height, 10 inches in front of torso.",
                timing_guide: "Hold steady for 2.0 seconds.",
                difficulty: "Beginner",
                order_index: 0
              },
              {
                id: 2,
                name: "Sign 'B'",
                category: "Alphabet",
                description: "Hold your four fingers straight up tightly together, with your thumb neatly folded across your palm.",
                hand_shape_guide: "Flat palm with four extended fingers and tucked thumb.",
                motion_guide: "Static upright posture.",
                position_guide: "Mid-chest level, palm facing outward.",
                timing_guide: "Hold steady for 2.0 seconds.",
                difficulty: "Beginner",
                order_index: 1
              },
              {
                id: 3,
                name: "Sign 'C'",
                category: "Alphabet",
                description: "Curve all four fingers and thumb into an arc, creating an open 'C' shape facing sideways.",
                hand_shape_guide: "Curved cup shape with thumb and fingers forming an open curve.",
                motion_guide: "Hold steady in space.",
                position_guide: "Chest level, oriented toward conversational partner.",
                timing_guide: "Hold steady for 2.0 seconds.",
                difficulty: "Beginner",
                order_index: 2
              },
              {
                id: 4,
                name: "Sign 'D'",
                category: "Alphabet",
                description: "Point your index finger straight up while your middle, ring, and pinky fingers touch your thumb to form a circle.",
                hand_shape_guide: "Index extended straight up, remaining fingers touch thumb tip.",
                motion_guide: "Static hold.",
                position_guide: "Upper chest level.",
                timing_guide: "Hold steady for 2.0 seconds.",
                difficulty: "Beginner",
                order_index: 3
              }
            ]
          }
        ]
      }
    ]
  },
  {
    id: 2,
    title: 'Everyday Communication & Greetings',
    slug: 'everyday-communication',
    category: 'Everyday Communication',
    level: 'Beginner',
    estimated_hours: 5.0,
    icon: 'MessageSquare',
    description: 'Learn essential conversational signs: Hello, Thank You, Please, Yes, No, and Help.',
    modules: [
      {
        id: 102,
        course_id: 2,
        title: 'Module 1: Essential Courtesy Signs',
        order_index: 0,
        lessons: [
          {
            id: 202,
            module_id: 102,
            title: 'Lesson 1.1: Common Conversational Greetings',
            duration_minutes: 20,
            order_index: 0,
            signs: [
              {
                id: 5,
                name: "Hello",
                category: "Greeting",
                description: "Open flat hand starts at temple and makes a fluid outward salute motion.",
                hand_shape_guide: "Open flat hand, fingers together.",
                motion_guide: "Smooth diagonal salute from forehead outward.",
                position_guide: "Starts at temple, finishes 6 inches outward.",
                timing_guide: "1.5 second smooth arc.",
                difficulty: "Beginner",
                order_index: 0
              },
              {
                id: 6,
                name: "Thank You",
                category: "Courtesy",
                description: "Fingertips of flat hand touch your chin, then extend forward and slightly downward.",
                hand_shape_guide: "Flat open hand.",
                motion_guide: "Forward projection arc from chin.",
                position_guide: "Chin to upper chest space.",
                timing_guide: "1.5 second forward movement.",
                difficulty: "Beginner",
                order_index: 1
              },
              {
                id: 7,
                name: "Please",
                category: "Courtesy",
                description: "Flat open hand rubs in a gentle circular clockwise motion against your upper chest.",
                hand_shape_guide: "Flat open palm against chest.",
                motion_guide: "2 clockwise circular rubs.",
                position_guide: "Centered over sternum.",
                timing_guide: "2.0 second circular cadence.",
                difficulty: "Beginner",
                order_index: 2
              },
              {
                id: 8,
                name: "Yes",
                category: "Affirmation",
                description: "Closed fist nods up and down pivoting purely at the wrist, mimicking a head nod.",
                hand_shape_guide: "Closed fist (Sign S shape).",
                motion_guide: "Two vertical wrist dips.",
                position_guide: "Upper chest level.",
                timing_guide: "1.5 second double-dip.",
                difficulty: "Beginner",
                order_index: 3
              }
            ]
          }
        ]
      }
    ]
  },
  {
    id: 3,
    title: 'Intermediate Conversational Flow',
    slug: 'intermediate-conversational',
    category: 'Intermediate Sign Language',
    level: 'Intermediate',
    estimated_hours: 6.0,
    icon: 'Users',
    description: 'Connect dynamic expressions, spatial referencing, question signs, and two-handed interaction phrases.',
    modules: [
      {
        id: 103,
        course_id: 3,
        title: 'Module 1: Question Signs & Interrogatives',
        order_index: 0,
        lessons: [
          {
            id: 203,
            module_id: 103,
            title: 'Lesson 1.1: Core WH-Question Forms',
            duration_minutes: 25,
            order_index: 0,
            signs: [
              {
                id: 9,
                name: "Where",
                category: "Questions",
                description: "Hold your index finger upright in front of your chest and shake it gently side-to-side with furrowed eyebrows.",
                hand_shape_guide: "Index finger extended upright, other fingers closed.",
                motion_guide: "Pivot hand side-to-side 2-3 times with smooth wrist movement.",
                position_guide: "Chest height, centered.",
                timing_guide: "1.5 second side-to-side oscillation.",
                difficulty: "Intermediate",
                order_index: 0
              },
              {
                id: 10,
                name: "What",
                category: "Questions",
                description: "Both open hands held palm up at waist-to-chest level, shaking gently back and forth laterally.",
                hand_shape_guide: "Open flat palms facing upward, fingers relaxed.",
                motion_guide: "Simultaneous side-to-side oscillation of both hands.",
                position_guide: "Lower chest level, shoulder-width apart.",
                timing_guide: "2.0 second dual-hand motion.",
                difficulty: "Intermediate",
                order_index: 1
              },
              {
                id: 11,
                name: "Why",
                category: "Questions",
                description: "Touch your forehead near your temple with your dominant hand fingertips, then pull downward into a 'Y' handshape.",
                hand_shape_guide: "Starts flat touching temple, transitions to 'Y' handshape (thumb and pinky extended).",
                motion_guide: "Downward transition away from face into 'Y' hold.",
                position_guide: "Temple to upper chest.",
                timing_guide: "1.5 second fluid draw.",
                difficulty: "Intermediate",
                order_index: 2
              },
              {
                id: 12,
                name: "How",
                category: "Questions",
                description: "Both curved hands with knuckles touching back-to-back roll forward and turn palms upward.",
                hand_shape_guide: "Curved cup hands with bent knuckles touching.",
                motion_guide: "Forward rotating roll opening palms skyward.",
                position_guide: "Mid-torso level.",
                timing_guide: "1.8 second rotating roll.",
                difficulty: "Intermediate",
                order_index: 3
              }
            ]
          },
          {
            id: 204,
            module_id: 103,
            title: 'Lesson 1.2: Emotional Expressions & Understanding',
            duration_minutes: 20,
            order_index: 1,
            signs: [
              {
                id: 13,
                name: "Happy",
                category: "Emotions",
                description: "Open flat hands brush upward against your chest with a light lifting cadence twice.",
                hand_shape_guide: "Open flat palms facing body.",
                motion_guide: "Double upward brushing sweeps over chest.",
                position_guide: "Sternum to collarbone area.",
                timing_guide: "1.5 second upward rhythm.",
                difficulty: "Intermediate",
                order_index: 0
              },
              {
                id: 14,
                name: "Understand",
                category: "Cognitive",
                description: "Closed fist held near the temple suddenly flicks the index finger upward like a light bulb popping on.",
                hand_shape_guide: "Fist with thumb in front, flicking index finger upright.",
                motion_guide: "Quick, crisp upward snap of index finger.",
                position_guide: "Near eyebrow / temple.",
                timing_guide: "1.0 second decisive snap.",
                difficulty: "Intermediate",
                order_index: 1
              }
            ]
          }
        ]
      },
      {
        id: 104,
        course_id: 3,
        title: 'Module 2: Relationships & Social Interaction',
        order_index: 1,
        lessons: [
          {
            id: 205,
            module_id: 104,
            title: 'Lesson 2.1: Interpersonal Connection Signs',
            duration_minutes: 20,
            order_index: 0,
            signs: [
              {
                id: 15,
                name: "Friend",
                category: "Social",
                description: "Hook your index fingers together (one over the other), then reverse the clasp.",
                hand_shape_guide: "Both hands in 'X' shape (hooked index fingers).",
                motion_guide: "Interlock right over left, then flip left over right.",
                position_guide: "Mid-chest level in front of body.",
                timing_guide: "2.0 second interlocked flip.",
                difficulty: "Intermediate",
                order_index: 0
              },
              {
                id: 16,
                name: "Together",
                category: "Social",
                description: "Both hands in 'A' fist shape with thumbs touching, moving smoothly together in a horizontal circle.",
                hand_shape_guide: "Both hands in 'A' fists, palms facing each other with thumbs alongside.",
                motion_guide: "Horizontal circular loop moving outward and back in unison.",
                position_guide: "Centered at lower chest.",
                timing_guide: "2.0 second circular sweep.",
                difficulty: "Intermediate",
                order_index: 1
              }
            ]
          }
        ]
      }
    ]
  },
  {
    id: 4,
    title: 'Educational & Classroom Vocabulary',
    slug: 'educational-vocabulary',
    category: 'Educational Vocabulary',
    level: 'Intermediate',
    estimated_hours: 5.5,
    icon: 'GraduationCap',
    description: 'Specialized signs for academic environments, instructions, learning concepts, and subjects.',
    modules: [
      {
        id: 105,
        course_id: 4,
        title: 'Module 1: Academic Actions & Learning Tools',
        order_index: 0,
        lessons: [
          {
            id: 206,
            module_id: 105,
            title: 'Lesson 1.1: Study & Instruction Fundamentals',
            duration_minutes: 20,
            order_index: 0,
            signs: [
              {
                id: 17,
                name: "Learn",
                category: "Education",
                description: "Non-dominant flat palm acts as a page; dominant hand lifts imaginary knowledge from the palm and places it into forehead.",
                hand_shape_guide: "Flat non-dominant base, dominant hand closes from flat to pinched O at forehead.",
                motion_guide: "Scoop upward from palm to center of forehead.",
                position_guide: "Base palm at chest level up to forehead.",
                timing_guide: "1.8 second lifting motion.",
                difficulty: "Intermediate",
                order_index: 0
              },
              {
                id: 18,
                name: "Practice",
                category: "Education",
                description: "Non-dominant index finger points horizontally; dominant 'A' fist rubs back and forth along the top of the index finger.",
                hand_shape_guide: "Non-dominant '1' pointing right, dominant 'A' fist with palm down.",
                motion_guide: "Back-and-forth friction slide across index edge.",
                position_guide: "Mid-chest level.",
                timing_guide: "2.0 second rhythmic slide.",
                difficulty: "Intermediate",
                order_index: 1
              },
              {
                id: 19,
                name: "Book",
                category: "Education",
                description: "Both flat palms pressed together edge-to-edge open outward like opening a book.",
                hand_shape_guide: "Flat hands together, thumbs parallel.",
                motion_guide: "Hinged opening motion keeping pinky edges close.",
                position_guide: "Chest height.",
                timing_guide: "1.5 second smooth opening.",
                difficulty: "Intermediate",
                order_index: 2
              }
            ]
          }
        ]
      }
    ]
  },
  {
    id: 5,
    title: 'Professional Workplace Communication',
    slug: 'professional-communication',
    category: 'Professional Communication',
    level: 'Advanced',
    estimated_hours: 7.0,
    icon: 'Briefcase',
    description: 'Corporate dialogue, meeting terminology, collaboration, scheduling, and presentations.',
    modules: [
      {
        id: 106,
        course_id: 5,
        title: 'Module 1: Workplace Operations & Meetings',
        order_index: 0,
        lessons: [
          {
            id: 207,
            module_id: 106,
            title: 'Lesson 1.1: Collaboration & Meetings',
            duration_minutes: 25,
            order_index: 0,
            signs: [
              {
                id: 20,
                name: "Work",
                category: "Professional",
                description: "Dominant 'S' fist taps the back of non-dominant 'S' wrist twice firmly.",
                hand_shape_guide: "Both hands in solid 'S' closed fists.",
                motion_guide: "Two crisp downward taps on base wrist.",
                position_guide: "Lower chest level.",
                timing_guide: "1.5 second double tap.",
                difficulty: "Advanced",
                order_index: 0
              },
              {
                id: 21,
                name: "Meeting",
                category: "Professional",
                description: "Both open 5 hands facing each other close into flattened O-shapes meeting together in the center.",
                hand_shape_guide: "Open 5 hands converging into flattened O shapes.",
                motion_guide: "Horizontal convergence from outside inwards.",
                position_guide: "Chest level.",
                timing_guide: "1.8 second convergence.",
                difficulty: "Advanced",
                order_index: 1
              }
            ]
          }
        ]
      }
    ]
  },
  {
    id: 6,
    title: 'Advanced Dynamic Syntax & Idioms',
    slug: 'advanced-syntax-idioms',
    category: 'Advanced Sign Language',
    level: 'Advanced',
    estimated_hours: 8.0,
    icon: 'Sparkles',
    description: 'Complex grammatical structures, directional verbs, facial inflection alignment, and fluent storytelling.',
    modules: [
      {
        id: 107,
        course_id: 6,
        title: 'Module 1: Directional Syntax & Expressive Flow',
        order_index: 0,
        lessons: [
          {
            id: 208,
            module_id: 107,
            title: 'Lesson 1.1: Directional Verbs & Classifiers',
            duration_minutes: 30,
            order_index: 0,
            signs: [
              {
                id: 22,
                name: "Help",
                category: "Directional",
                description: "Dominant 'A' fist rests on flat non-dominant palm, lifting forward and upward toward the recipient.",
                hand_shape_guide: "Dominant 'A' fist resting upright on flat base palm.",
                motion_guide: "Upward and forward directional projection.",
                position_guide: "Waist to chest level.",
                timing_guide: "1.8 second smooth upward arc.",
                difficulty: "Advanced",
                order_index: 0
              },
              {
                id: 23,
                name: "Inspire",
                category: "Expression",
                description: "Flattened O-hands at chest level blossom open upward into vibrant open 5 hands with lifting facial expression.",
                hand_shape_guide: "Starts in flattened O near ribs, explodes into open 5 at shoulders.",
                motion_guide: "Dual upward blossoming expansion.",
                position_guide: "Ribs to shoulder space.",
                timing_guide: "2.0 second expansive motion.",
                difficulty: "Advanced",
                order_index: 1
              }
            ]
          }
        ]
      }
    ]
  }
];

export const INITIAL_NOTIFICATIONS: Notification[] = [
  // Learner Notifications
  {
    id: 101,
    title: "Daily Practice Reminder",
    message: "Keep your 5-day streak alive! 10 minutes of ASL alphabet practice scheduled for today.",
    type: "PRACTICE_REMINDER",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
    target_role: 'Learner',
    action_link: 'practice',
    action_label: 'Start Practice Studio'
  },
  {
    id: 102,
    title: "New Alphabet Chapter Unlocked: Letters N–Z",
    message: "You've successfully mastered Letters A–M with 88% average accuracy! Chapter 2 is ready.",
    type: "COURSE_COMPLETION",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
    target_role: 'Learner',
    action_link: 'courses',
    action_label: 'Explore Courses & Signs'
  },
  {
    id: 103,
    title: "Assessment Milestone: 94% on Sign 'A'",
    message: "Hand shape accuracy reached 94% in your recent session with perfect thumb tucking.",
    type: "ACHIEVEMENT",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 360).toISOString(),
    target_role: 'Learner',
    action_link: 'reports',
    action_label: 'View Performance Breakdown'
  },
  {
    id: 104,
    title: "Instructor Feedback on Alphabet Assignment",
    message: "Prof. David Vance approved your submission with personalized notes on wrist angle.",
    type: "ASSESSMENT_ALERT",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 600).toISOString(),
    target_role: 'Learner',
    action_link: 'reports',
    action_label: 'View Graded Reports'
  },

  // Instructor Notifications
  {
    id: 201,
    title: "3 New Student Submissions for Review",
    message: "Chloe Patel and Liam Vance submitted 'ASL Alphabet Foundations' for evaluation.",
    type: "STUDENT_SUBMISSION",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
    target_role: 'Instructor',
    action_link: 'instructor',
    action_label: 'Review Submissions'
  },
  {
    id: 202,
    title: "Cohort Alert: Finger Crossover Pattern",
    message: "4 students showed rotational drift on Letter 'R'. Automated practice drills recommended.",
    type: "ACCURACY_WARNING",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 95).toISOString(),
    target_role: 'Instructor',
    action_link: 'instructor',
    action_label: 'View Cohort Analytics'
  },
  {
    id: 203,
    title: "Certification Exam Signoff Required",
    message: "Marcus Chen completed the Level 1 Beginner Exam with a 94.2% score. Pending signoff.",
    type: "COURSE_COMPLETION",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 240).toISOString(),
    target_role: 'Instructor',
    action_link: 'certifications',
    action_label: 'Verify Certificate'
  },
  {
    id: 204,
    title: "Curriculum Sync Successful",
    message: "Updated ASL fingerspelling benchmarks published to all enrolled beginner cohorts.",
    type: "ANNOUNCEMENT",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 720).toISOString(),
    target_role: 'Instructor',
    action_link: 'instructor',
    action_label: 'View Curriculum'
  },

  // Accessibility Trainer Notifications
  {
    id: 301,
    title: "Practice Profile Updated: Smooth Motion",
    message: "Liam Vance's hold time set to 1.5s with gentle motion smoothing.",
    type: "ADAPTATION_ALERT",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 20).toISOString(),
    target_role: 'Accessibility Trainer',
    action_link: 'trainer',
    action_label: 'View Practice Profiles'
  },
  {
    id: 302,
    title: "Adaptive Assignment Submission Ready",
    message: "Marcus Chen submitted Single-Hand Finger Drills with an 88% AI score.",
    type: "STUDENT_SUBMISSION",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 80).toISOString(),
    target_role: 'Accessibility Trainer',
    action_link: 'trainer',
    action_label: 'Grade Submission'
  },
  {
    id: 303,
    title: "1:1 Live Coaching Session in 45 min",
    message: "Scheduled coaching session with Liam Vance on 'Custom Hold Timing & Wrist Alignment'.",
    type: "COACHING_REQUEST",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
    target_role: 'Accessibility Trainer',
    action_link: 'trainer',
    action_label: 'Start Live Coaching'
  },
  {
    id: 304,
    title: "Cohort Sign Mastery Up +14%",
    message: "Gentle Pace cohort reached 86% average accuracy on numbers 1–10.",
    type: "ACHIEVEMENT",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 450).toISOString(),
    target_role: 'Accessibility Trainer',
    action_link: 'trainer',
    action_label: 'View Mastery Heatmap'
  },

  // Administrator Notifications
  {
    id: 401,
    title: "AI Vision Engine Integrity: Optimal (99.8%)",
    message: "MediaPipe landmark pipeline processed 1,420 real-time inference frames with <18ms latency.",
    type: "SYSTEM_AUDIT",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 10).toISOString(),
    target_role: 'Administrator',
    action_link: 'admin',
    action_label: 'View System Audit'
  },
  {
    id: 402,
    title: "New Faculty Member Registered",
    message: "Prof. Sarah Jenkins registered as Instructor in Department of Deaf Studies.",
    type: "USER_REGISTRATION",
    is_read: false,
    created_at: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
    target_role: 'Administrator',
    action_link: 'admin',
    action_label: 'Manage Users'
  },
  {
    id: 403,
    title: "Certificate Verification Hash Generated",
    message: "SHA-256 immutable verification record created for SLLAP-2026-ASL-88429.",
    type: "SECURITY_EVENT",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 300).toISOString(),
    target_role: 'Administrator',
    action_link: 'admin',
    action_label: 'View Cert Audit'
  },
  {
    id: 404,
    title: "Platform Privacy Sandbox Verified",
    message: "Zero raw video retention verified. All skeletal landmark tokens encrypted in transit.",
    type: "ANNOUNCEMENT",
    is_read: true,
    created_at: new Date(Date.now() - 1000 * 60 * 800).toISOString(),
    target_role: 'Administrator',
    action_link: 'admin',
    action_label: 'View Compliance Logs'
  }
];

export const INITIAL_RECOMMENDATIONS: Recommendation[] = [
  {
    id: 1,
    title: "Reinforce Sign 'B' Flat Palm",
    reason: "Thumb positioning was slightly flared in your last trial. Practice tucking your thumb firmly against the palm.",
    target_type: "SIGN",
    target_id: 2,
    priority: 1
  },
  {
    id: 2,
    title: "Complete Everyday Greetings Lesson",
    reason: "Expand conversational fluency with standard courtesy signs.",
    target_type: "LESSON",
    target_id: 202,
    priority: 2
  }
];

export const INITIAL_CERTIFICATIONS: Certification[] = [
  {
    id: 1,
    title: "Level 1: Beginner ASL Articulation Certificate",
    level: "Beginner",
    certificate_number: "SLLAP-2026-ASL-88429",
    final_score: 89.4,
    status: "ACTIVE",
    issue_date: "2026-08-10T14:30:00Z",
    verified_by: "SLLAP AI Assessment Board & Accessibility Council",
    verification_hash: "SHA256:7f83b1657ff1fc53b92dc18148a1d65dfc2d4b1fa3d677284addd200126d9069"
  }
];

// Classifies current hand gesture against known ASL alphabet and phrases
export function classifyHandGesture(landmarks: NormalizedLandmark[]): {
  predictedSign: string;
  confidence: number;
  allMatches: { sign: string; score: number }[];
  analysis: HandGeometryAnalysis;
} {
  const analysis = analyzeHandGeometry(landmarks);
  const { thumb, index, middle, ring, pinky, openFingerCount, curledFingerCount, palmScale } = analysis;
  const wrist = landmarks[0];

  const scores: { sign: string; score: number }[] = [];

  // Helper to score closeness
  const testSignA = () => {
    // Solid fist: 4 fingers curled, thumb upright alongside index
    let s = 96;
    if (openFingerCount > 0) s -= openFingerCount * 28;
    if (!thumb.isUpright && thumb.isExtended) s -= 15;
    return Math.max(10, Math.min(99, s));
  };

  const testSignB = () => {
    // 4 fingers straight up together, thumb tucked across palm
    let s = 96;
    if (curledFingerCount > 0) s -= curledFingerCount * 28;
    if (thumb.isExtended && thumb.distanceToIndexMcp > palmScale * 0.7) s -= 15;
    return Math.max(10, Math.min(99, s));
  };

  const testSignC = () => {
    // All fingers curved like open C
    let s = 95;
    if (openFingerCount === 4 && index.straightnessRatio > 0.82) s -= 45; // Flat hand
    if (curledFingerCount === 4) s -= 50; // Fist
    if (index.isCupped && middle.isCupped) s = 96;
    return Math.max(10, Math.min(99, s));
  };

  const testSignD = () => {
    // Index extended, middle/ring/pinky curled touching thumb
    let s = 96;
    if (!index.isExtended) s -= 50;
    if (middle.isExtended) s -= 25;
    if (ring.isExtended) s -= 25;
    if (pinky.isExtended) s -= 25;
    return Math.max(10, Math.min(99, s));
  };

  const testHello = () => {
    // Open flat hand
    let s = 95;
    if (curledFingerCount > 1) s -= curledFingerCount * 25;
    return Math.max(10, Math.min(99, s));
  };

  const testYes = () => {
    // Closed fist
    return testSignA();
  };

  const testWhere = () => {
    // Index extended upright
    return testSignD();
  };

  const testWhy = () => {
    // Y shape: Thumb & Pinky extended, middle 3 curled
    let s = 96;
    if (!thumb.isExtended) s -= 30;
    if (!pinky.isExtended) s -= 30;
    if (index.isExtended) s -= 30;
    if (middle.isExtended) s -= 30;
    return Math.max(10, Math.min(99, s));
  };

  scores.push({ sign: "Sign 'A'", score: testSignA() });
  scores.push({ sign: "Sign 'B'", score: testSignB() });
  scores.push({ sign: "Sign 'C'", score: testSignC() });
  scores.push({ sign: "Sign 'D'", score: testSignD() });
  scores.push({ sign: "Hello", score: testHello() });
  scores.push({ sign: "Thank You", score: testHello() });
  scores.push({ sign: "Please", score: testHello() });
  scores.push({ sign: "Yes", score: testYes() });
  scores.push({ sign: "Where", score: testWhere() });
  scores.push({ sign: "Why", score: testWhy() });

  scores.sort((a, b) => b.score - a.score);
  const topMatch = scores[0];

  return {
    predictedSign: topMatch.score >= 60 ? topMatch.sign : "Unknown Posture",
    confidence: topMatch.score,
    allMatches: scores,
    analysis
  };
}

// Evaluates gesture using normalized landmarks
export function evaluateLandmarksLocally(
  signName: string, 
  landmarks: { x: number; y: number; z?: number }[],
  durationSeconds: number = 2.0
): AssessmentResult {
  if (!landmarks || landmarks.length < 21) {
    return {
      sign_id: 1,
      sign_name: signName,
      predicted_sign: "No Hand Detected",
      predicted_confidence: 0,
      metrics: {
        hand_shape_accuracy: 0.0,
        motion_accuracy: 0.0,
        gesture_timing: 0.0,
        position_accuracy: 0.0,
        overall_sign_accuracy: 0.0
      },
      feedback: [{
        type: 'MISSING_COMPONENTS',
        severity: 'HIGH',
        message: 'No hand detected in the camera frame.',
        correction_suggestion: 'Please raise your hand clearly into the camera frame.'
      }],
      passed: false,
      timestamp: new Date().toISOString()
    };
  }

  const classification = classifyHandGesture(landmarks as NormalizedLandmark[]);
  const { analysis, predictedSign, confidence } = classification;
  const { thumb, index, middle, ring, pinky, openFingerCount, curledFingerCount, palmScale } = analysis;
  const wrist = landmarks[0];

  const feedback: FeedbackItem[] = [];
  let shapeScore = 95;
  const target = signName.trim().toUpperCase();

  // 1. SIGN 'A': Solid fist, 4 fingers curled, thumb resting upright along index
  if (target.includes("'A'") || target.includes("SIGN A") || target === "A") {
    if (openFingerCount > 0) {
      shapeScore = Math.max(10, 96 - (openFingerCount * 28));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: `${openFingerCount} finger(s) are open or extended instead of curled.`,
        correction_suggestion: 'Make a tight closed fist. Curl index, middle, ring, and pinky fingers into your palm with thumb resting upright on the outside.'
      });
    } else if (thumb.isExtended && !thumb.isUpright) {
      shapeScore -= 12;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'MEDIUM',
        message: 'Thumb is spread sideways away from fist.',
        correction_suggestion: 'Rest thumb upright against the outer edge of your curled index finger.'
      });
    } else {
      shapeScore = 96;
    }
  }

  // 2. SIGN 'B': 4 fingers straight up together, thumb folded flat across palm
  else if (target.includes("'B'") || target.includes("SIGN B") || target === "B") {
    if (curledFingerCount > 0) {
      shapeScore = Math.max(10, 96 - (curledFingerCount * 28));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: `${curledFingerCount} finger(s) are curled. Sign 'B' requires all 4 fingers held straight upright.`,
        correction_suggestion: 'Extend index, middle, ring, and pinky fingers straight up together and tuck thumb across palm.'
      });
    } else if (thumb.isExtended && thumb.distanceToIndexMcp > palmScale * 0.7) {
      shapeScore -= 12;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'MEDIUM',
        message: 'Thumb is sticking out sideways.',
        correction_suggestion: 'Fold your thumb flat across the lower palm.'
      });
    } else {
      shapeScore = 96;
    }
  }

  // 3. SIGN 'C': All fingers and thumb curved like the letter 'C' (arc shape)
  else if (target.includes("'C'") || target.includes("SIGN C") || target === "C") {
    if (curledFingerCount === 4) {
      // User is holding a fist (Sign A)
      shapeScore = 20;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is in a closed fist instead of forming a curved "C" shape.',
        correction_suggestion: 'Open your hand and curve all 4 fingers and thumb into a smooth semi-circle arc.'
      });
    } else if (openFingerCount === 4 && index.straightnessRatio > 0.80) {
      // User is holding a flat hand (Sign B / Hello)
      shapeScore = 30;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is held flat and straight rather than curved.',
        correction_suggestion: 'Bend the knuckles and joints to cup your hand like holding a small cup.'
      });
    } else if (index.isExtended && !middle.isExtended && !ring.isExtended && !pinky.isExtended) {
      // User is holding Sign D
      shapeScore = 20;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Only index finger is extended.',
        correction_suggestion: 'Curve all 4 fingers together with the thumb to make an open "C".'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 4. SIGN 'D': Index finger pointing straight up, thumb touching middle/ring/pinky tips
  else if (target.includes("'D'") || target.includes("SIGN D") || target === "D") {
    if (!index.isExtended) {
      shapeScore = 20;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Index finger must be pointed straight up.',
        correction_suggestion: 'Extend your index finger vertically upwards while curling the other 3 fingers.'
      });
    } else if (middle.isExtended || ring.isExtended || pinky.isExtended) {
      const extraCount = (middle.isExtended ? 1 : 0) + (ring.isExtended ? 1 : 0) + (pinky.isExtended ? 1 : 0);
      shapeScore = Math.max(15, 96 - (extraCount * 28));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: `${extraCount} other finger(s) are extended. Sign 'D' requires only index finger pointing up.`,
        correction_suggestion: 'Touch your thumb to your curled middle, ring, and pinky fingertips, keeping only index extended.'
      });
    } else {
      shapeScore = 96;
    }
  }

  // 5. HELLO: Open flat hand with fluid salute
  else if (target.includes("HELLO")) {
    if (curledFingerCount > 1) {
      shapeScore = Math.max(15, 95 - (curledFingerCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Fingers are curled or in a fist. "Hello" requires an open flat palm.',
        correction_suggestion: 'Open your palm fully with all 4 fingers held straight together near temple.'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 6. THANK YOU / PLEASE: Open flat palm
  else if (target.includes("THANK") || target.includes("PLEASE")) {
    if (curledFingerCount > 1) {
      shapeScore = Math.max(15, 95 - (curledFingerCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is closed or in a fist. This sign requires an open flat palm.',
        correction_suggestion: 'Keep a flat open hand with 4 fingers extended together.'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 7. YES: Closed fist nodding
  else if (target.includes("YES")) {
    if (openFingerCount > 0) {
      shapeScore = Math.max(15, 95 - (openFingerCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: `${openFingerCount} finger(s) are open. Sign "Yes" requires a closed fist.`,
        correction_suggestion: 'Make a closed fist and tilt gently at the wrist like nodding.'
      });
    } else {
      shapeScore = 96;
    }
  }

  // 8. WHERE: Index finger upright wagging
  else if (target.includes("WHERE")) {
    if (!index.isExtended) {
      shapeScore = 20;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Index finger must be extended upright.',
        correction_suggestion: 'Point index finger upright while curling middle, ring, and pinky into your palm.'
      });
    } else if (middle.isExtended || ring.isExtended || pinky.isExtended) {
      const extraCount = (middle.isExtended ? 1 : 0) + (ring.isExtended ? 1 : 0) + (pinky.isExtended ? 1 : 0);
      shapeScore = Math.max(15, 95 - (extraCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Multiple fingers are open. "Where" requires only index finger pointing up.',
        correction_suggestion: 'Curl your middle, ring, and pinky fingers into your palm.'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 9. WHAT: Both open flat hands
  else if (target.includes("WHAT")) {
    if (curledFingerCount > 1) {
      shapeScore = Math.max(20, 95 - (curledFingerCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is in a fist or closed posture. "What" requires open palms.',
        correction_suggestion: 'Hold open flat palms facing upward and relaxed.'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 10. WHY: 'Y' handshape (Thumb & Pinky extended, middle 3 curled)
  else if (target.includes("WHY")) {
    const isYHand = thumb.isExtended && pinky.isExtended && !index.isExtended && !middle.isExtended && !ring.isExtended;
    if (!isYHand) {
      if (curledFingerCount === 4) {
        shapeScore = 20;
        feedback.push({
          type: 'INCORRECT_HAND_SHAPE',
          severity: 'HIGH',
          message: 'Hand is in a closed fist.',
          correction_suggestion: 'Form a "Y" handshape by extending thumb and pinky outwards while keeping the middle 3 fingers curled.'
        });
      } else if (index.isExtended || middle.isExtended) {
        shapeScore = 25;
        feedback.push({
          type: 'INCORRECT_HAND_SHAPE',
          severity: 'HIGH',
          message: 'Index or middle fingers are open.',
          correction_suggestion: 'Curl index, middle, and ring fingers down. Extend only thumb and pinky ("Y" hand).'
        });
      } else {
        shapeScore = 30;
      }
    } else {
      shapeScore = 96;
    }
  }

  // 11. HOW: Cupped curved hands
  else if (target.includes("HOW")) {
    if (curledFingerCount === 4) {
      shapeScore = 25;
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is in a closed fist.',
        correction_suggestion: 'Curve both hands with bent knuckles touching.'
      });
    } else {
      shapeScore = 94;
    }
  }

  // 12. HAPPY: Open flat hands brushing chest
  else if (target.includes("HAPPY")) {
    if (curledFingerCount > 1) {
      shapeScore = Math.max(20, 95 - (curledFingerCount * 25));
      feedback.push({
        type: 'INCORRECT_HAND_SHAPE',
        severity: 'HIGH',
        message: 'Hand is in a fist or closed posture.',
        correction_suggestion: 'Open flat hands and brush upward against chest twice.'
      });
    } else {
      shapeScore = 95;
    }
  }

  // 13. GENERAL / OTHER SIGNS
  else {
    shapeScore = 88;
  }

  shapeScore = Math.max(10, Math.min(99, Math.round(shapeScore)));

  // Spatial location analysis
  const centerX = 0.5;
  const centerY = 0.5;
  const distFromCenter = Math.hypot(wrist.x - centerX, wrist.y - centerY);
  const positionScore = Math.max(40, Math.min(98, Math.round(100 - distFromCenter * 65)));

  if (positionScore < 60) {
    feedback.push({
      type: 'INCORRECT_POSITION',
      severity: 'LOW',
      message: 'Hand is positioned slightly towards the edge of the frame.',
      correction_suggestion: 'Center your hand directly in the camera frame.'
    });
  }

  // Timing analysis
  const timingScore = durationSeconds >= 1.2 ? 95.0 : Math.max(50, Math.round(durationSeconds * 65));
  if (durationSeconds < 1.2) {
    feedback.push({
      type: 'TIMING_ISSUES',
      severity: 'LOW',
      message: 'Sign hold duration was brief.',
      correction_suggestion: 'Hold your hand posture steadily for at least 1.5 to 2.0 seconds.'
    });
  }

  // Motion accuracy
  const motionScore = Math.round((shapeScore * 0.75) + (positionScore * 0.25));

  // Overall accuracy
  const overallAccuracy = Math.round(
    (shapeScore * 0.55) + (motionScore * 0.20) + (positionScore * 0.15) + (timingScore * 0.10)
  );

  const passed = overallAccuracy >= 70 && shapeScore >= 65;

  if (passed && feedback.length === 0) {
    feedback.push({
      type: 'PERFECT_EXECUTION',
      severity: 'LOW',
      message: `Excellent articulation for ${signName}! Your hand shape matches the target form accurately.`,
      correction_suggestion: 'Great consistency! Practice transitions to build fluid speed.'
    });
  }

  return {
    sign_id: 1,
    sign_name: signName,
    predicted_sign: predictedSign,
    predicted_confidence: confidence,
    metrics: {
      hand_shape_accuracy: shapeScore,
      motion_accuracy: motionScore,
      gesture_timing: Math.round(timingScore),
      position_accuracy: positionScore,
      overall_sign_accuracy: overallAccuracy
    },
    feedback,
    passed,
    timestamp: new Date().toISOString()
  };
}
