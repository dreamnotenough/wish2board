# 铺铜与缝合


## 2026-12-09 更新：D/E 也缝合完成

给 `tools/pour_fill.js` 的缝合加了一层**异网避让**：候选孔位要逐层（1/2 + 内层 15–18）过一遍 `buildObstacles()`，落在别的网络线/焊盘/过孔净空内就跳过。这样内层 VBAT 长线跨过的位置不再放孔，D/E 那 1 个 0.0 mil 违例从根上消失。

| 案例 | 层数 | 缝合孔 | 铺铜块 | 本地 DRC |
|---|---|---|---|---|
| A | 2 | 28 | 213 | 0 error / 96 分 |
| B | 2 | 27 | 249 | 0 error / 94 分 |
| D | 4 | 24（新增） | 200 | 0 error / 96 分 |
| E | 6 | 24（新增） | 96 | 0 error / 96 分 |
| K | 2 | 28 | 323 | 0 error / 82 分 |

复现：`tools/pour_fill.js` 传 `{stitch:{spacing:260,drill:12,diameter:26}}`，D 用 4 层 planes、E 用 6 层 planes，见各案例 `out/stitch.json`。
