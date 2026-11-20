# VoiceForm — Mô tả sản phẩm và kịch bản video demo

> Vinmec AI Exploration Sprint — hồ sơ sàng lọc giữa kỳ (đợt 1: 20/11/2026).
> Tài liệu viết bằng tiếng Việt cho mentor chấm và để dựng video demo; các mục đánh số theo đúng bộ tiêu chí.
> Chỗ ghi **[Nhóm điền: …]** là thông tin nhóm cần bổ sung, không được để trống khi nộp.

## Tóm tắt

**VoiceForm ghi phiếu khám ngoại trú Ngoại thần kinh – Cột sống ngay trong lúc bác sĩ trò chuyện với bệnh nhân.**
Bác sĩ khám như bình thường; lời nói được nhận dạng tiếng Việt, chuẩn hóa thuật ngữ ("lờ bốn lờ năm" → L4-L5), rồi
được viết dần vào 53 mục của phiếu khám ngay trên màn hình. Mỗi mục đều kèm câu nói gốc làm bằng chứng. Hết buổi
khám, bác sĩ duyệt từng mục (xác nhận, sửa, bỏ) và xuất phiếu. AI chỉ viết **bản nháp**; không mục nào được coi là
đã xác nhận nếu bác sĩ chưa duyệt.

---

## Bước 1 — Điều kiện

| # | Điều kiện | Tình trạng | Bằng chứng |
|---|---|---|---|
| 01 | Nhu cầu được xác thực | Đạt | Báo cáo khảo sát tuần 1–2 (CP-02): quan sát trực tiếp và phỏng vấn tại phòng khám Ngoại thần kinh – Cột sống (xem A1). |
| 02 | Xác nhận từ khoa/phòng | **[Nhóm điền]** | [Nhóm điền: tên, chức danh bác sĩ/nhân viên đã xác nhận nhu cầu; hình thức xác nhận — email, biên bản, tin nhắn.] |
| 03 | An toàn người bệnh, đạo đức | Đạt | Xem mục "An toàn" bên dưới: bản nháp, có bằng chứng, bác sĩ duyệt từng mục, không tự ký, không chẩn đoán. |
| 04 | Dữ liệu và bảo mật | Đạt | 100% dữ liệu giả lập (20 hội thoại do nhóm viết, mã ca `MOCK_`); hệ thống từ chối mã ca thật. Luồng dữ liệu ở mục "Dữ liệu" bên dưới. |
| 05 | Nguyên mẫu đã thử *(không bắt buộc)* | Một phần | Demo chạy đầu-cuối trên web; đã đo trên 20 hội thoại giả lập (C1). **Chưa** thử với bác sĩ thật. |
| 06 | Hồ sơ đầy đủ, đúng hạn | **[Nhóm điền]** | [Nhóm điền: đối chiếu checklist 10 mục.] |

### An toàn người bệnh (điều kiện 03)

- **Chỉ là bản nháp.** Mọi mục AI ghi đều ở trạng thái "AI suy ra, chưa xác nhận" cho tới khi bác sĩ bấm xác nhận
  hoặc sửa. Không có nút "xác nhận tất cả". Mục chưa duyệt vẫn được xuất kèm nhãn chưa xác nhận.
- **Có bằng chứng hoặc để trống.** Mỗi mục phải trích nguyên văn câu nói; không có câu nói thì để trống. Bộ kiểm tra
  tự động (không dùng AI) loại mọi mục có trích dẫn không khớp, số không có trong câu nói, hoặc "Không" dựa trên câu
  trả lời mơ hồ ("không để ý") hay sai chủ đề.
- **Phân biệt "Không" và "Chưa hỏi".** "Không tê" ≠ không nhắc tới ≠ "chưa khám". Nhầm "chưa hỏi" thành "không" là
  lỗi nguy hiểm nhất (bỏ sót dấu hiệu cảnh báo), nên được đo riêng và phải bằng 0 (xem C1).
- **Không chẩn đoán, không gợi ý điều trị, không ghi vào bệnh án điện tử, không ký số.**
- Lời nói được coi là dữ liệu, không phải mệnh lệnh: câu nói không thể điều khiển AI làm việc khác.

### Dữ liệu và bảo mật (điều kiện 04)

```
Micro trình duyệt ─► nhận dạng giọng nói ─► chuẩn hóa thuật ngữ ─► trích xuất vào phiếu ─► kiểm tra bằng chứng
      ─► bác sĩ duyệt từng mục ─► xuất JSON
```

