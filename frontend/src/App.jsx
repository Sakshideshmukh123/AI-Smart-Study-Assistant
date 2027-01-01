import { domAnimation, LazyMotion, MotionConfig } from "motion/react";
import { lazy, Suspense, useEffect } from "react";
import { Outlet, Route, Routes, useLocation } from "react-router";
import { PREVIEW_ENABLED } from "./brand";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { NotFound, PreviewClosed, Privacy, SignIn, Start, Terms } from "./landing/InfoPages";
import Landing from "./landing/Landing";
import SiteLayout from "./landing/SiteLayout";
import { ROLES } from "./workspace/nav";

const WorkspaceLayout = lazy(() => import("./workspace/WorkspaceLayout"));
const PlannedPage = lazy(() => import("./workspace/pages/PlannedPage"));
const PAGES = {
  Dashboard: lazy(() => import("./workspace/pages/Dashboard")),
  AiWorkspace: lazy(() => import("./workspace/pages/AiWorkspace")),
  Coach: lazy(() => import("./workspace/pages/Coach")),
  Practice: lazy(() => import("./workspace/pages/Practice")),
  ProgressPage: lazy(() => import("./workspace/pages/ProgressPage")),
  EvidenceMap: lazy(() => import("./workspace/pages/EvidenceMap")),
  StudyPlan: lazy(() => import("./workspace/pages/StudyPlan")),
  Revision: lazy(() => import("./workspace/pages/Revision")),
  LibraryPage: lazy(() => import("./workspace/pages/LibraryPage")),
  QuestionPapers: lazy(() => import("./workspace/pages/QuestionPapers")),
  SettingsPage: lazy(() => import("./workspace/pages/SettingsPage")),
};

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

const workspaceRoutes = Object.entries(ROLES).map(([role, { items }]) => (
  <Route key={role} path={role} element={<Suspense fallback={null}><WorkspaceLayout role={role} /></Suspense>}>
    {items.map((item) => {
      const Page = PAGES[item.page];
      return <Route key={item.label} index={!item.path} path={item.path || undefined} element={Page ? <Page /> : <PlannedPage item={item} />} />;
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
                {PREVIEW_ENABLED && workspaceRoutes}
                <Route element={<SiteLayout />}>
                  <Route index element={<Landing />} />
                  <Route path="start" element={PREVIEW_ENABLED ? <Start /> : <PreviewClosed />} />
                  <Route path="sign-in" element={<SignIn />} />
                  <Route path="privacy" element={<Privacy />} />
                  <Route path="terms" element={<Terms />} />
                  {!PREVIEW_ENABLED && Object.keys(ROLES).map((role) => <Route key={role} path={`${role}/*`} element={<PreviewClosed />} />)}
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
