import { useState } from "react";
import type { FormEvent } from "react";
import { api } from "../api";
import type { KnowledgeEvaluation, KnowledgeImportResult, RagTrace } from "../types";

const groups: Record<string, string> = {
  treatment_goals: "Mục tiêu", non_pharmacological: "Phương pháp chăm sóc",
  medication: "Thuốc", procedure_indication: "Can thiệp", investigations: "Xét nghiệm và thăm dò",
  follow_up: "Theo dõi", patient_instructions: "Hướng dẫn người bệnh",
};
const targets: Record<string, string> = {
  treatment_goals: "Mục tiêu", plan_methods: "Phương pháp chăm sóc",
  follow_up: "Lời dặn và theo dõi", special_care: "Theo dõi đặc biệt", health_education: "Hướng dẫn người bệnh",
  plan_diagnosis: "Chẩn đoán đã xác nhận",
  treatment_direction: "Hướng điều trị bằng thuốc",
  planned_investigations: "Kế hoạch xét nghiệm, thăm dò chính",
};
const categories = {
  other: "Tổng hợp",
  treatment_indications: "Điều trị và chăm sóc",
  rehabilitation_follow_up: "Phục hồi và theo dõi",
  disease_overview: "Tổng quan",
  clinical_symptoms: "Triệu chứng",
  diagnostic_criteria: "Chẩn đoán",
  imaging_findings: "Hình ảnh",
  surgical_indications: "Chỉ định phẫu thuật",
  postoperative_care: "Chăm sóc sau phẫu thuật",
};
const reasons: Record<string, string> = {
  invalid_or_duplicate_target: "Ô không hợp lệ hoặc trùng",
  source_outside_group: "Đoạn nguồn ngoài nhóm",
  invalid_record_reference: "Dẫn dữ kiện không có trong đầu vào",
  unverified_source_quote: "Câu trích không khớp đoạn nguồn",
  invalid_text: "Nội dung không hợp lệ",
};

const targetMessages = {
  accepted: "Có gợi ý qua kiểm tra kỹ thuật",
  missing_data: "Thiếu dữ kiện đã duyệt để tìm nguồn",
  no_source: "Chưa truy xuất được đoạn nguồn phù hợp",
  omitted: "Mô hình bỏ qua ô này",
  rejected: "Gợi ý bị loại khi kiểm tra",
  unavailable: "Chưa chạy được bước tạo gợi ý",
};

/** `names` are trace outcome keys, "section:target": two sections can write to the same form field. */
export function RagTargetStatuses({ trace, names }: { trace: RagTrace; names: readonly string[] }) {
  const rows = names.flatMap((name) => {
    const outcome = trace.target_outcomes?.[name];
    if (!outcome || outcome === "accepted") return [];
    const [section, target] = name.split(":");
    const rejection = outcome === "rejected" ? trace.metrics?.rejected.find((row) =>
      row.target === target && (row.section ?? section) === section) : undefined;
    const label = `${groups[section] ?? section} › ${targets[target] ?? target}`;
    return [{ name, label, message: targetMessages[outcome], reason: rejection && reasons[rejection.reason] }];
  });
  if (!rows.length) return null;
  return <ul>{rows.map(({ name, label, message, reason }) => <li key={name}>
    <b>{label}</b> · {message}{reason ? ` · ${reason}` : ""}
  </li>)}</ul>;
}

function JsonView({ value }: { value: unknown }) {
  return <pre className="trace-json">{JSON.stringify(value, null, 2)}</pre>;
}

