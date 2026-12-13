> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 作品提交页逐字段填写（2026-12-07 版）

对着提交页从上往下填，每格都是可直接复制的成品。规则里的硬要求只有一条：**填的内容必须在仓库里找得到**，所以每一格后面都写了「评审怎么核」。

---

## 1. 赛道（已选，不用动）

```
AI Agent 赛道（Agent / Skill / Workflow）
```

## 2. 项目名称（已填，必须与报名时一字不差）

```
DreamEDA 许愿台：把愿望变成工程
```

> 别写 WishBoard——那是代码里的产品名，报名表用的是「DreamEDA 许愿台」，两处不一致会被当成两个项目。

## 3. GitHub 公开仓库地址

```
https://github.com/dreamnotenough/wish2board
```

- 已确认 `private: false`，匿名可打开；默认分支 `main`；MIT 许可。
- 评审怎么核：点进 README → 「12 块板一览」表格 → 每个数字在 `cases/*/report.json` 里能对上。

## 4. 项目演示视频

```
（上传后把链接填这里；B 站 / 小红书 / 抖音 / 视频号均可，别设私密）
```

- **片子已经渲染好了，带配音和字幕**：仓库里 `docs/demo/wish2board-demo.mp4`（1920×1080、**4 分 24 秒、24.7 MB**，Edge 晓晓配音 13 段 + 硬字幕，QC 五项全过；720p 8.6 MB 用于线上）。直接下载上传，不用再录。
- 静音版留作对照：`docs/demo/wish2board-demo-silent.mp4`（2 分 56 秒）。
- 想改词重录：只改 `docs/demo/vo/script.json` 里对应页的 `text`，再跑 `python tools/make_voiced_video.py`；质检跑 `python tools/qc_video.py`。
- 视频简介第一行必须带话题：`#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛`。
- 上传后自己用手机流量点开一次，确认能播、不是私密。

## 5. 立项目标完成情况简述（≤ 2000 字，下面这段 1180 字可直接粘）

```text
一、立项目标回顾
立项时承诺三件事：把一句自然语言愿望编译成可验收的工程契约；据此生成能在嘉立创EDA里打开、能继续手工修改的 .eprj3 工程并导出制造文件；判定由确定性规则给出，越界就拒单并给替代方案。

二、完成情况（全部为本机实测，数字可在仓库逐项复核）
1）端到端跑通。12 块板 + 1 个拒单，一条命令复跑：
   · 案例A（合规愿望，锂电+Type-C 的 555 呼吸灯）：网表 52 引脚一致，本地 6mil DRC 0 error，客户端 DRC 按 JLCPCB 工艺规则 passed=true，导出 14 个 Gerber（34,395 B）与 BOM 表。
   · 案例B（增量改版，频率减半并加测试点）：只重生受影响子图，C5 4.7µF→10µF、新增 TP1；网表 53 引脚一致，双 DRC 全过，lock 三项（板框/安装孔/器件位置）0 违规。
   · 案例C（不可行愿望，5 元 4 层 + PD 100W）：12.4 秒给出拒单，列 4 条触发理由与 3 条替代方案，不生成工程。
2）判定与解释分离。合格与否由 netcheck / 本地 DRC / 客户端 DRC / 规则引擎给出，模型只负责把愿望解析成契约、把命中项翻译成修复建议，同一句话换模型结果一致。
3）模型兼容性。除报名登记的两家（DeepSeek-V4.1-Flash、GLM-5.3-Flash）外，仓库内还有 22 个模型（9 API + 7 宿主 + 6 本地）/ 9 家厂商在同一愿望、同一校验下的通过记录；另在 Trae 宿主内用 GLM-5.3-Flash（16 s）与 DeepSeek-V4.1-Flash（5 s）各跑一次，均 6/6 通过。
4）可复现与自检。agent/selftest.py 49 项断言全绿，GitHub Actions 每次 push 自动跑；干净克隆按 README 的六步安装可复跑全部案例。

三、明确没做的（写在 README「已知限制」里）
不做自动布线（布线交给客户端）、不重建铺铜区域、不支持 USB PD / DCDC 等需要协议芯片与电感的块（遇到即拒单）、不能从命令行创建账号云工程（客户端未开放接口）、原理图 lint 因「桩线+网络标签」画法稳定在 50–52/100（网表不受影响）。

四、复核路径
仓库 README → 三个案例的真实结果表 → cases/A|B|C/out 的报表与原始 DRC 输出 → docs/trae-validation.md（宿主实测）→ docs/compliance-audit.md（赛规逐条对照）→ docs/demo/wish2board-demo.mp4（4 分 24 秒演示视频，随仓库提供，一条命令可重建）。
```

> 如果评审更看重「模型兼容」，把第 3 条提到第 1 条前面；如果更看重「真跑通」，就保持现在的顺序。

## 6. 已验证的全球模型厂商

现在表单里是：

```
deepseekV4.1Flash
GLMS.3Flash
```

建议改成规范的模型名（官方要求「注明模型名称及版本」，大小写和连字符按厂商写法来，评审才好核对）：

```
DeepSeek-V4.1-Flash
GLM-5.3-Flash
```

- 这两家都已经在 Trae 宿主里实测通过（`cases/trae/deepseek-v4.1-flash.json`、`cases/trae/glm-5.3-flash.json`，校验命令 `python agent/check_contract.py <文件> --case A`）。
- 还能再加：`Qwen3.8-Flash`、`Kimi-K2.7`、`MiniMax-M3`、`MiMo-V2.6-Pro`、`Prime-Sol`——仓库里都有通过记录（`docs/models.md` 的表格），**填了就得能对上**，加之前确认矩阵里确实有这一行。

## 7. 底部勾选框

```
☑ 本项目确认已在 GitHub 仓库 README.md 和项目介绍视频的发布信息中原样加入参赛话题：#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛
```

- README 首屏第 8 行已有话题，可以直接勾。
- 但视频还没发——**这一勾是「提交时」的承诺**，提交前务必确认视频简介里也带了同一个话题，否则属于材料不实。

---

## 提交前 5 秒自检

| 检查 | 一眼判定 |
| --- | --- |
| 仓库打开是 README，不是 404 | 无痕窗口打开一次 |
| 项目名与报名表一字不差 | 复制粘贴，别手打 |
| 视频链接点开能播、没设私密 | 手机流量再开一次 |
| 两个厂商名写全、拼写规范 | 对照 `docs/models.md` 的写法 |
| 话题勾选与 README、视频简介三处一致 | 搜索 `#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛` |

提交只有一次，**建议先「保存草稿」，刷新页面确认没丢，再点「提交作品」**。

## 在线展厅（可直接填进「作品链接」）

- https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/
- 视频同目录：https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/wish2board-demo.mp4