- Giai đoạn sprint: **chỉ dữ liệu giả lập**. Hệ thống từ chối mọi mã ca không bắt đầu bằng `MOCK_`.
- Để chạy được trên máy hiện có, nhận dạng giọng nói và trích xuất đang dùng OpenAI API — **chỉ với dữ liệu giả lập**,
  có khóa cứng trong code. Với dữ liệu thật, hệ thống có sẵn chế độ chạy **hoàn toàn nội bộ** (Whisper/PhoWhisper và mô
  hình ngôn ngữ chạy trên máy chủ của bệnh viện); chế độ cloud bị chặn.
- Audio không lưu trên máy chủ (file tạm bị xóa ngay sau nhận dạng); nhật ký chỉ ghi số lượng và thời gian, không ghi
  nội dung lời nói hay giá trị trong phiếu.
- Căn cứ pháp lý cần tuân thủ khi thử thật: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, Nghị định 13/2023/NĐ-CP;
  cần phê duyệt của khoa, CNTT Vinmec và đồng ý ghi âm của bệnh nhân.

---

## Bước 2 — Chấm điểm

### A · Nhu cầu và tác động (35 điểm)

**A1 — Mức độ nghiêm trọng, quy mô vấn đề**

- Bác sĩ khám ngoại trú vừa hỏi bệnh vừa gõ EForm (phiếu đánh giá ban đầu, bệnh sử, đơn thuốc, ký số 3 lần).
- Nhập liệu chiếm **8,5 phút (7–10 phút) trong một lượt khám 30 phút**; **2/7 lượt** quan sát bị quá giờ 5–15 phút.
- Mỗi bác sĩ khám **18–25 lượt/buổi** → khoảng **2,5–3,5 giờ nhập liệu mỗi buổi** (8,5 phút × 18–25 lượt; nhóm tự tính).
- Nhiều thông tin đã được nói ra trong lúc hỏi bệnh nhưng vẫn phải gõ lại; bác sĩ phải tự tạo phím tắt để xoay xở.
- Bác sĩ chia sẻ: *"Vừa nhập liệu vừa hỏi khám… tạo áp lực lớn, dễ mất tập trung."*

**A2 — Xác thực nhu cầu từ khoa/phòng**

[Nhóm điền: ai trong khoa đã xác nhận; trích lời xác nhận; số bác sĩ đã phỏng vấn. Nếu có, ghi kết quả bác sĩ xem demo.]

**A3 — Tác động kỳ vọng, đo lường được**

| Chỉ số | Hiện tại | Mục tiêu đề xuất | Cách đo |
|---|---|---|---|
| Thời gian hoàn thiện phần bệnh sử/khám | 8,5 phút/lượt | **≤ 5 phút/lượt** (giảm ≥ 40%) | Đồng hồ trong app so với mốc EForm 8 phút 30; mỗi lần xuất ghi thời gian ca vào nhật ký |
| Mục bác sĩ phải sửa khi duyệt | chưa đo | theo dõi | Nhật ký: số mục xác nhận / sửa / bỏ mỗi ca |
| Lỗi "Không" nguy hiểm (ghi Không khi chưa hỏi) | — | **0** | Bộ đánh giá trên ca giả lập (C1) |
| Độ chính xác trích xuất (F1) | — | ≥ 0,85 | Bộ đánh giá trên ca giả lập (C1) |

Quy đổi theo buổi: giảm 3,5 phút/lượt × 18–25 lượt ≈ **1–1,5 giờ/bác sĩ/buổi** (ước tính, cần đo thật).
Các mục tiêu trên là đề xuất kỹ thuật; ngưỡng cuối cùng do mentor và bác sĩ chốt.

### B · Giải pháp và khả thi (30 điểm)

**B1 — Phù hợp nhu cầu, tính mới**

- Giải đúng chỗ đau: bác sĩ không phải đổi cách khám, không phải đọc theo mẫu câu; phiếu được ghi **trong lúc nói**,
  không phải sau khi khám.
- Điểm mới so với ghi âm – tóm tắt thông thường:
  - **Ghi trực tiếp vào từng mục của phiếu** (53 mục có cấu trúc, có Có/Không/Chưa khám), không phải một đoạn tóm tắt
    tự do phải đọc lại.
  - **Mỗi mục kèm câu nói gốc**; bấm vào mục thấy ngay câu nguồn và nghe lại đúng đoạn audio.
  - **Hiểu hội thoại thật**: câu hỏi không bị coi là dữ kiện, lấy ý sau cùng khi bệnh nhân nói lại, câu trả lời mơ hồ
    thì để trống thay vì đoán.
  - **Thuật ngữ Ngoại thần kinh tiếng Việt**: từ điển 235 thuật ngữ + 66 cách đọc/nghe nhầm (Lasègue, L4-L5, VAS…).
