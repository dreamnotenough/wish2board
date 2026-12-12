## 一句话

给 Agent 一句「做一块锂电供电、Type-C 充电的 555 呼吸灯板」，交回一个能在嘉立创EDA 里打开并继续手工改的 `.eprj3`，
外加 Gerber / BOM / 坐标文件和一份逐条写清检查项的体检报告。

## 这一版包含

- **12 块可打开工程**：2 层 10 块、4 层 1 块、6 层 1 块；单板 / 三通道 / 四通道 / 16P USB-C。
- **五道确定性门禁**：生成 → 本地 DRC（6 mil 规则）→ 客户端 DRC（`JLCPCB Capability(Two Layers Board)`）→ 电源预算 → 导出；任一不过只出报告不出 Gerber。
- **实测状态**：本地 DRC 11/12 零 error；客户端 DRC 10/12 零违例（E 5、K 3，逐条判定见 `docs/KNOWN_ISSUES.md`）；
  合计 2,218 走线 / 1,195 过孔。
- **可复跑**：`python agent/pipeline.py --case cases/A` 一条命令；49 项断言 `python agent/selftest.py`。
- **演示**：4 分 23.8 秒视频（`docs/demo/wish2board-demo.mp4`）、专题页 https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/ 。

## 怎么复核（60 秒）

1. `python agent/selftest.py` → 49/49；
2. `python tools/check_delivery.py` → `ALL OK`（12 块板的 pcb/sch 哈希与交付目录一致）；
3. 打开 `cases/A/out/锂电呼吸灯-16P-v2.eprj3`，或直接看 `docs/DELIVERY.md §2` 的逐板表。

## 已知限制

见 `README.md`「已知限制」与 `docs/KNOWN_ISSUES.md`：3 层直接拒单、铺铜用 Fill 矩形而非引擎 pour、
客户端规则集残留 8 条（换封装/重画板才能消，已判定接受并写明打样检查项）。
