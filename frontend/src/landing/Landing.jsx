import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import { BRAND } from "../brand";
import { Accordion, Badge, Button, Card } from "../components/ui";
import { SEMESTERS, UNIVERSITY } from "../lib/semesters";
import { NOTES, PRIORITIES } from "../workspace/evidence";
import { FAQ, FEATURES, STEPS } from "./content";

const Section = ({ id, title, intro, children, className = "" }) => (
  <section id={id} aria-labelledby={`${id}-title`} className={`py-16 sm:py-20 ${className}`}>
    <div className="mx-auto max-w-7xl px-4 sm:px-6">
      <div className="mb-10 max-w-2xl">
        <h2 id={`${id}-title`} className="text-2xl sm:text-3xl">{title}</h2>
        {intro && <p className="mt-3 leading-7 text-muted">{intro}</p>}
      </div>
      {children}
    </div>
  </section>
);

// Real result of the past paper analysis for the sample files in this project.
const DEMO_TOPICS = [
  ["Clustering", 3, "covered", "study_first"],
  ["Evaluation Metrics", 2, "missing", "find_notes"],
  ["Support Vector Machines (SVM)", 1, "mentioned", "review"],
  ["Logistic Regression", 0, "missing", "not_asked"],
];

const Demo = () => (
  <figure className="min-w-0">
    <div className="overflow-hidden rounded-2xl border border-line bg-surface shadow-lg">
      <table className="w-full text-left text-sm">
        <caption className="border-b border-line px-5 py-3.5 text-left"><span className="flex items-center justify-between gap-3 font-semibold">Machine Learning: past papers<Badge tone="warning">Demonstration</Badge></span></caption>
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
    <figcaption className="mt-3 text-sm text-muted">Four topics from the project's sample files. This panel is not live.</figcaption>
  </figure>
);

export default function Landing() {
  return (
    <>
      <title>{`${BRAND.name}: ${BRAND.title}`}</title>
      <section className="border-b border-line">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-4 py-14 sm:px-6 sm:py-20 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
          <div>
            <h1 className="text-3xl leading-tight font-bold tracking-tight sm:text-5xl sm:leading-[1.12]">Exam preparation for engineering students</h1>
            <p className="mt-5 max-w-xl text-lg leading-8 text-muted">Add your subjects, notes and past papers. See what your exams ask, then practise the topics you find difficult.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button to="/start" size="lg">Get Started</Button>
              <Button to="/#subjects" size="lg" variant="secondary">See the subjects</Button>
            </div>
          </div>
          <Demo />
        </div>
      </section>
      <Section id="features" title="Everything for one exam, in one place">
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text, to }) => (
            <Card as="li" key={title} className="flex flex-col">
              <Icon aria-hidden className="size-6 text-primary" />
              <h3 className="mt-4 text-base">{title}</h3>
              <p className="mt-2 flex-1 text-sm leading-6 text-muted">{text}</p>
              <Link to={to} className="mt-3 inline-flex min-h-11 items-center gap-1.5 self-start text-sm font-semibold text-primary hover:underline">Open<span className="sr-only"> {title}</span><ArrowRight aria-hidden className="size-4" /></Link>
            </Card>
          ))}
        </ul>
      </Section>
      <Section id="subjects" title="Subjects for your branch and semester" intro={`Core subjects from the published NEP syllabus of ${UNIVERSITY}, Semesters I to VI, with their units and topics. You can also create your own.`} className="border-y border-line bg-surface">
        <ul className="grid gap-x-10 gap-y-8 sm:grid-cols-2 lg:grid-cols-3">
          {SEMESTERS.map(({ branch, semesters }) => <li key={branch}><h3 className="text-base">{branch}</h3><p className="mt-2 text-sm leading-6 text-muted">{semesters.slice(2).flat().join(", ")}</p></li>)}
        </ul>
      </Section>
      <Section id="how-it-works" title="How it works">
        <ol className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map(({ title, text }, i) => <li key={title}><span aria-hidden className="mb-4 flex size-9 items-center justify-center rounded-full bg-brand text-sm font-bold text-white">{i + 1}</span><h3 className="text-base">{title}</h3><p className="mt-1.5 text-sm leading-6 text-muted">{text}</p></li>)}
        </ol>
      </Section>
      <Section id="faq" title="Frequently asked questions" className="border-t border-line bg-surface"><Accordion items={FAQ} /></Section>
    </>
  );
}
