# a3-crag-lite: corrective retrieval against k6-haiku-n20 on dev

Corrected = queries whose top score of the first rerank stage was under the threshold and whose rewrite brought a new wording. Better / same / worse: nDCG@10 against the baseline on the same queries. LLM calls are those of a run with an empty cache; the rewrite tokens and their cost at 0.10 / 0.50 USD per million tokens in / out are what the corrective round adds, averaged over all the queries of the run. API time: as measured when each call was made, not official.

## dev: 50 queries, 50 scored, baseline nDCG@10 0.7737

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku | 0.82 | 15 (30%) | 15 | 5 / 39 / 6 | 0.98 | 10 | 50 rerank2, 15 rewrite | 8431 / 1574 | 0.00003 | 1132 |

## dev/nodiac: 29 queries, 29 scored, baseline nDCG@10 0.7401

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.nodiac | 0.82 | 12 (41%) | 12 | 7 / 18 / 4 | 0.9759 | 7 | 29 rerank2, 12 rewrite | 7132 / 1245 | 0.00005 | 1139 |

## dev/xl: 50 queries, 50 scored, baseline nDCG@10 0.6624

| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.xl | 0.82 | 20 (40%) | 20 | 14 / 33 / 3 | 0.97 | 15 | 50 rerank2, 20 rewrite | 9070 / 1914 | 0.00004 | 1064 |

## Queries that lose nDCG@10, and the corrected queries of one system

- a3-crag-q30-haiku, worse: q-dev-022 -0.832, q-dev-018 -0.285, q-dev-049 -0.071, q-dev-011 -0.066, q-dev-032 -0.010, q-dev-028 -0.006

