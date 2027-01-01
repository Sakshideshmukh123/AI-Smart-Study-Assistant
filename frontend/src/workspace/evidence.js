/** Labels for the evidence map. The API decides which one applies. */
export const PRIORITIES = {
  study_first: { student: "Study first", faculty: "Often asked", tone: "primary" },
  find_notes: { student: "Find notes", faculty: "Asked, no notes", tone: "warning" },
  review: { student: "Review", faculty: "Sometimes asked", tone: "accent" },
  not_asked: { student: "Not asked yet", faculty: "Not asked yet", tone: "neutral" },
};

export const NOTES = {
  covered: { label: "In notes", tone: "success" },
  mentioned: { label: "Only mentioned", tone: "warning" },
  missing: { label: "Not found", tone: "danger" },
};

export const QUIZ_LEVELS = {
  not_tested: { label: "Not tested", tone: "neutral" },
  too_few: { label: "Too few answers", tone: "neutral" },
  weak: { label: "Weak", tone: "danger" },
  developing: { label: "Getting there", tone: "warning" },
  strong: { label: "Strong", tone: "success" },
};
