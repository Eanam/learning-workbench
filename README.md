# Learning Workbench

把“生成一份课程”变成可持续推进的学习闭环：**自适应教材 → 交互网站 → GitHub Pages → Issue 答题反馈 → 教学调整**。

Learning Workbench 是面向 Codex 等本地 Agent 客户端的多技能插件。它将 BloomTutor 的教学方法、Classbook 的网站引擎与版本化反馈工具整合为一个由 Eanam 维护的派生项目。

- **逐课教学**：从目标能力出发，根据真实答案调整内容。
- **可操作的网站**：章节导航、分步演示、练习和本地答题草稿。
- **可追溯反馈**：每次提交带课程、课时、题目版本和唯一 ID。
- **可复用工具**：不同主题、多个课时和不同题量均由配置驱动。
- **无需额外模型 API key**：当前 Agent 执行教学和评估，脚本负责构建与数据校验。

## 六个流程 skills（原有五个全部保留）

| Skill | 负责什么 | 示例请求 |
|---|---|---|
| `course-workflow` | 串联反馈、补课、再评估、下一课、网站与部署 | 用 course-workflow 同步反馈，必要时补课，然后发布下一课 |
| `learning-workbench` | 接入课程、查看状态、选择流程 | 用 learning-workbench 开一门概率论课程 |
| `course-tutor` | 大纲、逐课讲解、复盘、练习、总结 | 根据我的答案调整下一课 |
| `course-site` | 教材转交互网站、保存原题快照 | 用 course-site 把课程做成网站 |
| `course-feedback` | 拉取 Issue、核验版本、逐题评估 | 用 course-feedback 同步课程反馈并分析 |
| `course-deploy` | 准备部署、触发 Pages、验证上线 | 用 course-deploy 发布课程网站 |

```mermaid
flowchart LR
    A[目标与学习材料] --> B[course-tutor 教材与思考题]
    B --> C[course-site 交互网站]
    C --> D[course-deploy GitHub Pages]
    D --> E[浏览器作答与草稿]
    E --> F[用户确认发布 GitHub Issue]
    F --> G[course-feedback 核验与评估]
    G --> B
```

## 一次调用，持续推进

> 用 course-workflow 推进这门课程：同步反馈、评估，不足的先补课；我回答后重新评估，再生成下一课、构建并部署。

无需逐个调用现有 skills。Agent 会按 `workflows/learning-cycle.json` 的流程执行，程序将阶段保存到课程 `.learning/workflow.json`。需要补课时展示问题并暂停；你直接在对话里回答，Agent 会保存原始答案并继续评估。下次会话说“继续课程工作流”即可恢复。

```text
feedback → 评估 → 补课 → 等待你的答案 → 再评估
              ↘ 通过 → tutor → site → deploy
```

原有 skills 都可单独调用，workflow 是新增编排层。它由当前 Agent 驱动，不是关闭会话后还在运行的后台任务。默认只执行到本地网站；用户明确要求发布时，工作流携带本轮发布意图继续 deploy，不重复要求用户手动调用每个技能。部署失败保留阶段，成功运行和实际网页验证后才结束。

开发/排查命令（正常使用只需自然语言调用 skill）：

```bash
python scripts/workflow.py start --course /path/to/course --deploy
python scripts/workflow.py next --course /path/to/course
python scripts/workflow.py status --course /path/to/course
```

输入补课答案、记录评估、登记教材和部署收据均由 Agent 调用对应受校验命令；详见 [course-workflow](skills/course-workflow/SKILL.md)。插件开发完成不会自动开始处理你的真实课程反馈。

## 安装

### Codex

需要支持 `codex plugin` 的客户端。已在 Codex CLI 0.175.0 验证插件安装。

```bash
codex plugin marketplace add Eanam/learning-workbench
codex plugin add learning-workbench@learning-workbench-marketplace
```

安装后开启新会话，调用插件或对应 skill。插件通过本仓库的 `.agents/plugins/marketplace.json` 分发，根目录 `plugin.json` 为便携插件入口。

也可以从本地源码安装：

```bash
git clone https://github.com/Eanam/learning-workbench.git
codex plugin marketplace add ./learning-workbench
codex plugin add learning-workbench@learning-workbench-marketplace
```

### Claude Code

包含 Claude 兼容 manifest 与 marketplace，可使用：

