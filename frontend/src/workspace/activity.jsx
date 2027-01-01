import { BookOpenCheck, Bot, BriefcaseBusiness, CalendarCheck, ClipboardCheck, FileCheck2, FilePlus2, Flag, NotebookPen, PlayCircle, ThumbsUp, Timer, Trophy } from "lucide-react";
import { Link } from "react-router";
import { formatMoment } from "../lib/dates";

/** `to` opens the item. Items without one have no page of their own. */
export const ACTIVITIES = {
  document_uploaded: { label: "Document uploaded", icon: FilePlus2, to: (id) => `/student/knowledge-library?document=${id}` },
  document_processed: { label: "Document processed", icon: FileCheck2, to: (id) => `/student/knowledge-library?document=${id}` },
  notes_generated: { label: "Notes generated", icon: Bot, to: (id) => `/student/notes?note=${id}` },
  note_saved: { label: "Note created", icon: NotebookPen, to: (id) => `/student/notes?note=${id}` },
  assessment_completed: { label: "Assessment completed", icon: ClipboardCheck, to: (id) => `/student/assessment-history?attempt=${id}` },
  session_completed: { label: "Study session completed", icon: Timer, to: () => "/student/focus-mode" },
  goal_created: { label: "Goal created", icon: Flag, to: () => "/student/goals" },
  goal_completed: { label: "Goal completed", icon: Trophy, to: () => "/student/goals" },
  task_completed: { label: "Task completed", icon: CalendarCheck, to: () => "/student/study-planner" },
  topic_completed: { label: "Topic completed", icon: BookOpenCheck },
  video_watched: { label: "Lecture watched", icon: PlayCircle },
  placement_completed: { label: "Placement round completed", icon: BriefcaseBusiness, to: (id) => `/student/placement?round=${id}` },
  recommendation_accepted: { label: "Recommendation accepted", icon: ThumbsUp },
};

export function ActivityList({ items, zone, timeOnly }) {
  return (
    <ul className="divide-y divide-line">
      {items.map((a) => {
        const { label, icon: Icon, to } = ACTIVITIES[a.activity_type];
        return (
          <li key={a.id} className="flex items-start gap-3 py-3 text-sm">
            <span className="rounded-lg bg-primary-soft p-2 text-primary"><Icon aria-hidden className="size-4" /></span>
            <div className="min-w-0 flex-1"><p className="text-muted">{label}</p>{a.title === null ? <p className="text-muted italic">Deleted item</p> : to ? <Link to={to(a.resource_id)} className="font-medium wrap-anywhere hover:text-primary hover:underline">{a.title}</Link> : <p className="font-medium wrap-anywhere">{a.title}</p>}</div>
            <time dateTime={a.created_at} className="shrink-0 text-muted">{formatMoment(a.created_at, zone, timeOnly ? { timeStyle: "short" } : { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })}</time>
          </li>
        );
      })}
    </ul>
  );
}