Corrected queries of a3-crag-q30-haiku (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-011 | -1.0225 | -0.066 | 1 -> 1 | Cách vệ sinh lưới lọc bụi điều hòa đúng cách / How to clean an air conditioner filter properly / Hướng dẫn vệ sinh máy lạnh: tháo lưới lọc, dàn lạnh và xả nước đúng kỹ thuật |
| q-dev-018 | 0.1572 | -0.285 | 7 -> 36 | washing machine stops midway through the cycle, unknown cause / máy giặt dừng giữa chu trình, không vắt, nguyên nhân và cách khắc phục / washer stops mid-cycle, does not spin or drain, error code, troubleshooting |
| q-dev-020 | -0.3784 | +0.000 | 10 -> 10 | no lên nguồn nữa, bấm nút nào cũng im / appliance not powering on anymore, no response to any button press / Máy không khởi động, không phản hồi khi nhấn bất kỳ nút nào, kiểm tra nguồn điện và khóa trẻ em |
| q-dev-021 | -2.6138 | +0.030 | 1 -> 1 | máy giặt không vắt, đồ ra còn ướt nhẹp / washing machine does not spin during the spin cycle, clothes come out soaked / Washer does not spin or spin is ineffective, drum stops at spin stage, wet laundry after cycle / Máy giặt không vắt được, quần áo vẫn ướt sau khi giặt xong |
| q-dev-022 | -0.6455 | -0.832 | – -> – | washing machine smells sour and musty after a wash cycle, clothes still smell when door opened / máy giặt có mùi chua, hôi sau khi giặt xong, đồ giặt vẫn có mùi khó chịu / washer odor after cycle: musty or sour smell in drum and gasket, cleaning and maintenance |
| q-dev-025 | 0.5984 | +0.156 | 1 -> 1 | máy giặt LG hiện mã lỗi dE nghĩa là gì / LG washing machine error code dE meaning / Mã lỗi dE máy giặt LG cửa trên – nắp máy giặt không đóng kín, cách khắc phục |
| q-dev-026 | -0.9597 | +0.000 | 1 -> 1 | tủ lạnh toshiba ngăn mát không lạnh, ngăn đá vẫn lạnh / Toshiba refrigerator fridge compartment not cold, freezer still cold / Toshiba refrigerator fresh food compartment warm while freezer operates normally, troubleshooting |
| q-dev-028 | -0.8459 | -0.006 | 1 -> 1 | tủ lạnh nào cũng có nước dưới chân tủ, không biết từ đâu ra / why is there water on the floor under my refrigerator on all models / Tủ lạnh chảy nước ra sàn phía trước, nguyên nhân và cách khắc phục |
| q-dev-031 | -5.3079 | +0.000 | – -> 81 | fridge door shock when touching metal, electric shock from refrigerator door, leakage voltage fridge cabinet ungrounded / tủ lạnh bị giật khi chạm vào cửa, cửa tủ lạnh có điện giật nhẹ / refrigerator door electrical leakage, appliance chassis live voltage, electric shock from household appliance casing |
| q-dev-032 | 0.5552 | -0.010 | 1 -> 1 | Ice dispenser not dispensing ice side by side refrigerator / Tủ lạnh 2 cánh cửa không ra đá ở ngăn đá bên ngoài / Refrigerator ice dispenser no ice output troubleshooting, dispenser auger motor or ice chute blockage |
| q-dev-034 | -0.761 | +0.218 | 1 -> 1 | tủ lạnh cửa bật ra khi đóng, không kín, gioăng cửa hỏng / refrigerator door pops open when closed, does not latch, door gasket issue / refrigerator door will not stay closed, door alignment or latch problem |
| q-dev-037 | -1.7525 | +0.255 | 1 -> 1 | tivi có vạch ngang trên hình lúc có lúc không / TV horizontal lines on screen intermittent / Horizontal lines on TV screen appearing and disappearing |
| q-dev-039 | -0.0102 | +0.077 | 1 -> 1 | remote tivi không hoạt động khi bấm, phải đứng gần mới nhận tín hiệu / TV remote not responding unless pointed up close, weak IR range / TV remote control range reduced, must be close to TV to work, troubleshooting |
| q-dev-047 | -1.4999 | +0.000 | – -> – | my air conditioner makes a loud clanking noise at night / máy lạnh kêu lộc cộc lớn vào ban đêm / air conditioner unusually loud banging or rattling noise during night operation, indoor unit compressor fan vibration |
| q-dev-049 | -1.5517 | -0.071 | 1 -> 1 | air conditioner emits sour smelling odor when turned on, unbearable / Máy lạnh bật lên bị bốc mùi chua, khó chịu nguyên nhân |

- a3-crag-q30-haiku.nodiac, worse: q-dev-026 -0.316, q-dev-022 -0.124, q-dev-020 -0.077, q-dev-027 -0.071

Corrected queries of a3-crag-q30-haiku.nodiac (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-018 | -2.9272 | +0.042 | 9 -> 10 | Washing machine smells bad / odor in drum / Máy giặt có mùi hôi / bốc mùi trong lồng giặt / Máy giặt rung lắc mạnh và phát ra tiếng ồn khi vắt |
| q-dev-020 | -0.3784 | -0.077 | 10 -> 12 | Không lên nguồn, bấm nút nào cũng không phản hồi / Appliance won't power on, no response to any button press / Washer control panel unresponsive, child lock or standby mode troubleshooting / Home appliance no power, buttons unresponsive, reset or lockout steps |
| q-dev-021 | -3.9435 | +0.252 | 2 -> 2 | máy giặt bình thường mà tôi lúc vắt thì đứng im, đồ lấy ra ướt nhẹp / my washing machine is working normally but when it spins it stops, and clothes come out soaking wet / washer stops during spin cycle, clothes still wet after spin, drain pump or unbalanced load error |
| q-dev-022 | -0.6727 | -0.124 | – -> – | Máy giặt xong vẫn còn hơi nước, mở cửa ra thấy mùi chua / Washing machine finished cycle, door won't open, sour smell when opened / Washer door locked after cycle, sour odor inside drum, how to open door safely |
| q-dev-025 | -0.268 | +0.156 | 1 -> 1 | may giat LG loi dE nap mo / LG washing machine error code dE lid open / LG washer dE error door not closed |
| q-dev-026 | -1.327 | -0.316 | 1 -> 2 | tủ lạnh Toshiba ngăn dưới không mát, rau và sữa để một ngày là hư, ngăn đá vẫn lạnh / Toshiba refrigerator bottom compartment not cooling, vegetables and milk spoil within a day, freezer still cold / Toshiba refrigerator lower fridge compartment warm, freezer cold, cooling loss in crisper drawer |
| q-dev-027 | 0.0217 | -0.071 | 1 -> 1 | tủ lạnh samsung đóng tuyết dày trong ngăn đông / Samsung refrigerator thick frost buildup in freezer compartment / Samsung refrigerator freezer frost accumulation evaporator defrost troubleshooting |
| q-dev-030 | -1.5913 | +0.037 | 1 -> 1 | thành bên tủ lạnh nóng bình thường không / refrigerator side wall hot to touch normal or fault / tủ lạnh thành ngoài nóng hiện tượng bình thường ống tản nhiệt |
| q-dev-034 | -2.7973 | +0.506 | 1 -> 1 | tủ lạnh đẹp cửa bị đóng lại mà vẫn bật lại, phải để mới chịu đóng / refrigerator door closes then pops back open, must hold it to stay shut / refrigerator door won't stay closed / door not latching properly, door seal gasket and hinge alignment troubleshooting |
| q-dev-037 | -2.1007 | +0.285 | 1 -> 1 | tivi nha minh co vach ngang tren man hinh luc co luc khong / TV has horizontal lines on the screen, intermittently / Lines appear on TV screen intermittently, possible LCD panel or T-Con board fault |
| q-dev-044 | -0.4657 | +0.000 | 1 -> 1 | Điều hòa LG bị rò nước xuống tường nguyên nhân và cách khắc phục / LG air conditioner water leaking from indoor unit onto wall causes and fixes / LG split air conditioner indoor unit drainage problem water dripping |
| q-dev-048 | 0.2638 | +0.034 | 1 -> 1 | máy lạnh bốc mùi khét như dây điện cháy / air conditioner smells like burning wires / air conditioner burning electrical smell, wiring or PCB overheating, control board troubleshooting / khi nào máy lạnh có mùi khét hay khói cần ngắt điện và kiểm tra / air conditioner burning odor or smoke: causes and what to check |

- a3-crag-q30-haiku.xl, worse: q-dev-018 -0.112, q-dev-020 -0.044, q-dev-034 -0.035

Corrected queries of a3-crag-q30-haiku.xl (rank of the first grade-2 section, baseline -> corrected):

| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |
|---|---|---|---|---|
| q-dev-006 | -0.7384 | +0.389 | – -> 1 | Tủ lạnh LG hiển thị FF và ngăn đông không đóng băng / LG refrigerator display shows FF and freezer will not freeze / LG refrigerator error code FF freezer not freezing, fridge not cooling |
| q-dev-009 | -0.7113 | +0.186 | 1 -> 1 | Cách vệ sinh lưới lọc ở đầu nối ống cấp nước của máy giặt / How to clean the inlet hose filter screen where the water supply hose connects to a washing machine / Washing machine water inlet valve filter screen cleaning and removal |
| q-dev-014 | -2.9427 | +0.344 | 5 -> 1 | Samsung WA10J5710SG máy giặt kêu to và rung mạnh khi vắt / Samsung WA10J5710SG loud rumbling noise during spin cycle / Samsung WA10J5710SG front load washer abnormal noise spin troubleshooting bearing drum suspension |
| q-dev-018 | -2.1163 | -0.112 | – -> 90 | washer stops mid cycle no power / máy giặt dừng giữa chu trình không có điện / washing machine stops mid-cycle, cycle interrupted, no error code displayed |
| q-dev-020 | -3.3086 | -0.044 | 92 -> – | Máy giặt không lên nguồn, bấm nút không phản hồi là gì / Washing machine completely dead, no response to any button / Washer has no power, control panel unresponsive, no lights or display after pressing buttons / Appliance not responding at all, no display or indicator lights, troubleshooting dead unit |
| q-dev-021 | -2.0176 | +0.043 | 1 -> 1 | Washer agitates but won't spin, clothes come out soaking wet / Máy giặt quay giặt nhưng không vắt, quần áo ra còn ướt nhỏ nước / Washing machine no spin cycle, drum agitates but does not spin, drain pump and lid switch troubleshooting |
| q-dev-022 | -1.6797 | +0.000 | – -> – | mùi hôi trên quần áo sau khi giặt và mùi chua khi mở cửa máy giặt / washing machine odor persists after wash cycle, sour smell when opening door, musty odor on laundry / laundry smells bad after washing, foul odor from washer |
| q-dev-024 | 0.2922 | +0.304 | 1 -> 1 | Máy giặt không mở được cửa sau khi giặt xong 10 phút / Washing machine door will not open 10 minutes after the wash cycle ended / Washer door locked after cycle completion, door safety lock active, cannot pull open |
| q-dev-027 | -2.4714 | +0.120 | 3 -> 1 | Samsung refrigerator freezer heavy frost buildup troubleshooting / Tủ lạnh Samsung ngăn đá đóng tuyết dày nguyên nhân và cách khắc phục / Samsung refrigerator freezer ice buildup defrost heater thermistor fault |
| q-dev-028 | -5.9684 | +0.487 | – -> 1 | refrigerator water leaking underneath every morning, cause unknown / tủ lạnh rò rỉ nước bên dưới mỗi sáng, không rõ nguyên nhân / refrigerator water leak underneath defrost drain clogged or pan overflow |
| q-dev-030 | -1.9626 | +0.219 | 1 -> 1 | Refrigerator side wall hot to the touch normal heat from condenser coils / Fridge side panel warm or hot, cause and fix / Hot refrigerator exterior, condenser fan or compressor overheating |
| q-dev-031 | -1.5081 | +0.000 | 1 -> 1 | Tủ lạnh bị rò rỉ điện gây tê khi chạm vào cửa / Refrigerator door tingling shock when touched, electric leakage / Tủ lạnh bị giật điện khi chạm vào vỏ hoặc cửa (rò điện, nối đất) |
| q-dev-032 | 0.6322 | +0.092 | 2 -> 2 | tủ lạnh hai cánh không ra đá ở ngăn lấy đá bên ngoài / French door refrigerator not dispensing ice from the exterior ice dispenser / Ice dispenser not working on side-by-side refrigerator: no ice from door dispenser |
| q-dev-034 | 0.1808 | -0.035 | 1 -> 1 | Refrigerator door bounces back open when pushed closed, must hold it shut / Tủ lạnh cửa bật ra khi đóng, phải giữ cửa mới đóng được / Refrigerator door won't latch or stay closed, rebounds after closing, door closing cams and gasket adjustment |
| q-dev-037 | -2.7098 | +0.131 | 1 -> 1 | TV hiển thị một vài sọc ngang trên hình, lúc có lúc không / horizontal lines intermittent on TV screen, flickering bands come and go |
| q-dev-038 | -0.9547 | +0.633 | 1 -> 1 | TV picture flashing on and off / Màn hình tivi bị nhấp nháy, hình ảnh chập chờn / TV screen flickering or blinking intermittently, picture flashes repeatedly |
| q-dev-039 | 0.1165 | +0.175 | 1 -> 1 | Remote control range problem TV only responds at close distance / Điều khiển TV không hoạt động khi đứng xa, chỉ nhận tín hiệu khi đứng gần / Infrared remote control reduced range weak signal TV troubleshooting |
| q-dev-047 | 0.5125 | +0.053 | – -> – | may lạnh ban đêm kêu lạch cạch to / Air conditioner making loud clicking or rattling noise at night / Máy lạnh kêu lạch cạch, tiếng ồn bất thường khi chạy ban đêm, cách khắc phục |
| q-dev-048 | 0.1308 | +0.000 | 1 -> 1 | Máy lạnh phát ra mùi khét như dây điện cháy khi đang chạy / Air conditioner emits a burnt wire smell while running / Điều hòa có mùi cháy khét, nghi chập điện hoặc cháy dây dẫn bo mạch khi vận hành |
| q-dev-049 | -0.8213 | +0.072 | 1 -> 1 | Máy lạnh bốc mùi chua/hôi ngay khi bật là gì? / Air conditioner gives off a sour, foul smell right after turning on / Mùi chua hôi khi bật máy lạnh: nguyên nhân và cách khắc phục / Sour smell when starting the air conditioner: causes and fixes |


## Unjudged sections

32 rows, 32 distinct (query, section) pairs in the top 10 of the runs above have no grade: `unjudged-k6-haiku-n20-dev.tsv`, for a later labelling round.

## Real spend

Live calls in the usage log of the LLM cache for the requests of every corrective run in this folder since 2026-12-19T16:41 UTC: rerank2: 46 calls, 302327 tokens in, 28858 out, 0.0447 USD; rewrite: 202 calls, 108262 tokens in, 19704 out, 0.0207 USD. Total 0.0653 USD.
