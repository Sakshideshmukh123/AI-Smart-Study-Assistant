import { ArrowRight, Check, CircleDashed, FileText } from "lucide-react";
import { m } from "motion/react";
import { Link } from "react-router";
import { BRAND } from "../brand";
import { Accordion, Badge, Button, Card, StatusBadge } from "../components/ui";
import { NOTES, PRIORITIES } from "../workspace/evidence";
import { AUDIENCES, CAPABILITIES, FACULTY, FAQ, PLANNED_AGENTS, STEPS, STUDENT, TEAM } from "./content";

const Section = ({ id, title, intro, children, className = "" }) => (
  <section id={id} aria-labelledby={`${id}-title`} className={`py-16 sm:py-24 ${className}`}>
    <div className="mx-auto max-w-7xl px-4 sm:px-6">
      <div className="mb-10 max-w-2xl">
        <h2 id={`${id}-title`} className="text-2xl sm:text-3xl">{title}</h2>
        {intro && <p className="mt-3 leading-7 text-muted">{intro}</p>}
      </div>
      {children}
    </div>
  </section>
);

// Real output of the Study Agent for the sample files in this project.
const DEMO_STEPS = [
  ["Checked your Study Library", "Found 5 uploaded file(s) in your Study Library."],
  ["Analyzed past question papers for repeats", "Scanned 3 paper(s) and found 13 unique questions."],
  ["Built your visual Timetable & Study Plan PDF", "Created a 7-day timetable (PNG + PDF ready)."],
];

function HeroDemo() {
  return (
    <figure className="min-w-0">
      <div className="overflow-hidden rounded-2xl border border-line bg-surface shadow-lg">
        <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-3.5">
          <span className="text-sm font-semibold">Study Agent</span>
          <Badge tone="warning">Demonstration</Badge>
        </div>
        <div className="p-5">
          <p className="ml-auto w-fit max-w-[88%] rounded-xl rounded-br-sm bg-brand px-4 py-3 text-sm leading-6 text-white">
            Check my files and past papers, then build a 7-day study plan.
          </p>
          <ol className="mt-6">
            {DEMO_STEPS.map(([title, detail], i) => (
              <m.li
                key={title}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.25 + i * 0.25, duration: 0.35 }}
                className="relative flex gap-3 pb-5 not-last:before:absolute not-last:before:top-6 not-last:before:bottom-0 not-last:before:left-3 not-last:before:w-px not-last:before:bg-line"
              >
                <span className="z-10 flex size-6 shrink-0 items-center justify-center rounded-full bg-success-soft text-success"><Check aria-hidden className="size-3.5" /></span>
                <span className="text-sm"><span className="block font-semibold">{title}</span><span className="text-muted">{detail}</span></span>
              </m.li>
            ))}
          </ol>
          <div className="flex flex-wrap gap-2">
            {["study-plan.pdf", "timetable.png"].map((name) => (
              <span key={name} className="inline-flex items-center gap-2 rounded-lg bg-sunken px-3 py-2 text-sm"><FileText aria-hidden className="size-4 text-primary" />{name}</span>
            ))}
          </div>
        </div>
      </div>
      <figcaption className="mt-3 text-sm text-muted">The steps are real output from the project's sample files. This panel is not live.</figcaption>
    </figure>
  );
}

const Hero = () => (
  <section className="border-b border-line">
    <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-14 sm:px-6 sm:py-20 lg:grid-cols-[1.05fr_1fr] lg:gap-16">
      <div>
        <h1 className="text-3xl leading-tight font-bold tracking-tight sm:text-5xl sm:leading-[1.12]">One Intelligent Platform. Limitless Learning Possibilities.</h1>
        <p className="mt-5 max-w-xl text-lg leading-8 text-muted">
          Transform learning and teaching with autonomous AI agents, personalized learning pathways, intelligent assessments and real-time competency insights.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button to="/start" size="lg">Get Started</Button>
          <Button to="/#features" size="lg" variant="secondary">Explore Platform</Button>
        </div>
        <p className="mt-6 max-w-xl text-sm leading-6 text-muted">This is an early version. Each feature below is marked Available, Partly available or Planned.</p>
      </div>
      <HeroDemo />
    </div>
  </section>
);

// Real result of the evidence map for the sample files in this project.
const DEMO_TOPICS = [
  ["Clustering", 3, "covered", "study_first"],
  ["Evaluation Metrics", 2, "missing", "find_notes"],
  ["Support Vector Machines (SVM)", 1, "mentioned", "review"],
  ["Logistic Regression", 0, "missing", "not_asked"],
];

