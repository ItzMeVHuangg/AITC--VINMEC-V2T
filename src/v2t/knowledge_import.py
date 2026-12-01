"""Import public knowledge documents into the existing Supabase staging tables."""

from __future__ import annotations

import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
from dataclasses import dataclass
from html.parser import HTMLParser
from io import BytesIO
from math import isfinite
from urllib.parse import urljoin, urlsplit

import httpx
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from src.v2t.treatment_rag import PassageStore

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1024
MAX_BYTES = 4 * 1024 * 1024
MAX_TEXT = 144_000
SKIP_TAGS = {"script", "style", "nav", "footer", "aside", "noscript", "svg"}
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "tr", "br", "article", "main"}
HEADING_TAGS = {f"h{level}" for level in range(1, 7)}
CATEGORIES = {
    "other", "disease_overview", "clinical_symptoms", "diagnostic_criteria", "imaging_findings",
    "treatment_indications", "rehabilitation_follow_up", "surgical_indications", "postoperative_care",
}
HEADING_CATEGORIES = {
    "postoperative_care": r"post.?operative|after surgery|sau mổ|hậu phẫu",
    "surgical_indications": r"surgery|surgical|phẫu thuật|can thiệp|ngoại khoa|thủ thuật|giải ép",
    "rehabilitation_follow_up": r"follow[ -]?up|reassess|return to work|recovery|see a gp|when to (seek|get)|"
    r"rehabilitation|theo dõi|khám lại|tái khám|phục hồi|mục tiêu",
    "imaging_findings": r"imaging|radiolog|mri|hình ảnh|cộng hưởng từ|cắt lớp vi tính",
    "diagnostic_criteria": r"diagnosis|diagnostic|chẩn đoán|xét nghiệm|cận lâm sàng|điện não đồ",
    "clinical_symptoms": r"symptoms|triệu chứng",
    "treatment_indications": r"treatment|exercise|self[ -]management|self[ -]care|điều trị|tập luyện|thuốc|nội khoa",
}


@dataclass(frozen=True)
class DocumentChunk:
    heading: str
    text: str


