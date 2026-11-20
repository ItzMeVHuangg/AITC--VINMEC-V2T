import { useEffect, useRef, useState } from "react";
import { useVisit } from "../App";
import { fmtClock } from "../lib/format";
import { useClock } from "./useClock";

const STYLE_VI: Record<string, string> = { C1: "nói rõ ràng", C2: "nói lộn xộn" };

/** Bottom of the conversation column: controls while the visit runs, the review guide once it has ended. */
export function Console() {
  const ctl = useVisit();
  const panel = ctl.live ? <LiveControls /> : ctl.mode === "done" ? <ReviewPanel /> : null;
  if (!panel) return null; // idle: the StartCard shows the notices itself
  return (
    <div className="console">
      {panel}
      <Notices />
    </div>
  );
}

function Notices() {
  const ctl = useVisit();
  if (!ctl.notices.length) return null;
  return (
    <div className="notices">
      {ctl.notices.map((n, i) => (
        <p key={i} className="notice" role="alert">
          {n}
        </p>
      ))}
    </div>
  );
}

/** How a visit starts — shown in the middle of the empty conversation column. */
export function StartCard() {
  const ctl = useVisit();
  const [sample, setSample] = useState("");
  const [pasteOpen, setPasteOpen] = useState(false);
  const [paste, setPaste] = useState("");
  const asr = Boolean(ctl.health?.asr);

  return (
    <div className="start">
      <button className="rec" type="button" disabled={!asr} onClick={() => void ctl.startMic()}>
        <span className="rec-core" aria-hidden="true" />
        <span className="rec-copy">
          <strong>{asr ? "Bắt đầu ghi âm buổi khám" : "Chưa bật nhận dạng giọng nói"}</strong>
          <span>{asr ? "Cứ trò chuyện như bình thường, phiếu được ghi ngay trong lúc nói." : "Chạy ca mẫu hoặc dán hội thoại bên dưới."}</span>
        </span>
      </button>

      <div className="start-or">hoặc</div>

      <div className="sample-pick">
        <label htmlFor="sample">Ca mẫu giả lập</label>
        <div className="sample-row">
          <select id="sample" value={sample} onChange={(e) => setSample(e.target.value)}>
            <option value="">Chọn một ca</option>
            {ctl.samples.map((s) => (
              <option key={s.id} value={s.id}>
                {s.topic}, {STYLE_VI[s.style] ?? s.style}
              </option>
            ))}
          </select>
          <button className="btn btn-primary" type="button" disabled={!sample} onClick={() => ctl.runSample(sample)}>
            Chạy
          </button>
        </div>
      </div>

      <div className="alt-links">
        <button className="btn-link" type="button" aria-expanded={pasteOpen} aria-controls="paste-box" onClick={() => setPasteOpen(!pasteOpen)}>
          Dán hội thoại
        </button>
        {asr && (
          <label className="btn-link">
            Tải file audio
            <input
              type="file"
              hidden
              accept="audio/*,.webm,.m4a,.mp4,.wav,.mp3,.ogg,.flac"
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) void ctl.runFile(f);
              }}
            />
          </label>
        )}
      </div>
      {pasteOpen && (
        <div className="paste-box" id="paste-box">
          <textarea
            rows={6}
            autoFocus
            aria-label="Hội thoại"
            value={paste}
            onChange={(e) => setPaste(e.target.value)}
            placeholder={"Mỗi lượt nói một dòng, ví dụ:\nBS: Bác thấy khó chịu gì?\nBN: Tôi bị tê hai bàn tay."}
          />
          <button className="btn btn-quiet" type="button" disabled={!paste.trim()} onClick={() => ctl.runPaste(paste)}>
            Chạy hội thoại
          </button>
        </div>
      )}
      <Notices />
    </div>
  );
}

function LiveControls() {
  const ctl = useVisit();
  const s = useClock(ctl);
  const ring = useRef<HTMLSpanElement>(null);
  const replay = ctl.mode === "replay";

  useEffect(() => {
    ctl.onLevel = (level) => ring.current?.style.setProperty("--level", level.toFixed(3));
    return () => {
      ctl.onLevel = null;
    };
  }, [ctl]);

  const label = ctl.mode === "transcribing" ? "Đang nhận dạng file audio" : ctl.paused ? "Đã tạm dừng" : ctl.liveLabel;
  return (
    <div className={`live ${replay ? "replay" : ""} ${ctl.paused ? "paused" : ""}`}>
      <div className="live-state">
        <span className="live-ring" ref={ring} aria-hidden="true" />
        <span>{label}</span>
        <span className="live-time">{fmtClock(s)}</span>
      </div>
      <div className="live-actions">
        {replay && (
          <>
            <div className="speed" role="group" aria-label="Tốc độ phát">
              {[1, 2, 4].map((n) => (
                <button key={n} type="button" aria-pressed={ctl.speed === n} onClick={() => ctl.setSpeed(n)}>
                  {n}×
                </button>
              ))}
            </div>
            <button className="btn btn-quiet" type="button" onClick={() => ctl.togglePause()}>
              {ctl.paused ? "Tiếp tục" : "Tạm dừng"}
            </button>
          </>
        )}
        <button className="btn btn-primary" type="button" disabled={ctl.liveLabel !== "Đang nghe" && ctl.mode === "mic"} onClick={() => ctl.finish()}>
          Kết thúc khám
        </button>
      </div>
    </div>
  );
}

/** After the visit: what is left to review, and the fastest way through it. */
function ReviewPanel() {
  const ctl = useVisit();
  const total = ctl.fields.size;
  const left = ctl.undecided;
  if (!total) {
    return (
      <div className="review">
        <p className="review-title">Không ghi được mục nào từ buổi khám này.</p>
        <button className="btn btn-quiet" type="button" onClick={() => ctl.newCase()}>
          Ca mới
        </button>
      </div>
    );
  }
  return (
    <div className="review">
      <div>
        <p className="review-title">{left ? `Còn ${left} trên ${total} mục chưa duyệt` : `Đã duyệt cả ${total} mục`}</p>
        <p className="review-keys">
          Phím tắt khi đang chọn một mục: <kbd>A</kbd> xác nhận, <kbd>S</kbd> sửa, <kbd>X</kbd> bỏ, <kbd>N</kbd> mục tiếp theo
        </p>
      </div>
      {left > 0 ? (
        <button className="btn btn-primary" type="button" onClick={() => ctl.revealNext()}>
          Duyệt mục tiếp theo
        </button>
      ) : (
        <button className="btn btn-quiet" type="button" onClick={() => ctl.newCase()}>
          Ca mới
        </button>
      )}
    </div>
  );
}
