/**
 * Core theory subjects of Sant Gadge Baba Amravati University (SGBAU), NEP scheme, Semesters I to VI.
 * Units come from the syllabus files on sgbau.ac.in (read on 1 January 2027). Topic names are shortened, because they
 * are matched with the words in notes and past papers. Electives, labs and two-credit common courses are left out.
 */
import { SEMESTERS } from "./semesters.js";
import { COMMON, COMPUTER } from "./syllabusCommon.js";
import { CIVIL, ELECTRICAL, ELECTRONICS, MECHANICAL } from "./syllabusBranches.js";

const ALL = { ...COMMON, ...COMPUTER, ...ELECTRONICS, ...ELECTRICAL, ...MECHANICAL, ...CIVIL };
const readUnit = (line, number) => {
  const [unit, topics] = line.split(/: (.*)/);
  return topics.split("; ").map((title) => ({ title, description: `Unit ${number + 1}: ${unit}` }));
};
const subject = (name) => ({ name, topics: ALL[name].flatMap(readUnit) });

/** [{ branch, semesters: [{ semester, subjects: [{ name, topics: [{ title, description }] }] }] }] */
export const BRANCHES = SEMESTERS.map(({ branch, semesters }) => ({
  branch, semesters: semesters.map((names, i) => ({ semester: i + 1, subjects: names.map(subject) })),
}));
