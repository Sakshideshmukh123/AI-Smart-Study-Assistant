import { Menu } from "lucide-react";
import { useState } from "react";
import { Link, Outlet } from "react-router";
import { BRAND } from "../brand";
import { Logo } from "../components/Logo";
import { Button, Modal, ThemeToggle } from "../components/ui";
import { NAV } from "./content";

const NavLinks = ({ className, onClick }) =>
  NAV.map(({ label, hash }) => <Link key={hash} to={`/${hash}`} onClick={onClick} className={className}>{label}</Link>);

function Header() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-4 sm:px-6">
        <Logo />
        <nav aria-label="Main" className="mx-auto hidden items-center lg:flex">
          <NavLinks className="rounded-lg px-3 py-2 text-sm font-medium text-muted hover:text-ink" />
        </nav>
        <div className="flex items-center gap-2 max-lg:ml-auto">
          <ThemeToggle />
          <Button to="/sign-in" variant="ghost" className="max-sm:hidden">Sign In</Button>
          <Button to="/start" className="max-sm:hidden">Get Started</Button>
          <Button variant="ghost" size="icon" aria-label="Open menu" className="lg:hidden" onClick={() => setOpen(true)}>
            <Menu aria-hidden className="size-5" />
          </Button>
        </div>
      </div>
      <Modal open={open} onClose={close} title="Menu" side>
        <nav aria-label="Mobile" className="flex flex-col">
          <NavLinks onClick={close} className="rounded-lg px-3 py-3 font-medium hover:bg-sunken" />
        </nav>
        <div className="mt-6 grid gap-3">
          <Button to="/start" onClick={close}>Get Started</Button>
          <Button to="/sign-in" variant="secondary" onClick={close}>Sign In</Button>
        </div>
      </Modal>
    </header>
  );
}

const FOOTER = [
  ["Product", [["Features", "/#features"], ["How It Works", "/#how-it-works"], ["AI agents", "/#agents"], ["FAQ", "/#faq"]]],
  ["Students", [["Exam evidence map", "/student/evidence"], ["Knowledge workspace", "/student/knowledge"], ["Study plans", "/student/roadmap"], ["Past paper analysis", "/student/revision"]]],
  ["Faculty", [["Syllabus coverage", "/faculty/coverage"], ["Knowledge library", "/faculty/library"], ["Question papers", "/faculty/question-papers"]]],
  ["Company", [["About", "/#about"], ["Privacy policy", "/privacy"], ["Terms of service", "/terms"]]],
];

function Footer() {
  const link = "inline-block py-1.5 text-sm text-muted hover:text-ink";
  return (
    <footer className="border-t border-line bg-surface">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-[1.4fr_2fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-sm text-sm leading-6 font-medium">{BRAND.title}</p>
          <p className="mt-2 max-w-sm text-sm leading-6 text-muted">{BRAND.tagline}</p>
        </div>
        <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
          {FOOTER.map(([title, links]) => (
            <nav key={title} aria-label={title}>
              <h2 className="mb-2 text-sm">{title}</h2>
              <ul>
                {links.map(([label, to]) => <li key={label}><Link to={to} className={link}>{label}</Link></li>)}
                {title === "Company" && (
                  <>
                    <li><a href={`${BRAND.github}/issues`} className={link}>Contact (GitHub)</a></li>
                    <li><a href={BRAND.github} className={link}>Source code</a></li>
                  </>
                )}
              </ul>
            </nav>
          ))}
        </div>
      </div>
      <p className="border-t border-line px-4 py-6 text-center text-sm text-muted">© {new Date().getFullYear()} {BRAND.name}</p>
    </footer>
  );
}

export default function SiteLayout() {
  return (
    <div id="top">
      <a href="#main" className="sr-only z-50 rounded-lg bg-brand px-4 py-3 font-semibold text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3">Skip to content</a>
      <Header />
      <main id="main" tabIndex={-1} className="outline-none"><Outlet /></main>
      <Footer />
    </div>
  );
}
