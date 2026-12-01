import { createContext, useContext, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Console } from "./components/Console";
import { Conversation } from "./components/Conversation";
import { Dock } from "./components/Dock";
import { ExportCard } from "./components/ExportCard";
import { FormSheet } from "./components/FormSheet";
import { KnowledgePage } from "./components/Knowledge";
import { Outpatient } from "./components/Outpatient";
import { TopBar } from "./components/TopBar";
import { VisitController } from "./lib/visit";

const VisitContext = createContext<VisitController | null>(null);

/** The controller, re-rendering the caller on every change (useSyncExternalStore on a version counter). */
export function useVisit(): VisitController {
  const ctl = useContext(VisitContext);
  if (!ctl) throw new Error("useVisit outside <App>");
  useSyncExternalStore(ctl.subscribe, ctl.getSnapshot);
  return ctl;
}

export function App() {
  return window.location.pathname.replace(/\/$/, "") === "/knowledge" ? <KnowledgePage /> : <VisitApp />;
}

function VisitApp() {
  const [ctl] = useState(() => new VisitController());
  const [error, setError] = useState<string | null>(null);
  const player = useRef<HTMLAudioElement>(null);

  useEffect(() => {
    ctl.player = player.current;
    ctl.load().catch((e: Error) => setError(`Không tải được cấu hình: ${e.message}`));
    return () => ctl.reset();
  }, [ctl]);

  return (
    <VisitContext.Provider value={ctl}>
      <Shell error={error} />
      <audio
        ref={player}
        preload="auto"
        hidden
        onTimeUpdate={(e) => {
          if (ctl.playing && e.currentTarget.currentTime >= ctl.playing.stopAt) {
            e.currentTarget.pause();
            ctl.playing = null;
          }
        }}
      />
    </VisitContext.Provider>
  );
}

function Shell({ error }: { error: string | null }) {
  const ctl = useVisit();
  const h = ctl.health;
  const note = error
    ? { text: error, error: true }
    : h?.cloud && !h.credentials
      ? { text: "Chưa có OPENAI_API_KEY trong .env: không ghi âm được, phiếu được điền bằng luật trích xuất.", error: true }
      : null;

  return (
    <div className={`app ${note ? "has-note" : ""}`}>
      <TopBar />
      {note && <p className={`env-note ${note.error ? "error" : ""}`}>{note.text}</p>}
      <main className="visit">
        <section className="talk" aria-labelledby="talk-title">
          <Conversation />
          <Console />
        </section>
        {ctl.mode === "done" ? (
          <section className="sheet-scroll" aria-label="Duyệt hồ sơ">
            <Outpatient key={ctl.result?.dictation_id} />
            {ctl.exported && <ExportCard />}
          </section>
        ) : ctl.patient ? <FormSheet /> : (
          <section className="sheet-scroll sheet-empty" aria-label="Phiếu khám">
            <p>Chọn bệnh nhân ở cột bên trái để mở phiếu khám. Thông tin hành chính được lấy sẵn từ hồ sơ bệnh nhân.</p>
          </section>
        )}
      </main>
      <Dock />
    </div>
  );
}
