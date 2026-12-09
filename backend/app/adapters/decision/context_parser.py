"""Extract short, user-reviewable context from uploaded field notes."""
from __future__ import annotations

import base64
import io
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader

from app.adapters.decision.openai_compatible import NoRedirect, configured
from app.core.config import Settings


class ContextParseError(Exception):
    pass


def parse_context_file(settings: Settings, filename: str, raw: bytes) -> str:
    suffix = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    if not raw or len(raw) > 5 * 1024 * 1024:
        raise ContextParseError('文件须非空且不超过 5 MB。')
    if suffix in {'txt', 'md'}:
        try:
            value = raw.decode('utf-8-sig').strip()
        except UnicodeDecodeError as exc:
            raise ContextParseError('文字文件请保存为 UTF-8 编码。') from exc
    elif suffix == 'pdf':
        try:
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted or len(reader.pages) > 10:
                raise ContextParseError('仅支持未加密、10 页以内的 PDF。')
            value = '\n'.join((page.extract_text() or '') for page in reader.pages).strip()
        except ContextParseError:
            raise
        except Exception as exc:
            raise ContextParseError('PDF 无法解析，请检查文件。') from exc
        if not value:
            raise ContextParseError('PDF 没有可提取文字；请上传图片或输入文字。')
    elif suffix in {'jpg', 'jpeg', 'png', 'webp'}:
        if not configured(settings) or settings.decision_provider != 'openai_compatible':
            raise ContextParseError('图片解析需要先启用外部 AI 服务。')
        try:
            with Image.open(io.BytesIO(raw)) as source:
                if source.width * source.height > 25_000_000:
                    raise ContextParseError('图片像素过大，请压缩后上传。')
                image = ImageOps.exif_transpose(source).convert('RGB')
                image.thumbnail((1600, 1600))
                output = io.BytesIO()
                image.save(output, format='JPEG', quality=82)
        except ContextParseError:
            raise
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ContextParseError('图片格式无效，请使用 JPG、PNG 或 WebP。') from exc
        value = _describe_image(settings, output.getvalue())
    else:
        raise ContextParseError('仅支持 TXT、MD、PDF、JPG、PNG、WebP 文件。')
    value = ' '.join(value.split())
    if not value:
        raise ContextParseError('未能从文件中提取有效内容。')
    return value[:3000]


def _describe_image(settings: Settings, jpeg: bytes) -> str:
    request_body = {
        'model': settings.openai_model,
        'messages': [
            {'role': 'system', 'content': '只提取这张现场补充图片中清楚可见的文字和可直接观察的事实。不要推断地名、日期、天气、积水、蚊虫孳生或疾病。若无法看清，请明确说无法辨认。简短输出中文纯文本。'},
            {'role': 'user', 'content': [
                {'type': 'text', 'text': '请解析这张待人工核对的现场补充图片。'},
                {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(jpeg).decode('ascii'), 'detail': 'low'}},
            ]},
        ],
        'thinking': {'type': 'disabled'} if urlsplit(settings.openai_base_url).hostname == 'api.deepseek.com' else None,
        'max_tokens': 700,
        'stream': False,
    }
    if request_body['thinking'] is None:
        del request_body['thinking']
    request = Request(
        settings.openai_base_url.rstrip('/') + '/chat/completions',
        data=json.dumps(request_body).encode('utf-8'),
        headers={'Authorization': 'Bearer ' + settings.openai_api_key.strip(), 'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=min(settings.decision_api_timeout_seconds, 60)) as response:
            raw = response.read(100_001)
        if len(raw) > 100_000:
            raise ValueError('response too large')
        envelope = json.loads(raw)
        if envelope['choices'][0].get('finish_reason') != 'stop':
            raise ValueError('incomplete')
        content = envelope['choices'][0]['message']['content']
        if not isinstance(content, str) or not content.strip():
            raise ValueError('empty')
        return content
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise ContextParseError('图片 AI 解析失败，请重试或手动填写现场信息。') from exc