class PublicHttpsConnection(http.client.HTTPSConnection):
    """Connect to a validated address while keeping TLS validation on the requested host."""

    def __init__(self, host: str, address: str):
        super().__init__(host, timeout=12, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        raw_socket = socket.create_connection((self.address, self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw_socket, server_hostname=self.host)
        except BaseException:
            raw_socket.close()
            raise


def public_ip(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def fetch_public(url: str) -> tuple[str, str, bytes]:
    for _ in range(5):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.port not in (None, 443)):
            raise ValueError("Chỉ hỗ trợ URL HTTPS công khai.")
        host = parsed.hostname.encode("idna").decode()
        addresses = sorted({row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})
        if not addresses or any(not public_ip(address) for address in addresses):
            raise ValueError("URL phải trỏ đến địa chỉ mạng công khai.")
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        connection = PublicHttpsConnection(host, addresses[0])
        try:
            connection.request("GET", path, headers={"User-Agent": "VM21-Knowledge/1.0", "Accept-Encoding": "identity"})
            response = connection.getresponse()
            if response.status in (301, 302, 303, 307, 308) and response.getheader("Location"):
                url = urljoin(url, response.getheader("Location"))
                continue
            if response.status != 200:
                raise ValueError(f"Nguồn tài liệu trả HTTP {response.status}.")
            kind = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
            if kind not in {"text/html", "application/xhtml+xml", "application/pdf", "text/plain"}:
                raise ValueError("Chỉ hỗ trợ trang HTML, PDF có lớp văn bản và văn bản thuần.")
            content = response.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise ValueError("Tài liệu vượt giới hạn 4 MB.")
            return url.split("#", 1)[0], kind, content
        finally:
            connection.close()
    raise ValueError("Nguồn tài liệu chuyển hướng quá nhiều lần.")


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skipped = []
        self.in_title = False
        self.title = []
        self.text = []
        self.heading = []
        self.heading_tag = None
        self.parents: list[tuple[int, str]] = []
        self.sections: list[tuple[str, str]] = []

    def finish_section(self):
        text = "".join(self.text)
        if text.strip():
            self.sections.append((" › ".join(label for _, label in self.parents), text))
        self.text.clear()

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skipped.append(tag)
        elif tag == "title" and not self.skipped:
            self.in_title = True
        elif tag in HEADING_TAGS and not self.skipped:
            self.finish_section()
            self.heading_tag = tag
            self.heading.clear()
        elif tag in BLOCK_TAGS and not self.skipped:
            self.text.append("\n")

    def handle_endtag(self, tag):
        if self.skipped:
            if self.skipped[-1] == tag:
                self.skipped.pop()
        elif tag == "title":
            self.in_title = False
        elif tag == self.heading_tag:
            level = int(tag[1])
            label = " ".join("".join(self.heading).split())
            self.parents = [(depth, parent) for depth, parent in self.parents if depth < level]
            if label:
                self.parents.append((level, label))
            self.heading_tag = None
        elif tag in BLOCK_TAGS and not self.skipped:
            self.text.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.skipped:
            (self.heading if self.heading_tag else self.text).append(data)


def extract_document(url: str, kind: str, content: bytes) -> tuple[str, list[DocumentChunk]]:
    title = urlsplit(url).hostname or url
    if kind == "application/pdf":
        try:
            pdf = PdfReader(BytesIO(content))
            if pdf.is_encrypted or len(pdf.pages) > 40:
                raise ValueError("PDF có mật khẩu hoặc vượt giới hạn 40 trang.")
            title = str((pdf.metadata or {}).get("/Title") or title)
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        except PdfReadError as exc:
            raise ValueError("Không đọc được tệp PDF.") from exc
        sections = [("", text)]
    else:
        text = content.decode("utf-8-sig", errors="replace")
        sections = [("", text)]
        if kind != "text/plain":
            parser = PageText()
            parser.feed(text)
            parser.close()
            parser.finish_section()
            title = "".join(parser.title).strip() or title
            sections = parser.sections
    if sum(len(text) + len(heading) for heading, text in sections) > MAX_TEXT:
        raise ValueError("Văn bản sau trích xuất vượt giới hạn 144.000 ký tự.")
    chunks = [DocumentChunk(heading, chunk) for heading, text in sections for chunk in split_passages(text)]
    if not chunks:
        raise ValueError("Không trích được văn bản từ nguồn này.")
    return title[:300], list(dict.fromkeys(chunks))


def split_passages(text: str) -> list[str]:
    words = re.findall(r"\S+", text)
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for word in words:
        if len(word) > 1800:
            continue
        if current and size + len(word) > 1800:
            chunks.append(" ".join(current))
            current = current[-20:]
            size = sum(len(item) + 1 for item in current)
            if size + len(word) > 1800:
                current, size = [], 0
        current.append(word)
        size += len(word) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks


def passage_category(heading: str, fallback: str) -> str:
    for label in reversed(heading.split(" › ")):
        for category, pattern in HEADING_CATEGORIES.items():
            if re.search(pattern, label, re.IGNORECASE):
                return category
    return fallback


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class KnowledgeImport:
    def __init__(self, store: PassageStore, api_url: str, api_key: str):
        self.store = store
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key

    def embed(self, chunks: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=45, headers={"Authorization": f"Bearer {self.api_key}"}) as client:
            vectors = []
            for start in range(0, len(chunks), 32):
                batch = chunks[start:start + 32]
                response = client.post(f"{self.api_url}/embeddings", json={
                    "model": EMBEDDING_MODEL, "input": batch, "dimensions": EMBEDDING_DIM, "encoding_format": "float",
                })
                response.raise_for_status()
                rows = sorted(response.json()["data"], key=lambda row: row["index"])
                if [row["index"] for row in rows] != list(range(len(batch))):
                    raise ValueError("OpenAI trả thiếu embedding.")
                for row in rows:
                    vector = row["embedding"]
                    if len(vector) != EMBEDDING_DIM or not all(isfinite(number) for number in vector):
                        raise ValueError("OpenAI trả embedding không hợp lệ.")
                    vectors.append(vector)
            return vectors

    def run(self, url: str, category: str) -> dict:
        if category not in CATEGORIES:
            raise ValueError("Nhóm tài liệu không hợp lệ.")
        if not self.api_key or not self.store.url or not self.store.key:
            raise ValueError("Cần cấu hình OpenAI và Supabase trước khi nạp.")
        base_url, headers = self.store.connection()
        final_url, kind, content = fetch_public(url)
        title, passages = extract_document(final_url, kind, content)
        chunks = [passage.text for passage in passages]
        metadata = [(" › ".join(dict.fromkeys(filter(None, (title, passage.heading))))[:300],
                     passage_category(passage.heading, category)) for passage in passages]
        source_id = "vm21-url-" + digest(final_url)[:20]
        version_parts = [title, category, EMBEDDING_MODEL, *chunks]
        if any(section != title or label != category for section, label in metadata):
            version_parts.append(json.dumps(metadata, ensure_ascii=False))
        version = digest("\n".join(version_parts))[:20]
        document_id = f"{source_id}.{version}"
        document = {"document_id": document_id, "source_id": source_id, "title": title, "version": version,
                    "source_url": final_url, "license_status": "unknown",
                    "report": {"origin": "vm21_url_import", "chunks": len(chunks), "format": kind}}
        with httpx.Client(timeout=25, headers=headers) as client:
            response = client.get(f"{base_url}/kb_staging_chunks", params={
                "document_id": f"eq.{document_id}", "embedding_model": f"eq.{EMBEDDING_MODEL}",
                "embedding": "not.is.null", "select": "chunk_id",
            })
            response.raise_for_status()
            reused = len(response.json()) == len(chunks)
            if not reused:
                vectors = self.embed(chunks)
                response = client.post(f"{base_url}/kb_staging_documents", json=document,
                                       headers={"Prefer": "resolution=ignore-duplicates,return=minimal"})
                response.raise_for_status()
                rows = [
                    {"chunk_id": f"{document_id}:{i}", "document_id": document_id, "source_id": source_id,
                     "version": version, "source_url": final_url, "section": section, "section_index": i,
                     "category": label, "text": text, "content_hash": digest(text), "license_status": "unknown",
                     "embedding": json.dumps(vector, separators=(",", ":")), "embedding_model": EMBEDDING_MODEL}
                    for i, (text, vector, (section, label)) in enumerate(zip(chunks, vectors, metadata, strict=True))
                ]
                response = client.post(f"{base_url}/kb_staging_chunks", json=rows,
                                       headers={"Prefer": "resolution=merge-duplicates,return=minimal"})
                response.raise_for_status()
        return {"url": final_url, "title": title, "document_id": document_id, "chunks": len(chunks),
                "embedding_model": EMBEDDING_MODEL, "dimensions": EMBEDDING_DIM,
                "reused": reused, "preview": chunks[0][:400]}