export function RagTraceDetails({ trace, extraction }: { trace: RagTrace; extraction?: unknown }) {
  let output: unknown = trace.llm_output;
  if (trace.llm_output) {
    try {
      output = JSON.parse(trace.llm_output);
    } catch {
      output = trace.llm_output;
    }
  }
  return <details className="rag-trace">
    <summary>Xem hồ sơ, nguồn và phản hồi LLM</summary>
    <p>{trace.store === "supabase" ? "Supabase" : "Kho cục bộ"} · Tìm từ khóa · {trace.model ?? "Chưa có mô hình"}</p>
    {trace.error && <p role="alert">Lỗi xử lý <code>{trace.error}</code></p>}
    {extraction !== undefined && <details><summary>Bản trích xuất hồ sơ</summary><JsonView value={extraction} /></details>}
    {trace.retrieval && <details>
      <summary>Truy xuất · {trace.retrieval.candidate_count} ứng viên · {trace.retrieval.ms} ms</summary>
      <p>Từ khóa tìm kiếm <b>{trace.retrieval.terms.join(" · ")}</b></p>
      {Object.entries(trace.retrieval.groups).map(([group, rows]) => <div key={group}>
        <h4>{groups[group] ?? group}</h4>
        <ul>{rows.map(({ chunk_id, score }) => {
          const source = trace.retrieval?.passages[chunk_id];
          return <li key={chunk_id}>{source?.title ?? chunk_id} · {source?.category} · {score} điểm
            <div className="trace-id">{chunk_id} · phiên bản {source?.version}</div>
          </li>;
        })}</ul>
        {!rows.length && <p>Chưa tìm được đoạn phù hợp.</p>}
      </div>)}
    </details>}
    {trace.llm_input && <details><summary>Dữ liệu gửi tới LLM</summary><JsonView value={trace.llm_input} /></details>}
    {output !== undefined && <details><summary>Phản hồi nguyên bản của LLM · {trace.llm_ms} ms</summary>
      <JsonView value={output} />
    </details>}
    {trace.metrics && <p>{trace.metrics.accepted_count}/{trace.metrics.model_item_count} mục qua kiểm tra kỹ thuật
      {trace.metrics.rejected.length > 0 && <span> · {trace.metrics.rejected.map(({ target, reason }) =>
        `${target} (${reasons[reason] ?? reason})`).join(", ")}</span>}
    </p>}
  </details>;
}

type ImportRow = { url: string; result?: KnowledgeImportResult; error?: string };

