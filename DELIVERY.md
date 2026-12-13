> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](README.md)、[实测数据](docs/replay.md)和[硬件复查](docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。


## 当前轮次新增（第 77–81 轮）

- 交付目录同步：tools/sync_pcb_folder.py 把 cases/<C>/out 同步到 F:/嘉立创比赛/PCB工程/<文件夹>；A 已回退可读基线。
- 配音候选：docs/demo/voice-samples/index.html（5 个 edge-tts 音色同句试听），选定后 make_voiced_video.py --voice <id> 重跑。
- 铺铜排查：docs/images/pour-clear-sweep.png（8/10/12 mil 三档均 0 error 94 分、肉眼无差）；repour_all.sh 暴露 POUR_CLEAR/POUR_THERMAL_RING/POUR_THERMAL_SPOKE/STITCH_SPACING；根因候选见 docs/design-notes.md。
- 用户板参考：docs/reference/user-boards.md §十四（打开云工程与量测清单、半离线限制、在线编辑器路径）。
