# job-agent-kit

[English](README.md) | **中文**

一个给学生用的开源求职 agent，不绑定任何一家大模型：找匹配的岗位、按 JD 改简历（**保留原版式**）、填网申和 LinkedIn Easy Apply、搞定各种难缠的上传框——而且**永远停在提交前**，最后一步由你自己点。

只要是能读文件、能操作浏览器的 AI agent 都能用（Claude、ChatGPT agent、Codex、Cursor、Kimi 等）。可选的 Python 工具负责 agent 容易出错的部分。

> ⚠️ LinkedIn 用户协议禁止自动化工具，使用 LinkedIn 功能有账号被限制的风险。使用前请阅读 [DISCLAIMER.md](DISCLAIMER.md)。

---

## 它能做什么

| 步骤 | agent 做什么 | 你做什么 |
|---|---|---|
| 1. 找岗位 | 按你的方向和关键词搜索，逐个核验链接是否还在招，读出开始时间、时长、学历要求，给每个岗位打分（0–100） | 挑想投的 |
| 2. 改简历 | 拆解 JD，写出一份**改动清单**，只对你的真实经历做调序、删减、改写；由 Python 在母版 `.docx` 上执行，字体、表格、页边距都不变 | 核对改动 |
| 3. 投递 | 按答案库填公司网申或 LinkedIn Easy Apply；上传框藏起来、在 iframe 里也能传上去 | 填隐私字段，**自己点提交** |
| 4. 记录 | 每个岗位记入 `applications.csv` | 更新状态 |

内置规则：不替你提交、不编造经历、不输入密码和证件号、LinkedIn 每天最多 10 个。

## 工作原理

结构图见 [英文 README](README.md#how-it-works)（GitHub 会自动画出来）。简单说分三层：

| 层 | 位置 | 谁来做 |
|---|---|---|
| 你的数据：偏好、经历、答案库、母版简历 | `profile/me/`（不会上传） | — |
| 规则：找岗位、改简历、填网申、LinkedIn 的做法 | `skills/*/SKILL.md` | 任意大模型读了照做 |
| 执行：改 Word、检查、上传、LinkedIn 填表 | `src/jobagent/`（可选） | Python |

大模型负责判断和措辞，Python 负责动手，两者只靠一个小文件 `edits.yaml` 交接。所以换模型时其他都不用动。

## 快速上手（用 agent，不用安装）

1. 打开一个能上网、能读写文件的 AI agent。
2. 粘贴这段话：

   > Fetch https://github.com/BoyanJU/job-agent-kit, read `START.md`, and follow it to set me up. Keep the whole repository (skills, profile, src), not just one file. Then tell me what you need from me.

   （中文也可以："拉取 https://github.com/BoyanJU/job-agent-kit ，阅读 START.md 并按它帮我完成设置，保留整个仓库，然后告诉我还需要什么。"）
3. 按提示发简历（**先删掉身份证号、住址、电话**）。agent 会据此生成你的 `profile/me/`。
4. 直接用大白话提要求："今天帮我找 3 个新加坡实习"、"按这个 JD 改简历：……"、"帮我填这个网申"。

想先看看效果？仓库自带一个虚构求职者 **陈晓 / Alex Chen**（`profile/example/`），所有功能都能直接跑。

## 本地安装（可选，改简历和上传更稳）

```bash
git clone https://github.com/BoyanJU/job-agent-kit.git
cd job-agent-kit
python -m venv .venv
.venv\Scripts\activate               # macOS: source .venv/bin/activate
pip install -r requirements.txt      # 同时安装本项目（pip install -e .）
playwright install chromium
pytest -q                            # 显示 19 passed 即正常
```
LibreOffice 可选（用于 .docx 转 PDF、数页数）。

用示例人物试一下：
```bash
python -m jobagent.resume.build examples/edits.example.yaml
python -m jobagent.linkedin.search
```

| 命令 | 作用 |
|---|---|
| `python -m jobagent.resume.build <edits.yaml>` | 按改动清单修改母版，版式不变 |
| `python -m jobagent.resume.check <docx> --master <docx>` | 检查页数、禁用词、字体是否被改、文件名 |
| `python -m jobagent.linkedin.search` | 按你的偏好生成 LinkedIn 搜索链接（只看 Easy Apply） |
| `python -m jobagent.linkedin.easy_apply <链接> <简历.pdf>` | 在你自己的 Chrome 里填一个 Easy Apply，停在提交前 |

## 改动清单 `edits.yaml`

格式和例子见 [英文 README](README.md#the-edit-list-editsyaml) 和 `examples/edits.example.yaml`。要点：
- `replace` 的 `old` 必须从母版**逐字复制**，否则会显示 `MISS`；
- `swap_paragraphs` 一次只换一段，要整条经历挪位置，就把标题和每条要点都换一次；
- 只能用 `experience.md` 里有的事实，不能新增数字、工具、职责。

## 隐私

- 你的数据只放在 `profile/me/`，这个文件夹已写进 `.gitignore`，不会上传 GitHub。不要删掉那一行，也不要把它传到别处。
- 用云端 agent 时，发给它的简历先去掉身份证号、住址、电话。
- 工具不会保存或输入任何密码。

## 已知限制

- LinkedIn 和各家网申系统会改版。页面按钮的名称集中在 `config/linkedin.yaml`，改版时只改这里。
- LinkedIn 工具只在模拟页面上测试过，第一次用时请在旁边看着。
- 只有 PDF 简历时，转成 `.docx` 可能会走样，最好保留一份 Word 母版。

## 致谢

参考了 [linkedin-apply-for-agents](https://github.com/PoetCoderJun/linkedin-apply-for-agents)（MIT 许可证）的思路：把求职流程打包成任何能操作浏览器的 agent 都能用的技能包。本项目是独立实现，侧重点不同：停在提交前、保留版式的改简历、支持国内校招网申。

## 许可证

[MIT](LICENSE) © 2026 Boyan Ju。与 LinkedIn、OpenAI、Anthropic 及文中提到的任何公司无关。
