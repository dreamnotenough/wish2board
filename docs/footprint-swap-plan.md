# 换封装作业单（K/N 的 16P USB-C、E 的 TP4056）

> 用户 2026-12-12 已明确同意换封装。本文记录**已探明的通道**与**逐步可执行的做法**，
> 下一轮照此执行即可，不需要再重新摸索。

## 1. 现状

| 板 | 元件 | 现用封装 | 客户端残余 |
|---|---|---|---|
| K | J1 | `USB-C_SMD-TYPE-C-31-M-12_1`（LCSC C165948） | 3 × `Fill Region to Slot Region 0.0`（fill e147/e368/e367 ↔ slot e6e56/e6e55） |
| N | J1 | 同上 | 3 条同类 |
| E | U2 | TP4056 封装 | 1 × `SMD Pad to Via 5.2<6` + 4 × `ConnectError`（同网络断连） |

根因已排除铺铜参数、客户端 API 补线、槽位裁剪、同网避让等路线（见 `PROGRESS §3.22/§3.33/§3.36`），
只剩**换封装**一条。

## 2. 已探明的通道（本轮实测）

`eda.lib_Footprint` 有 `search / getGeometry / get / copy` 等方法；**冷启动直接搜会报
`DOCUMENT_NOT_READY`（"库列表尚未初始化完成"）**，等 2–3 秒重试即可。实测可用的 16P 候选：

| 名称 | uuid |
|---|---|
| `USB-TYPE-C-SMD_TYPE-C-SMT-16P` | `df7632fb0448484f967db7b1199b5f84` |
| `USB-TYPE-C-SMD_TYPEC-302-ARP16SC16` | `11768c89be2f4c65b3644bf213044bc2` |
| `TYPE-C-USB-SMD_CONNUSBTYPECRT.ANGLEJACK` | `e69ec949dbb54f9db9f90ae9b9d19e4d` |

探针脚本见 `tools/` 下临时文件的做法：`eda.js run --dir cases/K/out --file <snip.js>`，
snippet 里 `const r = await eda.lib_Footprint.search('TYPE-C')`。

## 3. 执行步骤（每块板，先做临时副本）

```bash
# ① 建临时副本，绝不直接改交付
cp -r cases/K /tmp/Kswap && cp -r cases/K/out /tmp/Kswap/out

# ② 取候选封装几何，确认无 SLOT、焊盘数 ≥ 16
#    在 /tmp/Kswap 里跑 eda.js run，getGeometry(uuid) 打印 pads

# ③ 换 build.json 的 footprint 名（或写 inline footprint）
#    part.footprint 支持对象形式：{ name, pads:[[num,x,y,w,h],...], outline:[...] }（docs/build.md:81）

# ④ 重建 → 布线 → 铺铜 → 双 DRC → 目检
bash tools/rebuild_sch_only.sh K     # 仅示意；整板重建要用 build.js --force 并接受重路由
python tools/refresh_stats.py K
python tools/client_drc.py K

# ⑤ 通过标准：客户端 0 违例 + 本地 0 error + 截图无明显残缺
#    通过才同步回 cases/K/out 并重导 Gerber；否则整个 /tmp/Kswap 丢弃
```

## 4. 风险与回滚

- 换封装会改变焊盘位置 → **必须重路由**，K 现有 177 条走线不能沿用；
  若重路由质量差（0 error 但走线更长/绕），按 §5 的判断决定是否值得。
- E 的 TP4056 同理，且 E 是 6 层板，重路由成本更高。
- 回滚：`cases/<id>/out` 与 `cases/<id>/build.json` 都在 git 里，`git checkout -- cases/<id>` 即可。

## 5. 判断标准（先想清楚再动手）

换封装的收益是 **3 条（K）/ 3 条（N）/ 5 条（E）** 静态 DRC 违例清零；
代价是重路由后整板走线全变、需要重新目检与重新导出。
如果重路由后出现新的 `D004/D012` 警告或走线明显变绕，**应保留现板**并把这条写进 KNOWN_ISSUES，
而不是为了数字好看换一块更差的板。

## 6. 本轮追加探明（2026-12-12 09:5x）

1. **`lib_Footprint.getGeometry(uuid)` 必须带系统库 UUID**，否则返回 `false`（不报错，静默失败）：
   ```js
   const sys = await eda.lib_LibrariesList.getSystemLibraryUuid();   // 0819f05c4eef4c71ace90d822a990e87
   await eda.lib_LibrariesList.getAllLibrariesList().catch(() => {});
   const g = await eda.lib_Footprint.getGeometry('df7632fb0448484f967db7b1199b5f84', sys);
   ```
   实测 `USB-TYPE-C-SMD_TYPE-C-SMT-16P`：16 个焊盘（23.6×51.2 与 11.8×51.2 mil），
   **注意：`getGeometry` 返回的 pad 对象里根本没有 `hole` 字段**（键只有 padId/padNumber/shape/
   type/plated/x/y/rotation/width/height/layerIds/bbox），所以"无 SLOT"不能从这个接口判断——
   要判断 TH/SLOT 必须**把封装放到板上**，读 `pcb_PrimitivePad.getState_Hole()`
   （K 的 J1 就是这样读出 `['SLOT', 31.5, 59.06]` 的）。
2. `lib_Footprint.get(uuid)` 只返回元数据（libraryType/uuid/name/classification…），**不含 pads**，别用它取几何。
3. J1 在 `design.json` 里不是 `footprint` 而是 **`"ic": "TYPE-C-31-M-12"`**（预设名，build.js 展开成
   `USB-C_SMD-TYPE-C-31-M-12_1`）。换装时把它改成内联 `footprint` 对象，或者换成新预设名。
