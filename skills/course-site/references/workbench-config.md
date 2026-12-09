# 课程配置

课程根目录包含 course.json、syllabus.md、教材（编号 Markdown 或自定义相对路径），以及可选 interactives/。

```json
{
  "schema_version": 1,
  "course_id": "agent-development",
  "title": "Agent 开发",
  "language": "zh-CN",
  "site_dir": "site",
  "feedback_repo": "OWNER/REPO",
  "learner": "LOGIN",
  "lessons": [
    {
      "id": "01",
      "source": "01.md",
      "title": "从回答到执行",
      "interaction": {
        "after": "3. 用一段轨迹看清反馈",
        "widget": "agentTrace",
        "script": "interactives/01.js"
      }
    }
  ]
}
```

可选 `site_repo` 指定不同的网站仓库，不填则与 feedback_repo 相同。仓库省略或空字符串时可离线构建，不能同步/部署。language 默认 zh-CN；languages 是代码语言字典，例如 `{"py":"Python"}`。

每课可配置 `questions_heading`（默认“思考题”），或 `questions: [{"id":"q1","prompt":"问题"}]` 覆盖解析结果。自定义问题 ID 可含字母、数字、下划线、连字符。修改显式 questions 也会产生新版本。key_ideas 可将源文件 H2/H3 标题映射为本节关键句。

source、site_dir、interaction.script 必须是课程内部路径，不允许指向安装目录或课程之外。site_dir 不能是课程根目录、.learning、.workbench、.git。默认生成目录请勿存手写文件。

## 状态与版本

- `.learning/content/<lesson>/<version>.json`：不可变教材与原题快照。
- `.learning/inbox/<submission>.json`：原始输入、来源与 payload hash。
- `.learning/reviews/<submission>.json`：逐题证据、决定与下一步。
- `.learning/learning-log.jsonl`：简短学习事件。

`.learning/` 默认在 .gitignore 中，必须独立保留和备份；插件不会把它部署到网站。

course.json 中 lessons 顺序就是网站导航顺序，新增课必须显式登记。init 只识别已有编号 Markdown，不创建示例教材或猜测掌握程度。
