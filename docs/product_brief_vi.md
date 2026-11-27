# AI hỗ trợ ghi chép và gợi ý điều trị

## Phạm vi đề xuất ngày 27/11/2026

Trong một lượt khám, bác sĩ có thể xem lại hội thoại, đọc bản tóm tắt, duyệt dữ kiện trên phiếu khám và phiếu đánh giá ban đầu, rồi yêu cầu gợi ý cho từng ô điều trị. VM21 là ứng dụng chính. Bản gộp đã có ba biểu mẫu, bản tóm tắt kèm nguồn và luồng gợi ý đã kiểm tra với ca mô phỏng. [Luồng đã triển khai](../specs/outpatient_workflow.md)

| Bước trong lượt khám | Bác sĩ thấy gì? | Căn cứ để ghi |
|---|---|---|
| 1. Tóm tắt hội thoại | Lý do khám, diễn tiến, tiền sử, khám và xử trí đã được nhắc tới. Bấm một ý để xem đoạn hội thoại. | Mỗi ý giữ mã đoạn và câu trích. Trình điền phiếu có thể dùng các ý đã nhóm này nhưng phải đối chiếu lại lời gốc. |
| 2. Duyệt hồ sơ | Hai phiếu đầu hiển thị dữ liệu hành chính, số đo và dữ kiện hỏi/khám. Bác sĩ xác nhận, sửa, bỏ hoặc bổ sung ô trống. | Lời nói, số đo, dữ liệu tiếp nhận hoặc người nhập có nguồn riêng. Câu hỏi chưa trả lời và mục chưa hỏi để trống. |
| 3. Gợi ý theo trường | Bác sĩ chọn tạo gợi ý từ phiên bản hồ sơ vừa duyệt. Mỗi ý nêu trường đích, dữ kiện của ca và đoạn tài liệu chuyên môn đã duyệt. | Chỉ dùng dữ kiện đã xác nhận. Thiếu dữ kiện hoặc tài liệu phù hợp thì nêu lý do ở chính ô đó. |
| 4. Hoàn thiện | Bác sĩ nhận, sửa hoặc bỏ từng ý, sau đó xuất hồ sơ kèm nguồn. | Lưu bản gợi ý gốc và quyết định của người duyệt. Nếu dữ kiện đầu vào thay đổi, các ý phụ thuộc cần duyệt lại. |

Ví dụ giả lập: khi bác sĩ nói “tôi dự kiến cho làm xét nghiệm”, bản ghi có thể điền nháp **Kế hoạch xét nghiệm, thăm dò chính** và dẫn lại câu nói. **Kết quả xét nghiệm** và **Đã xử lý** vẫn trống. Nếu sau đó trợ lý cũng gợi ý cùng xét nghiệm, giao diện đối chiếu với kế hoạch đã có để bác sĩ xử lý một lần.

### Chỉ mục 14 ảnh dùng để đối chiếu

Mã dưới đây là bốn chữ số cuối của tiền tố thời gian trong tên JPG tại `img-fields/` ở thư mục cha của repo. Bảng chỉ ghi nhãn và cấu trúc biểu mẫu. Các ô có giá trị, ô được chọn, thông tin người bệnh và chữ ký trong ảnh không dùng làm mặc định hoặc dữ liệu mẫu.

| Mã ảnh | Nội dung đọc được | Ứng dụng vào thiết kế |
|---|---|---|
| 7785 | Phiếu khám trên màn hình, đánh giá chung, sinh hiệu, thông tin buổi khám, lý do, tiền sử bản thân/gia đình, dị ứng, bệnh sử | Đối chiếu phiếu khám; sinh hiệu được dùng lại ở phiếu đánh giá. |
| 7836 | Bảng thuốc tại nhà, bốn phần khám lâm sàng, chẩn đoán ban đầu, xét nghiệm/thăm dò chính và chẩn đoán ra viện | Dòng thuốc lặp; phân biệt từng thời điểm chẩn đoán. |
| 7864 | Đã xử lý, điều trị, lời dặn, hẹn tái khám, tình trạng ra viện; khối nhập nội trú | Thêm nhánh chuyển nội trú khi có quyết định. |
| 7890, 7916 | Các góc chụp chồng lặp của thông tin khác, trạng thái bệnh nhân và xác nhận | Metadata nghiệp vụ; tránh đếm một trường hai lần. |
| 7942, 7968, 7993 | Bản in hành chính, hỏi bệnh, khám, điều trị ngoại trú, tổng kết bệnh án và bàn giao hồ sơ | Chi tiết hành chính, thuốc, chẩn đoán và cách tái sử dụng trường khi in. |
| 8019, 8045, 8071 | Các phần của y lệnh kháng sinh dự phòng trước phẫu thuật tiêu hóa | Mẫu nghiệp vụ riêng gồm chẩn đoán, điều kiện áp dụng, thời gian/loại phẫu thuật, lựa chọn thuốc và xác nhận thực hiện. Tách khỏi phạm vi gợi ý ngoại trú. |
| 8098, 8126, 8153 | Phiếu khai thác tiền sử dùng thuốc cho người lớn, hai bảng thuốc/thực phẩm chức năng và đánh giá tuân thủ | Nguồn mở rộng cho tiền sử thuốc; lưu được nhiều dòng và thời điểm liều cuối. |

