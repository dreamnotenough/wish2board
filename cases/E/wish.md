# 案例 E：六层板

同一份愿望、同一套 placement，把叠层从 2 层换成 **6 层**（Inner1–Inner4，layer id 15–18）：
验证「换层数不改设计」——契约、原理图、器件与位置都不动，只改 `board.layers` 与内层平面分配。

- 内层：`15 GND / 16 VBAT / 17 GND / 18 VBAT`（铺铜边界，填充需在客户端重建一次）
- 结果：netcheck OK（52 pins）、本地 DRC 4 mil 口径 0 error、客户端 DRC passed、Gerber 26,598 B、BOM 7,230 B
