# Edge-TTS Web 应用

基于微软 Edge TTS 的本地文本转语音工具，使用 FastAPI 后端 + 纯 HTML 前端。

## 界面预览

![桌面端界面](docs/screenshot-desktop.png)

移动端：

<img src="docs/screenshot-mobile.png" alt="移动端界面" width="320">

## 功能特性

- **文本转语音**：支持中文普通话和美国英语
- **文本长度限制**：最多 5000 字符，前端实时显示字数
- **设置记忆**：自动保存上次选择的语音、语速和音量
- **取消生成**：生成过程中可点击按钮取消，支持 Ctrl+Enter 快捷生成
- **语音名称汉化**：中文语音显示友好中文名称（如"晓晓"、"云希"等）
- **语速调节**：支持 -50% 到 +50% 的语速调整
- **音量调节**：支持 -50% 到 +50% 的音量调整
- **音调调节**：支持 -50Hz 到 +50Hz 的音调调整
- **SRT 字幕**：可同时生成与音频同步的字幕文件并下载
- **在线播放**：内置音频播放器，生成后可立即播放
- **MP3 下载**：支持下载生成的音频文件

## 支持的语音列表

### 中文普通话

| 语音名称 | 显示名 | 性别 |
|---------|--------|------|
| zh-CN-XiaoxiaoNeural | 晓晓 | 女 |
| zh-CN-XiaoyiNeural | 晓伊 | 女 |
| zh-CN-YunjianNeural | 云健 | 男 |
| zh-CN-YunxiNeural | 云希 | 男 |
| zh-CN-YunxiaNeural | 云夏 | 男 |
| zh-CN-YunyangNeural | 云扬 | 男 |

### 中文方言

| 语音名称 | 显示名 | 性别 | 方言 |
|---------|--------|------|------|
| zh-CN-liaoning-XiaobeiNeural | 辽宁-小北 | 女 | 辽宁话 |
| zh-CN-shaanxi-XiaoniNeural | 陕西-小妮 | 女 | 陕西话 |

### 英语(美国)

| 语音名称 | 性别 |
|---------|------|
| en-US-AvaNeural | 女 |
| en-US-AvaMultilingualNeural | 女 |
| en-US-EmmaNeural | 女 |
| en-US-EmmaMultilingualNeural | 女 |
| en-US-AnaNeural | 女 |
| en-US-AriaNeural | 女 |
| en-US-JennyNeural | 女 |
| en-US-MichelleNeural | 女 |
| en-US-AndrewNeural | 男 |
| en-US-AndrewMultilingualNeural | 男 |
| en-US-BrianNeural | 男 |
| en-US-BrianMultilingualNeural | 男 |
| en-US-ChristopherNeural | 男 |
| en-US-EricNeural | 男 |
| en-US-GuyNeural | 男 |
| en-US-RogerNeural | 男 |
| en-US-SteffanNeural | 男 |

## 快速开始

### 环境要求

- Python 3.9+（edge-tts 7.4 起要求）

### 安装依赖

```bash
pip install -r requirements.txt
```

`requirements.txt` 要求 edge-tts 7.4.2 及以上版本。

### 启动服务

```bash
python server.py
```

### 访问应用

打开浏览器访问：http://localhost:8000

## 项目结构

```
.
├── server.py        # FastAPI 后端服务
├── index.html       # 前端页面（纯 HTML/CSS/JS）
├── requirements.txt # Python 依赖
├── docs/
│   ├── screenshot-desktop.png # 桌面端界面截图
│   └── screenshot-mobile.png  # 移动端界面截图
└── README.md        # 项目文档
```

### server.py

FastAPI 后端服务，提供以下功能：
- 语音列表获取（过滤中文和英文语音，缓存 1 小时）
- 文本转语音 API（最多 5000 字符，音频不完整时自动重试最多 3 次）
- 静态文件服务（index.html）

### index.html

纯前端页面，包含：
- 暖纸色编辑排版风格 UI（桌面端两栏、移动端单列）
- 语音选择下拉框（按语言分组）
- 语速/音量/音调滑块调节
- 字幕开关、音频播放、MP3 与 SRT 字幕下载
- 本地保存上次设置、生成中可取消、Ctrl+Enter 快捷生成

## API 文档

### GET /

返回前端页面。

**响应**：HTML 页面

---

### GET /api/voices

获取可用语音列表。

**响应**：
```json
[
  {
    "Name": "Microsoft Server Speech Text to Speech Voice (zh-CN, XiaoxiaoNeural)",
    "ShortName": "zh-CN-XiaoxiaoNeural",
    "Gender": "Female",
    "Locale": "zh-CN",
    "DisplayName": "晓晓"
  }
]
```

---

### POST /api/tts

文本转语音接口。

**请求体**：
```json
{
  "text": "要转换的文本内容",
  "voice": "zh-CN-XiaoxiaoNeural",
  "rate": "+0%",
  "volume": "+0%",
  "pitch": "+0Hz",
  "subtitles": false
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| text | string | 是 | - | 要转换的文本内容（最多 5000 字符） |
| voice | string | 否 | zh-CN-XiaoxiaoNeural | 语音名称 |
| rate | string | 否 | +0% | 语速调节，格式：±N% |
| volume | string | 否 | +0% | 音量调节，格式：±N% |
| pitch | string | 否 | +0Hz | 音调调节，格式：±NHz |
| subtitles | bool | 否 | false | 为 true 时返回 JSON，包含 base64 音频和 SRT 字幕 |

**响应**：

- `subtitles: false`（默认）：音频流（audio/mpeg）
- `subtitles: true`：JSON，格式 `{"audio": "<base64 编码的 MP3>", "srt": "<SRT 字幕文本>"}`

**错误响应**：

| 状态码 | 说明 |
|--------|------|
| 400 | 文本为空或超过 5000 字符，或 rate/volume 不符合 `±N%` 格式，或 pitch 不符合 `±NHz` 格式，或语音名称无效 |
| 502 | edge-tts 上游服务异常（连接提前关闭、音频不完整、未收到音频等），服务端自动重试最多 3 次后仍失败 |
| 500 | 其他服务端错误 |

> edge-tts 7.4.1 起会在连接提前关闭时自动重试每个文本分片，失败后抛出 `NoAudioReceived`、`ConnectionClosedBeforeAudio` 或 `IncompleteAudio`。对 `IncompleteAudio` 等无法自动重试的情况，本服务会重试整个请求最多 3 次，仍失败则返回 502。
>
> edge-tts 本身没有总长度上限，它会自动按 4096 字节分段请求微软服务（中文约 1365 字一段）；5000 字符的上限是本服务为避免单次生成过久设置的应用层限制。

## 技术栈

- **后端**：
  - [edge-tts](https://github.com/rany2/edge-tts) - 微软 Edge TTS 的 Python 封装
  - [FastAPI](https://fastapi.tiangolo.com/) - 现代 Python Web 框架
  - [Uvicorn](https://www.uvicorn.org/) - ASGI 服务器

- **前端**：
  - HTML5
  - CSS3（自定义样式，无第三方 CSS 框架）
  - Vanilla JavaScript（无第三方 JS 框架）

## 致谢

感谢 [edge-tts](https://github.com/rany2/edge-tts) 项目提供的微软 Edge TTS 接口封装。
