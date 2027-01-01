import { ChevronRight, FileText, LogIn, LogOut, Menu, PanelLeftClose, PanelLeftOpen, Search, Settings } from "lucide-react";
import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { BRAND } from "../brand";
import { Logo } from "../components/Logo";
import { Avatar, Button, Dropdown, LoadingBlock, Modal, SearchBar, ThemeToggle, Tooltip } from "../components/ui";
import { isPreview, useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { itemUrl, pagesOf, ROLES } from "./nav";
import { StreakChip } from "./Rewards";
import { useWorkspace, WorkspaceProvider } from "./WorkspaceContext";

function SidebarNav({ role, collapsed, onNavigate }) {
  return (
    <nav aria-label="Workspace">
      <ul className="space-y-0.5">
        {ROLES[role].items.map((item) => {
          const link = (
            <NavLink
              to={itemUrl(role, item)}
              end
              onClick={onNavigate}
              aria-label={collapsed ? item.label : undefined}
              className={({ isActive }) =>
                `flex min-h-11 w-full items-center gap-3 rounded-lg px-3 text-sm font-medium ${collapsed ? "justify-center" : ""} ${isActive ? "bg-primary-soft text-primary" : "text-muted hover:bg-sunken hover:text-ink"}`
              }
            >
              <item.icon aria-hidden className="size-5 shrink-0" />
              {!collapsed && <span className="flex-1">{item.label}</span>}
            </NavLink>
          );
          return <li key={item.label}>{collapsed ? <Tooltip text={item.label}>{link}</Tooltip> : link}</li>;
        })}
      </ul>
    </nav>
  );
}

function GlobalSearch({ role }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const { documents } = useWorkspace();
  useEffect(() => {
    const shortcut = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen(true);
      }
    };
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, []);
  const close = () => { setOpen(false); setQuery(""); };
  const matches = (text) => text.toLowerCase().includes(query.trim().toLowerCase());
  const pages = ROLES[role].items.filter((i) => matches(i.label));
  const files = query.trim() ? (documents.data ?? []).filter((d) => matches(d.filename)) : [];
  const row = "flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm hover:bg-sunken";

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm text-muted hover:bg-sunken md:w-64 md:border md:border-line md:bg-surface">
        <Search aria-hidden className="size-4" /><span className="max-md:sr-only">Search</span><kbd className="ml-auto text-xs max-md:hidden">Ctrl K</kbd>
      </button>
      <Modal open={open} onClose={close} title="Search">
        <SearchBar label="Search pages and document names" value={query} onChange={(e) => setQuery(e.target.value)} autoFocus />
        <ul className="mt-3">
          {pages.map((i) => <li key={i.label}><Link to={itemUrl(role, i)} onClick={close} className={row}><i.icon aria-hidden className="size-4 text-muted" />{i.label}</Link></li>)}
          {files.map((d) => <li key={d.id}><Link to={role === "student" ? `/student/knowledge-library?document=${d.id}` : "/faculty/library"} onClick={close} className={row}><FileText aria-hidden className="size-4 shrink-0 text-muted" /><span className="wrap-anywhere">{d.filename}</span></Link></li>)}
        </ul>
        {!pages.length && !files.length && <p className="px-3 py-6 text-center text-sm text-muted">Nothing matches “{query}”.</p>}
      </Modal>
    </>
  );
}

