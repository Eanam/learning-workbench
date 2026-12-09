---
name: course-deploy
description: 将已构建的课程网站通过 gh 与 GitHub Actions 部署到 Pages，并核验运行结果和线上页面。用于发布或更新课程网站，不会自行更改仓库可见性。
license: MIT
---

# 课程网站部署

先确认本轮发布范围、网站仓库和反馈仓库，沿用已有明确授权，不重复询问。只发布网站成品；不将学习状态、工作区 memory 或凭证打包。

1. 定位插件根 P 与课程目录 COURSE。读取配置、Git 状态、现有 Pages 设置与 workflow，执行 course-site 的构建和检查。成品必须具体可审阅。
2. 没有部署工作流时执行 `python3 P/scripts/workbench.py prepare-deploy --course COURSE`。这会把插件运行时复制到课程 `.workbench/learning-workbench/`，生成仅 workflow_dispatch 的 `.github/workflows/learning-pages.yml`，CI 仅上传 site_dir。它只写本地文件。
3. 已有工作流或 vendored runtime 时先检查差异，保留定制。当前工具拒绝覆盖，更新时在临时目录生成与比较，然后进行必要变更；不要直接强制清空。现有课程可继续沿用已验证的部署脚本，无需为封装迁移线上站点。
4. 按用户授权提交并 push；如未授权远端发布，先完成本地准备再说明具体待发布项。仓库尚未创建时先按用户指定名称/可见性创建，不猜测公开许可。
5. 明确得到发布授权后运行 `python3 P/scripts/workbench.py deploy --course COURSE`，或操作课程已有的已核验工作流。脚本只启用 workflow Pages 并触发任务，不改可见性、不自动 push。
6. 私有仓库若被套餐拒绝（GitHub 422），说明具体原因与备选方案，不能自动改成公开。用户授权公开后才改；说明同仓库 Issue 也公开。已有授权不再重复确认。
7. 查运行 ID，等待 `gh run watch RUN --repo OWNER/REPO --exit-status` 成功。若失败看日志，修复当前问题并至多重试两次；权限、计费、配额或缺少配置需明确报告，不无限重试。
8. 用 HTTP 验证首页、至少一个课时、feedback-config.js 返回 200 且内容符合配置。浏览器可用时验证真实子路径资源。只有成功运行和在线验证都通过才说已部署成功，给可点击网址。

公开网页不放 GitHub token；反馈入口沿用用户的 GitHub 登录。浏览器草稿仍是本地存储，部署不让它变成后台同步。
