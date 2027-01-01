import { useEffect, useRef, useState } from "react";

const Recognition = typeof window === "undefined" ? undefined : window.SpeechRecognition ?? window.webkitSpeechRecognition;
export const canListen = !!Recognition;
export const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window;

export function speak(text) {
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(text), { lang: "en-IN" }));
}

/** Turns speech into text with the browser's own service. `onText` gets each finished sentence. */
export function useDictation(onText) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const current = useRef(null);
  useEffect(() => () => { current.current?.abort(); if (canSpeak) window.speechSynthesis.cancel(); }, []);
  const start = () => {
    setError("");
    if (canSpeak) window.speechSynthesis.cancel();
    const recognition = Object.assign(new Recognition(), { lang: "en-IN", continuous: true, interimResults: false });
    recognition.onresult = (event) => { for (let i = event.resultIndex; i < event.results.length; i++) if (event.results[i].isFinal) onText(event.results[i][0].transcript.trim()); };
    recognition.onerror = (event) => { if (!["aborted", "no-speech"].includes(event.error)) setError(event.error === "not-allowed" ? "Allow the microphone in your browser to speak your answer." : "Speech input stopped. You can type your answer."); };
    recognition.onend = () => setListening(false);
    current.current = recognition;
    recognition.start();
    setListening(true);
  };
  return { listening, error, start, stop: () => current.current?.stop() };
}
