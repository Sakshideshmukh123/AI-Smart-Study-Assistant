import { BarChart3, BookMarked, BriefcaseBusiness, ClipboardCheck, FileSearch, Flame, NotebookPen, PlayCircle, Sparkles } from "lucide-react";

/** Only features that work today. */
export const FEATURES = [
  { icon: BookMarked, title: "Engineering subjects", to: "/student/subjects", text: "Pick your branch and semester. Each subject comes with the units and topics of the Amravati University syllabus." },
  { icon: PlayCircle, title: "Video lectures", to: "/student/videos", text: "Watch free YouTube lectures inside the app, matched to your topics." },
  { icon: FileSearch, title: "Past papers", to: "/student/evidence", text: "See which topics your past papers ask, with the exact question, file and page." },
  { icon: ClipboardCheck, title: "Quizzes", to: "/student/assessments", text: "Practise with questions made from your own notes. Weak topics come first." },
  { icon: Sparkles, title: "Ask AI", to: "/student/ai-workspace", text: "Ask about your study material and check the source of every answer." },
  { icon: NotebookPen, title: "Notes", to: "/student/notes", text: "Write notes for each subject and export them as Markdown or PDF." },
  { icon: BarChart3, title: "Progress", to: "/student/analytics", text: "Follow your scores and find the topics that need more work." },
  { icon: BriefcaseBusiness, title: "Placement prep", to: "/student/placement", text: "Aptitude and technical tests, group discussion, and AI interviews based on your resume, with a full analysis." },
  { icon: Flame, title: "Streaks and rewards", to: "/student/rewards", text: "Study every day, earn points and collect badges." },
];

export const STEPS = [
  { title: "Add your subjects", text: "Choose your branch and select the subjects you study." },
  { title: "Upload your material", text: "Add notes and past papers as PDF, Word or text files." },
  { title: "See what matters", text: "Find the topics your past papers ask and your notes miss." },
  { title: "Practise and improve", text: "Take a quiz, review your mistakes and try again." },
];

export const FAQ = [
  { question: "Which engineering branches are included?", answer: "Computer Science, Computer Engineering, Data Science, AI and Data Science, IT, Electronics and Telecommunication, Electrical, Mechanical and Civil, with the common first year. Semesters I to VI are included, and I to V for Electrical. You can also create your own subject." },
  { question: "Which syllabus do the subjects follow?", answer: "The NEP syllabus that Sant Gadge Baba Amravati University publishes on its website. This app is independent and not run by the university. Topic names are shortened, and electives and labs are left out. You can edit the topics, or upload your own syllabus and use that instead." },
  { question: "Which files can I upload?", answer: "PDF, Word (DOCX) and plain text files. The limits are 10 MB and 300 pages with the default settings. Scanned documents are not supported yet." },
  { question: "How do the mock interviews work?", answer: "You upload your resume and choose a role. An AI interviewer, Google Gemini, asks one question at a time, and then scores your answers and shows what to improve. It reads your words only, so it cannot judge your voice or body language. The aptitude and technical tests work without AI." },
  { question: "How is my data protected?", answer: "The API links every document to its owner, and automated tests check that one user cannot open another user's files. This is an early version, so do not upload confidential documents to it. When you use a Gemini feature, text from your documents is sent to Google." },
];

export const NAV = [
  { label: "Features", hash: "#features" },
  { label: "Subjects", hash: "#subjects" },
  { label: "How It Works", hash: "#how-it-works" },
  { label: "FAQ", hash: "#faq" },
];
