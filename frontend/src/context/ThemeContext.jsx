import { createContext, useContext, useState } from "react";

const ThemeContext = createContext(null);
export const useTheme = () => useContext(ThemeContext);

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => (document.documentElement.classList.contains("dark") ? "dark" : "light"));
  const change = (next) => {
    document.documentElement.classList.toggle("dark", next === "dark");
    try {
      localStorage.setItem("theme", next);
    } catch {
      // Private browsing can block storage. The theme still changes for this visit.
    }
    setTheme(next);
  };
  return <ThemeContext value={{ theme, setTheme: change }}>{children}</ThemeContext>;
}