export function KnowledgePage() {
  const [urls, setUrls] = useState("");
  const [category, setCategory] = useState<keyof typeof categories>("other");
  const [token, setToken] = useState("");
  const [rows, setRows] = useState<ImportRow[]>([]);
  const [progress, setProgress] = useState("");
  const [evaluation, setEvaluation] = useState<KnowledgeEvaluation | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState("");

  async function importUrls(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const queued = [...new Set(urls.split(/\r?\n/).map((url) => url.trim()).filter(Boolean))];
    if (!queued.length || progress) return;
    setRows([]);
    for (const [index, url] of queued.entries()) {
      setProgress(`Đang nạp ${index + 1}/${queued.length}`);
      try {
        const result = await api.importKnowledge(url, category, token);
        setRows((items) => [...items, { url, result }]);
      } catch (e) {
        setRows((items) => [...items, { url, error: (e as Error).message }]);
      }
    }
    setProgress("");
  }

  async function evaluate() {
    setError("");
    setEvaluation(null);
    setEvaluating(true);
    try {
      setEvaluation(await api.evaluateKnowledge());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEvaluating(false);
    }
  }

  function downloadEvaluation(value: KnowledgeEvaluation) {
    const blob = new Blob([JSON.stringify(value, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "vm21-rag-evaluation.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <main className="knowledge-page">
    <header className="knowledge-header">
      <a className="knowledge-link" href="/">← Lượt khám</a>
      <h1>Kho tài liệu RAG</h1>
    </header>
    <section className="knowledge-panel" aria-labelledby="import-heading">
      <h2 id="import-heading">Nạp tài liệu và vector</h2>
      <p>Nhập URL HTTPS công khai của tài liệu anh có quyền sử dụng. Hỗ trợ HTML, PDF có văn bản và văn bản thuần.</p>
      <form className="knowledge-form" onSubmit={(event) => void importUrls(event)}>
        <label>URL tài liệu · mỗi dòng một URL
          <textarea required rows={4} value={urls} onChange={(e) => setUrls(e.target.value)} spellCheck={false} />
        </label>
        <label>Nhóm mặc định khi đoạn không có tiêu đề phù hợp
          <select value={category} onChange={(e) => setCategory(e.target.value as keyof typeof categories)}>
            {Object.entries(categories).map(([value, name]) => <option value={value} key={value}>{name}</option>)}
          </select>
        </label>
        {!["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname) && <label>Mã truy cập kho tài liệu
          <input type="password" required value={token} onChange={(e) => setToken(e.target.value)} autoComplete="off" />
        </label>}
        <button className="btn btn-primary" type="submit" disabled={Boolean(progress) || evaluating}>Nạp vào Supabase</button>
      </form>
      <p role="status">{progress}</p>
      {rows.length > 0 && <ul className="knowledge-results">
        {rows.map(({ url, result, error: failure }) => <li key={url}>
          <b>{result?.title ?? url}</b>
          {result ? <p>{result.reused ? "Đã có" : "Đã nạp"} {result.chunks} đoạn · {result.embedding_model} · {result.dimensions} chiều</p>
            : <p role="alert">{failure}</p>}
          {result && <details><summary>Xem đoạn trích và mã tài liệu</summary>
            <p>{result.preview}</p><code>{result.document_id}</code>
          </details>}
        </li>)}
      </ul>}
    </section>
    <section className="knowledge-panel" aria-labelledby="eval-heading">
      <h2 id="eval-heading">Đánh giá tìm nguồn trên ca L4–L5</h2>
      <p>Chạy cách cũ và cách xếp hạng theo nhóm trên cùng bản trích xuất. Điểm và số ô qua kiểm tra hỗ trợ đối chiếu,
        còn mức độ phù hợp của nội dung cần được đọc cùng đoạn nguồn.</p>
      <button className="btn btn-primary" type="button" disabled={evaluating || Boolean(progress)} onClick={() => void evaluate()}>
        {evaluating ? "Đang so sánh…" : "Chạy so sánh"}
      </button>
      {error && <p role="alert">{error}</p>}
      {evaluation && <div className="knowledge-comparison">
        <button className="btn btn-quiet" type="button" onClick={() => downloadEvaluation(evaluation)}>Tải dấu vết JSON</button>
        <details><summary>Bản trích xuất chung của ca giả lập</summary><JsonView value={evaluation.extraction} /></details>
        <div className="knowledge-columns">
          {(["baseline", "grouped"] as const).map((name) => {
            const run = evaluation.runs[name];
            const metrics = run.trace?.metrics;
            return <article key={name}>
              <h3>{name === "baseline" ? "Cách cũ · chung nguồn" : "Cách mới · theo nhóm"}</h3>
              {metrics && <p>{metrics.accepted_count}/{metrics.target_count} ô có gợi ý · {metrics.document_count} tài liệu
                {metrics.source_target_count !== undefined && <> · {metrics.source_target_count}/{metrics.target_count} ô có đoạn được chọn</>}
              </p>}
              {metrics && <ul>
                {Object.entries(metrics.category_hits).map(([group, count]) => <li key={group}>
                  {groups[group]} · {count} đoạn đúng nhóm
                </li>)}
              </ul>}
              {run.trace?.target_outcomes && <RagTargetStatuses trace={run.trace}
                names={Object.keys(run.trace.target_outcomes)} />}
              {run.sections.flatMap((section) => section.items).map((item) => <details key={item.id}>
                <summary>{targets[item.target] ?? item.target}</summary>
                <p>{item.text}</p>
                <blockquote>{item.citation.excerpt}</blockquote>
              </details>)}
              {run.trace && <RagTraceDetails trace={run.trace} />}
            </article>;
          })}
        </div>
      </div>}
    </section>
  </main>;
}