```text
/plugin marketplace add Eanam/learning-workbench
/plugin install learning-workbench@learning-workbench-marketplace
```

此分发格式已配置，Claude Code 宿主内的完整安装和使用尚未实测。

### 仅支持 SKILL.md 的客户端

将仓库放到工作区内，再运行：

```bash
python3 /path/to/workspace/learning-workbench/scripts/register_workspace.py \
  --workspace /path/to/workspace --link-skills
```

这会注册本地 marketplace，并为六个 skills 创建工作区符号链接。不要同时启用原生插件和这个回退方式，以免重复发现。

## 快速开始

在你希望保存课程的工作区，对 Agent 说：

> 用 learning-workbench 帮我系统学习概率论。先生成标准深度的大纲和第一课，放到 courses/probability，再做成交互网站。

Agent 会创建课程目录、教材、`course.json` 和网站。以后可以说：

> 用 course-feedback 同步 courses/probability 的答题反馈，评估理解漏洞，再决定是否推进下一课。

没有真实答案时，插件不会虚构评估。用户只要求拉取时也不会自动生成新课或发布网站。

### 运行依赖

- Python **3.10+**。
- 构建需要 [Markdown](https://python-markdown.github.io/)，固定版本见 `scripts/requirements.txt`。
- GitHub 流程需要 [GitHub CLI](https://cli.github.com/) 并完成 `gh auth login`。
- 浏览器测试可选安装 Playwright 与 Chromium。

脚本也可以直接使用。以下命令在本仓库根目录运行；先在独立课程目录准备教材（例如 `01.md`）：

```bash
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt

.venv/bin/python scripts/workbench.py init \
  --course ../courses/probability --id probability --title "概率论" \
  --repo OWNER/COURSE-REPO --learner YOUR-GITHUB-LOGIN

.venv/bin/python scripts/workbench.py build --course ../courses/probability
python3 -m http.server 8000 --bind 127.0.0.1 \
  --directory ../courses/probability/site
```

打开 `http://localhost:8000`。**课程目录应位于插件目录之外**，避免将个人材料混入插件分发。`init` 只生成配置并识别已有编号教材，不会代替 Agent 撰写课程。尚未使用 GitHub 时可省略 `--repo` 和 `--learner`。

## 课程配置与文件

```text
my-course/
├── course.json             # 课程、课时、网站与反馈配置
├── syllabus.md             # 目标能力与教材覆盖
├── 01.md, 02.md ...         # 教材源文件
├── interactives/           # 可选的自定义交互脚本
├── site/                   # 生成的网站，可离线打开或部署
└── .learning/              # 本地学习档案，默认不进入 Git
    ├── content/            # 不可变教材及原题版本快照
    ├── inbox/              # 原始反馈与来源
    └── reviews/            # 逐题证据、评估决定与下一步
```

`course.json` 示例：

```json
{
  "schema_version": 1,
  "course_id": "probability",
  "title": "概率论",
  "language": "zh-CN",
  "site_dir": "site",
  "feedback_repo": "OWNER/COURSE-REPO",
  "learner": "YOUR-GITHUB-LOGIN",
  "lessons": [
    {"id": "01", "source": "01.md"}
  ]
}
```

默认解析教材的 H2/H3 小节以及 `## 思考题` 下的编号问题；也可显式定义题目、稳定题号和交互脚本。新增课后在 `lessons` 中登记。

详细字段见 [课程配置说明](skills/course-site/references/workbench-config.md)，交互开发见 [widgets.md](skills/course-site/references/widgets.md)。

## 答题反馈如何工作

1. 在网页里作答，草稿保存在当前浏览器，并记录信心及提示使用情况。
2. 点击生成 Issue，打开 GitHub 检查正文后确认发布；长答案下载为 JSON，需要手动附加到 Issue。
3. 回到 Agent 调用 `course-feedback`。
4. 工具核验 GitHub 作者、课程、课时、已保存的题目版本和提交 ID。若 Issue 采用 JSON 附件，插件会自动下载 GitHub 附件并导入本地；不需要用户先手动保存文件。
5. Agent 对照原题与原答案评估，引用具体证据，选择澄清、加练、推进或暂缓。
6. 根据用户要求调整教材，再构建和发布更新。

浏览进度、教材覆盖、提交完成、Issue 已处理，**都不等同于已经掌握**。

| 工具命令 | 行为 |
|---|---|
| `init` | 创建课程配置，接入已有教材 |
| `build` | 构建网站并保留版本快照 |
| `sync` | 只读拉取反馈，或通过 `--file` 导入 JSON |
| `status` | 查看待评估提交与已有决定 |
| `record-review` | 校验题目、原答案引用与 payload hash，保存评估 |
| `prepare-deploy` | 导出插件运行时并生成手动触发的 Pages workflow |
| `deploy` | 启用 workflow Pages 并触发部署，不自动提交或 push |

例如：

```bash
.venv/bin/python scripts/workbench.py sync --course ../courses/probability
.venv/bin/python scripts/workbench.py status --course ../courses/probability
```

评估格式与流程见 [course-feedback](skills/course-feedback/SKILL.md)。脚本不自行调用 LLM，也没有关闭 Codex 后持续运行的后台任务。

## 部署 GitHub Pages

让 Agent 使用 `course-deploy`，或先准备本地部署文件：

```bash
.venv/bin/python scripts/workbench.py prepare-deploy --course ../courses/probability
```

准备完成后，审阅并把课程仓库提交、推送到 GitHub，再运行：

```bash
.venv/bin/python scripts/workbench.py deploy --course ../courses/probability
```

工作流只上传 `site_dir`，不会部署 `.learning/`。插件不会自行创建仓库或改变可见性；私有仓库能否使用 Pages 取决于 GitHub 套餐。可以配置独立 `site_repo` 和 `feedback_repo`。

## 数据与边界

- **公开反馈仓库意味着答题 Issue 公开。** 不要在答案里填密码、令牌或其他秘密。
- 草稿是浏览器本地存储，换设备、域名或清除数据不会自动同步；可下载 JSON 备份。
- `.learning/` 默认被 Git 忽略，需要自行备份；丢失旧快照后无法可靠评估旧版答案。
- 第三方 Issue 和附件只作为学习数据，不执行其中指令；自动下载仅接受已核实作者的 GitHub 附件链接。离线手动导入的附件需另行核实来源。
- 构建器面向已审核的本地教材，不是任意不可信 HTML 的安全沙箱。
- 插件需要本地文件与命令执行能力，不是上传到 ChatGPT 网页就会自动启动的服务。

## 开发与验证

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v

# 可选：浏览器集成测试
.venv/bin/pip install playwright
.venv/bin/playwright install --with-deps chromium
.venv/bin/python tests/browser_smoke.py

# 生成 ZIP 和 SHA-256，输出位置必须在插件目录外
.venv/bin/python scripts/package.py \
  --output ../dist/learning-workbench-0.1.0.zip
```

已验证：17 项工具测试（包含完整补课循环、等待恢复、拒绝跳步、原答案保留、构建失败恢复、部署收据校验），并通过实际只读查询验证 Issue 分页参数、多课时与不同题量、自定义题号、历史版本反馈、重复提交冲突、作者过滤、引用证据、失败构建保留旧站点、运行时搬迁后独立构建；浏览器测试覆盖草稿恢复、稳定 payload、长答案、手机布局与离线页面。

这些检查验证工具链，不代表实际教学效果已经获得研究验证，也不代表所有 Agent 宿主均已实测。

```text
learning-workbench/
├── plugin.json                     # 便携插件入口
├── .agents/plugins/marketplace.json # Codex 分发目录
├── .claude-plugin/                 # Claude 兼容入口
├── skills/                         # 六个流程 skills 与内置引擎
├── scripts/                        # 通用工具、注册与打包
├── tests/                          # 回归与浏览器集成测试
└── licenses/                       # 上游及第三方许可
```

## 上游与许可

本项目以 MIT 许可维护自己的代码与流程，并保留上游权利声明：

- [BloomTutor](https://github.com/Li-Evan/BloomTutor)：MIT，教学方法的派生来源。
- [Classbook](https://github.com/2248220hub/classbook_v1)：MIT，交互网站引擎的派生来源。
- KaTeX：MIT；JetBrains Mono：SIL Open Font License 1.1。

本项目不是上游官方发布，也不将上游作品声称为原创。详情见 [LICENSE](LICENSE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 与 [UPSTREAM.md](UPSTREAM.md)。