function ProfileMenu({ role }) {
  const { user, signOut } = useAuth();
  const toast = useToast();
  const preview = isPreview(user);
  const name = preview ? "Preview User" : user.full_name || user.email;
  const row = "flex min-h-11 w-full items-center gap-3 rounded-lg px-3 text-sm hover:bg-sunken";
  return (
    <Dropdown label="Profile menu" trigger={<Avatar name={name} />}>
      {(close) => (
        <>
          <div className="border-b border-line px-3 pt-2 pb-3"><p className="text-sm font-semibold wrap-anywhere">{name}</p><p className="text-sm text-muted wrap-anywhere">{preview ? `${ROLES[role].label} view, not signed in` : user.email}</p></div>
          {preview ? (
            <>
              <Link to="/sign-in" className={`mt-1 ${row}`}><LogIn aria-hidden className="size-4 text-muted" />Sign in</Link>
              <Link to="/" className={row}><LogOut aria-hidden className="size-4 text-muted" />Leave the preview</Link>
            </>
          ) : (
            <>
              <Link to={`/${role}/settings`} onClick={close} className={`mt-1 ${row}`}><Settings aria-hidden className="size-4 text-muted" />Settings</Link>
              <button type="button" onClick={() => signOut().catch((error) => toast(error.message, "error"))} className={row}><LogOut aria-hidden className="size-4 text-muted" />Sign out</button>
            </>
          )}
        </>
      )}
    </Dropdown>
  );
}

function Shell({ role }) {
  const [collapsed, setCollapsed] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const preview = isPreview(useAuth().user);
  const current = pagesOf(role).find((i) => itemUrl(role, i) === pathname.replace(/\/$/, ""));
  // Work on the last page may have earned points.
  const { reload } = useWorkspace().rewards;
  useEffect(() => { reload(); }, [pathname, reload]);
  const Toggle = collapsed ? PanelLeftOpen : PanelLeftClose;

  return (
    <div className="flex min-h-dvh">
      <title>{`${current?.label ?? "Workspace"} | ${BRAND.name}`}</title>
      <a href="#main" className="sr-only z-50 rounded-lg bg-brand px-4 py-3 font-semibold text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3">Skip to content</a>
      <aside className={`sticky top-0 z-20 hidden h-dvh shrink-0 flex-col border-r border-line bg-surface lg:flex ${collapsed ? "w-18" : "w-68"}`}>
        <div className="flex h-16 items-center px-4"><Logo compact={collapsed} /></div>
        <div className={`flex-1 px-3 py-2 ${collapsed ? "" : "overflow-y-auto"}`}><SidebarNav role={role} collapsed={collapsed} /></div>
        <div className="border-t border-line p-3">
          <Button variant="ghost" className="w-full" onClick={() => setCollapsed(!collapsed)} aria-expanded={!collapsed} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}>
            <Toggle aria-hidden className="size-5" />{!collapsed && "Collapse"}
          </Button>
        </div>
      </aside>
      <Modal open={menuOpen} onClose={() => setMenuOpen(false)} title={`${ROLES[role].label} workspace`} side><SidebarNav role={role} onNavigate={() => setMenuOpen(false)} /></Modal>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-10 flex h-16 items-center gap-1 border-b border-line bg-canvas px-3 sm:px-6">
          <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open menu" onClick={() => setMenuOpen(true)}><Menu aria-hidden className="size-5" /></Button>
          <nav aria-label="Breadcrumb" className="min-w-0 flex-1">
            <ol className="flex items-center gap-1.5 text-sm">
              <li className="text-muted max-sm:hidden"><button type="button" onClick={() => navigate(`/${role}`)} className="rounded py-2 hover:text-ink">{ROLES[role].label}</button></li>
              <li aria-hidden className="text-muted max-sm:hidden"><ChevronRight className="size-4" /></li>
              <li aria-current="page" className="truncate font-medium">{current?.label}</li>
            </ol>
          </nav>
          <GlobalSearch role={role} />
          {role === "student" && <StreakChip />}
          <ThemeToggle />
          <ProfileMenu role={role} />
        </header>
        {preview && <aside aria-label="Preview notice" className="border-b border-line bg-warning-soft px-4 py-2 text-center text-sm text-warning">Development preview: no sign-in, and your work is saved only on this computer.</aside>}
        <main id="main" tabIndex={-1} className="mx-auto max-w-7xl px-4 py-8 outline-none sm:px-6">
          <Suspense fallback={<LoadingBlock label="Loading page" />}><Outlet context={role} /></Suspense>
        </main>
      </div>
    </div>
  );
}

export default function WorkspaceLayout({ role }) {
  return <WorkspaceProvider role={role}><Shell role={role} /></WorkspaceProvider>;
}