4. **关键待解**：内联封装 `pads: [[num,x,y,w,h], …]` 的 `num` 必须等于网表里用到的引脚名
   （J1 用的是 `A1B12 / A4B9 / A5 / B5 / A6 / B6 / A7 / B7 / A8 / B8 / 1..4`）；而库封装
   `USB-TYPE-C-SMD_TYPE-C-SMT-16P` 的焊盘编号是 1..16，**需要一张映射表**。
   最稳的做法：从现板 `cases/K/out/pcb/PCB1.epcb2` 里取 TYPE-C-31-M-12 的 16 个焊盘相对坐标
   （它天然带我们的引脚名），只把 `SLOT` 形状改 `RECT`，其余几何照抄 —— 这样引脚名天然对齐。
   文件级解析注意：PAD 记录用 `groupId` 关联父级（不是 `parentId`），几何在
   `defaultPad = { padType, width, height, radius }` 里，`num` 即引脚名；body 可能是多段 JSON，
   要用 `json.JSONDecoder().raw_decode` 循环解析。

## 7. 试换装的结果（2026-12-12 10:0x，K 板临时副本）

在 `%TEMP%/Kswap` 上用内联封装重建，撞到三条 builder 约束：

1. `ic` 与 `footprint` **不能同时给** → `part "J1": give "ic" OR "footprint", not both`；
2. 去掉 `ic` 就必须自己给 `symbol`，否则 `part "J1" has no "symbol"`；
3. 自建 `symbol` 的引脚是 **自动两列布局**（`docs/build.md:43`：偶左奇右、x=−20、按引脚数取 20/10 mil 间距），
   **无法复刻原 `TYPE-C-31-M-12` 符号的引脚位置** → 手工写的原理图导线对不上：
   `Error: P1: wire CC2 touches J1.A1B12 at 75,375 — supply or correct the AI layout`。

结论：**"改 design.json 换成内联封装再重建"这条路会连带打乱原理图**，不可用。

两条可行替代（下一轮二选一）：

- **A. 建后改封装（推荐）**：先用原 `ic` 正常 build（符号/连线不动），再在客户端里对 J1 做焊盘手术——
  删掉 4 个 SLOT 壳焊盘，用 `pcb_PrimitivePad` 在同样中心加 OVAL 贴片焊盘（39.37×82.7 / 39.37×70.9），
  然后只重路由 J1 的几个网络。风险集中在"删/加焊盘"这一步，且只影响 J1。
- **B. 换器件**：把 J1 的 `ic` 换成库里的 SMD 16P 器件（符号也是库的），
  代价是符号几何变了、整张原理图要重排（L/M 用 `relayout_sch.py` 那套流程）。

判断标准不变：客户端 0 违例 + 目检通过才同步回 `cases/K`；否则保留现板。

## 8. 扫描结论的修正（2026-12-12 10:0x）

用 `lib_Footprint.search('TYPE-C', sys)` 扫到 10 个候选（每次固定返回 10 条），
其中名字看着像 TH 的有 `USB-C-TH_LAIL-TYPE-C-16PIN-02Y-ZC`（20 焊盘）、
`TYPE-C-TH_NS-USB-A01094`（20 焊盘）、`TYPE-C-TH_918-468K2028Y10000`（8 焊盘）。
**但无法用 getGeometry 判断它们是不是 TH/有没有槽孔**，只能逐个放进临时板再读 `getState_Hole()`。
下一步验证顺序：先试这三个 "TH" 候选，若有 20 焊盘且壳脚是 ROUND 孔，就优先换它
（装配方式不变，最稳妥）；都不合适再回到 SMD 换装方案。

## 9. 结论：任何"换器件"都会连带重生成原理图（2026-12-12 10:0x）

用 `lib_Device.search('TYPE-C-31-M-12', sys)` 查到 5 个同族器件，其中
`TYPE-C-31-M-12A`（C5337088，封装 `USB-C-SMD_TYPE-C-31-M-12A`）最接近。
把它设成 J1 的 `ic` 后 build 直接报：

```
part "J1" (TYPE-C-31-M-12A): net "GND" assigned to pin "2", which does not exist
  (pins: A1/B12, A4/B9, A5, A6, A7, A8, B1/A12, B4/A9, B5, B6, B7, B8, 1)
```

——该器件只有 **13 个引脚**（壳脚合并成 "1"，且引脚名带斜杠 `A1/B12`），
我们的网表用 16 个（`A1B12…B8` + 壳脚 1/2/3/4）。**引脚集合不同 ⇒ 原理图必须重新生成**
（导线按坐标落在引脚上，引脚位置一变，`sch.wires` 全部作废）。

三条路的最终判定：

| 路线 | 可行性 |
|---|---|
| 改 `design.json` 内联封装 | ❌ builder 不允许 `ic`+`footprint` 并存，内联符号自动布局会打乱原理图 |
| 换 `ic` 器件 | ❌ 同族器件引脚集合不同（13 vs 16），原理图需重生成 |
| 建后焊盘手术 | ❌ `pcb_PrimitivePad` 仅文档化了 `getAll`，无 add/delete；`lib_Footprint.copy` 实测报错 |

**所以 K/N 的 3+3 条 `Fill Region to Slot Region` 在当前工具能力内无法消除**，
要么接受并记为已知限制，要么**从零重做 K/N 的原理图 + PCB（换 13 脚 SMD 器件）**——
后者等于换一颗连接器并按新器件重画，需要单独一轮完整重建。
