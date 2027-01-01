import { BrainCircuit, BriefcaseBusiness, ClipboardList, Cpu, FolderGit2, HeartHandshake, UsersRound } from "lucide-react";

/** The rounds in the usual order of a campus placement. `ai` rounds need Gemini, and `resume` rounds also need a resume. */
export const KINDS = {
  aptitude: { title: "Aptitude test", icon: BrainCircuit, text: "15 quantitative, reasoning and verbal questions in 20 minutes." },
  assessment: { title: "Technical assessment", icon: ClipboardList, text: "Questions on your branch in 15 minutes, like a company's online test." },
  gd: { title: "Group discussion", icon: UsersRound, ai: true, text: "Discuss a topic with three AI students. You speak five times." },
  project: { title: "Project discussion", icon: FolderGit2, ai: true, resume: true, text: "Explain and defend the projects on your resume." },
  technical: { title: "Technical round", icon: Cpu, ai: true, resume: true, text: "An AI interviewer asks about your skills and core subjects." },
  managerial: { title: "Managerial round", icon: BriefcaseBusiness, ai: true, resume: true, text: "Situations about teamwork, ownership, deadlines and conflict." },
  hr: { title: "HR round", icon: HeartHandshake, ai: true, resume: true, text: "Introduction, motivation, strengths and goals." },
};
export const scoreTone = (score) => (score >= 70 ? "success" : score >= 40 ? "warning" : "danger");
