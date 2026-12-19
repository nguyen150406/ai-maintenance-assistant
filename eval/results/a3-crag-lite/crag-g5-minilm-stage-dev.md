# a3-crag-lite: corrective retrieval against g5-minilm-stage on dev

Corrected = queries whose top score of the first rerank stage was under the threshold and whose rewrite brought a new wording. Better / same / worse: nDCG@10 against the baseline on the same queries. LLM calls are those of a run with an empty cache; the rewrite tokens and their cost at 0.10 / 0.50 USD per million tokens in / out are what the corrective round adds, averaged over all the queries of the run. API time: as measured when each call was made, not official.

## dev: 50 queries, 50 scored, baseline nDCG@10 0.5991

Top score of the baseline run, quantiles 10%: -1.07, 30%: 0.82, 50%: 3.22, 70%: 5.10, 90%: 6.89.

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-never-r1 | -inf | 0 (0%) | 0 | 0 / 50 / 0 | 1.0 | 0 |  | 0 / 0 | 0.00000 | – |
| a3-crag-q10-r1 | -1.07 | 5 (10%) | 5 | 2 / 47 / 1 | 1.0 | 0 | 5 rewrite | 2739 / 575 | 0.00001 | 1404 |
| a3-crag-q30-r1 | 0.82 | 15 (30%) | 15 | 7 / 40 / 3 | 0.984 | 8 | 15 rewrite | 8431 / 1574 | 0.00003 | 1132 |
| a3-crag-q50-r1 | 3.22 | 25 (50%) | 25 | 9 / 36 / 5 | 0.982 | 9 | 25 rewrite | 14473 / 2381 | 0.00005 | 1123 |
| a3-crag-q70-r1 | 5.1 | 35 (70%) | 35 | 13 / 29 / 8 | 0.982 | 9 | 35 rewrite | 19629 / 3371 | 0.00007 | 1126 |
| a3-crag-q90-r1 | 6.89 | 45 (90%) | 45 | 14 / 25 / 11 | 0.982 | 9 | 45 rewrite | 25630 / 4354 | 0.00009 | 1123 |
| a3-crag-always-r1 | inf | 50 (100%) | 50 | 14 / 24 / 12 | 0.982 | 9 | 50 rewrite | 28562 / 4766 | 0.00010 | 1096 |
| a3-crag-always-r2 | inf | 50 (100%) | 74 | 13 / 26 / 11 | 0.978 | 11 | 100 rewrite | 56333 / 9377 | 0.00021 | 1090 |

## dev/nodiac: 29 queries, 29 scored, baseline nDCG@10 0.5774

Top score of the baseline run, quantiles 10%: -2.24, 30%: -0.33, 50%: 1.98, 70%: 4.68, 90%: 5.94.

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-never-r1.nodiac | -inf | 0 (0%) | 0 | 0 / 29 / 0 | 1.0 | 0 |  | 0 / 0 | 0.00000 | – |
| a3-crag-q10-r1.nodiac | -1.07 | 6 (21%) | 6 | 5 / 23 / 1 | 0.9828 | 5 | 6 rewrite | 3392 / 721 | 0.00002 | 1182 |
| a3-crag-q30-r1.nodiac | 0.82 | 12 (41%) | 12 | 6 / 19 / 4 | 0.9793 | 6 | 12 rewrite | 7132 / 1245 | 0.00005 | 1139 |
| a3-crag-q50-r1.nodiac | 3.22 | 16 (55%) | 16 | 8 / 17 / 4 | 0.9793 | 6 | 16 rewrite | 9193 / 1626 | 0.00006 | 1139 |
| a3-crag-q70-r1.nodiac | 5.1 | 24 (83%) | 24 | 8 / 16 / 5 | 0.9793 | 6 | 24 rewrite | 13996 / 2471 | 0.00009 | 1102 |
| a3-crag-q90-r1.nodiac | 6.89 | 27 (93%) | 27 | 8 / 15 / 6 | 0.9793 | 6 | 27 rewrite | 15936 / 2774 | 0.00010 | 1105 |
| a3-crag-always-r1.nodiac | inf | 29 (100%) | 29 | 8 / 15 / 6 | 0.9793 | 6 | 29 rewrite | 17267 / 2949 | 0.00011 | 1104 |
| a3-crag-always-r2.nodiac | inf | 29 (100%) | 43 | 5 / 15 / 9 | 0.9483 | 15 | 58 rewrite | 33628 / 5885 | 0.00022 | 1102 |

