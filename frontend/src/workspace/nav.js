import {
  Award, BarChart3, BookOpenCheck, Briefcase, ClipboardCheck, ClipboardList, FilePenLine, FlaskConical, GraduationCap,
  LayoutDashboard, Library, Map, MessagesSquare, Presentation, Route, School, Settings, Sparkles, UserRoundCheck,
} from "lucide-react";

/** Items with a `page` work today. The others open a page that says what is planned. */
const SHARED = {
  dashboard: { path: "", label: "Dashboard", icon: LayoutDashboard, page: "Dashboard" },
  settings: { path: "settings", label: "Settings", icon: Settings, page: "SettingsPage" },
  research: { path: "research", label: "Research Hub", icon: FlaskConical, phase: 6, text: "Collect sources for a topic, compare them and keep the references.", points: ["Search and save sources", "Summaries linked to their source", "Export references"] },
};

export const ROLES = {
  student: {
    label: "Student",
    items: [
      SHARED.dashboard,
      { path: "knowledge", label: "AI Knowledge Workspace", icon: Sparkles, page: "AiWorkspace" },
      { path: "evidence", label: "Exam Evidence Map", icon: Map, page: "EvidenceMap" },
      { path: "classrooms", label: "My Classrooms", icon: School, phase: 6, text: "See your courses, their material and upcoming work.", points: ["Join a course", "Open material shared by faculty", "See deadlines"] },
      { path: "roadmap", label: "Learning Roadmap", icon: Route, page: "StudyPlan" },
      { path: "tutor", label: "AI Tutor", icon: MessagesSquare, phase: 3, text: "Learn a topic step by step, with explanations based on your own documents.", points: ["Questions and follow-ups", "Page references for each explanation", "Short study notes"] },
      { path: "assessments", label: "Assessments", icon: ClipboardCheck, phase: 3, text: "Practise with quizzes and MCQs created from your documents.", points: ["Choose topic and difficulty", "Explanations for each answer", "Saved results"] },
      { path: "revision", label: "Smart Revision", icon: BookOpenCheck, page: "Revision" },
      { path: "analytics", label: "Performance Analytics", icon: BarChart3, phase: 5, text: "Charts of your progress, based only on real assessment results.", points: ["Results over time", "Strong and weak topics", "What to revise next"] },
      SHARED.research,
      { path: "career", label: "Career and Placement", icon: Briefcase, text: "Prepare for interviews and compare your skills with a role.", points: ["Interview practice", "Skills for a chosen role"] },
      { path: "passport", label: "Competency Passport", icon: Award, text: "A record of your skills, with the evidence behind each one.", points: ["Skills backed by results", "A version you can share"] },
      SHARED.settings,
    ],
  },
  faculty: {
    label: "Faculty",
    items: [
      SHARED.dashboard,
      { path: "classrooms", label: "My Classrooms", icon: School, phase: 6, text: "Manage courses, students and shared material.", points: ["Create a course", "Invite students", "Share documents"] },
      { path: "teaching", label: "Teaching Studio", icon: Presentation, phase: 6, text: "Prepare lessons from your syllabus and notes.", points: ["Lecture plans", "Examples and activities", "Review before sharing"] },
      { path: "library", label: "Knowledge Library", icon: Library, page: "LibraryPage" },
      { path: "coverage", label: "Syllabus Coverage", icon: Map, page: "EvidenceMap" },
      { path: "question-papers", label: "Question Paper Studio", icon: FilePenLine, page: "QuestionPapers" },
      { path: "assignments", label: "Assignment Management", icon: ClipboardList, phase: 6, text: "Set assignments and follow submissions.", points: ["Create and schedule", "Collect submissions"] },
      { path: "evaluation", label: "Answer Evaluation", icon: GraduationCap, phase: 5, text: "Get suggested marks against a rubric. You approve every grade.", points: ["Rubric-based suggestions", "Reasons for each mark", "Faculty approval"] },
      { path: "analytics", label: "Classroom Analytics", icon: BarChart3, phase: 6, text: "See which topics a class finds difficult.", points: ["Results by topic", "Changes over time"] },
      { path: "interventions", label: "Student Interventions", icon: UserRoundCheck, phase: 6, text: "Find students who may need help, with the reasons shown.", points: ["Evidence for each suggestion", "Faculty decides what to do"] },
      SHARED.research,
      SHARED.settings,
    ],
  },
};

export const itemUrl = (role, item) => `/${role}${item.path && `/${item.path}`}`;
