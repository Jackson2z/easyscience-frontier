# EasyScience 前沿选读

前沿站由 GitHub Pages 托管，公开地址以仓库 Pages 设置为准。读者从首页进入主题章节，再打开单篇解读。

文章、摘要和原文链接只在 `content.json` 维护。修改后用 `python3 build.py` 生成页面，提交前运行 `python3 build.py --check`。页面使用相对链接，可在 GitHub Pages 的项目子路径下直接访问，不依赖 JavaScript 或 API。

## 每日选题

[`sources.json`](sources.json) 是收集源清单。GitHub Actions 每天北京时间 09:17 左右查 GitHub Releases 和 arXiv RSS，也可手动运行「前沿选题收集」。结果在运行页的 `frontier-candidates` 附件；按原文地址去重，已发表的原文不会再列出。遇到来源失败，仍保留候选清单和失败明细。

收集只保留标题、日期、来源和链接，不抓取或转载全文。确认适合公开的选题后，在 `content.json` 写短解读，再用上面的命令生成页面。这个步骤不由定时任务代做。

封面是 NASA／NACA 的[八英尺高速风洞试验段照片](https://images.nasa.gov/details/LRC-1957-B701_P-00959)。
