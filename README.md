# Chat2Project

把一段 Codex 对话变成可以接着做的项目。

> **你**　刚才聊的周末读书会，帮我正式立项，放到 Obsidian 下面。

Chat2Project 会为读书会建一个独立目录，把已经拍板的事、还要讨论的问题和下一步写进 Markdown。在支持项目管理的 Codex 桌面端，它还会尝试把**原对话**移入项目，分别核对侧栏归属和实际工作目录。

## 安装

把下面这句话发给 Codex。

```text
用 $skill-installer 安装 https://github.com/MadErgo/Chat2Project/tree/main/skills/chat2project
```

也可以把 [skills/chat2project](skills/chat2project) 整个目录复制到 `$CODEX_HOME/skills/`（默认 `~/.codex/skills/`）。本地脚本使用 Python 3.9+ 标准库，无需安装 Python 依赖。

## 在对话里使用

| 你想做什么 | 发给 Codex 的话 |
| --- | --- |
| 让刚才的讨论落地 | `$chat2project 帮我把当前对话正式立项。` |
| 指定项目名和位置 | `$chat2project 叫它「周末读书会」，放在 ~/Documents/Obsidian 下。` |
| 保持当前聊天归属 | `$chat2project 只建目录和交接笔记，别移动聊天。` |
| 在新会话中继续 | `读 handoff.local/PROJECT.md，核对工作目录，然后从第一条待办开始。` |

如果没有指定位置，也没有已知的项目根目录，默认使用 `~/Projects/<项目名>`。

### 交接笔记示例

在项目中打开 `handoff.local/PROJECT.md`。下面是一份虚构的读书会记录，未决定的选项会单独保留。

> **周末读书会**
>
> **目标**　办一场试读会，看看大家愿不愿意定期参加。
>
> **已定事项**　首场限 8 人，先在现有群里报名。
>
> **已有进展**　已选好首篇短文。
>
> **下一步**
> - [ ] 写一版群公告，列出时长和报名截止时间。
>
> **待确认**　选周六还是周日？

有有效线程 ID 时，笔记还会附上打开原对话的本机链接。可以直接在 Obsidian 中勾选待办、补充决定。相同输入重跑会保留原文件，内容有变化时脚本会停下，方便先核对手写修改。

## 原对话去了哪里？

- **Codex 桌面端**　Skill 通过可用的项目工具匹配目录并核验原线程 ID。若移动会让新项目访问旧目录，Codex 可能要求你在侧栏拖动原对话并确认。此时交接笔记已经可用。
- **仅本地命令行**　可以建目录、写笔记。没有桌面项目工具时，不会报告已移动对话。
- **核对工作目录**　侧栏归属变更后，正在运行的命令仍可能位于旧目录。Skill 会报告实际路径，后续工作显式使用目标路径。下轮可用 `pwd -P` 再核对默认目录。

## 数据范围

脚本只接收整理好的字段和本机线程 ID，不抓取聊天记录，不联网。它在 `handoff.local/` 中先写入 `.gitignore`，再写交接笔记。Git 默认忽略该目录内的未跟踪文件。**这不会阻止云盘同步、Obsidian 同步、强制添加或整目录打包。** 分享项目前请检查文件清单。

立项不会自动创建远端仓库、发布聊天或复制旧项目文件。想查看具体行为，可阅读 [Skill 指令](skills/chat2project/SKILL.md) 和 [本地脚本](skills/chat2project/scripts/start.py)。

## 本地测试

在仓库根目录运行以下命令。测试使用临时目录和虚构数据，不会移动真实对话。

```sh
python3 -m unittest discover -s tests -v
```

## 开源许可

Chat2Project 采用 [MIT 许可证](LICENSE)。你可以将它用于商业项目，也可以修改后闭源分发。复制或分发本项目的全部或实质性部分时，请保留版权声明和许可声明。

---

**English** · Turn a Codex chat into a project with a Markdown handoff, decisions and next steps. Install with the prompt above, then try `$chat2project Turn this chat into a project in ~/Projects/BookClub. Use English headings.` Moving the original chat requires Codex desktop project tools and may require your confirmation.
