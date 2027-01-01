import { useCallback, useEffect, useState } from "react";

export type View = "jobs" | "saved" | "applied" | "profile" | "status";
const VIEWS: View[] = ["jobs", "saved", "applied", "profile", "status"];

function read(): { view: View; query: string } {
  const hash = window.location.hash.replace(/^#\/?/, "");
  const [path = "", query = ""] = hash.split("?");
  const view = (VIEWS as string[]).includes(path) ? (path as View) : "jobs";
  return { view, query };
}

/** Tiny hash router: #/jobs?q=devops, #/saved, #/profile ... (works on GitHub Pages without server rewrites). */
export function useHashRoute() {
  const [route, setRoute] = useState(read);

  useEffect(() => {
    const onChange = () => setRoute(read());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const navigate = useCallback((view: View, query = "", replace = false) => {
    const next = `#/${view}${query ? `?${query}` : ""}`;
    if (replace) {
      window.history.replaceState(null, "", next);
      setRoute(read());
    } else if (window.location.hash !== next) {
      window.location.hash = next;
    }
  }, []);

  return { ...route, navigate };
}