const EvidenceSection = () => (
  <section id="evidence-map" aria-labelledby="evidence-map-title" className="border-b border-line bg-surface py-16 sm:py-24">
    <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 sm:px-6 lg:grid-cols-[1fr_1.35fr] lg:gap-16">
      <div>
        <h2 id="evidence-map-title" className="text-2xl sm:text-3xl">Know what to study next, and see the proof</h2>
        <p className="mt-4 leading-7 text-muted">The Exam Evidence Map connects every syllabus topic to the past papers that asked it and the notes that explain it. Open any topic to see the exact question, file and page.</p>
        <p className="mt-3 leading-7 text-muted">Faculty see the same map from the other side: topics their papers never test.</p>
        <Button to="/student/evidence" className="mt-7">Open the evidence map</Button>
      </div>
      <figure className="min-w-0">
        <div className="overflow-hidden rounded-2xl border border-line bg-canvas">
          <table className="w-full text-left text-sm">
            <caption className="border-b border-line px-5 py-3.5 text-left"><span className="flex items-center justify-between gap-3 font-semibold">Exam Evidence Map<Badge tone="warning">Demonstration</Badge></span></caption>
            <thead className="text-muted"><tr>{["Topic", "Asked in", "Notes", "Next step"].map((h) => <th key={h} scope="col" className={`px-3 py-3 font-medium sm:px-5 ${h === "Notes" ? "max-sm:hidden" : ""}`}>{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-line border-t border-line">
              {DEMO_TOPICS.map(([title, papers, notes, priority]) => (
                <tr key={title}>
                  <th scope="row" className="px-3 py-4 font-semibold sm:px-5">{title}</th>
                  <td className="px-3 py-4 whitespace-nowrap sm:px-5">{papers} of 3</td>
                  <td className="px-3 py-4 max-sm:hidden sm:px-5"><Badge tone={NOTES[notes].tone}>{NOTES[notes].label}</Badge></td>
                  <td className="px-3 py-4 sm:px-5"><Badge tone={PRIORITIES[priority].tone}>{PRIORITIES[priority].student}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <figcaption className="mt-3 text-sm text-muted">Four of the ten topics from the project's sample files. This panel is not live.</figcaption>
      </figure>
    </div>
  </section>
);

const Capability = ({ icon: Icon, title, status, text, to }) => (
  <Card as="li" className="flex flex-col">
    <div className="flex items-start justify-between gap-3"><Icon aria-hidden className="size-6 text-primary" /><StatusBadge status={status} /></div>
    <h3 className="mt-4 text-base">{title}</h3>
    <p className="mt-2 flex-1 text-sm leading-6 text-muted">{text}</p>
    {to && (
      <Link to={to} className="mt-3 inline-flex min-h-11 items-center gap-1.5 self-start text-sm font-semibold text-primary hover:underline">
        Open<span className="sr-only"> {title}</span><ArrowRight aria-hidden className="size-4" />
      </Link>
    )}
  </Card>
);

const FeatureList = ({ items }) => (
  <ul className="divide-y divide-line border-y border-line">
    {items.map(({ title, status, note }) => (
      <li key={title} className="flex items-center gap-3 py-4">
        {status === "planned" ? <CircleDashed aria-hidden className="size-5 shrink-0 text-muted" /> : <Check aria-hidden className="size-5 shrink-0 text-success" />}
        <span className="flex-1"><span className="font-medium">{title}</span>{note && <span className="block text-sm text-muted">{note}</span>}</span>
        <StatusBadge status={status} />
      </li>
    ))}
  </ul>
);

function Solution({ id, title, text, items, action, flip }) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className={`py-16 sm:py-24 ${flip ? "" : "border-y border-line bg-surface"}`}>
      <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-2 lg:gap-20">
        <div className={flip ? "lg:order-2" : ""}>
          <h2 id={`${id}-title`} className="text-2xl sm:text-3xl">{title}</h2>
          <p className="mt-4 max-w-lg leading-7 text-muted">{text}</p>
          <Button to={action.to} variant="secondary" className="mt-7">{action.label}<ArrowRight aria-hidden className="size-4" /></Button>
        </div>
        <FeatureList items={items} />
      </div>
    </section>
  );
}

export default function Landing() {
  return (
    <>
      <title>{`${BRAND.name}: study and teaching assistant`}</title>
      <Hero />
      <EvidenceSection />
      <Section id="features" title="One place for study material, planning and assessment" intro="Start with what works today. The rest is on the roadmap and labelled that way.">
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{CAPABILITIES.map((c) => <Capability key={c.title} {...c} />)}</ul>
      </Section>
      <Solution
        id="students"
        title="For students: know what to study next"
        text="Put your syllabus, notes and past papers in one place. Ask the Study Agent to search them, pull out exam questions and build a timetable you can print."
        items={STUDENT}
        action={{ to: "/student", label: "Open the student preview" }}
      />
      <Solution
        flip
        id="faculty"
        title="For faculty: spend less time on paperwork"
        text="Turn a syllabus into a balanced question paper with sections, marks and a rubric. You stay in control: every draft is yours to check and edit."
        items={FACULTY}
        action={{ to: "/faculty", label: "Open the faculty preview" }}
      />
      <Section id="how-it-works" title="How it works" intro="Each quiz you take improves the next plan, so the steps form a loop." className="border-y border-line bg-surface">
        <ol className="grid gap-x-6 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {STEPS.map(({ title, text, status }, i) => (
            <li key={title}>
              <div className="mb-4 flex items-center gap-3">
                <span className={`flex size-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${status === "planned" ? "border border-dashed border-muted text-muted" : "bg-brand text-white"}`}>{i + 1}</span>
                {i < STEPS.length - 1 && <span aria-hidden className="flex flex-1 items-center text-muted max-sm:hidden"><span className="h-px flex-1 bg-line" /><ArrowRight className="size-4" /></span>}
              </div>
              <h3 className="text-base">{title}</h3>
              <p className="mt-1.5 mb-3 text-sm leading-6 text-muted">{text}</p>
              <StatusBadge status={status} />
            </li>
          ))}
        </ol>
      </Section>
      <Section id="agents" title="A team of agents that checks its own work" intro="The Exam Coach turns your documents into a study plan. Its reviewer sends the plan back when it skips a topic that past papers ask.">
        <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
          <div className="rounded-xl bg-slate-900 p-6 text-slate-100 dark:border dark:border-line dark:bg-surface">
            <div className="flex flex-wrap items-center justify-between gap-3"><h3 className="text-xl">Exam Coach</h3><StatusBadge status="available" /></div>
            <ol className="mt-5 grid gap-x-8 gap-y-4 sm:grid-cols-2">
              {TEAM.map(({ id, name, text }, i) => <li key={id} className="flex gap-3"><span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-brand text-xs font-bold text-white">{i + 1}</span><span><span className="block font-semibold">{name}</span><span className="text-sm text-slate-300">{text}</span></span></li>)}
            </ol>
            <Link to="/student/coach" className="mt-6 inline-flex min-h-11 items-center gap-1.5 font-semibold text-indigo-200 hover:underline">Start the Exam Coach<ArrowRight aria-hidden className="size-4" /></Link>
          </div>
          <div className="rounded-xl border border-dashed border-line px-5">
            <h3 className="pt-5 text-base">Coming later</h3>
            <ul className="divide-y divide-line">
              {PLANNED_AGENTS.map(({ name, text, phase }) => <li key={name} className="py-4"><div className="flex items-center justify-between gap-3"><h4 className="text-sm">{name}</h4><Badge>Planned, phase {phase}</Badge></div><p className="mt-1 text-sm text-muted">{text}</p></li>)}
            </ul>
          </div>
        </div>
      </Section>
      <Section id="global" title="Designed for learners everywhere" intro="These goals guide the design. Except where noted, they are planned." className="border-y border-line bg-surface">
        <ul className="grid gap-x-10 gap-y-8 sm:grid-cols-2 lg:grid-cols-3">
          {AUDIENCES.map(({ icon: Icon, title, text }) => (
            <li key={title} className="flex gap-4"><Icon aria-hidden className="mt-0.5 size-5 shrink-0 text-accent" /><div><h3 className="text-base">{title}</h3><p className="mt-1 text-sm leading-6 text-muted">{text}</p></div></li>
          ))}
        </ul>
      </Section>
      <Section id="about" title={`About ${BRAND.name}`}>
        <div className="grid gap-6 leading-7 text-muted lg:grid-cols-2 lg:gap-16">
          <p>{BRAND.name} began as an exam preparation tool for university students. It is growing into an autonomous multi-agent platform for education, knowledge intelligence and competency development.</p>
          <p>We follow three rules: show where information comes from, say clearly what is not built yet, and never invent results. AI can make mistakes, so check important answers against your course material.</p>
        </div>
      </Section>
      <Section id="faq" title="Frequently asked questions" className="border-t border-line bg-surface"><Accordion items={FAQ} /></Section>
    </>
  );
}