Trong 14 ảnh chưa thấy toàn bộ màn hình mang tiêu đề **Đánh giá ban đầu người bệnh ngoại trú thông thường** hoặc **Kế hoạch điều trị và chăm sóc**. Danh sách ở hai mục này dựa trên ghi chép của người dùng. Chỗ có đối chiếu trực tiếp với một trường ở phiếu khác được ghi rõ bên dưới. Tên kỹ thuật có dấu ngoặc ngược là khóa VM21 hiện có, trừ nơi ghi rõ là đề xuất.

### Phiếu khám ngoại trú

| Mục | Trường và cấu trúc cần giữ | Đối chiếu VM21 và cách điền |
|---|---|---|
| I. Hành chính | Họ tên, ngày sinh, tuổi, giới, nghề nghiệp, dân tộc, ngoại kiều, địa chỉ, nơi làm việc; đối tượng (BHYT, thu phí, miễn, khác), số thẻ và hạn BHYT; người liên hệ, địa chỉ và điện thoại; thời điểm đến khám, nơi giới thiệu/tự đến, chẩn đoán nơi giới thiệu. Màn hình còn có mã người bệnh/lượt khám, phòng khám, bác sĩ khám, thời gian khám. | Nguồn ưu tiên là tiếp nhận hoặc nhân viên nhập. VM21 có mã ca kỹ thuật và `age_years`; mã ca thử chưa phải mã hành chính. Tuổi dùng cho sàng lọc cần tính tại ngày khám. |
| II. Lý do vào viện / đến khám | Văn bản ngắn theo lời người bệnh. | `chief_complaint`. Giữ lý do đến khám riêng với chẩn đoán. |
| III.1. Quá trình bệnh lý | Khởi phát, diễn tiến, triệu chứng và điều trị trước khi đến khám. | Thêm ô diễn tiến; dùng `symptom_duration`, `radiating_pain`, `numbness`, `weakness`, `prior_treatment` khi có căn cứ. |
| III.2–3. Tiền sử bệnh và dị ứng | Tiền sử bản thân, gia đình, phẫu thuật; tiền sử dị ứng và chất dị ứng nếu biết. | `medical_history`, `previous_surgery`, `allergies` đã có; cần phần gia đình riêng và trạng thái dị ứng có cấu trúc, dùng chung với đánh giá ban đầu. |
| III.4. Thuốc đang dùng tại nhà | Có dùng thuốc hay không/chưa rõ; mỗi thuốc một dòng: tên, nồng độ/hàm lượng nếu có, liều, số ngày, đường dùng, ngày/thời điểm dùng gần nhất. Màn hình ghi “Liều/số ngày”, bản in ghi “Liều dùng/ngày”. | `current_medications` hiện là văn bản đơn. Giữ nguyên cách diễn đạt khi đơn vị hoặc ý nghĩa chưa rõ. Bác sĩ có thể ghi lại liều bệnh nhân đã dùng. Đây là tiền sử dùng thuốc. |
| IV.1. Khám lâm sàng | Toàn thân; chuyên khoa; tim mạch và hô hấp; các bộ phận khác. | Tách bốn ô. Giữ các trường khám thần kinh chi tiết như `motor_strength`, `sensory_exam`, `reflexes`, `straight_leg_raise` dưới khám chuyên khoa; từng phát hiện giữ bằng chứng. |
| IV.2–4. Chẩn đoán và thăm dò | Chẩn đoán ban đầu, chẩn đoán khác nếu ghi; các xét nghiệm/thăm dò chính cùng kết quả đã có; chẩn đoán khi ra viện (bệnh chính, bệnh kèm, mã ICD nếu có). | `working_diagnosis`, `icd10` và bốn trường `mri_report_text`, `xray_report_text`, `emg_eeg_report_text`, `other_tests` là điểm xuất phát. Tách mã theo lần chẩn đoán. Bệnh chính khi ra viện do bác sĩ xác nhận. |
| IV.5. Đã xử lý | Thuốc đã dùng trong lượt khám, chăm sóc hoặc can thiệp đã thực hiện. | Thêm trường sự kiện đã thực hiện. Chỉ ghi từ lời xác nhận hoặc hồ sơ thực hiện có nguồn. |
| IV.6–8. Hướng điều trị, lời dặn và hẹn | Hướng điều trị; lời dặn và theo dõi; ngày hẹn tái khám. | Ba trường riêng. Kế hoạch bác sĩ đã nói có thể trích từ hội thoại. Gợi ý mới ở bước 3 có nhãn riêng. Ghi riêng khoảng tái khám dự kiến và ngày hẹn được xác nhận. |
| IV.9. Tình trạng người bệnh ra viện | Khỏi / Đỡ (bản in: Đỡ, giảm) / Chưa thay đổi / Nặng hơn / Khác. | Một lựa chọn do người khám đánh giá; cho phép bỏ trống trước khi đánh giá. |

