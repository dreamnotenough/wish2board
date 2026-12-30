> **早期版本记录。** 当前版本请查看[项目首页](../README.md)、[参赛演示](https://dreamnotenough.github.io/wish2board/)与[复现步骤](reproducibility.md)。

# 图片 / 视频生成接入（豆包 + MiniMax）

> 状态：**两条链路都已打通到"提交即生成"，当前卡在账号额度**。本文记录模型 id、参数、复现命令与失败证据，
> 充值或补 key 之后按下面命令即可直接出片，不需要改代码。

## 1. 图片：豆包（Seedream 家族）

| 项目 | 值 |
| --- | --- |
| 通道 | WorkRally MCP `canvas_generate_image` |
| 模型 | `Seedream-5 Pro`（`model_id=vzajz9vl65`）；同族还有 `Seedream-5.5`（`bqc1h37yoq`）、`Seedream-4`（`dxf3xs1t2l`） |
| 参数 | `aspect_ratio=16:9`、`resolution=5`（1440P/2K，出图为 1920×1080）、`count=1` |
| 实测任务 | `2sq2ii6vgzr4` |
| 结果 | **FAILED**：`企业积分余额不足，请联系管理员充值`（`insufficient_credit=true`） |
| 充值入口 | <https://workrally.qq.com/token/admin/pay-management> |

备用通道（本机 DSH 内置）：`generate_image(provider="seedream")` —— 当前报
`generate_image requires the Seedream API key; configure it in Settings > Plugins > Image generation`，
填 Volcano Ark 的 key 后可用，走的是官方 `doubao-seedream` 接口。

## 2. 视频：MiniMax

| 项目 | 值 |
| --- | --- |
| 通道 | WorkRally MCP `canvas_generate_video` |
| 模型 | `MiniMax-H3`（`provider=cgmr507ycu`，720p/2K，5–15 s，**不支持音效**）；另有 `MiniMax-H3-Max`（`ym0d8bxf29`）、`MiniMax-Hailuo-2.3`（`7tf7zt13aq`，6/10 s） |
| 参数 | `mode=Text`、`duration=5`、`resolution=3`（720p）、`aspect_ratio="16:9"`、`count=1` |
| 实测任务 | `2sq2u3ji8iyo` |
| 结果 | **FAILED**：同上，`企业积分余额不足` |

复现命令（额度恢复后直接跑）：

```bash
# 图片
# mcp: canvas_generate_image(model="vzajz9vl65", prompt="<见 docs/demo/ai/prompts.md>",
#                            aspect_ratio="16:9", resolution=5, count=1)

# 视频
# mcp: canvas_generate_video(mode="Text", model="cgmr507ycu", prompt="...",
#                            duration=5, resolution=3, aspect_ratio="16:9", count=1)
```

## 3. 已备好的素材

- 提示词：`docs/demo/ai/prompts.md`（封面/概念图/5 秒展示镜头各一条，可直接复用）
- 封面兜底：`docs/demo/covers/bili-1146x717.png`、`douyin-1080x1440.png`（PIL 生成，已用于站点/投稿包）
- 视频兜底：`docs/demo/wish2board-demo.mp4`（4 分 24 秒，Edge TTS + ffmpeg 渲染，已过 QC）

## 4. 解除阻塞的两个选项（任选其一）

1. **给 WorkRally 账号充值**（管理后台链接见上），然后我按第 2 节的命令直接出图/出片；
2. **给本机配 key**：Ark（豆包）用于 `provider="seedream"`；MiniMax 官方 key 用于视频。
   key 只需填进 DSH 的 `Settings > Plugins > Image generation`（图片），视频侧我可以写一个直连脚本。

## 5. 本轮已完成的相关工作（不含出图/出片）

- 多模型适配：Trae 宿主侧新增 5 个模型实测并全部通过契约校验（见 `docs/models.md`、`docs/trae-validation.md`），
  自动化脚本 `tools/trae_multimodel.py`（CDP 驱动切模型 → 同一句提示词 → 等契约落盘 → 计时）。
- 站点/数据集：`datasets/models.csv` 由 `tools/make_dataset.py` 从 `cases/trae/run-log.json` 自动汇总，
  面板"多模型兼容"现为 **11 个 API 模型 + 7 个宿主**。

## 6. 2026-12-12 实测：额度口径（重要）

| 通道 | 探测结果 | 说明 |
|---|---|---|
| WorkRally 成员额度 | `quota=10000, usage=0, remaining=10000` | 这是**成员可用上限**，不等于可花费余额 |
| WorkRally 生成任务 | `state=5 FAILED` / `企业积分余额不足，请联系管理员充值` | 换模型（Seedream-5.5、美宝-6.1）同样报错 → **企业积分池为 0** |
| OpenClaw 网关（`~/.openclaw/openclaw.json` 的 baomiao-oneapi） | `该令牌额度已用尽 (one_api_error)` | 文本多模型通道的令牌额度已耗尽 |
| DSH 本地图片/视频 | `generate_image requires the ... API key`（Google / Seedream 均未配置） | 需在 Settings > Plugins > Image generation 填 key |

结论：**图片与视频目前没有任何可用额度**。要恢复只需三选一：
1) 给 WorkRally 企业积分充值（`https://workrally.qq.com/token/admin/pay-management`）——豆包 Seedream-5.5 / MiniMax 立刻可用；
2) 在 DSH 设置里填火山 Ark（Seedream）与 MiniMax 的 key——绕开 WorkRally；
3) 换一个 OpenClaw 网关令牌——恢复多模型文本通道。
