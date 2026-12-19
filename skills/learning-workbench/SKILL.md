---
name: learning-workbench
description: 管理自适应课程到交互网站、GitHub Pages 与学习反馈的完整流程。用于开新课、接入已有课程、查看学习工作台状态，或用户要求推进整条学习链路。
license: MIT
---

# Learning Workbench

这是一个本地文件驱动的学习工作台。使用同插件中的 skills，无需安装原版 BloomTutor 或 Classbook。

## 定位与路由

以本文件实际路径（若为符号链接先 resolve）向上两级得到插件根目录 P。所有脚本通过绝对路径 `python3 P/scripts/workbench.py ...` 调用；操作对象通过 `--course` 指定，不向插件安装目录写课程数据。

- 一键闭环、补课后自动继续到发布：读取 [course-workflow](../course-workflow/SKILL.md)，不要让用户逐个调用 skills。
- 新课、继续教学、学习问题：读取 [course-tutor](../course-tutor/SKILL.md)。
- 把教材做成网站、更新已生成课时：读取 [course-site](../course-site/SKILL.md)。
- 拉取答题、同步反馈、评估与下一步：读取 [course-feedback](../course-feedback/SKILL.md)。
- 上线、更新线上站点：读取 [course-deploy](../course-deploy/SKILL.md)。

明确任务可直接走对应入口，不强制重走全流程。

## 接入已有课程

先读课程目录的 AGENTS.md、syllabus.md、已有编号教材及反馈记录。存在 `course.json` 时直接使用；没有时运行：

```bash
python3 P/scripts/workbench.py init --course COURSE --id STABLE-SLUG --title "课程名" --repo OWNER/REPO --learner LOGIN
```

仓库和学习者尚未确定时省略最后两个参数，网站仍可本地构建。`init` 只创建配置并识别已有编号 Markdown，不生成教材、不创建远端仓库。对已有网站选择新的 site_dir，避免覆盖自定义呈现层。配置格式见 [course-site 的配置说明](../course-site/references/workbench-config.md)。

查看状态：`python3 P/scripts/workbench.py status --course COURSE`。状态区分教材、待评估提交、已记录评估；不将浏览、提交、生成文章或解决 Issue 等同于学会。

## 范围

Python 3.10+；构建需安装 `P/scripts/requirements.txt`，GitHub 操作需已登录的 gh。插件没有后台进程，也不自动调用另一个模型；教学与评估由当前 Agent 按 skills 执行。创建新课默认先交付大纲和一课，反馈后再推进。用户只让构建网站时不自动部署；部署授权沿用当前会话，不重复索要已明确的授权。