- Đối chiếu trùng VSF: [Nhóm điền: kết quả đối chiếu với các dự án VSF/Vinmec đã có.]

**B2 — Khả thi kỹ thuật, độ hoàn thiện demo**

- Demo web chạy đầu-cuối: ghi âm trực tiếp / ca mẫu / dán hội thoại / tải audio → phiếu được ghi dần → duyệt → xuất JSON.
- Kiến trúc tách lớp: thay mô hình nhận dạng hoặc mô hình ngôn ngữ (cloud ↔ nội bộ) chỉ là đổi cấu hình.
- 185 kiểm thử tự động cho backend và 11 cho giao diện, gồm kiểm thử chặn dữ liệu thật và kiểm thử bộ lọc bằng chứng.
- Phần cứng chạy nội bộ dự kiến: máy có GPU 6 GB (RTX 4050) cho nhận dạng + mô hình 7B chạy lần lượt.

**B3 — Hợp quy trình, người dùng chấp nhận**

- Không thêm bước trong lúc khám: bấm ghi âm một lần, nói chuyện như bình thường.
- Duyệt nhanh: "Duyệt mục tiếp theo" đưa thẳng tới mục chưa duyệt; phím tắt A (xác nhận), S (sửa), X (bỏ), N (tiếp);
  bấm A hay X là tự sang mục kế.
- Phiếu in sẵn đủ 53 mục: bác sĩ nhìn thấy ngay mục nào đã có, mục nào còn trống để hỏi thêm.
- Kết quả xuất JSON có nguồn gốc từng mục (AI ghi / bác sĩ sửa / bác sĩ xác nhận), sẵn sàng nối vào EForm sau này.
- Mức chấp nhận của bác sĩ: [Nhóm điền nếu đã cho bác sĩ xem demo.]

### C · Bằng chứng thử nghiệm (15 điểm)

**C1 — Kết quả thử nghiệm trên dữ liệu mẫu**

Bộ thử: **20 hội thoại bác sĩ – bệnh nhân giả lập** (8 ca nói tương đối rõ, 12 ca lộn xộn: ậm ừ, nói lại, người nhà nói
thay, trả lời mơ hồ), mỗi ca có phiếu đáp án do nhóm lập. Đo ngày 19/11/2026 trên transcript chuẩn:

| Cách trích xuất | Độ chính xác (P) | Độ phủ (R) | F1 | Mục thừa | "Không" nguy hiểm | Thời gian/ca |
|---|---|---|---|---|---|---|
| Chỉ dùng luật | 0,971 | 0,368 | 0,533 | 1 | 0 | 0,01 s |
| **gpt-4.1 + prompt v3 (mặc định)** | **0,976** | **0,915** | **0,945** | **6** | **0** | **4,1 s** |

- So sánh 4 mô hình, chọn mô hình có F1 cao nhất **và** 0 lỗi "Không" nguy hiểm; hai mô hình khác cho lỗi này nên bị loại.
- Sau đợt đo đã thêm bộ lọc chặn đúng loại lỗi quan sát được (ví dụ "Sốt không? – Không" bị gán thành "không mang thai").
- **Giới hạn cần nói rõ:** đáp án do nhóm tự lập (cần bác sĩ mentor duyệt); chưa đo trên audio ghi âm thật (độ chính
  xác nhận dạng giọng nói chưa đo); chưa đo thời gian với bác sĩ thật.

### D · Triển khai, nhân rộng (12 điểm)

**D1 — Chi phí – lợi ích**

- Lợi ích: khoảng 1–1,5 giờ nhập liệu/bác sĩ/buổi (ước tính A3); giảm quá giờ; bác sĩ nhìn bệnh nhân thay vì màn hình.
- Chi phí: chế độ nội bộ cần một máy GPU cho mỗi [Nhóm điền: số phòng khám/máy dùng chung]; phần mềm mã nguồn mở
  (Whisper/PhoWhisper, Qwen). [Nhóm điền: báo giá phần cứng; chi phí API mỗi ca nếu dùng cloud được phê duyệt.]

**D2 — Lộ trình dữ liệu, pháp lý, nhân rộng**

1. Bác sĩ mentor duyệt từ điển thuật ngữ và 20 phiếu đáp án.
2. Thành viên nhóm ghi âm 20 kịch bản (≥ 3 giọng) → đo độ chính xác nhận dạng, chọn mô hình tiếng Việt.
3. Chuyển sang chạy hoàn toàn nội bộ; đo thời gian với bác sĩ trên ca giả lập so với gõ EForm.
4. Xin phê duyệt khoa + CNTT, quy trình đồng ý ghi âm → thí điểm có kiểm soát.
5. Nối kết quả vào EForm; mở rộng sang các khoa khác bằng cách thay danh mục mục phiếu và từ điển thuật ngữ.

