import {
  BarChart3, BookMarked, BriefcaseBusiness, ClipboardCheck, FilePenLine, FileSearch, LayoutDashboard, Library, Map, NotebookPen, PlayCircle, Settings, Sparkles,
} from "lucide-react";

/** Every item in `items` is in the menu. */
export const ROLES = {
  student: {
    label: "Student",
    items: [
      { path: "dashboard", label: "Dashboard", icon: LayoutDashboard, page: "StudentDashboard" },
      { path: "subjects", label: "Subjects", icon: BookMarked, page: "Subjects" },
      { path: "videos", label: "Video Lectures", icon: PlayCircle, page: "Videos" },
      { path: "knowledge-library", label: "Study Material", icon: Library, page: "KnowledgeLibrary" },
      { path: "ai-workspace", label: "Ask AI", icon: Sparkles, page: "StudyWorkspace" },
      { path: "notes", label: "Notes", icon: NotebookPen, page: "Notes" },
      { path: "assessments", label: "Quizzes", icon: ClipboardCheck, page: "Practice" },
      { path: "evidence", label: "Past Papers", icon: FileSearch, page: "EvidenceMap" },
      { path: "placement", label: "Placement Prep", icon: BriefcaseBusiness, page: "Placement" },
      { path: "analytics", label: "Progress", icon: BarChart3, page: "Analytics" },
      { path: "settings", label: "Settings", icon: Settings, page: "SettingsPage" },
    ],
    /**
     * Pages that are not in the menu. Quiz Results and Rewards are opened from other pages.
     * The others are switched off for now: nothing links to them, but their address still works.
     * To bring one back, move its line to `items` and give it an icon.
     */
    hidden: [
      { path: "assessment-history", label: "Quiz Results", page: "AssessmentHistory" },
      { path: "rewards", label: "Streaks and Rewards", page: "Rewards" },
      { path: "goals", label: "Learning Goals", page: "Goals" },
      { path: "study-planner", label: "Study Planner", page: "Planner" },
      { path: "focus-mode", label: "Focus Mode", page: "Focus" },
      { path: "bookmarks", label: "Bookmarks", page: "Bookmarks" },
      { path: "activity", label: "Activity Timeline", page: "ActivityPage" },
      { path: "agent", label: "Study Agent", page: "AiWorkspace" },
      { path: "coach", label: "Exam Coach", page: "Coach" },
      { path: "roadmap", label: "Learning Roadmap", page: "StudyPlan" },
      { path: "revision", label: "Smart Revision", page: "Revision" },
    ],
  },
  faculty: {
    label: "Faculty",
    items: [
      { path: "", label: "Dashboard", icon: LayoutDashboard, page: "Dashboard" },
      { path: "library", label: "Knowledge Library", icon: Library, page: "LibraryPage" },
      { path: "coverage", label: "Syllabus Coverage", icon: Map, page: "EvidenceMap" },
      { path: "question-papers", label: "Question Paper Studio", icon: FilePenLine, page: "QuestionPapers" },
      { path: "settings", label: "Settings", icon: Settings, page: "SettingsPage" },
    ],
    hidden: [],
  },
};

export const pagesOf = (role) => [...ROLES[role].items, ...ROLES[role].hidden];
export const itemUrl = (role, item) => `/${role}${item.path && `/${item.path}`}`;