**Cách giữ 53 trường của VM21.** Danh mục hiện tại có 6 trường triệu chứng, 6 trường khám thần kinh, 5 trường tiền sử, 4 trường cận lâm sàng, 3 trường đánh giá, 22 dấu hiệu cảnh báo và 7 trường an toàn thuốc. Năm nhóm đầu cung cấp dữ kiện cho phiếu khám. Hai nhóm sau vẫn cần cho phần chuyên khoa và bước gợi ý, kể cả khi mẫu in thiếu ô tương ứng. Ví dụ, cân nặng có thể dùng lại từ cùng lần đo, còn chức năng thận (`egfr`, `renal_impairment`) chỉ có giá trị khi hồ sơ có căn cứ riêng. Trường không xuất hiện trên mẫu in vẫn giữ được nguồn và trạng thái duyệt trong bản xuất chi tiết.

**Chi tiết bổ sung từ ảnh.** Khi chuyển nội trú, ảnh 7864 có lý do chuyển, kế hoạch tiếp theo, tình trạng hiện tại, nơi nhận và cờ dùng biên bản bàn giao. Ảnh 7890/7916 có bác sĩ chính, bác sĩ được ủy quyền, chuyển nội soi, xác nhận bệnh tật, nghỉ việc hưởng BHXH, xác nhận người mẹ không đủ sức khỏe chăm sóc con và trạng thái bệnh nhân. Đây là dữ liệu quy trình do nhân viên xác nhận.

Bản in có khoảng ngày điều trị ngoại trú và phần **Tổng kết bệnh án** gồm diễn biến, kết quả cận lâm sàng có giá trị chẩn đoán, bệnh chính/kèm theo, phương pháp điều trị, tình trạng ra viện, hướng điều trị tiếp theo. Phần bàn giao có loại và số tờ hồ sơ/phim/ảnh, người giao, người nhận, ngày và bác sĩ điều trị. Khi cùng một dữ kiện xuất hiện trên màn hình và bản in, nên hiển thị từ cùng giá trị đã duyệt.

Phiếu tiền sử dùng thuốc cho người lớn ghi thêm tiền sử rượu/thuốc lá, nhóm thuốc điều trị mạn tính và thuốc dùng ngoài. Hai bảng **Thuốc** và **Thực phẩm chức năng** có tên/hàm lượng, liều/cách dùng, thời gian dùng liều cuối, kế hoạch dùng thuốc, lưu ý và nguồn. Phần tuân thủ ghi khó khăn khi dùng thuốc, người hỗ trợ, hiểu biết của người bệnh và ghi chú khác. Các trường này là phần mở rộng của đối chiếu thuốc; kế hoạch có sẵn trong phiếu thuốc phải giữ nguồn của người ghi.

### Đánh giá ban đầu người bệnh ngoại trú thông thường

