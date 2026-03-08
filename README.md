ComfyUI-AudioTools

概述
- 针对 ComfyUI 的音频工具扩展，提供可直接通过 HTTP 调用的上传/预览接口，以及一组便于在工作流中读写音频的节点。
- 目标：让 N8N Webhook 等自动化流程能更方便地把音频“进/出” ComfyUI，实现「上传 → 处理 → 回传」的闭环。

功能一览
- REST 接口
  - POST /upload/audio：表单方式上传音频到 ComfyUI 输入/输出目录
  - GET /audio：按文件名返回音频数据（支持多种后缀，含正确的 Content-Type）
- ComfyUI 节点
  - Save Audio (Websocket URL)：将 AUDIO 保存为 .wav，并返回相对路径、完整 URL 与 base64
  - Audio to Base64 (Output)：把 AUDIO 转换为 data:audio/wav;base64,… 字符串
  - Load Audio (Base64/URL)：从 Base64 或外部 URL 读取音频到 AUDIO
  - Upload/Base64 to URL：从上传文件名或 Base64 生成可访问的音频 URL，配套前端预览按钮

安装与启动
- 将仓库放到 ComfyUI/custom_nodes/ 目录下，例如：
  - ComfyUI/custom_nodes/ComfyUI-AudioTools
- 安装依赖（在 ComfyUI 使用的 Python 环境中）：

```bash
pip install -r requirements.txt
```

- 启动 ComfyUI 后，扩展会自动加载。默认服务监听 http://127.0.0.1:8188

环境变量
- COMFYUI_BASE_URL：用于在节点输出中拼接完整 URL（例如通过反向代理对外暴露时）。
  - 示例：COMFYUI_BASE_URL=https://example.com

HTTP 接口说明
- 上传音频
  - 方法：POST
  - 路径：/upload/audio
  - 表单字段（multipart/form-data）：
    - audio：必填，文件字段名（音频文件）
    - type：可选，input 或 output（默认 input），决定保存目录类型
    - subfolder：可选，保存到指定子目录
    - overwrite：可选，true/false（默认 false），存在同名时是否覆盖
  - 返回：
    - JSON：{"name": "文件名", "subfolder": "子目录或空", "type": "input|output"}
  - 示例（cURL）：

```bash
curl -X POST "http://127.0.0.1:8188/upload/audio" \
  -F "audio=@path/to/audio.wav" \
  -F "type=input" \
  -F "subfolder=" \
  -F "overwrite=false"
```

- 获取/预览音频
  - 方法：GET
  - 路径：/audio
  - 查询参数：
    - filename：必填，文件名（如 1709988888888.wav）
    - subfolder：可选，子目录
    - type：可选，input 或 output（默认 output）
  - 示例：

```bash
# 访问输出目录中的某个音频
curl "http://127.0.0.1:8188/audio?filename=1709988888888.wav&type=output&subfolder=audio" --output out.wav
```

接口实现参考
- 上传：websocket_audio_upload_to_url.py 中的 POST /upload/audio
  - 源码：[websocket_audio_upload_to_url.py](file:///d:/singleAI_Project/ComfyUI-AudioTools/websocket_audio_upload_to_url.py)
- 读取：websocket_audio_save.py 中的 GET /audio
  - 源码：[websocket_audio_save.py](file:///d:/singleAI_Project/ComfyUI-AudioTools/websocket_audio_save.py)

ComfyUI 节点简介
- Save Audio (Websocket URL)
  - 输入：AUDIO
  - 行为：保存为 .wav 至 output/audio 子目录
  - 输出：
    - url_path：相对路径（/audio?filename=...）
    - url_full：完整 URL（结合 COMFYUI_BASE_URL 或监听地址）
    - base64：data:audio/wav;base64,…
- Audio to Base64 (Output)
  - 输入：AUDIO
  - 行为：编码为 WAV 后输出 Base64 字符串
- Load Audio (Base64/URL)
  - 输入：source_type=base64|url，对应 Base64 或外部 URL
  - 行为：将外部音频载入为 AUDIO，供后续节点处理
- Upload/Base64 to URL
  - 输入：source_type=upload|base64；当为 upload 时配合 UI「选择音频上传」按钮；当为 base64 时直接接收字符串
  - 行为：在 output/audio 生成文件并返回可访问的 URL

N8N 集成示例
- 场景：Webhook 接收音频 → 上传到 ComfyUI → 获取可访问链接（或后续触发工作流处理）。
- 前置：Webhook 节点把音频作为 Binary 数据（假设属性名为 data）。
- 步骤：
  1) HTTP Request（上传音频）
     - Method：POST
     - URL：http://<ComfyUI主机>:8188/upload/audio
     - 发送方式：multipart/form-data
     - 表单项：
       - 名称 audio，类型 File，来源选择 Binary Property（如 data）
       - 名称 type，值 input（或 output）
       - 名称 subfolder，值可选（如 audio）
       - 名称 overwrite，值 false（或根据需要）
  2) Set/Function（生成可访问链接）
     - 从上一步响应 JSON 中取 name，拼接：
       - http://<ComfyUI主机>:8188/audio?filename={{$json.name}}&type=input&subfolder=audio
  3) HTTP Request（可选：下载或转发音频）
     - Method：GET
     - URL：使用上一步拼接的音频 URL

进阶：在 ComfyUI 中处理后回传
- 在 ComfyUI 工作流里使用：
  - Load Audio (Base64/URL)：用上一步拼好的 URL 作为输入
  - …（你的处理节点链）…
  - Save Audio (Websocket URL)：导出结果，获得 url_full
- N8N 可在触发工作流完成后（例如配合 ComfyUI 标准 API）按 url_full 拉取处理结果。

注意事项
- 接口未内置鉴权，请勿直接暴露到公网；若需外网访问，建议置于网关/反向代理之后并加鉴权。
- /audio 会做简单的路径校验，但仍建议限制可见目录和服务范围。
- soundfile 依赖系统的 libsndfile，在某些平台需额外安装运行库方可读写更多格式。

许可与贡献
- 欢迎提交 Issue/PR 改进接口与文档。许可证请遵循上游项目或仓库配置（若未提供，可在提交 PR 时讨论）。

