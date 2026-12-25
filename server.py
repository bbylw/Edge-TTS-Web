from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel
import edge_tts
from edge_tts.exceptions import EdgeTTSException, IncompleteAudio, NoAudioReceived
from pathlib import Path
import asyncio
import base64
import re
import time

app = FastAPI(title="TTS Server", description="Edge TTS API Server")

BASE_DIR = Path(__file__).parent

# 与 edge-tts 7.4 TTSConfig 一致的格式校验规则
PERCENT_PATTERN = re.compile(r"^[+-]\d+%$")
PITCH_PATTERN = re.compile(r"^[+-]\d+Hz$")

# edge-tts 会按 4096 字节自动分段请求上游，本身没有总长度上限；
# 这里设置应用层上限，避免单个请求生成过久且中途失败无法续传
MAX_TEXT_LENGTH = 5000

# 语音列表缓存时间（秒）
VOICES_CACHE_TTL = 3600
_voices_cache = {"data": None, "time": 0.0}

# 音频不完整或未收到音频时重试整个请求（edge-tts 只自动重试每段开始前的断连）
TTS_MAX_ATTEMPTS = 3
TTS_RETRY_DELAY = 1.0

# 中文语音显示名称映射表
ZH_CN_DISPLAY_NAMES = {
    "zh-CN-XiaoxiaoNeural": "晓晓",
    "zh-CN-XiaoyiNeural": "晓伊",
    "zh-CN-YunjianNeural": "云健",
    "zh-CN-YunxiNeural": "云希",
    "zh-CN-YunxiaNeural": "云夏",
    "zh-CN-YunyangNeural": "云扬",
    "zh-CN-liaoning-XiaobeiNeural": "辽宁-小北",
    "zh-CN-shaanxi-XiaoniNeural": "陕西-小妮",
}


class TTSRequest(BaseModel):
    text: str
    voice: str = "zh-CN-XiaoxiaoNeural"
    rate: str = "+0%"
    volume: str = "+0%"
    pitch: str = "+0Hz"
    subtitles: bool = False


@app.get("/")
async def root():
    """返回 index.html 文件"""
    index_path = BASE_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(index_path)


@app.get("/api/voices")
async def get_voices():
    """获取所有可用语音列表（缓存 1 小时）"""
    now = time.monotonic()
    if _voices_cache["data"] is not None and now - _voices_cache["time"] < VOICES_CACHE_TTL:
        return _voices_cache["data"]

    try:
        voices = await edge_tts.list_voices()
        voices = [v for v in voices if v["Locale"].startswith("zh-CN") or v["Locale"] == "en-US"]
        # 为每个语音添加 DisplayName 字段
        for v in voices:
            v["DisplayName"] = ZH_CN_DISPLAY_NAMES.get(v["ShortName"], v["ShortName"])
        _voices_cache["data"] = voices
        _voices_cache["time"] = time.monotonic()
        return voices
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list voices: {str(e)}")


async def synthesize_audio(text: str, voice: str, rate: str, volume: str, pitch: str) -> tuple[bytes, str]:
    """合成完整音频和 SRT 字幕；音频不完整或未收到音频时重试整个请求"""
    last_error = None
    for attempt in range(TTS_MAX_ATTEMPTS):
        chunks = []
        submaker = edge_tts.SubMaker()
        try:
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=rate,
                volume=volume,
                pitch=pitch
            )
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                    submaker.feed(chunk)
        except (IncompleteAudio, NoAudioReceived) as e:
            last_error = e
        except EdgeTTSException:
            raise
        else:
            if chunks:
                return b"".join(chunks), submaker.get_srt()
            last_error = NoAudioReceived("The service finished the request without sending any audio.")

        if attempt < TTS_MAX_ATTEMPTS - 1:
            await asyncio.sleep(TTS_RETRY_DELAY * 2 ** attempt)

    raise last_error


@app.post("/api/tts")
async def text_to_speech(req: TTSRequest):
    """文本转语音；subtitles 为 true 时返回 JSON（base64 音频 + SRT 字幕），否则返回 MP3 音频"""
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    if len(text) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Text is too long: {len(text)} characters (max {MAX_TEXT_LENGTH})",
        )

    # edge-tts 7.4 起会拒绝不符合格式的 rate/volume/pitch，这里提前返回 400
    if not PERCENT_PATTERN.fullmatch(req.rate):
        raise HTTPException(status_code=400, detail=f"Invalid rate '{req.rate}'. Expected format like '+10%'")
    if not PERCENT_PATTERN.fullmatch(req.volume):
        raise HTTPException(status_code=400, detail=f"Invalid volume '{req.volume}'. Expected format like '+10%'")
    if not PITCH_PATTERN.fullmatch(req.pitch):
        raise HTTPException(status_code=400, detail=f"Invalid pitch '{req.pitch}'. Expected format like '+10Hz'")

    try:
        audio, srt = await synthesize_audio(text, req.voice, req.rate, req.volume, req.pitch)
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=f"Invalid TTS parameters: {e}")
    except EdgeTTSException as e:
        raise HTTPException(status_code=502, detail=f"TTS generation failed: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {e}")

    if req.subtitles:
        return JSONResponse({
            "audio": base64.b64encode(audio).decode("ascii"),
            "srt": srt,
        })

    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": "inline; filename=tts.mp3"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