## dev/xl: 50 queries, 50 scored, baseline nDCG@10 0.5503

Top score of the baseline run, quantiles 10%: -2.15, 30%: 0.13, 50%: 1.54, 70%: 3.98, 90%: 6.10.

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-never-r1.xl | -inf | 0 (0%) | 0 | 0 / 50 / 0 | 0.986 | 7 |  | 0 / 0 | 0.00000 | – |
| a3-crag-q10-r1.xl | -1.07 | 10 (20%) | 10 | 5 / 42 / 3 | 0.982 | 9 | 10 rewrite | 4103 / 923 | 0.00002 | 1110 |
| a3-crag-q30-r1.xl | 0.82 | 20 (40%) | 20 | 9 / 33 / 8 | 0.974 | 13 | 20 rewrite | 9070 / 1914 | 0.00004 | 1064 |
| a3-crag-q50-r1.xl | 3.22 | 32 (64%) | 32 | 12 / 25 / 13 | 0.968 | 16 | 32 rewrite | 15535 / 3342 | 0.00006 | 1160 |
| a3-crag-q70-r1.xl | 5.1 | 39 (78%) | 39 | 16 / 21 / 13 | 0.966 | 17 | 39 rewrite | 19142 / 4059 | 0.00008 | 1160 |
| a3-crag-q90-r1.xl | 6.89 | 47 (94%) | 47 | 18 / 16 / 16 | 0.97 | 15 | 47 rewrite | 23714 / 4834 | 0.00010 | 1136 |
| a3-crag-always-r1.xl | inf | 50 (100%) | 50 | 19 / 14 / 17 | 0.966 | 17 | 50 rewrite | 25243 / 5073 | 0.00010 | 1066 |
| a3-crag-always-r2.xl | inf | 50 (100%) | 85 | 22 / 14 / 14 | 0.97 | 15 | 100 rewrite | 52965 / 10040 | 0.00021 | 1046 |

## Queries that lose nDCG@10, and the corrected queries of one system

- a3-crag-never-r1, worse: none
- a3-crag-q10-r1, worse: q-dev-049 -0.010
- a3-crag-q30-r1, worse: q-dev-018 -0.140, q-dev-049 -0.010, q-dev-039 -0.006

