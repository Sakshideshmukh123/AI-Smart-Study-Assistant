import { domAnimation, LazyMotion, MotionConfig } from "motion/react";
import { lazy, Suspense, useEffect } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { NotFound, Privacy, Start, Terms } from "./landing/InfoPages";
import Landing from "./landing/Landing";
import SignIn from "./landing/SignIn";
import SiteLayout from "./landing/SiteLayout";
import Gate from "./workspace/Gate";
import { pagesOf, ROLES } from "./workspace/nav";

const WorkspaceLayout = lazy(() => import("./workspace/WorkspaceLayout"));
const PAGES = {
  Dashboard: lazy(() => import("./workspace/pages/Dashboard")),
  StudentDashboard: lazy(() => import("./workspace/pages/StudentDashboard")),
  Videos: lazy(() => import("./workspace/pages/Videos")),
  Placement: lazy(() => import("./workspace/pages/Placement")),
  Rewards: lazy(() => import("./workspace/Rewards")),
  Subjects: lazy(() => import("./workspace/pages/Subjects")),
  KnowledgeLibrary: lazy(() => import("./workspace/pages/KnowledgeLibrary")),
  StudyWorkspace: lazy(() => import("./workspace/pages/StudyWorkspace")),
  AiWorkspace: lazy(() => import("./workspace/pages/AiWorkspace")),
  Notes: lazy(() => import("./workspace/pages/Notes")),
  Bookmarks: lazy(() => import("./workspace/pages/Bookmarks")),
  Goals: lazy(() => import("./workspace/pages/Goals")),
  Planner: lazy(() => import("./workspace/pages/Planner")),
  Focus: lazy(() => import("./workspace/pages/Focus")),
  Coach: lazy(() => import("./workspace/pages/Coach")),
  StudyPlan: lazy(() => import("./workspace/pages/StudyPlan")),
  Practice: lazy(() => import("./workspace/pages/Practice")),
  AssessmentHistory: lazy(() => import("./workspace/pages/AssessmentHistory")),
  EvidenceMap: lazy(() => import("./workspace/pages/EvidenceMap")),
  Revision: lazy(() => import("./workspace/pages/Revision")),
  Analytics: lazy(() => import("./workspace/pages/Analytics")),
  ActivityPage: lazy(() => import("./workspace/pages/ActivityPage")),
  LibraryPage: lazy(() => import("./workspace/pages/LibraryPage")),
  QuestionPapers: lazy(() => import("./workspace/pages/QuestionPapers")),
  SettingsPage: lazy(() => import("./workspace/pages/SettingsPage")),
};
/** Addresses from earlier versions. */
const MOVED = { "": "dashboard", knowledge: "ai-workspace" };

/** Go to the section in the address, or to the top of a new page. */
function ScrollToPlace() {
  const { pathname, hash, key } = useLocation();
  useEffect(() => {
    const target = hash && document.getElementById(hash.slice(1));
    if (target) target.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [pathname, hash, key]);
  return <Outlet />;
}

const workspaceRoutes = Object.keys(ROLES).map((role) => (
  <Route key={role} path={role} element={<Gate role={role}><Suspense fallback={null}><WorkspaceLayout role={role} /></Suspense></Gate>}>
    {role === "student" && Object.entries(MOVED).map(([from, to]) => <Route key={from} index={!from} path={from || undefined} element={<Navigate to={`/student/${to}`} replace />} />)}
    {pagesOf(role).map((item) => {
      const Page = PAGES[item.page];
      return <Route key={item.label} index={!item.path} path={item.path || undefined} element={<Page />} />;
    })}
  </Route>
));

export default function App() {
  return (
    <ThemeProvider>
      <LazyMotion features={domAnimation} strict>
        <MotionConfig reducedMotion="user">
          <ToastProvider>
            <Routes>
              <Route element={<ScrollToPlace />}>
                <Route element={<AuthProvider />}>
                  {workspaceRoutes}
                  <Route element={<SiteLayout />}>
                    <Route path="start" element={<Start />} />
                    <Route path="sign-in" element={<SignIn />} />
                  </Route>
                </Route>
                <Route element={<SiteLayout />}>
                  <Route index element={<Landing />} />
                  <Route path="privacy" element={<Privacy />} />
                  <Route path="terms" element={<Terms />} />
                  <Route path="*" element={<NotFound />} />
                </Route>
              </Route>
            </Routes>
          </ToastProvider>
        </MotionConfig>
      </LazyMotion>
    </ThemeProvider>
  );
}
