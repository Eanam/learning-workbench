---
name: course-workflow
description: 连续执行课程反馈、评估、补课及补课作答再评估、下一课、网站构建与部署。用于用户希望一键推进学习闭环或回答上次工作流的补课问题；保留并调用原有独立 skills。
license: MIT
---

# 可暂停恢复的学习工作流

本入口只编排，同插件 course-feedback、course-tutor、course-site、course-deploy 的职责保持不变。定位插件根 P，执行 `python3 P/scripts/workflow.py ACTION --course COURSE`。脚本管理状态，当前 Agent 依次调用 skills 完成语义判断与内容生成；不启动后台进程或额外模型。

阶段图定义在 `P/workflows/learning-cycle.json`，程序校验允许的阶段转换，并返回 next_skill。工作流不会自行产生学习证据。

## 启动与恢复

用户要求“一键同步反馈到部署”时，使用 `start --deploy`；只要推进到本地网站时用 `start`。`--deploy` 表示本次用户已请求发布，但它不能替代实际授权；不能只因用户让开发插件就创建真实课程工作流。已有未完成状态则恢复，不重置。用户仅回答补课题时先 status，恢复等待中的流程，不让用户重新点名后续 skills。

用 `next` 自动同步并选中提交，优先最新课时的未评估反馈；没有未评估时可接续现有评估（例如 clarify）。没有反馈则保留 sync 阶段并说明等待。状态存 `.learning/workflow.json`，历史运行存 `.learning/workflows/`。只有一个运行可活动；不并行推进同一课程。

## 阶段执行循环

读取命令返回的 phase，持续执行到 waiting_answer、hold、无反馈或 complete；不要在每个 skill 结束后就停下来要求用户调用下一个。

- **review**：读 course-feedback 与对应原题快照，分析当前 submission。用它的评估格式准备 JSON，然后使用 `workflow.py review --file REVIEW.json`（不是直接改状态）。它复用原有 record-review 校验并转换阶段。若是补课提交，题目来自 `.learning/content/remedial-*/`，答案来自 inbox，原题答案保持不变。
- **remediate**：读 course-tutor，根据误解生成简短补讲和针对性题目。保存 JSON：`{"explanation":"补讲正文","questions":[{"id":"r1","prompt":"需要学习者回答的问题"}]}`，执行 `remediate --file FILE`。向用户展示实际补讲与问题后暂停；不能伪造补课答案或立刻生成下一课。
- **waiting_answer**：等用户在对话中输入答案。忠实记录原话为 JSON：`{"answers":[{"question_id":"r1","answer":"用户原话","confidence":"unsure","assistance":"independent"}],"feedback":""}`，未知信心用 unsure，使用过补讲提示则标 notes；不要润色成正确答案。执行 `answer --file FILE`，再进入 review。题目未答全则问缺失项。仅当用户明确改走其他安排才偏离当前流程。
- **hold**：解释评估的 next_action，等待用户决定，不自动推进或发布。
- **tutor**：读 course-tutor，依据原始反馈和所有补课轮次生成一篇下一课，更新 syllabus、course.json。教材不含个人原始答案。执行 `taught --lesson NEW-ID` 登记存在且本轮新建的课，重复恢复不得多生成课；若上轮已写文件尚未登记，先核对并登记同一篇。
- **site**：读 course-site，执行 `workflow.py build`，它调用原有构建器。随后完成页面检查；失败留在当前阶段修复，不继续部署。对已有自定义网站遵从课程 AGENTS.md，不能把预览站误当线上成品；需要适配时先完成适配和验证。
- **deploy**：读 course-deploy，按原工作流准备/提交/推送/发布并验证，不重新询问当前用户已明确授予的发布权限。不改仓库可见性。部署失败保留此阶段，至多按 deploy skill 重试；恢复时先查看最近运行，成功则不再重复触发。成功后保存收据 JSON（见下），执行 `deployed --file FILE`。
- **complete**：给新课与站点链接，说明本轮闭环结束。再次 start 会归档本轮；不会覆盖原始反馈、评估与补课记录。

部署收据由 Agent 根据实际观察填写，程序只校验结构，不能冒充独立网络验证：

```json
{"conclusion":"success","run_url":"https://github.com/OWNER/REPO/actions/runs/123","site_url":"https://OWNER.github.io/REPO/","checks":[{"url":"https://OWNER.github.io/REPO/","status":200,"content_verified":true},{"url":"https://OWNER.github.io/REPO/05/index.html","status":200,"content_verified":true},{"url":"https://OWNER.github.io/REPO/feedback-config.js","status":200,"content_verified":true}]}
```

`status` 随时可读阶段与历史。脚本不会自动生成文字或执行发布，也不保证 Agent 判断正确；它保证检查阶段、保存输入输出，拒绝跳过补课等待及评估直接推进。所有中间 JSON 放 `.learning/`，不要上传公开仓库。原有 skills 仍可单独使用；用户显式单独调用时不强行启动 workflow。
