import {
  BarChart3, BookOpenText, Building2, ChartNoAxesCombined, ClipboardCheck, FlaskConical, GraduationCap, Languages,
  Library, Presentation, Route, School, Accessibility, Users, Briefcase,
} from "lucide-react";

/**
 * Every feature has a status: "available", "partial" or "planned".
 * Change a status only when the feature really works in the product.
 */
export const CAPABILITIES = [
  { icon: Library, title: "AI Knowledge Workspace", status: "available", to: "/student/knowledge", text: "Keep course PDFs together and give the Study Agent a goal. It searches your files and shows each step it took." },
  { icon: Route, title: "Personalized Learning Roadmaps", status: "available", to: "/student/coach", text: "The Exam Coach plans your time from past papers, your notes and your quiz results." },
  { icon: Presentation, title: "Intelligent Teaching Studio", status: "partial", to: "/faculty/question-papers", text: "Draft balanced question papers from your syllabus. Lecture planning comes later." },
  { icon: ClipboardCheck, title: "Adaptive Assessments", status: "available", to: "/student/assessments", text: "Quizzes made from your own notes. Weak topics come first, and questions get harder as you improve." },
  { icon: ChartNoAxesCombined, title: "Classroom Intelligence", status: "planned", text: "See which topics a class finds difficult, based on real assessment results." },
  { icon: FlaskConical, title: "AI Research Companion", status: "planned", text: "Find, compare and summarise sources, with references you can check." },
  { icon: Languages, title: "Multilingual Learning", status: "planned", text: "Study the same material in the language you understand best." },
  { icon: BarChart3, title: "Competency Analytics", status: "partial", to: "/student/analytics", text: "Follow your quiz scores and your level in each topic. Wider skill records come later." },
];

export const STUDENT = [
  { title: "See what to study next, with proof", status: "available" },
  { title: "Learn from uploaded documents", status: "available" },
  { title: "Generate personalized study plans", status: "available" },
  { title: "Prepare for examinations and interviews", status: "partial", note: "Exam preparation works today." },
  { title: "Practice adaptive assessments", status: "available" },
  { title: "Identify weak concepts", status: "available" },
  { title: "Track learning progress", status: "available" },
];

export const FACULTY = [
  { title: "Find syllabus topics your papers never test", status: "available" },
  { title: "Create question papers", status: "available" },
  { title: "Generate lecture plans", status: "planned" },
  { title: "Manage assessments", status: "planned" },
  { title: "Evaluate student performance", status: "planned" },
  { title: "Identify classroom knowledge gaps", status: "planned" },
  { title: "Recommend personalized academic interventions", status: "planned" },
];

export const STEPS = [
  { title: "Upload Knowledge", status: "available", text: "Add syllabi, notes and past papers as PDFs." },
  { title: "AI Agents Analyze", status: "available", text: "The agent team links topics, questions and notes." },
  { title: "Personalized Learning", status: "available", text: "Get a checked plan that fits your time." },
  { title: "Intelligent Assessment", status: "available", text: "Test yourself on your own notes." },
  { title: "Performance Analysis", status: "available", text: "See which topics are strong or weak." },
  { title: "Continuous Improvement", status: "available", text: "Your scores change the next plan." },
];

/** The Exam Coach team. The ids match backend/app/agents/registry.py. */
export const TEAM = [
  { id: "supervisor", name: "Supervisor", text: "Decides which agent works next." },
  { id: "knowledge", name: "Knowledge Agent", text: "Links topics to questions and notes." },
  { id: "skill_gap", name: "Skill Gap Agent", text: "Ranks what needs work most." },
  { id: "planner", name: "Learning Planner", text: "Shares your time between topics." },
  { id: "reviewer", name: "Plan Reviewer", text: "Checks the plan and can send it back." },
  { id: "assessment", name: "Assessment Agent", text: "Makes a quiz from your notes." },
  { id: "tutor", name: "AI Tutor", text: "Explains a topic. Needs Gemini." },
];

export const PLANNED_AGENTS = [
  { name: "Evaluation Agent", text: "Marks written answers against a rubric.", phase: 5 },
  { name: "Revision Agent", text: "Reminds you to revise at the right time.", phase: 5 },
  { name: "Teaching Agent", text: "Helps faculty prepare lessons.", phase: 6 },
  { name: "Research Agent", text: "Collects and compares sources.", phase: 6 },
];

export const AUDIENCES = [
  { icon: Languages, title: "Multilingual learning", text: "Explanations in more than one language." },
  { icon: Accessibility, title: "Accessible education", text: "Keyboard use, clear contrast and reduced motion are built in today." },
  { icon: GraduationCap, title: "Different academic backgrounds", text: "Explanations that match what a student already knows." },
  { icon: Users, title: "Faculty collaboration", text: "Shared courses, papers and teaching material." },
  { icon: Building2, title: "Institution-level learning", text: "Departments, courses and roles in one place." },
  { icon: Briefcase, title: "Enterprise employee training", text: "The same tools for skills at work." },
];

export const FAQ = [
  { question: "What is ExamPrep AI?", answer: "A study and teaching assistant that works from your own course material. Today it links your syllabus, past papers and notes, builds study plans, makes quizzes from your notes and drafts question papers. Features marked Planned are not built yet." },
  { question: "How does the platform use AI agents?", answer: "The Exam Coach is a team of seven agents. A supervisor decides who works next, and a reviewer can send a weak plan back. Six of them follow clear rules, so every choice can be explained. The AI Tutor uses Google Gemini. A separate Study Agent chooses tools for a goal you type." },
  { question: "Can faculty members use the platform?", answer: "Yes. Faculty can store course files and draft question papers today. Classrooms, grading and class analytics are planned." },
  { question: "Which document formats are supported?", answer: "PDF files that contain selectable text, up to 10 MB and 300 pages with the default settings. Scanned documents are not supported yet." },
  { question: "How is student data protected?", answer: "The API links every document to its owner, and automated tests check that one user cannot open another user's files. This website is an early preview without sign-in, so do not upload confidential documents to it. When you use a Gemini feature, text from your documents is sent to Google." },
  { question: "Does the platform support multiple languages?", answer: "Not yet. The interface is in English, and multilingual learning is planned." },
];

export const NAV = [
  { label: "Home", hash: "#top" },
  { label: "Features", hash: "#features" },
  { label: "For Students", hash: "#students" },
  { label: "For Faculty", hash: "#faculty" },
  { label: "How It Works", hash: "#how-it-works" },
  { label: "About", hash: "#about" },
];
export const ICONS = { student: BookOpenText, faculty: School };