| Mục | Trường, lựa chọn và điều kiện hiển thị | Đối chiếu VM21 |
|---|---|---|
| 1. Đánh giá chung | Ghi nhận chung của người đánh giá. | Thêm ô riêng, có người ghi và thời điểm. |
| 2. Dấu hiệu sinh tồn | Mạch (lần/phút), nhiệt độ (°C), huyết áp tâm thu/tâm trương (mmHg), SpO₂ (%), nhịp thở (lần/phút), cân nặng (kg), chiều cao (cm), BMI, ghi chú. | Ảnh 7785 xác nhận các số đo và BMI; ghi chú theo ghi chép. Có `weight_kg`. Liên kết cùng lần đo ở hai phiếu. Nếu tính BMI, lưu nguồn là phép tính từ cân nặng và chiều cao cùng lần đo. |
| 3. Dị ứng | Không / Không xác định / Có. Nếu Có, ghi chất dị ứng (có thể có nhiều chất). | `allergies` là văn bản. “Không xác định” là câu trả lời đã ghi; chưa hỏi vẫn để trống. |
| 4. Đau | Không / Có. Nếu Có: điểm đau, vị trí, ngày/thời điểm khởi phát, tần suất (theo cơn / liên tục / khi kích thích / khác), tính chất; đã dùng thuốc giảm đau chưa. Nếu đã dùng: danh sách thuốc và hiệu quả (tốt / không tốt / không áp dụng theo ghi chép). | Có `pain_vas`; cần các ô điều kiện. Liên kết thuốc giảm đau với dòng thuốc tại nhà khi là cùng một thuốc. Trống điểm đau không đồng nghĩa với điểm 0. |
| 5–6. Có thai, cho con bú | Hai câu độc lập, mỗi câu có Không / Có / Không áp dụng. | `pregnancy`, `breastfeeding` hiện là `finding`. Cần biểu diễn “không áp dụng” riêng với âm tính, chưa đánh giá và chưa có dữ liệu. |
| 7. Sàng lọc bệnh dịch truyền nhiễm trong 14 ngày | C1 đi du lịch/đến vùng dịch (danh sách vùng thay đổi theo thời điểm), C2 tiếp xúc gần người hoặc động vật nghi nhiễm/mắc bệnh: mỗi câu Không / Có. C3 chọn triệu chứng: sốt, “ho và khó thở”, phát ban, tiêu chảy, không. | Thêm nhóm câu hỏi có mốc 14 ngày và phiên bản. “Không” loại trừ các triệu chứng đã chọn. Trường `fever` chuyên khoa thiếu ngữ cảnh của câu hỏi này. |
| 8. Kết quả sàng lọc | Âm tính / dương tính; lưu người xác nhận hoặc phiên bản quy tắc, tuổi tại lượt khám và các câu trả lời nguồn. | Theo ghi chép, nhóm ≤ 6 tuổi dương tính nếu C1 hoặc C2 là Có. Với nhóm > 6 tuổi ghi “Câu 1 hoặc câu 2 trả lời CÓ, và/khi người bệnh có 2 triệu chứng trở lên tại câu 3”. Cần xác nhận phép kết hợp và cách đếm “ho và khó thở”. |

Để chốt quy tắc, cần khoa điền kết quả mong đợi cho ba ca giả lập: đúng 6 tuổi, C1 Có và không triệu chứng; trên 6 tuổi, C2 Có và một triệu chứng; trên 6 tuổi, cả C1/C2 Không và có hai triệu chứng. Hai ca sau phân biệt cách hiểu **và** với **hoặc**. Khi chưa rõ phiên bản quy tắc hoặc thiếu đầu vào quyết định, giữ câu trả lời gốc, để kết quả tự tính ở trạng thái chờ xác nhận.

### Kế hoạch điều trị và chăm sóc

“Yêu cầu đặc biệt về chăm sóc và theo dõi” xuất hiện hai lần trong ghi chép. Bản tổng hợp dùng một trường cho đến khi có mẫu gốc cho thấy hai vị trí mang ý nghĩa khác nhau.

