"""Rewrite the synthetic visit scripts so every case carries what the three outpatient forms and a treatment plan need.

T-045 (ADR 14). Each numbered case keeps its original turns (and their gold) and gains natural turns: medical history,
allergies, home medications and pain details mid-visit; the nurse's vital signs, general examination, the working
diagnosis, management, advice and follow-up at the end. Turns are renumbered and gold evidence is remapped. The two
L4-L5 demos are rewritten whole. Every gold quote is checked against its turn. SYNTHETIC data only (invariant 5).

Run:  .venv/Scripts/python.exe eval/author_samples.py
Idempotent: it rebuilds from the pre-T-045 files at git commit ORIGIN, cached in eval/scripts/originals/ (git-ignored).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parent / "scripts"
ORIGINALS = ROOT / "originals"
ORIGIN = "6d47310"  # last commit with the original scripts


def T(label: str, speaker: str, text: str) -> tuple[str, str, str]:  # noqa: N802
    return (label, speaker, text)


def G(name: str, status: str, value=None, *quotes: tuple[str, str]) -> dict:  # noqa: N802
    return {"name": name, "status": status, "value": value, "quotes": list(quotes)}


def screening(addr: str, ans_travel: str, ans_sym: str, who: str = "BN", fever: bool = True, english: bool = False):
    """Infection screening, 14 days: travel / contact, then symptoms (fever asked only where the case has not)."""
    if english:
        q2 = "Any fever, cough, shortness of breath, rash or diarrhea?" if fever else \
            "Any cough, shortness of breath, rash or diarrhea?"
        return [T("sc1", "BS", "In the last two weeks, have you traveled anywhere or been around anyone who was sick?"),
                T("sc2", who, ans_travel), T("sc3", "BS", q2), T("sc4", who, ans_sym)]
    q2 = f"Hai tuần nay {addr} có sốt, ho, khó thở, nổi ban hay tiêu chảy gì không?" if fever else \
        f"Ngoài chuyện đó, hai tuần nay {addr} có ho, khó thở, nổi ban hay tiêu chảy gì không?"
    return [T("sc1", "BS", f"Hai tuần nay {addr} có đi đâu xa, về vùng đang có dịch, hay tiếp xúc ai đang ốm sốt, ho không?"),
            T("sc2", who, ans_travel), T("sc3", "BS", q2), T("sc4", who, ans_sym)]


def fever_gold() -> dict:
    return G("fever", "negative", None, ("sc3", "có sốt, ho"), ("sc4", ""))


CASES: dict[str, dict] = {}

CASES["case_001"] = dict(
    after={"s10": [
        T("h1", "BS", "Anh có bệnh gì trước đây không, huyết áp, tiểu đường hay dạ dày chẳng hạn?"),
        T("h2", "BN", "Dạ em khỏe, chưa bị bệnh gì."),
        T("h3", "BS", "Có dị ứng thuốc gì không?"),
        T("h4", "BN", "Không ạ, em chưa dị ứng gì."),
        T("h5", "BS", "Ở nhà anh đang uống thuốc gì?"),
        T("h6", "BN", "Em chỉ uống paracetamol lúc đau, đỡ được chút ít."),
        T("h7", "BS", "Đau kiểu âm ỉ hay nhói lên, lúc nào đau nhiều nhất?"),
        T("h8", "BN", "Đau âm ỉ suốt, cứ ngồi lâu hay cúi xuống là nhói lên."),
        *screening("anh", "Không ạ, em chỉ đi làm rồi về nhà.", "Không có gì cả."),
    ]},
    end=[
        T("v1", "BS", "Lúc nãy điều dưỡng đo cho anh: mạch 76, huyết áp 125/80, nhiệt độ 36,7 độ, nhịp thở 16, SpO2 98%. Anh cao bao nhiêu, nặng bao nhiêu?"),
        T("v2", "BN", "Em cao 1m70, nặng 68 cân."),
        T("e1", "BS", "Toàn trạng ổn, da niêm hồng, không phù. Tim đều, phổi thông khí tốt hai bên."),
        T("d1", "BS", "Chẩn đoán ban đầu: đau rễ L5 trái do thoát vị đĩa đệm L4-L5."),
        T("p1", "BS", "Mình điều trị bảo tồn trước: thuốc giảm đau, giãn cơ và tập vật lý trị liệu. Anh tránh mang vác nặng, tránh ngồi lâu; nếu chân yếu đi hoặc bí tiểu thì vào viện ngay. Hai tuần nữa anh quay lại tái khám."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh mạn tính", ("h2", "em khỏe, chưa bị bệnh gì")),
        G("allergies", "present", "không", ("h4", "em chưa dị ứng gì")),
        G("current_medications", "present", "paracetamol lúc đau", ("h6", "uống paracetamol lúc đau")),
        fever_gold(),
        G("weight_kg", "present", 68, ("v2", "nặng 68 cân")),
        G("working_diagnosis", "present", "đau rễ L5 trái do thoát vị đĩa đệm L4-L5", ("d1", "đau rễ L5 trái do thoát vị đĩa đệm L4-L5")),
        G("clinician_notes", "present", "điều trị bảo tồn: giảm đau, giãn cơ, vật lý trị liệu; tái khám sau 2 tuần",
          ("p1", "Mình điều trị bảo tồn trước: thuốc giảm đau, giãn cơ và tập vật lý trị liệu")),
    ],
)

CASES["case_002"] = dict(
    after={"s10": [
        T("h1", "BS", "Chị có bệnh gì từ trước không?"),
        T("h2", "BN", "Dạ không, em vẫn khỏe."),
        T("h3", "BS", "Có dị ứng thuốc gì không?"),
        T("h4", "BN", "Không ạ."),
        T("h5", "BS", "Mấy hôm nay chị có uống thuốc gì không?"),
        T("h6", "BN", "Em có uống mấy viên giảm đau mua ở hiệu thuốc, không đỡ mấy."),
        T("h7", "BS", "Chị có đang mang thai hay cho con bú không?"),
        T("h8", "BN", "Dạ không, cả hai đều không."),
        *screening("chị", "Không ạ, em ở nhà suốt.", "Không có ạ.", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo rồi: mạch 92, huyết áp 130/85, nhiệt độ 37 độ, nhịp thở 18, SpO2 98%. Chị nặng bao nhiêu cân?"),
        T("v2", "BN", "Em cao 1m58, nặng 55 cân."),
        T("e1", "BS", "Da niêm hồng, không phù. Tim đều, phổi không rales. Cầu bàng quang căng."),
        T("p1", "BS", "Tôi đặt sonde tiểu cho chị, chuyển sang cấp cứu chụp MRI ngay và mời ngoại thần kinh hội chẩn mổ cấp cứu. Từ giờ chị nhịn ăn uống nhé."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh trước đây", ("h2", "em vẫn khỏe")),
        G("allergies", "present", "không", ("h3", "Có dị ứng thuốc gì không"), ("h4", "Không ạ")),
        G("current_medications", "present", "thuốc giảm đau mua ở hiệu thuốc", ("h6", "uống mấy viên giảm đau mua ở hiệu thuốc")),
        G("pregnancy", "negative", None, ("h7", "đang mang thai"), ("h8", "cả hai đều không")),
        G("breastfeeding", "negative", None, ("h7", "cho con bú"), ("h8", "cả hai đều không")),
        G("weight_kg", "present", 55, ("v2", "nặng 55 cân")),
    ],
    extend={"clinician_notes": ("chụp MRI cấp cứu; đặt sonde tiểu, hội chẩn ngoại thần kinh mổ cấp cứu",
                                ("p1", "chuyển sang cấp cứu chụp MRI ngay và mời ngoại thần kinh hội chẩn mổ cấp cứu"))},
)

CASES["case_003"] = dict(
    after={"s12": [
        T("h1", "BS", "Bác bị huyết áp bao lâu rồi ạ?"),
        T("h2", "BN", "Huyết áp cao chục năm nay rồi, uống thuốc đều."),
        T("h3", "BS", "Cổ bác có đau không?"),
        T("h4", "BN", "Không đau, chỉ tê với vụng tay thôi."),
        *screening("bác", "Không, tôi ở nhà với con cháu.", "Không có gì."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo cho bác: mạch 80, huyết áp 140/85, nhiệt độ 36,6 độ, nhịp thở 18, SpO2 97%. Bác cao bao nhiêu, nặng bao nhiêu?"),
        T("v2", "BN", "Tôi cao 1m65, nặng 62 cân."),
        T("e1", "BS", "Toàn trạng ổn, không phù. Tim đều, phổi không rales."),
        T("p1", "BS", "Tôi cho bác nhập viện, mời hội chẩn phẫu thuật giải ép tủy cổ. Trong lúc chờ bác đeo nẹp cổ mềm, tránh ngã, không xoa bóp hay bẻ cổ. Tuần sau có kết quả hội chẩn thì hẹn bác."),
    ],
    gold=[
        G("medical_history", "present", "tăng huyết áp", ("h2", "Huyết áp cao chục năm nay rồi")),
        fever_gold(),
        G("weight_kg", "present", 62, ("v2", "nặng 62 cân")),
        G("clinician_notes", "present", "nhập viện, hội chẩn phẫu thuật giải ép tủy cổ, đeo nẹp cổ mềm",
          ("p1", "Tôi cho bác nhập viện, mời hội chẩn phẫu thuật giải ép tủy cổ")),
    ],
)

CASES["case_004"] = dict(
    after={"s9": [
        T("h1", "BS", "Bà có dị ứng thuốc gì không?"),
        T("h2", "Người nhà", "Mẹ cháu không dị ứng thuốc gì ạ."),
        T("h3", "BS", "Bà đau kiểu gì, lúc nào thì đỡ?"),
        T("h4", "BN", "Mỏi rồi tê buốt hai chân, ngồi xuống cúi người một lúc là đỡ."),
        *screening("bà", "Không, mẹ cháu ở nhà suốt.", "Không có gì ạ.", who="Người nhà"),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo cho bà: mạch 88, huyết áp 145/80, nhiệt độ 36,5 độ, nhịp thở 18, SpO2 96%. Bà nặng bao nhiêu?"),
        T("v2", "Người nhà", "Mẹ cháu cao 1m50, nặng 48 cân."),
        T("e1", "BS", "Da niêm hồng, không phù chân. Tim loạn nhịp hoàn toàn, phổi không rales."),
        T("p1", "BS", "Tạm thời điều trị nội khoa và tập vật lý trị liệu. Thuốc chống đông giữ nguyên, không tự mua thuốc giảm đau chống viêm vì chức năng thận của bà đã giảm. Có MRI thì quay lại, khoảng một tuần."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "không dị ứng thuốc gì")),
        G("numbness", "positive", "hai chân khi đi lại", ("h4", "tê buốt hai chân")),
        fever_gold(),
        G("weight_kg", "present", 48, ("v2", "nặng 48 cân")),
    ],
    extend={"clinician_notes": ("chụp MRI; điều trị nội khoa, vật lý trị liệu, tránh thuốc chống viêm",
                                ("p1", "Tạm thời điều trị nội khoa và tập vật lý trị liệu"))},
)

CASES["case_005"] = dict(
    after={"s8": [
        T("h1", "BS", "Ông bị bệnh tim gì mà phải uống thuốc đó?"),
        T("h2", "Người nhà", "Ông cháu bị bệnh mạch vành, đặt stent năm ngoái ạ."),
        T("h3", "BS", "Ông có dị ứng thuốc gì không?"),
        T("h4", "Người nhà", "Không ạ, chưa thấy dị ứng gì."),
        *screening("ông", "Không ạ, ông chỉ ở nhà.", "Không có ạ.", who="Người nhà"),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 70, huyết áp 150/90, nhiệt độ 36,6 độ, nhịp thở 16, SpO2 97%. Ông nặng bao nhiêu?"),
        T("v2", "Người nhà", "Ông nặng khoảng 60 cân, cao 1m62."),
        T("e1", "BS", "Có vết bầm vùng chẩm, không chảy máu tai mũi. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: chấn thương đầu nhẹ ở người đang dùng thuốc chống kết tập tiểu cầu."),
        T("p1", "BS", "Chờ kết quả CT, nếu không chảy máu thì cho ông về, người nhà theo dõi sát 24 giờ, thấy bất thường thì đưa vào viện ngay. Chưa ngừng clopidogrel khi chưa hỏi bác sĩ tim mạch."),
    ],
    gold=[
        G("medical_history", "present", "bệnh mạch vành, đặt stent năm ngoái", ("h2", "bị bệnh mạch vành, đặt stent năm ngoái")),
        G("allergies", "present", "không", ("h4", "chưa thấy dị ứng gì")),
        fever_gold(),
        G("weight_kg", "present", 60, ("v2", "nặng khoảng 60 cân")),
        G("working_diagnosis", "present", "chấn thương đầu nhẹ ở người đang dùng thuốc chống kết tập tiểu cầu",
          ("d1", "chấn thương đầu nhẹ ở người đang dùng thuốc chống kết tập tiểu cầu")),
    ],
    extend={"clinician_notes": ("chụp CT sọ não, theo dõi sát 24 giờ; chưa ngừng clopidogrel",
                                ("p1", "người nhà theo dõi sát 24 giờ"))},
)

CASES["case_006"] = dict(
    after={"s10": [
        T("h1", "BS", "Ngoài ra anh có bệnh gì khác không?"),
        T("h2", "BN", "Không, em không có bệnh gì khác."),
        T("h3", "BS", "Có dị ứng thuốc không?"),
        T("h4", "BN", "Em không dị ứng."),
        T("h5", "BS", "Anh đang uống thuốc gì?"),
        T("h6", "BN", "Em chỉ uống thuốc hạ sốt lúc sốt cao, đỡ được vài tiếng."),
        *screening("anh", "Không, em không đi đâu.", "Không, chỉ sốt thôi.", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 102, huyết áp 115/70, nhiệt độ 38,2 độ, nhịp thở 20, SpO2 97%. Anh nặng bao nhiêu?"),
        T("v2", "BN", "Em cao 1m68, giờ nặng có 55 cân."),
        T("e1", "BS", "Da niêm hơi nhợt, gõ đau vùng cột sống ngực. Tim nhanh đều, phổi không rales."),
        T("p1", "BS", "Anh nhập viện, cấy máu trước rồi mới dùng kháng sinh, làm xét nghiệm viêm và MRI có tiêm thuốc. Tôi mời chuyên khoa truyền nhiễm cùng khám."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh khác", ("h2", "em không có bệnh gì khác")),
        G("allergies", "present", "không", ("h4", "Em không dị ứng")),
        G("current_medications", "present", "thuốc hạ sốt khi sốt cao", ("h6", "uống thuốc hạ sốt lúc sốt cao")),
        G("weight_kg", "present", 55, ("v2", "nặng có 55 cân")),
    ],
    extend={"clinician_notes": ("xét nghiệm viêm và MRI có tiêm thuốc; nhập viện, cấy máu trước kháng sinh",
                                ("p1", "cấy máu trước rồi mới dùng kháng sinh"))},
)

CASES["case_007"] = dict(
    after={"s14": [
        T("h1", "BS", "Ngoài mổ đẻ, chị có bệnh gì khác không?"),
        T("h2", "BN", "Dạ không, em khỏe."),
        T("h3", "BS", "Hiện chị đang uống thuốc gì?"),
        T("h4", "BN", "Em chỉ uống viên sắt với canxi bầu."),
        T("h5", "BS", "Đau kiểu gì, lúc nào nặng hơn?"),
        T("h6", "BN", "Đau nhói như điện giật, ngồi lâu hay trở mình là đau hơn."),
        *screening("chị", "Không ạ.", "Không có ạ."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 86, huyết áp 110/70, nhiệt độ 36,8 độ, nhịp thở 18, SpO2 99%. Chị nặng bao nhiêu?"),
        T("v2", "BN", "Em cao 1m60, giờ nặng 62 cân."),
        T("e1", "BS", "Da niêm hồng, không phù. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: đau thần kinh tọa phải ở phụ nữ mang thai 20 tuần."),
        T("p1", "BS", "Chị tiếp tục vật lý trị liệu, tập bài tập cho bà bầu, nằm nghiêng trái. Đau thì chỉ dùng paracetamol đúng liều, không tự dùng thuốc chống viêm. Có yếu chân hay rối loạn tiểu tiện thì đến khám ngay, hai tuần nữa tái khám cùng bác sĩ sản."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh khác", ("h2", "em khỏe")),
        G("current_medications", "present", "viên sắt, canxi", ("h4", "uống viên sắt với canxi bầu")),
        fever_gold(),
        G("weight_kg", "present", 62, ("v2", "nặng 62 cân")),
        G("working_diagnosis", "present", "đau thần kinh tọa phải ở phụ nữ mang thai 20 tuần",
          ("d1", "đau thần kinh tọa phải ở phụ nữ mang thai 20 tuần")),
        G("clinician_notes", "present", "vật lý trị liệu, nằm nghiêng trái, chỉ dùng paracetamol; tái khám 2 tuần cùng bác sĩ sản",
          ("p1", "Chị tiếp tục vật lý trị liệu, tập bài tập cho bà bầu, nằm nghiêng trái")),
    ],
)

CASES["case_008"] = dict(
    after={"s9": [
        T("h1", "BS", "Huyết áp chị đang uống thuốc gì?"),
        T("h2", "BN", "Em uống amlodipin 5 mg mỗi sáng."),
        T("h3", "BS", "Có dị ứng thuốc gì không?"),
        T("h4", "BN", "Không ạ."),
        *screening("chị", "Không ạ.", "Không sốt, không ho gì cả."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 64, huyết áp 185/100, nhiệt độ 37 độ, nhịp thở 20, SpO2 97%. Chị nặng khoảng bao nhiêu?"),
        T("v2", "Người nhà", "Vợ em nặng khoảng 60 cân."),
        T("e1", "BS", "Chị gọi hỏi trả lời chậm, cổ hơi cứng. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: nghi xuất huyết dưới nhện."),
        T("p1", "BS", "Chuyển cấp cứu ngay, nằm đầu cao, kiểm soát huyết áp. Nếu CT không thấy gì thì chọc dịch não tủy. Tôi mời ngoại thần kinh hội chẩn."),
    ],
    gold=[
        G("current_medications", "present", "amlodipin 5 mg mỗi sáng", ("h2", "uống amlodipin 5 mg mỗi sáng")),
        G("allergies", "present", "không", ("h3", "Có dị ứng thuốc gì không"), ("h4", "Không ạ")),
        fever_gold(),
        G("weight_kg", "present", 60, ("v2", "nặng khoảng 60 cân")),
        G("working_diagnosis", "present", "nghi xuất huyết dưới nhện", ("d1", "nghi xuất huyết dưới nhện")),
    ],
    extend={"clinician_notes": ("chụp CT sọ não cấp cứu, loại trừ xuất huyết dưới nhện; kiểm soát huyết áp, hội chẩn ngoại thần kinh",
                                ("p1", "Chuyển cấp cứu ngay, nằm đầu cao, kiểm soát huyết áp"))},
)

CASES["case_009"] = dict(
    after={"s10": [
        T("h1", "BS", "Any medical conditions I should know about?"),
        T("h2", "BN", "No, I'm pretty healthy."),
        T("h3", "BS", "Any allergies to medications?"),
        T("h4", "BN", "No allergies."),
        T("h5", "BS", "Are you taking anything for the pain?"),
        T("h6", "BN", "Just ibuprofen when it's bad, it helps a bit."),
        T("h7", "BS", "What does the pain feel like?"),
        T("h8", "BN", "Sharp and burning, it comes and goes, worse when I look up."),
        *screening("", "No, I haven't.", "No, none of those.", english=True),
    ]},
    end=[
        T("v1", "BS", "The nurse measured your pulse at 72, blood pressure 120/75, temperature 36.6, breathing rate 16 and oxygen 99%. How tall are you and how much do you weigh?"),
        T("v2", "BN", "About 175 centimeters, and I weigh 72 kilos."),
        T("e1", "BS", "General exam is fine, no swelling. Heart is regular, lungs are clear."),
        T("p1", "BS", "We'll start with physiotherapy, neck exercises and short-term pain relief. Avoid heavy lifting. If your arm gets weak or you have trouble walking, come back right away. Follow-up in 4 weeks."),
    ],
    gold=[
        G("medical_history", "present", "none", ("h2", "I'm pretty healthy")),
        G("allergies", "present", "none", ("h4", "No allergies")),
        G("current_medications", "present", "ibuprofen when needed", ("h6", "ibuprofen when it's bad")),
        G("fever", "negative", None, ("sc3", "Any fever"), ("sc4", "none of those")),
        G("weight_kg", "present", 72, ("v2", "I weigh 72 kilos")),
        G("clinician_notes", "present", "physiotherapy, neck exercises, short-term pain relief; follow-up in 4 weeks",
          ("p1", "We'll start with physiotherapy, neck exercises and short-term pain relief")),
    ],
)

CASES["case_010"] = dict(
    after={"s12": [
        T("h1", "BS", "Chú có dị ứng thuốc gì không?"),
        T("h2", "Người nhà", "Bố em không dị ứng gì."),
        *screening("chú", "Không ạ, bố em đang hóa trị nên ở nhà suốt.", "Không có.", who="Người nhà", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 84, huyết áp 130/80, nhiệt độ 36,8 độ, nhịp thở 18, SpO2 96%. Chú nặng bao nhiêu?"),
        T("v2", "Người nhà", "Bố em giờ còn 58 cân."),
        T("e1", "BS", "Da hơi xanh, không phù. Tim đều, phổi phải giảm thông khí nhẹ."),
        T("p1", "BS", "Tôi cho chú dùng thuốc chống động kinh, giữ dexamethasone, chụp MRI sọ não có thuốc và mời ung bướu hội chẩn. Chú không được lái xe; nếu cơn kéo dài quá 5 phút thì gọi cấp cứu."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "không dị ứng gì")),
        G("weight_kg", "present", 58, ("v2", "còn 58 cân")),
        G("clinician_notes", "present", "thuốc chống động kinh, giữ dexamethasone, MRI sọ não có thuốc, hội chẩn ung bướu",
          ("p1", "Tôi cho chú dùng thuốc chống động kinh, giữ dexamethasone")),
    ],
)

CASES["case_011"] = dict(
    after={"s9": [
        T("h1", "BS", "Em có bệnh gì không? Dị ứng thuốc gì không?"),
        T("h2", "BN", "Dạ em khỏe, không dị ứng gì."),
        T("h3", "BS", "Đã uống thuốc gì chưa?"),
        T("h4", "BN", "Em có uống diclofenac mua ở hiệu thuốc, đỡ được tí thôi."),
        T("h5", "BS", "Đau liên tục hay từng lúc?"),
        T("h6", "BN", "Lúc ngồi làm việc lâu là đau tăng, như kim châm xuống chân."),
        *screening("em", "Không ạ.", "Không có ạ."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 74, huyết áp 120/75, nhiệt độ 36,5 độ, nhịp thở 16, SpO2 99%. Em cao, nặng bao nhiêu?"),
        T("v2", "BN", "Em cao 1m72, nặng 70 cân."),
        T("e1", "BS", "Toàn trạng ổn, không phù. Tim đều, phổi không rales."),
        T("p1", "BS", "Cụ thể là thuốc giảm đau chống viêm và giãn cơ trong hai tuần, tập vật lý trị liệu, không bê vật nặng. Nếu yếu chân hơn hay tê vùng hậu môn thì vào viện ngay. Hai tuần nữa tái khám."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh", ("h2", "em khỏe")),
        G("allergies", "present", "không", ("h2", "không dị ứng gì")),
        G("current_medications", "present", "diclofenac", ("h4", "uống diclofenac mua ở hiệu thuốc")),
        fever_gold(),
        G("weight_kg", "present", 70, ("v2", "nặng 70 cân")),
    ],
    extend={"clinician_notes": ("điều trị nội khoa trước: giảm đau chống viêm, giãn cơ 2 tuần, vật lý trị liệu; tái khám 2 tuần",
                                ("p1", "thuốc giảm đau chống viêm và giãn cơ trong hai tuần"))},
)

CASES["case_012"] = dict(
    after={"s8": [
        T("h1", "BS", "Bác có dị ứng thuốc gì không?"),
        T("h2", "BN", "Không, chưa bị bao giờ."),
        *screening("bác", "Không, tôi ở nhà thôi.", "Không có.", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 78, huyết áp 135/80, nhiệt độ 36,6 độ, nhịp thở 18, SpO2 97%. Bác nặng bao nhiêu?"),
        T("v2", "BN", "Tôi nặng 57 cân."),
        T("e1", "BS", "Toàn trạng ổn, không phù. Tim đều, phổi không rales."),
        T("p1", "BS", "Trong lúc chờ MRI, bác đi lại có người đỡ, dùng gậy, tránh ngã, không xoa bóp vặn cổ. Nếu tay chân yếu nhanh hay tiểu khó thì vào viện ngay. Hẹn bác một tuần nữa."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "chưa bị bao giờ")),
        G("weight_kg", "present", 57, ("v2", "nặng 57 cân")),
    ],
    extend={"clinician_notes": ("chụp MRI cột sống cổ; dùng gậy, tránh ngã, tái khám sau 1 tuần",
                                ("p1", "bác đi lại có người đỡ, dùng gậy, tránh ngã"))},
)

CASES["case_013"] = dict(
    after={"s10": [
        T("h1", "BS", "Em có bệnh gì, có dị ứng thuốc gì không?"),
        T("h2", "BN", "Dạ em khỏe, không dị ứng gì ạ."),
        *screening("em", "Không ạ.", "Không có ạ."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 82, huyết áp 125/75, nhiệt độ 36,7 độ, nhịp thở 18, SpO2 99%. Em cao, nặng bao nhiêu?"),
        T("v2", "BN", "Em cao 1m75, nặng 65 cân."),
        T("e1", "BS", "Xây xát vùng trán phải, không chảy máu tai mũi. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: chấn thương đầu nhẹ do tai nạn giao thông."),
        T("p1", "BS", "Nếu CT bình thường thì em ở lại khoa theo dõi ít nhất 6 giờ, nghỉ ngơi, không lái xe trong 24 giờ. Đau đầu tăng hay nôn nhiều thì báo ngay."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh", ("h2", "em khỏe")),
        G("allergies", "present", "không", ("h2", "không dị ứng gì")),
        fever_gold(),
        G("weight_kg", "present", 65, ("v2", "nặng 65 cân")),
        G("working_diagnosis", "present", "chấn thương đầu nhẹ do tai nạn giao thông", ("d1", "chấn thương đầu nhẹ do tai nạn giao thông")),
    ],
    extend={"clinician_notes": ("chụp CT sọ não, theo dõi tại khoa ít nhất 6 giờ, không lái xe 24 giờ",
                                ("p1", "em ở lại khoa theo dõi ít nhất 6 giờ"))},
)

CASES["case_014"] = dict(
    after={"s8": [
        T("h1", "BS", "Bà có dị ứng thuốc gì không?"),
        T("h2", "BN", "Không, tôi không dị ứng."),
        *screening("bà", "Không, tôi ở nhà.", "Không, chỉ sốt thôi.", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 96, huyết áp 130/80, nhiệt độ 37,9 độ, nhịp thở 20, SpO2 96%. Bà nặng bao nhiêu?"),
        T("v2", "BN", "Tôi nặng 52 cân."),
        T("e1", "BS", "Da niêm hồng nhạt, gõ đau cột sống thắt lưng. Tim nhanh đều, phổi không rales."),
        T("p1", "BS", "Bà nhập viện, cấy máu hai mẫu trước khi dùng kháng sinh, kiểm soát đường huyết, không tự ngừng corticoid. Tôi mời nội cơ xương khớp hội chẩn."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "tôi không dị ứng")),
        G("weight_kg", "present", 52, ("v2", "nặng 52 cân")),
    ],
    extend={"clinician_notes": ("chụp MRI có thuốc; nhập viện, cấy máu trước kháng sinh, không tự ngừng corticoid",
                                ("p1", "cấy máu hai mẫu trước khi dùng kháng sinh"))},
)

CASES["case_015"] = dict(
    after={"s14": [
        T("h1", "BS", "Ngoài mổ đĩa đệm, chị có bệnh gì khác không?"),
        T("h2", "BN", "Dạ không, em không có bệnh gì khác."),
        T("h3", "BS", "Giờ chị đang uống thuốc gì?"),
        T("h4", "BN", "Em đang uống pregabalin, bác sĩ kê lần trước."),
        T("h5", "BS", "Đau kiểu gì?"),
        T("h6", "BN", "Đau buốt như điện giật, đứng lâu là đau hơn."),
        *screening("chị", "Không ạ.", "Không có ạ."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 78, huyết áp 120/80, nhiệt độ 36,6 độ, nhịp thở 16, SpO2 98%. Chị cao bao nhiêu?"),
        T("v2", "BN", "Em cao 1m58."),
        T("e1", "BS", "Sẹo mổ vùng thắt lưng liền tốt. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: đau rễ S1 trái tái phát sau mổ thoát vị đĩa đệm L4-L5."),
        T("p1", "BS", "Cho chụp MRI có thuốc để phân biệt tái phát hay xơ dính sau mổ. Tạm thời giữ pregabalin, tập vật lý trị liệu; nhớ không dùng ibuprofen vì chị dị ứng. Có kết quả thì tái khám, khoảng hai tuần."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh khác", ("h2", "em không có bệnh gì khác")),
        G("current_medications", "present", "pregabalin", ("h4", "Em đang uống pregabalin")),
        fever_gold(),
        G("working_diagnosis", "present", "đau rễ S1 trái tái phát sau mổ thoát vị đĩa đệm L4-L5",
          ("d1", "đau rễ S1 trái tái phát sau mổ thoát vị đĩa đệm L4-L5")),
        G("clinician_notes", "present", "MRI có thuốc phân biệt tái phát hay xơ dính; giữ pregabalin, vật lý trị liệu; tái khám 2 tuần",
          ("p1", "Cho chụp MRI có thuốc để phân biệt tái phát hay xơ dính sau mổ")),
    ],
)

CASES["case_016"] = dict(
    after={"s12": [
        T("h1", "BS", "Chị có bệnh gì khác, có dị ứng thuốc không?"),
        T("h2", "BN", "Dạ em khỏe, không dị ứng gì."),
        T("h3", "BS", "Chị đang dùng thuốc gì?"),
        T("h4", "BN", "Em chỉ uống paracetamol khi đau, sợ ảnh hưởng sữa."),
        T("h5", "BS", "Hiện chị không mang thai chứ?"),
        T("h6", "BN", "Dạ không ạ."),
        *screening("chị", "Không ạ, em ở nhà trông con.", "Không có ạ."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 80, huyết áp 110/70, nhiệt độ 36,7 độ, nhịp thở 16, SpO2 99%. Chị cao bao nhiêu?"),
        T("v2", "BN", "Em cao 1m56."),
        T("e1", "BS", "Toàn trạng ổn, không phù. Tim đều, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: đau rễ C6 trái, nghi thoát vị đĩa đệm cột sống cổ."),
        T("p1", "BS", "Trong lúc chờ MRI, chị dùng paracetamol, chườm ấm, tập vận động cổ nhẹ. Thuốc nào dùng cũng phải hợp với việc cho con bú. Có yếu tay thì khám ngay, hẹn hai tuần."),
    ],
    gold=[
        G("medical_history", "present", "không có bệnh", ("h2", "em khỏe")),
        G("allergies", "present", "không", ("h2", "không dị ứng gì")),
        G("current_medications", "present", "paracetamol khi đau", ("h4", "uống paracetamol khi đau")),
        G("pregnancy", "negative", None, ("h5", "không mang thai"), ("h6", "Dạ không ạ")),
        fever_gold(),
        G("working_diagnosis", "present", "đau rễ C6 trái, nghi thoát vị đĩa đệm cột sống cổ",
          ("d1", "đau rễ C6 trái, nghi thoát vị đĩa đệm cột sống cổ")),
    ],
    extend={"clinician_notes": ("chụp MRI cột sống cổ; paracetamol, chườm ấm, tập cổ nhẹ, tái khám 2 tuần",
                                ("p1", "Trong lúc chờ MRI, chị dùng paracetamol, chườm ấm, tập vận động cổ nhẹ"))},
)

CASES["case_017"] = dict(
    after={"s10": [
        T("h1", "BS", "Ông có dị ứng thuốc gì không?"),
        T("h2", "BN", "Không, tôi không dị ứng."),
        *screening("ông", "Không, tôi ở nhà.", "Không có."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 80, huyết áp 140/85, nhiệt độ 36,7 độ, nhịp thở 18, SpO2 97%. Ông cao, nặng bao nhiêu?"),
        T("v2", "BN", "Tôi cao 1m65, nặng 70 cân."),
        T("e1", "BS", "Toàn trạng ổn, không phù. Tim đều, phổi không rales."),
        T("p1", "BS", "Ông nhịn ăn để chuẩn bị mổ nếu cần, tôi mời ngoại thần kinh hội chẩn ngay hôm nay và tạm ngừng metformin trước khi chụp có thuốc cản quang."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "tôi không dị ứng")),
        fever_gold(),
        G("weight_kg", "present", 70, ("v2", "nặng 70 cân")),
    ],
    extend={"clinician_notes": ("MRI cấp cứu để xem mổ; nhịn ăn, hội chẩn ngoại thần kinh, tạm ngừng metformin",
                                ("p1", "tôi mời ngoại thần kinh hội chẩn ngay hôm nay"))},
)

CASES["case_018"] = dict(
    after={"s8": [
        T("h1", "BS", "Bà có dị ứng thuốc gì không?"),
        T("h2", "BN", "Không, tôi không dị ứng."),
        T("h3", "BS", "Giờ bà đang uống thuốc gì?"),
        T("h4", "BN", "Tôi uống tamoxifen theo bên ung bướu, đau quá thì uống paracetamol."),
        *screening("bà", "Không, tôi ở nhà.", "Không có.", fever=False),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 84, huyết áp 130/80, nhiệt độ 36,8 độ, nhịp thở 18, SpO2 97%. Bà nặng bao nhiêu?"),
        T("v2", "BN", "Giờ tôi còn 50 cân."),
        T("e1", "BS", "Da niêm hồng nhạt, gõ đau cột sống ngực đoạn giữa. Tim đều, phổi không rales."),
        T("p1", "BS", "Bà nằm nghỉ, không đi lại một mình, tôi cho dexamethasone ngay và nhập viện chụp MRI trong hôm nay. Nếu chân yếu thêm hay bí tiểu thì báo ngay."),
    ],
    gold=[
        G("allergies", "present", "không", ("h2", "tôi không dị ứng")),
        G("current_medications", "present", "tamoxifen; paracetamol khi đau", ("h4", "Tôi uống tamoxifen theo bên ung bướu, đau quá thì uống paracetamol")),
        G("weight_kg", "present", 50, ("v2", "còn 50 cân")),
    ],
    extend={"clinician_notes": ("MRI toàn bộ cột sống, hội chẩn ung bướu; dexamethasone, nhập viện trong ngày",
                                ("p1", "tôi cho dexamethasone ngay và nhập viện chụp MRI trong hôm nay"))},
)

CASES["case_019"] = dict(
    after={"s12": [
        T("h1", "BS", "Any other medical problems?"),
        T("h2", "BN", "High cholesterol, that's it."),
        T("h3", "BS", "What medicines are you on?"),
        T("h4", "BN", "Atorvastatin, and naproxen when the pain is bad."),
        T("h5", "BS", "Is the pain constant?"),
        T("h6", "BN", "It's a dull ache all day, and sharp when I bend or sit too long."),
        *screening("", "Nope, just home and work.", "Nope.", english=True, fever=False),
    ]},
    end=[
        T("v1", "BS", "Your pulse is 76, blood pressure 130/82, temperature 36.7, breathing 16 and oxygen 98%. Height and weight?"),
        T("v2", "BN", "About 183 centimeters, 90 kilos."),
        T("e1", "BS", "General exam is fine. Heart regular, lungs clear."),
        T("d1", "BS", "This looks like a left L5 radiculopathy, most likely from a disc."),
        T("p1", "BS", "Stay active, start physical therapy, and take naproxen short-term with food. No MRI for now unless it isn't better in 6 weeks or you get weakness or bladder problems. Follow-up in 4 weeks."),
    ],
    gold=[
        G("medical_history", "present", "high cholesterol", ("h2", "High cholesterol")),
        G("current_medications", "present", "atorvastatin; naproxen when needed", ("h4", "Atorvastatin, and naproxen when the pain is bad")),
        G("weight_kg", "present", 90, ("v2", "90 kilos")),
        G("working_diagnosis", "present", "left L5 radiculopathy", ("d1", "left L5 radiculopathy")),
        G("clinician_notes", "present", "stay active, physical therapy, short-term naproxen; follow-up in 4 weeks",
          ("p1", "Stay active, start physical therapy, and take naproxen short-term with food")),
    ],
)

CASES["case_020"] = dict(
    after={"s8": [
        T("h1", "BS", "Ông đau mấy điểm, 10 là đau nhất?"),
        T("h2", "BN", "Phải 8 điểm, trở mình là đau buốt."),
        T("h3", "BS", "Ông có dị ứng thuốc gì không?"),
        T("h4", "BN", "Không, tôi không dị ứng."),
        *screening("ông", "Không, tôi ở nhà.", "Không có."),
    ]},
    end=[
        T("v1", "BS", "Điều dưỡng đo: mạch 88 không đều, huyết áp 140/80, nhiệt độ 36,6 độ, nhịp thở 18, SpO2 96%. Ông nặng bao nhiêu?"),
        T("v2", "BN", "Tôi nặng 64 cân."),
        T("e1", "BS", "Gõ đau vùng thắt lưng, không thấy bầm tím. Tim loạn nhịp, phổi không rales."),
        T("d1", "BS", "Chẩn đoán ban đầu: nghi xẹp đốt sống thắt lưng do loãng xương sau ngã."),
        T("p1", "BS", "Ông dùng paracetamol giảm đau, nằm nghỉ, đeo đai lưng khi ngồi dậy, vẫn uống apixaban đều. Có X-quang tôi xem rồi hẹn chụp thêm nếu cần, tái khám sau một tuần."),
    ],
    gold=[
        G("pain_vas", "present", 8, ("h1", "đau mấy điểm"), ("h2", "8 điểm")),
        G("allergies", "present", "không", ("h4", "tôi không dị ứng")),
        fever_gold(),
        G("weight_kg", "present", 64, ("v2", "nặng 64 cân")),
        G("working_diagnosis", "present", "nghi xẹp đốt sống thắt lưng do loãng xương sau ngã",
          ("d1", "nghi xẹp đốt sống thắt lưng do loãng xương sau ngã")),
    ],
    extend={"clinician_notes": ("X-quang cột sống thắt lưng nghiêng loại trừ xẹp đốt sống; paracetamol, đai lưng, tái khám 1 tuần",
                                ("p1", "Ông dùng paracetamol giảm đau, nằm nghỉ, đeo đai lưng khi ngồi dậy"))},
)

# The L4-L5 demos, rewritten whole as a natural visit. The doctor states the conclusions the way a clinician dictates
# them; the medical history phrase carries its own negation (DEMO_MEDICAL_HISTORY in src/v2t/outpatient.py).
DEMO_TURNS = [
    ("BS", "Chào anh, mời anh ngồi. Hôm nay anh đến khám vì chuyện gì?"),
    ("BN", "Tôi 45 tuổi, ba tuần nay đau lưng lan xuống chân trái, đi bộ lâu là đau tăng."),
    ("BS", "Đau nhiều không, nếu 10 là đau nhất thì anh chấm mấy điểm?"),
    ("BN", "Chắc khoảng 6 điểm."),
    ("BS", "Vậy VAS 6. Đau kiểu âm ỉ hay nhói, lúc nào nặng hơn?"),
    ("BN", "Âm ỉ suốt ngày, đi bộ lâu hay cúi người thì nhói lên."),
    ("BS", "Anh có yếu chân, tê vùng yên ngựa hay thay đổi tiểu tiện không?"),
    ("BN", "Tôi không yếu chân, không tê vùng yên ngựa và vẫn đi tiểu bình thường."),
    ("BS", "Anh có bị loét dạ dày, xuất huyết tiêu hóa, bệnh thận, gan hay tim mạch bao giờ chưa?"),
    ("BN", "Chưa bao giờ, tôi khỏe."),
    ("BS", "Tiền sử bản thân: chưa ghi nhận loét dạ dày, xuất huyết tiêu hóa, bệnh thận, gan hoặc tim mạch."),
    ("BS", "Anh có dị ứng thuốc gì không?"),
    ("BN", "Không, tôi không dị ứng gì."),
    ("BS", "Ở nhà anh có đang uống thuốc gì không, kể cả thuốc giảm đau?"),
    ("BN", "Không, tôi không uống thuốc gì cả."),
    ("BS", "Hai tuần nay anh có đi đâu xa, về vùng đang có dịch, hay tiếp xúc ai đang ốm sốt, ho không?"),
    ("BN", "Không, tôi chỉ đi làm rồi về nhà."),
    ("BS", "Có sốt, ho, khó thở, nổi ban hay tiêu chảy gì không?"),
    ("BN", "Không có."),
    ("BS", "Điều dưỡng vừa đo cho anh: mạch 74, huyết áp 120/78, nhiệt độ 36,7 độ, nhịp thở 16, SpO2 98%. Anh cao, nặng bao nhiêu?"),
    ("BN", "Tôi cao 1m70, nặng 68 cân."),
    ("BS", "Toàn trạng ổn, da niêm hồng, không phù. Tim đều, phổi thông khí tốt hai bên."),
    ("BS", "Khám chuyên khoa: sức cơ hai chân 5/5, Lasègue trái dương tính khoảng 45 độ."),
    ("BS", "Anh có mang phim chụp không?"),
    ("BN", "Có, phim MRI tuần trước đây ạ."),
    ("BS", "Các xét nghiệm, thăm dò chính đã thực hiện: MRI có thoát vị đĩa đệm L4-L5 chèn rễ L5 bên trái."),
    ("BS", "Chẩn đoán ban đầu: đau rễ L5 trái do thoát vị đĩa đệm L4-L5."),
    ("BS", "Hôm nay mình lập kế hoạch điều trị bảo tồn cho anh, lát nữa tôi dặn kỹ từng việc."),
]


def written(text: str) -> str:
    """Gold transcripts are ideal ASR after normalization (numbers as digits, spine levels), see test_normalize."""
    from src.v2t.contract.draft import Transcript  # noqa: PLC0415
    from src.v2t.normalize.normalizer import RuleNormalizer  # noqa: PLC0415

    segment = {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": text}
    return RuleNormalizer().normalize(Transcript(dictation_id="d", asr_model="m", segments=[segment])).segments[0].text


def timed(turns: list[tuple[str, str]], dictation_id: str) -> tuple[list[dict], list[dict]]:
    segments, script, t = [], [], 0.0
    turns = [(speaker, written(text)) for speaker, text in turns]
    for i, (speaker, text) in enumerate(turns, 1):
        duration = round(max(1.5, 0.35 * len(text.split())), 1)
        segments.append({"segment_id": f"s{i}", "start_s": round(t, 1), "end_s": round(t + duration, 1), "text": text})
        script.append({"segment_id": f"s{i}", "speaker": speaker})
        t += duration + 0.6
    return segments, script


def rebuild_case(name: str, spec: dict) -> dict:
    d = json.loads((ORIGINALS / f"{name}.json").read_text(encoding="utf-8"))
    speakers = {row["segment_id"]: row["speaker"] for row in d["script"]}
    order: list[tuple[str, str, str]] = []  # (key, speaker, text); key = old id or "new:<label>"
    for seg in d["transcript"]["segments"]:
        order.append((seg["segment_id"], speakers.get(seg["segment_id"], ""), seg["text"]))
        for label, speaker, text in spec.get("after", {}).get(seg["segment_id"], []):
            order.append((f"new:{label}", speaker, text))
    for label, speaker, text in spec.get("end", []):
        order.append((f"new:{label}", speaker, text))
    keys = [k for k, _, _ in order]
    assert len(set(keys)) == len(keys), f"{name}: duplicate turn label"
    segments, script = timed([(sp, tx) for _, sp, tx in order], d["transcript"]["dictation_id"])
    new_id = {key: seg["segment_id"] for key, seg in zip(keys, segments, strict=True)}
    text_of = {seg["segment_id"]: seg["text"] for seg in segments}

    def ref(r: str) -> str:
        return new_id[r if r.startswith("s") and r in new_id else f"new:{r}"]

    fields = []
    for f in d["gold"]["fields"]:
        f = {**f, "evidence": [{"segment_id": new_id[e["segment_id"]], "quote": e["quote"]} for e in f["evidence"]]}
        if f["name"] in spec.get("extend", {}):
            value, (r, quote) = spec["extend"][f["name"]]
            f["value"] = value
            f["evidence"].append({"segment_id": ref(r), "quote": written(quote)})
        fields.append(f)
    existing = {f["name"] for f in fields}
    for g in spec.get("gold", []):
        assert g["name"] not in existing, f"{name}: gold already has {g['name']}"
        evidence = []
        for r, quote in g["quotes"]:
            seg = ref(r)
            evidence.append({"segment_id": seg, "quote": written(quote) if quote else text_of[seg].rstrip(".?!")})
        row = {"name": g["name"], "status": g["status"], "evidence": evidence}
        if g["value"] is not None:
            row["value"] = g["value"]
        fields.append(row)
    for f in fields:  # every gold quote is verbatim in its turn
        for e in f["evidence"]:
            assert e["quote"] and e["quote"].casefold() in text_of[e["segment_id"]].casefold(), (name, f["name"], e)
    d["transcript"]["segments"] = segments
    d["script"] = script
    d["gold"]["fields"] = fields
    d["_comment"] = ("SYNTHETIC doctor–patient conversation written by the agent for evaluation only. Not a real "
                     "patient, not clinical guidance. Needs clinical-mentor review. Covers the three outpatient "
                     "forms and a treatment plan (T-045).")
    return d


def write_text(name: str, d: dict) -> None:
    original = (ORIGINALS / f"{name}.txt")
    header = original.read_text(encoding="utf-8").splitlines()[:2] if original.exists() else [
        f"# {name} · Hội thoại tự nhiên · vi · {d['topic']}",
        "# SYNTHETIC — kịch bản hội thoại để ghi âm (đọc tự nhiên, cứ ậm ừ/ngắt lời như thật)."]
    speakers = {row["segment_id"]: row["speaker"] for row in d["script"]}
    lines = [*header, ""] + [f"{speakers[s['segment_id']]}: {s['text']}" for s in d["transcript"]["segments"]]
    (ROOT / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    ORIGINALS.mkdir(exist_ok=True)
    for path in [*ROOT.glob("case_*.json"), *ROOT.glob("case_*.txt"), *ROOT.glob("demo_*.json")]:
        cached = ORIGINALS / path.name
        if not cached.exists():
            blob = subprocess.run(["git", "show", f"{ORIGIN}:eval/scripts/{path.name}"], cwd=ROOT.parents[1],
                                  capture_output=True, check=True).stdout
            cached.write_bytes(blob)
    for name, spec in CASES.items():
        d = rebuild_case(name, spec)
        (ROOT / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        write_text(name, d)
    for demo in ("demo_l4l5_plan", "demo_l4l5_rag"):
        d = json.loads((ORIGINALS / f"{demo}.json").read_text(encoding="utf-8"))
        d["transcript"]["segments"], d["script"] = timed(DEMO_TURNS, d["transcript"]["dictation_id"])
        (ROOT / f"{demo}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"rewrote {len(CASES)} cases and 2 demos")


if __name__ == "__main__":
    main()
