/** The product name and wording used across the site. Change it here only. */
export const BRAND = {
  name: "ExamPrep AI",
  // The full title is shown in the footer.
  title: "Autonomous Multi-Agent Education, Knowledge Intelligence and Competency Development Platform",
  tagline: "Empowering Educators. Personalizing Learning. Connecting Knowledge.",
  github: "https://github.com/Sakshideshmukh123/AI-Smart-Study-Assistant",
};

/** The workspace has no sign-in yet, so it opens only as a labelled development preview. */
export const PREVIEW_ENABLED = import.meta.env.DEV || import.meta.env.VITE_ENABLE_PREVIEW === "true";
