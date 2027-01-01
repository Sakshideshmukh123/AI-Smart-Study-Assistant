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
  { icon: Route, title: "Personalized Learning Roadmaps", status: "partial", to: "/student/roadmap", text: "Build a study plan from your exam date, free hours and topics. Plans that adapt to your results come later." },
  { icon: Presentation, title: "Intelligent Teaching Studio", status: "partial", to: "/faculty/question-papers", text: "Draft balanced question papers from your syllabus. Lecture planning comes later." },
  { icon: ClipboardCheck, title: "Adaptive Assessments", status: "planned", text: "Quizzes and MCQs made from your own material, with difficulty that follows your answers." },
  { icon: ChartNoAxesCombined, title: "Classroom Intelligence", status: "planned", text: "See which topics a class finds difficult, based on real assessment results." },
  { icon: FlaskConical, title: "AI Research Companion", status: "planned", text: "Find, compare and summarise sources, with references you can check." },
  { icon: Languages, title: "Multilingual Learning", status: "planned", text: "Study the same material in the language you understand best." },
  { icon: BarChart3, title: "Competency Analytics", status: "planned", text: "Follow skills over time, with the evidence behind every score." },
];

export const STUDENT = [
  { title: "See what to study next, with proof", status: "available" },
  { title: "Learn from uploaded documents", status: "available" },
  { title: "Generate personalized study plans", status: "available" },
  { title: "Prepare for examinations and interviews", status: "partial", note: "Exam preparation works today." },
  { title: "Practice adaptive assessments", status: "planned" },
  { title: "Identify weak concepts", status: "planned" },
  { title: "Track learning progress", status: "planned" },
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
  { title: "AI Agents Analyze", status: "available", text: "The Study Agent reads, searches and compares them." },
  { title: "Personalized Learning", status: "partial", text: "Get a study plan that fits your time." },
  { title: "Intelligent Assessment", status: "planned", text: "Test yourself on your own material." },
  { title: "Performance Analysis", status: "planned", text: "See what you know and what needs work." },
  { title: "Continuous Improvement", status: "planned", text: "Your plan changes as you improve." },
];

export const PLANNED_AGENTS = [
  { name: "Supervisor Agent", text: "Sends each request to the right specialist.", phase: 3 },
  { name: "Knowledge Agent", text: "Finds answers in your documents and cites the page.", phase: 3 },
  { name: "AI Tutor Agent", text: "Explains a topic step by step.", phase: 3 },
  { name: "Assessment Agent", text: "Writes quizzes and MCQs.", phase: 3 },
  { name: "Evaluation Agent", text: "Marks answers against a rubric.", phase: 5 },
  { name: "Skill Gap Agent", text: "Finds weak topics from your results.", phase: 5 },
  { name: "Learning Planner Agent", text: "Updates your plan as you progress.", phase: 5 },
  { name: "Revision Agent", text: "Chooses what to revise next.", phase: 5 },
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
  { question: "What is ExamPrep AI?", answer: "A study and teaching assistant that works from your own course material. Today it stores PDFs, analyses past papers, writes model answers and study plans, and drafts question papers. Features marked Planned are not built yet." },
  { question: "How does the platform use AI agents?", answer: "One agent works today: the Study Agent. You give it a goal, and it chooses from five tools, such as searching your notes or building a timetable. With Google Gemini connected, the model chooses the tools. Without it, fixed rules do. The specialised agents on this page are planned." },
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
