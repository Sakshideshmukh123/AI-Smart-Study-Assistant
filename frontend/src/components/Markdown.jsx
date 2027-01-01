import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Shows text from the study tools. Raw HTML is ignored, and images are blocked so that text cannot load outside content. */
export default function Markdown({ children }) {
  return (
    <div className="prose-content">
      <ReactMarkdown remarkPlugins={[remarkGfm]} disallowedElements={["img"]}>
        {children}
      </ReactMarkdown>
    </div>
  );
}
