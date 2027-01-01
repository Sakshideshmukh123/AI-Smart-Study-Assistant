import { useLoad } from "../lib/useAsync";

// The list is large, so it is loaded only when a page needs it.
const load = () => import("../lib/videos.json").then((file) => file.default);

/** Lecture playlists of a subject, and the lecture that matches each of its topics. */
export function useLectures(name) {
  const { data, error, reload } = useLoad(load);
  const playlists = (data?.subjects[name] ?? []).map((id) => ({ id, ...data.playlists[id] }));
  return { loading: !data && !error, error, reload, playlists, topics: data?.topics[name] ?? {} };
}
export const searchUrl = (...words) => `https://www.youtube.com/results?search_query=${encodeURIComponent(words.join(" "))}`;
