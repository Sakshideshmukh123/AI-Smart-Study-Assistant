import { createContext, useCallback, useContext, useState } from "react";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";
import { useLoad } from "../lib/useAsync";

const WorkspaceContext = createContext(null);
export const useWorkspace = () => useContext(WorkspaceContext);

export const CATEGORIES = [
  { value: "notes", label: "Notes" },
  { value: "syllabus", label: "Syllabus" },
  { value: "pyq", label: "Past papers" },
];

let nextId = 0;
const newConversation = () => ({ id: ++nextId, title: "New conversation", messages: [] });

/** Data shared by the workspace pages: API status, documents and this visit's conversations. */
export function WorkspaceProvider({ children }) {
  const toast = useToast();
  const status = useLoad(api.status);
  const documents = useLoad(api.listDocuments);
  const [uploading, setUploading] = useState(false);
  const [conversations, setConversations] = useState(() => [newConversation()]);
  const [activeId, setActiveId] = useState(conversations[0].id);

  const upload = async (files, category) => {
    setUploading(true);
    for (const file of files) {
      try {
        await api.uploadDocument(file, category);
        toast(`${file.name} was added.`);
      } catch (error) {
        toast(`${file.name}: ${error.message}`, "error");
      }
    }
    setUploading(false);
    documents.reload();
  };

  const startConversation = () => {
    const next = newConversation();
    setConversations((all) => [next, ...all]);
    setActiveId(next.id);
  };

  const changeMessages = useCallback(
    (id, change) => setConversations((all) => all.map((c) => (c.id === id ? { ...c, ...change(c) } : c))),
    [],
  );

  const setFeedback = (conversationId, messageId, feedback) =>
    changeMessages(conversationId, (c) => ({ messages: c.messages.map((msg) => (msg.id === messageId ? { ...msg, feedback } : msg)) }));

  /** Send a request and add the real result, or the real error, to the conversation. */
  const send = async (conversationId, text, call) => {
    const replyId = ++nextId;
    changeMessages(conversationId, (c) => ({
      title: c.messages.length ? c.title : text.slice(0, 60),
      messages: [...c.messages, { id: ++nextId, from: "user", text }, { id: replyId, from: "assistant", state: "processing" }],
    }));
    let result;
    try {
      result = { state: "completed", ...(await call()) };
    } catch (error) {
      result = { state: "failed", error };
    }
    changeMessages(conversationId, (c) => ({ messages: c.messages.map((msg) => (msg.id === replyId ? { ...msg, ...result } : msg)) }));
  };

  const active = conversations.find((c) => c.id === activeId);
  return (
    <WorkspaceContext value={{ status, documents, upload, uploading, conversations, active, setActiveId, startConversation, send, setFeedback }}>
      {children}
    </WorkspaceContext>
  );
}