| Trường đích theo ghi chép | Dữ liệu có thể dùng từ VM20 | Cách đưa vào VM21 |
|---|---|---|
| Chẩn đoán | `working_diagnosis` | Ưu tiên chẩn đoán bác sĩ đã ghi trong hồ sơ. Mọi đề xuất chẩn đoán làm việc là một mục cần duyệt. |
| Phương pháp điều trị và kế hoạch chăm sóc chính; hướng điều trị trên phiếu khám | `non_pharmacological`, `medication`, `procedure_indication` | Hiển thị từng phương án để chọn trường đích. Phạm vi thuốc của VM20 là tên hoạt chất và nhóm, cần danh mục được duyệt. Giữ riêng tiền sử thuốc, phương án và xử trí thực tế. |
| Kế hoạch xét nghiệm, thăm dò chính | `investigations` | Ghi xét nghiệm dự kiến. Kết quả đã có thuộc IV.3 của phiếu khám. |
| Yêu cầu đặc biệt về chăm sóc và theo dõi | `follow_up` | Chỉ chuyển ý phù hợp với yêu cầu theo dõi cụ thể. |
| Phân cấp chăm sóc | Chưa có mục tương ứng | Nhân viên có thẩm quyền chọn cấp; danh mục và người được nhập cần xác nhận. |
| Kế hoạch giáo dục sức khỏe (GDSK); lời dặn và theo dõi trên phiếu khám | `patient_instructions`, `follow_up` | Duyệt ý giáo dục, lời dặn, nội dung theo dõi theo đúng ô đích. Bác sĩ xác nhận ngày hẹn thực tế. |
| Mục tiêu | `treatment_goals` | Duyệt từng mục tiêu; lưu riêng với kết quả đạt được. |
| Kết quả | Chưa có mục tương ứng | Ghi nhận đánh giá thực tế sau điều trị/chăm sóc, kèm thời điểm và người đánh giá. |
| Người xây dựng | Thông tin người dùng/nhân viên | Điền từ danh tính nhân viên xác thực hoặc do nhân viên xác nhận; lưu riêng với nguồn AI và người duyệt. |

### Thứ tự điều chỉnh và tiêu chí kiểm tra

1. **Chốt danh mục biểu mẫu.** Đối chiếu hai phiếu còn thiếu ảnh, lựa chọn “không áp dụng”, mục chăm sóc trùng, nghĩa của “liều/số ngày” và quy tắc sàng lọc với khoa. Bổ sung kiểu dữ liệu cho lựa chọn, nhiều lựa chọn, ngày và dòng thuốc lặp. Giữ ánh xạ 53 trường cũ, kể cả dấu hiệu cảnh báo và an toàn thuốc, để đọc lại các ca đã có.
2. **Mở rộng bước ghi chép của VM21.** Bổ sung bản tóm tắt và bố cục ba phiếu. Kiểm thử bằng hội thoại giả lập có hai thuốc, một trường bị phủ định, một câu hỏi chưa trả lời, một chỉ định dự kiến. Từng ô trích xuất và từng ý tóm tắt phải truy ngược được về đoạn nguồn; phụ lục in và các phiếu dùng chung cùng lần đo.
3. **Nối phần gợi ý vào hồ sơ đã duyệt.** Chuyển các phần phù hợp của VM20 vào VM21 qua ánh xạ trường. Xuất riêng các trường đã duyệt cho bước gợi ý vì bản xuất VM21 hiện còn chứa mục chưa duyệt. Mỗi gợi ý mang trường đích, phiên bản hồ sơ, tham chiếu dữ kiện, tài liệu và trạng thái duyệt. Thử ca thiếu tài liệu, dữ kiện bị bác sĩ sửa, hai gợi ý cùng đích và mục bị bác sĩ từ chối.
4. **Đo hai bước riêng.** Với ghi chép, đo độ đúng từng trường, dẫn nguồn, lỗi biến “chưa hỏi” thành “không” và thời gian duyệt. Với gợi ý, kiểm tra đúng trường đích và căn cứ, tỷ lệ bác sĩ nhận/sửa/bỏ, thời gian hoàn tất; thử cả khi bộ gợi ý tắt. Điểm F1 của 20 ca VM21 hiện có chỉ phản ánh bước trích xuất trên danh mục cũ.

VM20 đã có API copilot, hợp đồng dữ liệu cho tám mục, bộ truy xuất tài liệu và cơ chế kiểm tra đầu ra. Theo backlog VM20, phần truy xuất theo từng mục, sinh toàn bộ phác đồ, kiểm tra từng mục và giao diện duyệt phác đồ còn là việc tiếp theo (T-060–T-064). ADR 17 ghi nhận **0 đoạn tài liệu đã được duyệt chuyên môn tại lần kiểm tra 18/11/2026**. Cần kiểm lại kho tài liệu trước khi đánh giá khả năng sử dụng cho ca thật. [Định hướng sản phẩm trong VM21](../specs/product_vision.md)

---

## Hồ sơ sàng lọc giữa kỳ và kịch bản demo VoiceForm ngày 20/11/2026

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
