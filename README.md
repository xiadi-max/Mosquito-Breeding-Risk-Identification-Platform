# Mosquito Breeding Risk Identification Platform

蚊媒潜在孳生地智能识别与巡查工作台（v2.3）。项目提供交互式前端、FastAPI 后端、异步作业处理、图像拼接、目标识别、风险分析和报告导出能力。


## 版本与历史保留

当前工作台版本 **v2.3**，后端包版本 **0.9.0**。更新内容及升级说明见 [CHANGELOG.md](CHANGELOG.md)。

| 引用 | 用途 |
| --- | --- |
| `main` | 最新代码（v2.3） |
| `release/v2.3` | v2.3 发布版本 |
| `feature/v2.3-webodm` | v2.3 开发历史，继续保留 |
| `release/v2.2.2` | 上一发布版本，继续保留 |
| `archive/v2.2.1-before-20261205` | 更新前基线快照，指向 `fca509d` |
| `v2.1.0`、`workbuddy-v1.0` | 原有历史版本，继续保留 |

不覆盖已有标签、不强制推送，也不删除旧版展示页。查看历史版本建议使用单独的 clone 或 worktree，避免覆盖当前工作目录。

## 在线演示

[打开 Netlify 在线演示](https://mosquito-risk-demo-2.netlify.app/)

该链接用于展示工作台的页面设计与完整交互流程，使用预置演示数据，不连接 FastAPI、Worker、SQLite 数据库或 YOLO 模型。真实服务单独部署在云服务器上，演示站不使用真实上传或推理结果。

## 当前完成度

后端当前版本为 `0.9.0`，M0–M6 主流程已完成，包括：

- 任务、图片和产物管理；
- 异步作业、Worker、进度事件与超时处理；
- ROI、网格、目标识别结果及人工复核；
- WebODM 正射影像拼接，支持在界面设置目标地面分辨率；OpenCV `Stitcher_SCANS` 保留为可选 Provider；
- 风险计算、处置建议与 PDF/Excel 报告导出；
- v2.3 前端工作台与真实 API 联调；
- YOLOv13 与 YOLO11 两套隔离运行配置；
- 单元、接口、集成和端到端测试。

当前在阿里云试运行，已验证 WebODM 正射拼接、大图导入、YOLO11 分批推理、人工复核与整图 KDE 热力分析。WebODM 使用 GeoTIFF 生成平台主图与独立预览；无 GPS 的影像需检查输出尺寸并调整目标分辨率。PDF 的 Linux 字体修复已完成代码与自动化测试，服务器效果仍需确认。

## 当前运行环境

项目目前按开发者本机 Windows 环境配置：

- YOLOv13：Conda 环境 `mosquito311-yolov13`，Python 3.11.15，默认端口 `8000`；
- YOLO11：Conda 环境 `mosquito311-yolov11`，Python 3.11.16，默认端口 `8011`；
- 启动脚本使用本机 `D:\Anaconda3` 下的 Conda 环境；
- 模型权重使用本机 `E:` 盘路径，权重文件未上传到 GitHub；
- `.env`、虚拟环境、数据库、运行数据、模型和临时文件均不纳入仓库。

因此，仓库中的两个 `.bat` 启动文件当前只能在已配置上述环境和模型路径的本机直接运行。其他电脑克隆仓库后不能直接双击运行，需要另行安装依赖、准备模型并修改路径配置。

## 本机启动

- `启动蚊媒识别本地试运行-YOLOv13.bat`：启动 YOLOv13 API 和 Worker；
- `启动蚊媒识别-YOLOv11.bat`：启动 YOLO11 API 和 Worker。

服务就绪后，启动脚本会自动打开对应的本地网页。

## 项目结构

- `index.html`、`api-client.js`、`api-integration.js`：v2.3 前端工作台；
- `backend/`：FastAPI 服务、数据库迁移、Worker 与自动化测试；
- `backend-docs/`：架构、接口、部署和联调文档；
- `test_pictures/`：本地测试图像。

更详细的开发、启动和测试说明见 [`backend/README.md`](backend/README.md)。
