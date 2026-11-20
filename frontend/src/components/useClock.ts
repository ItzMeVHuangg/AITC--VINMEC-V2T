import { useEffect, useState } from "react";
import type { VisitController } from "../lib/visit";

/** Visit seconds, refreshed twice a second — only the component using it re-renders. */
export function useClock(ctl: VisitController): number {
  const [, tick] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => tick((n) => n + 1), 500);
    return () => window.clearInterval(id);
  }, []);
  return ctl.elapsed();
}