Corrected queries of a3-crag-q30-r1 (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-011 | -1.0225 | +0.000 | 1 -> 1 | Cách vệ sinh lưới lọc bụi điều hòa đúng cách / How to clean an air conditioner filter properly / Hướng dẫn vệ sinh máy lạnh: tháo lưới lọc, dàn lạnh và xả nước đúng kỹ thuật |
| q-dev-018 | 0.1572 | -0.140 | 10 -> 36 | washing machine stops midway through the cycle, unknown cause / máy giặt dừng giữa chu trình, không vắt, nguyên nhân và cách khắc phục / washer stops mid-cycle, does not spin or drain, error code, troubleshooting |
| q-dev-020 | -0.3784 | +0.000 | 10 -> 10 | no lên nguồn nữa, bấm nút nào cũng im / appliance not powering on anymore, no response to any button press / Máy không khởi động, không phản hồi khi nhấn bất kỳ nút nào, kiểm tra nguồn điện và khóa trẻ em |
| q-dev-021 | -2.6138 | +0.090 | 2 -> 3 | máy giặt không vắt, đồ ra còn ướt nhẹp / washing machine does not spin during the spin cycle, clothes come out soaked / Washer does not spin or spin is ineffective, drum stops at spin stage, wet laundry after cycle / Máy giặt không vắt được, quần áo vẫn ướt sau khi giặt xong |
| q-dev-022 | -0.6455 | +0.000 | – -> – | washing machine smells sour and musty after a wash cycle, clothes still smell when door opened / máy giặt có mùi chua, hôi sau khi giặt xong, đồ giặt vẫn có mùi khó chịu / washer odor after cycle: musty or sour smell in drum and gasket, cleaning and maintenance |
| q-dev-025 | 0.5984 | +0.245 | 1 -> 1 | máy giặt LG hiện mã lỗi dE nghĩa là gì / LG washing machine error code dE meaning / Mã lỗi dE máy giặt LG cửa trên – nắp máy giặt không đóng kín, cách khắc phục |
| q-dev-026 | -0.9597 | +0.073 | 1 -> 1 | tủ lạnh toshiba ngăn mát không lạnh, ngăn đá vẫn lạnh / Toshiba refrigerator fridge compartment not cold, freezer still cold / Toshiba refrigerator fresh food compartment warm while freezer operates normally, troubleshooting |
| q-dev-028 | -0.8459 | +0.092 | 1 -> 1 | tủ lạnh nào cũng có nước dưới chân tủ, không biết từ đâu ra / why is there water on the floor under my refrigerator on all models / Tủ lạnh chảy nước ra sàn phía trước, nguyên nhân và cách khắc phục |
| q-dev-031 | -5.3079 | +0.000 | – -> 81 | fridge door shock when touching metal, electric shock from refrigerator door, leakage voltage fridge cabinet ungrounded / tủ lạnh bị giật khi chạm vào cửa, cửa tủ lạnh có điện giật nhẹ / refrigerator door electrical leakage, appliance chassis live voltage, electric shock from household appliance casing |
| q-dev-032 | 0.5552 | +0.025 | 2 -> 2 | Ice dispenser not dispensing ice side by side refrigerator / Tủ lạnh 2 cánh cửa không ra đá ở ngăn đá bên ngoài / Refrigerator ice dispenser no ice output troubleshooting, dispenser auger motor or ice chute blockage |
| q-dev-034 | -0.761 | +0.295 | 1 -> 1 | tủ lạnh cửa bật ra khi đóng, không kín, gioăng cửa hỏng / refrigerator door pops open when closed, does not latch, door gasket issue / refrigerator door will not stay closed, door alignment or latch problem |
| q-dev-037 | -1.7525 | +0.122 | 1 -> 4 | tivi có vạch ngang trên hình lúc có lúc không / TV horizontal lines on screen intermittent / Horizontal lines on TV screen appearing and disappearing |
| q-dev-039 | -0.0102 | -0.006 | 3 -> 3 | remote tivi không hoạt động khi bấm, phải đứng gần mới nhận tín hiệu / TV remote not responding unless pointed up close, weak IR range / TV remote control range reduced, must be close to TV to work, troubleshooting |
| q-dev-047 | -1.4999 | +0.000 | – -> – | my air conditioner makes a loud clanking noise at night / máy lạnh kêu lộc cộc lớn vào ban đêm / air conditioner unusually loud banging or rattling noise during night operation, indoor unit compressor fan vibration |
| q-dev-049 | -1.5517 | -0.010 | 2 -> 2 | air conditioner emits sour smelling odor when turned on, unbearable / Máy lạnh bật lên bị bốc mùi chua, khó chịu nguyên nhân |

- a3-crag-q50-r1, worse: q-dev-018 -0.140, q-dev-038 -0.115, q-dev-019 -0.021, q-dev-049 -0.010, q-dev-039 -0.006
- a3-crag-q70-r1, worse: q-dev-018 -0.140, q-dev-038 -0.115, q-dev-041 -0.103, q-dev-035 -0.094, q-dev-036 -0.034, q-dev-019 -0.021, q-dev-049 -0.010, q-dev-039 -0.006
- a3-crag-q90-r1, worse: q-dev-018 -0.140, q-dev-038 -0.115, q-dev-015 -0.114, q-dev-041 -0.103, q-dev-035 -0.094, q-dev-036 -0.034, q-dev-012 -0.025, q-dev-019 -0.021, q-dev-049 -0.010, q-dev-039 -0.006, q-dev-006 -0.006
- a3-crag-always-r1, worse: q-dev-010 -0.142, q-dev-018 -0.140, q-dev-038 -0.115, q-dev-015 -0.114, q-dev-041 -0.103, q-dev-035 -0.094, q-dev-036 -0.034, q-dev-012 -0.025, q-dev-019 -0.021, q-dev-049 -0.010, q-dev-039 -0.006, q-dev-006 -0.006
- a3-crag-always-r2, worse: q-dev-019 -0.196, q-dev-038 -0.156, q-dev-010 -0.142, q-dev-018 -0.140, q-dev-015 -0.114, q-dev-041 -0.103, q-dev-012 -0.054, q-dev-036 -0.034, q-dev-049 -0.010, q-dev-039 -0.006, q-dev-006 -0.006
- a3-crag-never-r1.nodiac, worse: none
- a3-crag-q10-r1.nodiac, worse: q-dev-026 -0.200
- a3-crag-q30-r1.nodiac, worse: q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-027 -0.025

Corrected queries of a3-crag-q30-r1.nodiac (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-018 | -2.9272 | +0.014 | 5 -> 5 | Washing machine smells bad / odor in drum / Máy giặt có mùi hôi / bốc mùi trong lồng giặt / Máy giặt rung lắc mạnh và phát ra tiếng ồn khi vắt |
| q-dev-020 | -0.3784 | -0.083 | 10 -> 11 | Không lên nguồn, bấm nút nào cũng không phản hồi / Appliance won't power on, no response to any button press / Washer control panel unresponsive, child lock or standby mode troubleshooting / Home appliance no power, buttons unresponsive, reset or lockout steps |
| q-dev-021 | -3.9435 | +0.249 | 4 -> 2 | máy giặt bình thường mà tôi lúc vắt thì đứng im, đồ lấy ra ướt nhẹp / my washing machine is working normally but when it spins it stops, and clothes come out soaking wet / washer stops during spin cycle, clothes still wet after spin, drain pump or unbalanced load error |
| q-dev-022 | -0.6727 | -0.113 | – -> – | Máy giặt xong vẫn còn hơi nước, mở cửa ra thấy mùi chua / Washing machine finished cycle, door won't open, sour smell when opened / Washer door locked after cycle, sour odor inside drum, how to open door safely |
| q-dev-025 | -0.268 | +0.229 | 1 -> 1 | may giat LG loi dE nap mo / LG washing machine error code dE lid open / LG washer dE error door not closed |
| q-dev-026 | -1.327 | -0.200 | 1 -> 4 | tủ lạnh Toshiba ngăn dưới không mát, rau và sữa để một ngày là hư, ngăn đá vẫn lạnh / Toshiba refrigerator bottom compartment not cooling, vegetables and milk spoil within a day, freezer still cold / Toshiba refrigerator lower fridge compartment warm, freezer cold, cooling loss in crisper drawer |
| q-dev-027 | 0.0217 | -0.025 | 1 -> 1 | tủ lạnh samsung đóng tuyết dày trong ngăn đông / Samsung refrigerator thick frost buildup in freezer compartment / Samsung refrigerator freezer frost accumulation evaporator defrost troubleshooting |
| q-dev-030 | -1.5913 | +0.016 | 1 -> 1 | thành bên tủ lạnh nóng bình thường không / refrigerator side wall hot to touch normal or fault / tủ lạnh thành ngoài nóng hiện tượng bình thường ống tản nhiệt |
| q-dev-034 | -2.7973 | +0.329 | 5 -> 3 | tủ lạnh đẹp cửa bị đóng lại mà vẫn bật lại, phải để mới chịu đóng / refrigerator door closes then pops back open, must hold it to stay shut / refrigerator door won't stay closed / door not latching properly, door seal gasket and hinge alignment troubleshooting |
| q-dev-037 | -2.1007 | +0.281 | 2 -> 2 | tivi nha minh co vach ngang tren man hinh luc co luc khong / TV has horizontal lines on the screen, intermittently / Lines appear on TV screen intermittently, possible LCD panel or T-Con board fault |
| q-dev-044 | -0.4657 | +0.000 | 2 -> 2 | Điều hòa LG bị rò nước xuống tường nguyên nhân và cách khắc phục / LG air conditioner water leaking from indoor unit onto wall causes and fixes / LG split air conditioner indoor unit drainage problem water dripping |
| q-dev-048 | 0.2638 | +0.000 | 1 -> 1 | máy lạnh bốc mùi khét như dây điện cháy / air conditioner smells like burning wires / air conditioner burning electrical smell, wiring or PCB overheating, control board troubleshooting / khi nào máy lạnh có mùi khét hay khói cần ngắt điện và kiểm tra / air conditioner burning odor or smoke: causes and what to check |

- a3-crag-q50-r1.nodiac, worse: q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-027 -0.025
- a3-crag-q70-r1.nodiac, worse: q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-015 -0.037, q-dev-027 -0.025
- a3-crag-q90-r1.nodiac, worse: q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-015 -0.037, q-dev-027 -0.025, q-dev-006 -0.022
- a3-crag-always-r1.nodiac, worse: q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-015 -0.037, q-dev-027 -0.025, q-dev-006 -0.022
- a3-crag-always-r2.nodiac, worse: q-dev-030 -0.746, q-dev-018 -0.297, q-dev-026 -0.200, q-dev-022 -0.113, q-dev-020 -0.083, q-dev-039 -0.077, q-dev-006 -0.060, q-dev-015 -0.037, q-dev-027 -0.025
- a3-crag-never-r1.xl, worse: none
- a3-crag-q10-r1.xl, worse: q-dev-027 -0.166, q-dev-018 -0.047, q-dev-020 -0.042
- a3-crag-q30-r1.xl, worse: q-dev-027 -0.166, q-dev-039 -0.101, q-dev-018 -0.047, q-dev-020 -0.042, q-dev-032 -0.041, q-dev-049 -0.034, q-dev-047 -0.019, q-dev-034 -0.004

Corrected queries of a3-crag-q30-r1.xl (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-006 | -0.7384 | +0.123 | – -> 3 | Tủ lạnh LG hiển thị FF và ngăn đông không đóng băng / LG refrigerator display shows FF and freezer will not freeze / LG refrigerator error code FF freezer not freezing, fridge not cooling |
| q-dev-009 | -0.7113 | +0.135 | 4 -> 2 | Cách vệ sinh lưới lọc ở đầu nối ống cấp nước của máy giặt / How to clean the inlet hose filter screen where the water supply hose connects to a washing machine / Washing machine water inlet valve filter screen cleaning and removal |
| q-dev-014 | -2.9427 | +0.360 | 5 -> 1 | Samsung WA10J5710SG máy giặt kêu to và rung mạnh khi vắt / Samsung WA10J5710SG loud rumbling noise during spin cycle / Samsung WA10J5710SG front load washer abnormal noise spin troubleshooting bearing drum suspension |
| q-dev-018 | -2.1163 | -0.047 | – -> 90 | washer stops mid cycle no power / máy giặt dừng giữa chu trình không có điện / washing machine stops mid-cycle, cycle interrupted, no error code displayed |
| q-dev-020 | -3.3086 | -0.042 | 92 -> – | Máy giặt không lên nguồn, bấm nút không phản hồi là gì / Washing machine completely dead, no response to any button / Washer has no power, control panel unresponsive, no lights or display after pressing buttons / Appliance not responding at all, no display or indicator lights, troubleshooting dead unit |
| q-dev-021 | -2.0176 | +0.139 | 1 -> 1 | Washer agitates but won't spin, clothes come out soaking wet / Máy giặt quay giặt nhưng không vắt, quần áo ra còn ướt nhỏ nước / Washing machine no spin cycle, drum agitates but does not spin, drain pump and lid switch troubleshooting |
| q-dev-022 | -1.6797 | +0.000 | – -> – | mùi hôi trên quần áo sau khi giặt và mùi chua khi mở cửa máy giặt / washing machine odor persists after wash cycle, sour smell when opening door, musty odor on laundry / laundry smells bad after washing, foul odor from washer |
| q-dev-024 | 0.2922 | +0.200 | 1 -> 1 | Máy giặt không mở được cửa sau khi giặt xong 10 phút / Washing machine door will not open 10 minutes after the wash cycle ended / Washer door locked after cycle completion, door safety lock active, cannot pull open |
| q-dev-027 | -2.4714 | -0.166 | 1 -> 1 | Samsung refrigerator freezer heavy frost buildup troubleshooting / Tủ lạnh Samsung ngăn đá đóng tuyết dày nguyên nhân và cách khắc phục / Samsung refrigerator freezer ice buildup defrost heater thermistor fault |
| q-dev-028 | -5.9684 | +0.377 | – -> 2 | refrigerator water leaking underneath every morning, cause unknown / tủ lạnh rò rỉ nước bên dưới mỗi sáng, không rõ nguyên nhân / refrigerator water leak underneath defrost drain clogged or pan overflow |
| q-dev-030 | -1.9626 | +0.330 | 1 -> 1 | Refrigerator side wall hot to the touch normal heat from condenser coils / Fridge side panel warm or hot, cause and fix / Hot refrigerator exterior, condenser fan or compressor overheating |
| q-dev-031 | -1.5081 | +0.000 | 1 -> 1 | Tủ lạnh bị rò rỉ điện gây tê khi chạm vào cửa / Refrigerator door tingling shock when touched, electric leakage / Tủ lạnh bị giật điện khi chạm vào vỏ hoặc cửa (rò điện, nối đất) |
| q-dev-032 | 0.6322 | -0.041 | 2 -> 2 | tủ lạnh hai cánh không ra đá ở ngăn lấy đá bên ngoài / French door refrigerator not dispensing ice from the exterior ice dispenser / Ice dispenser not working on side-by-side refrigerator: no ice from door dispenser |
| q-dev-034 | 0.1808 | -0.004 | 1 -> 1 | Refrigerator door bounces back open when pushed closed, must hold it shut / Tủ lạnh cửa bật ra khi đóng, phải giữ cửa mới đóng được / Refrigerator door won't latch or stay closed, rebounds after closing, door closing cams and gasket adjustment |
| q-dev-037 | -2.7098 | +0.104 | 2 -> 1 | TV hiển thị một vài sọc ngang trên hình, lúc có lúc không / horizontal lines intermittent on TV screen, flickering bands come and go |
| q-dev-038 | -0.9547 | +0.586 | 8 -> 1 | TV picture flashing on and off / Màn hình tivi bị nhấp nháy, hình ảnh chập chờn / TV screen flickering or blinking intermittently, picture flashes repeatedly |
| q-dev-039 | 0.1165 | -0.101 | 1 -> 1 | Remote control range problem TV only responds at close distance / Điều khiển TV không hoạt động khi đứng xa, chỉ nhận tín hiệu khi đứng gần / Infrared remote control reduced range weak signal TV troubleshooting |
| q-dev-047 | 0.5125 | -0.019 | – -> – | may lạnh ban đêm kêu lạch cạch to / Air conditioner making loud clicking or rattling noise at night / Máy lạnh kêu lạch cạch, tiếng ồn bất thường khi chạy ban đêm, cách khắc phục |
| q-dev-048 | 0.1308 | +0.000 | 1 -> 1 | Máy lạnh phát ra mùi khét như dây điện cháy khi đang chạy / Air conditioner emits a burnt wire smell while running / Điều hòa có mùi cháy khét, nghi chập điện hoặc cháy dây dẫn bo mạch khi vận hành |
| q-dev-049 | -0.8213 | -0.034 | 1 -> 1 | Máy lạnh bốc mùi chua/hôi ngay khi bật là gì? / Air conditioner gives off a sour, foul smell right after turning on / Mùi chua hôi khi bật máy lạnh: nguyên nhân và cách khắc phục / Sour smell when starting the air conditioner: causes and fixes |

- a3-crag-q50-r1.xl, worse: q-dev-027 -0.166, q-dev-042 -0.133, q-dev-019 -0.122, q-dev-039 -0.101, q-dev-043 -0.063, q-dev-016 -0.055, q-dev-018 -0.047, q-dev-020 -0.042, q-dev-032 -0.041, q-dev-049 -0.034, q-dev-047 -0.019, q-dev-041 -0.006, q-dev-034 -0.004
- a3-crag-q70-r1.xl, worse: q-dev-027 -0.166, q-dev-042 -0.133, q-dev-019 -0.122, q-dev-039 -0.101, q-dev-043 -0.063, q-dev-016 -0.055, q-dev-018 -0.047, q-dev-020 -0.042, q-dev-032 -0.041, q-dev-049 -0.034, q-dev-047 -0.019, q-dev-041 -0.006, q-dev-034 -0.004
- a3-crag-q90-r1.xl, worse: q-dev-033 -0.240, q-dev-027 -0.166, q-dev-042 -0.133, q-dev-019 -0.122, q-dev-039 -0.101, q-dev-043 -0.063, q-dev-023 -0.057, q-dev-016 -0.055, q-dev-018 -0.047, q-dev-020 -0.042, q-dev-032 -0.041, q-dev-004 -0.039, q-dev-049 -0.034, q-dev-047 -0.019, q-dev-041 -0.006, q-dev-034 -0.004
- a3-crag-always-r1.xl, worse: q-dev-033 -0.240, q-dev-027 -0.166, q-dev-042 -0.133, q-dev-019 -0.122, q-dev-039 -0.101, q-dev-043 -0.063, q-dev-023 -0.057, q-dev-016 -0.055, q-dev-018 -0.047, q-dev-020 -0.042, q-dev-032 -0.041, q-dev-004 -0.039, q-dev-049 -0.034, q-dev-008 -0.021, q-dev-047 -0.019, q-dev-041 -0.006, q-dev-034 -0.004
- a3-crag-always-r2.xl, worse: q-dev-039 -0.263, q-dev-033 -0.205, q-dev-042 -0.133, q-dev-019 -0.118, q-dev-043 -0.063, q-dev-023 -0.057, q-dev-016 -0.055, q-dev-032 -0.053, q-dev-020 -0.042, q-dev-004 -0.039, q-dev-008 -0.025, q-dev-047 -0.019, q-dev-041 -0.006, q-dev-034 -0.001

## Unjudged sections

214 rows, 56 distinct (query, section) pairs in the top 10 of the runs above have no grade: `unjudged-g5-minilm-stage-dev.tsv`, for a later labelling round.

## Real spend

Live calls in the usage log of the LLM cache for the requests of every corrective run in this folder since 2026-12-19T16:41 UTC: rerank2: 46 calls, 302327 tokens in, 28858 out, 0.0447 USD; rewrite: 202 calls, 108262 tokens in, 19704 out, 0.0207 USD. Total 0.0653 USD.
