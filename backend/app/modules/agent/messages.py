"""What the agent says and the few word lists it reads replies with. Safety texts are in data/pipeline/safety.py."""

from __future__ import annotations

import re

TEXT = {
    "vi": {
        "ask_category_id": "Bạn đang hỏi về thiết bị nào? Nếu không có trong danh sách, bạn gõ tên thiết bị.",
        "ask_problem": "Thiết bị đang gặp hiện tượng gì? Bạn tả giúp mình: máy có lên nguồn không, có tiếng lạ, "
        "chảy nước hay hiện mã lỗi nào không?",
        "ask_brand_id": "Thiết bị của hãng nào? Cách xử lý khác nhau giữa các hãng.",
        "ask_model_id": "Model của máy là gì? Mã này thường in trên tem ở mặt sau, cạnh cửa hoặc hông máy. "
        "Bạn cũng có thể chụp ảnh tem gửi lên.",
        "ask_error_code_id": "Máy có hiện mã lỗi nào không? Bạn gõ đúng mã đang hiện, hoặc chụp ảnh màn hình.",
        "unknown": "Không rõ",
        "other_brand": "Hãng khác hoặc không rõ",
        "none": "Không có mã lỗi",
        "step": "Bước {n}: {text}",
        "only_brand": "Hướng dẫn này viết cho máy {brand}; máy hãng khác có thể có nút và menu khác.",
        "technician_part": "Phần sửa bên trong máy là việc của thợ, bạn không nên tự làm.",
        "resolved": "Đã hết lỗi",
        "not_resolved": "Vẫn chưa được",
        "next_step": "Chưa, sang bước tiếp theo",
        "info_resolved": "Đã rõ, cảm ơn",
        "info_not_resolved": "Mình cần thêm hỗ trợ",
        "check_again": "Sau khi làm bước vừa rồi, thiết bị đã hoạt động bình thường chưa?",
        "bye": "Tuyệt vời, thiết bị đã hoạt động lại. Nếu lỗi quay lại hay máy có vấn đề khác, bạn cứ nhắn tiếp ở đây nhé.",
        "exhausted": "Bạn đã thử hết các bước an toàn có thể tự làm mà máy vẫn chưa hết lỗi. Lúc này nên nhờ kỹ thuật "
        "viên kiểm tra. Mình đã tóm tắt những gì bạn đã thử để gửi cho họ.",
        "abstain": "Mình chưa có hướng dẫn đủ tin cậy cho trường hợp này nên không đoán bừa. Bạn có thể liên hệ "
        "trung tâm bảo hành; mình đã tóm tắt tình trạng máy để bạn gửi cho họ.",
        "turn_limit": "Chúng ta đã trao đổi khá lâu mà chưa xử lý xong. Bạn nên nhờ kỹ thuật viên xem trực tiếp; mình đã "
        "tóm tắt những gì đã thử.",
        "llm_down": "Mình chưa soạn được hướng dẫn từng bước lúc này. Đây là các tài liệu phù hợp nhất, bạn xem tạm "
        "nhé, hoặc thử gửi lại sau ít phút.",
        "ifixit": "iFixit và các tác giả, CC BY-NC-SA 3.0",
    },
    "en": {
        "ask_category_id": "Which appliance is it? If it is not in the list, type its name.",
        "ask_problem": "What is it doing? For example: does it power on, make a strange noise, leak, or show an error "
        "code?",
        "ask_brand_id": "Which brand is it? The fix differs between brands.",
        "ask_model_id": "What is the model? It is usually on a label at the back, by the door or on the side. You can "
        "also send a photo of the label.",
        "ask_error_code_id": "Does it show an error code? Type it exactly as shown, or send a photo of the display.",
        "unknown": "I don't know",
        "other_brand": "Another brand or not sure",
        "none": "No error code",
        "step": "Step {n}: {text}",
        "only_brand": "These instructions are written for {brand}; buttons and menus may differ on other brands.",
        "technician_part": "Repairs inside the device are for a technician; please do not do them yourself.",
        "resolved": "It works now",
        "not_resolved": "Not fixed yet",
        "next_step": "Not yet, next step",
        "info_resolved": "That's clear, thanks",
        "info_not_resolved": "I need more help",
        "check_again": "After that step, does the appliance work normally?",
        "bye": "Great, it works again. If the problem comes back or something else is wrong, just write here.",
        "exhausted": "You have tried every step that is safe to do yourself and the problem is still there. Please have "
        "a technician check it. I summarised what you tried so you can send it to them.",
        "abstain": "I do not have reliable instructions for this case, so I will not guess. Please contact the service "
        "centre; I summarised the problem so you can send it to them.",
        "turn_limit": "We have been at this for a while without a fix. Please have a technician look at it; I summarised "
        "what you tried.",
        "llm_down": "I cannot write step-by-step instructions right now. These are the best matching documents; have a "
        "look at them, or try again in a few minutes.",
        "ifixit": "iFixit and its authors, CC BY-NC-SA 3.0",
    },
}

# Words that name no symptom: "máy giặt nhà mình bị hỏng" still needs the question "what is it doing?"
FILLER = frozenset(
    "may bi loi hong hu nha toi minh em anh chi cua giup voi sua can muon cach nao gi la nhe a oi roi dang duoc "
    "is my the a an not working broken broke fix repair help please with problem issue it has i need how to "
    "nhung lai ma hang hieu loai nay kia vay chu dung xai chiec cai ban con chuyen nua them khac model but actually brand mine this that "
    "hom nay qua tu lanh giat dieu hoa tivi ti vi tv washing machine washer fridge refrigerator air conditioner "
    "aircon television".split()
)
THANKS = re.compile(r"\b(c[aả]m ơn|cám ơn|cam on|thanks?|thank you|tks)\b")
STILL_BROKEN = re.compile(
    r"\b(chưa (được|hết|ổn|khỏi|xong)|vẫn (bị|chưa|không|vậy|thế|như|còn|lỗi)|không (được|ăn thua|hết|khỏi)|van chua|van bi|"
    r"van khong|chua duoc|khong duoc|chua het|still|didn'?t (work|help)|not (fixed|working|yet)|no luck)\b"
)
FIXED = re.compile(
    r"\b(được rồi|hết lỗi|hết rồi|chạy lại (được|bình thường)|bình thường (lại|rồi)|ổn rồi|xong rồi|ok rồi|duoc roi|"
    r"het loi|binh thuong roi|on roi|fixed|works? (now|again|fine)|working (now|again)|solved)\b"
)
# "làm hết rồi", "chùi lưới lọc xong rồi", "còn cách nào nữa không": the steps are done, the fault is not said to be gone
NOT_FIXED = re.compile(
    r"\b(làm|thử|lau|chùi|rửa|tháo|lắp|vệ sinh|kiểm tra|dọn|cắm|rút|thay|lam|thu|chui|rua|thao|ve sinh|kiem tra)\b.*\b(hết|xong|het) (rồi|roi)\b|"
    r"\b(còn|con) (cách|bước|gì|cach|buoc|gi)\b|\b(nữa|nua) (không|ko|hông|khong)\b|\b(what|anything) else\b"
)
