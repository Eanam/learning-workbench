---
name: course-site
description: 把已有课程 Markdown 构建为多课时离线交互网站，含导航、公式或演示、答题草稿、版本化 Issue 反馈。用于课程转网页、更新课程网站或增加学习交互；不包含远端发布。
license: MIT
---

# 课程交互网站

Classbook 维护分支，保留 engine、templates、scripts 和内容宏；新增通用课程适配、答题状态与版本快照。无需另装 classbook。来源与许可见插件 THIRD_PARTY_NOTICES.md。

1. 读取课程配置 `course.json`、教材和用户反馈。没有配置先按同插件 learning-workbench 接入课程。配置见 [workbench-config.md](references/workbench-config.md)。
2. 确认教材完整、题目有稳定 ID、已生成的课已登记。默认解析 H2/H3，保留复盘；编号思考题进入答题表。它是本地可信教材的渲染器，不接受未审核的第三方 HTML。
3. 用插件根目录 P 执行：
   `python3 P/scripts/workbench.py build --course COURSE`
   构建依赖见 P/scripts/requirements.txt。每课与题量都由配置/源文件决定，不固定首课、主题或语言。
4. 知识确实需要交互时，添加课程内的 widgets.js 并在 lesson.interaction 中登记。先读 [widgets.md](references/widgets.md)；宏或定制内容参考 [authoring.md](references/authoring.md)，教学取舍参考 [pedagogy.md](references/pedagogy.md)。不要为装饰添加模拟器，不把工具动画称为真正运行 Agent。
5. 运行 `python3 P/skills/course-site/scripts/check.py SITE`。浏览器可用时检查所有课、答题保存、长答案导出和手机宽度；无浏览器时如实报告未验证部分。
6. 交付网站目录与预览方式。用户要求上线时路由 course-deploy。

构建会保留旧快照，不能随意清空 `.learning/content`；旧反馈依赖它。重新构建会刷新生成目录，手写交互放课程目录并通过配置引用，不直接修改生成文件。课时删除后不要把旧生成目录留在线上，部署前检查成品仅含当前课及必要资源。

浏览器草稿以课程/课时/内容版本隔离，不能当作云同步。提交由用户在 GitHub 确认；长 JSON 需要附加到 Issue。不要把令牌放网页。直接打开 HTML 与 http(s) 是不同存储来源。网页里不自动评分开放题。