### E · Đội ngũ (8 điểm)

**E1 — Đóng góp, cam kết của nhóm**

[Nhóm điền: thành viên, vai trò, phần việc đã làm, thời gian cam kết tới cuối sprint.]

---

## Kịch bản video demo (khoảng 3 phút)

Chuẩn bị: chạy với `OPENAI_API_KEY` (phiếu được ghi đầy đủ hơn nhiều so với chế độ chỉ dùng luật); trình duyệt toàn
màn hình; ca mẫu **"Thoát vị đĩa đệm L4-L5"** (case_001) hoặc **"Bệnh lý tủy cổ"** (case_003); tốc độ 1×.

| Thời gian | Hình ảnh | Lời thuyết minh (gợi ý) | Tiêu chí |
|---|---|---|---|
| 0:00–0:20 | Ảnh/số liệu khảo sát | "Bác sĩ Ngoại thần kinh mất 8,5 phút mỗi lượt khám 30 phút chỉ để gõ EForm; 2 trên 7 lượt quan sát bị quá giờ." | A1 |
| 0:20–0:35 | Màn hình bắt đầu, phiếu trống 53 mục | "VoiceForm để bác sĩ khám như bình thường; phiếu tự được ghi trong lúc nói." | B1, B3 |
| 0:35–1:25 | Bấm **Chạy** ca mẫu. Lời nói chạy bên trái, phiếu được ghi dần bên phải; dừng ở lúc mục "Đau lan", "Tê bì" được tick | "Bệnh nhân vừa nói 'đau lan xuống chân trái', mục Đau lan được ghi ngay, kèm câu nói gốc. Câu hỏi của bác sĩ không bị coi là dữ kiện." | B1, B2 |
| 1:25–1:45 | Chỉ vào chip mực xanh dưới câu nói; bấm chip → phiếu cuộn tới mục; câu nguồn tô vàng | "Mỗi mục đều truy được về câu nói. Không có câu nói thì để trống — AI không được đoán." | 03, B1 |
| 1:45–2:15 | Kết thúc khám → "Duyệt mục tiếp theo"; bấm A vài lần; sửa một mục (S); bỏ một mục (X) | "Bác sĩ duyệt từng mục, có phím tắt; không có nút xác nhận tất cả. Mục chưa duyệt vẫn là bản nháp." | 03, B3 |
| 2:15–2:30 | Bấm **Xác nhận và xuất**; thẻ kết quả: thời gian ca, số mục xác nhận/sửa/bỏ; mở JSON | "Kết quả có nguồn gốc từng mục, sẵn sàng nối vào EForm. Thời gian ca được so với mốc 8 phút 30." | A3, B3 |
| 2:30–2:50 | Bảng kết quả C1 | "Trên 20 hội thoại giả lập: F1 0,945, không có lỗi ghi 'Không' khi chưa hỏi." | C1 |
| 2:50–3:00 | Sơ đồ luồng dữ liệu, chữ "Dữ liệu giả lập · chạy nội bộ khi có dữ liệu thật" | "Bước tiếp theo: ghi âm thật, chạy nội bộ, đo với bác sĩ." | 04, D2 |

Cảnh tùy chọn (nếu có thời gian): một thành viên đóng vai bác sĩ và một người đóng vai bệnh nhân đọc kịch bản giả lập
`eval/scripts/case_001.txt`, bấm ghi âm trực tiếp để quay cảnh nói thật → phiếu được ghi.

### Nên và không nên nói trong video

- **Nên:** "bản nháp", "bác sĩ duyệt từng mục", "dữ liệu giả lập", "mục tiêu đề xuất", "đo trên 20 ca giả lập".
- **Không nên:** "chính xác 94,5% với bệnh nhân thật", "tiết kiệm 1,5 giờ" như số đã đo, "AI chẩn đoán", "tự động
  điền vào bệnh án" — các điều này chưa đúng hoặc chưa được đo.

### Checklist trước khi quay

- [ ] Có `OPENAI_API_KEY` trong `.env`, đã chạy thử ca mẫu một lần (kiểm tra mạng, độ trễ ~4 giây/lượt trích xuất).
- [ ] Mã ca bắt đầu bằng `MOCK_`; tên bác sĩ duyệt là tên giả (ví dụ `dr_mock`).
- [ ] Bấm **Ca mới** trước mỗi lần quay để đồng hồ bắt đầu từ 00:00.
- [ ] Tắt thông báo hệ điều hành; phóng to trình duyệt 100–110% cho chữ dễ đọc.
- [ ] Đã điền các mục **[Nhóm điền]** ở trên trước khi nộp hồ sơ.
