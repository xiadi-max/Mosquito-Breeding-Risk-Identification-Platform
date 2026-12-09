import io
import json
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image
from reportlab.pdfgen import canvas

from app.adapters.decision.context_parser import ContextParseError, parse_context_file
from app.core.config import Settings


def settings():
    return Settings(_env_file=None, decision_provider='openai_compatible',
                    openai_base_url='https://api.deepseek.com',
                    openai_api_key='test-secret', openai_model='deepseek-flash')


def test_text_and_pdf_notes_are_extracted_without_model_call():
    assert parse_context_file(settings(), 'note.txt', 'H01 已清理'.encode()) == 'H01 已清理'
    pdf = io.BytesIO()
    page = canvas.Canvas(pdf)
    page.drawString(40, 700, 'H02 inspection note')
    page.save()
    assert 'H02 inspection note' in parse_context_file(settings(), 'note.pdf', pdf.getvalue())


def test_image_is_sent_to_deepseek_vision_and_returns_reviewable_text():
    image = io.BytesIO()
    Image.new('RGB', (20, 20), 'white').save(image, 'PNG')
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps({
        'choices': [{'finish_reason': 'stop', 'message': {'content': '图片可见两个水桶，是否积水无法确认。'}}]
    }).encode()
    with patch('app.adapters.decision.context_parser.build_opener') as opener:
        opener.return_value.open.return_value = response
        value = parse_context_file(settings(), '现场.png', image.getvalue())
        request = opener.return_value.open.call_args.args[0]
    body = json.loads(request.data)
    assert value.startswith('图片可见两个水桶')
    assert body['model'] == 'deepseek-flash'
    assert body['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,')
    assert 'test-secret' not in request.data.decode()


def test_rejects_unsupported_and_oversized_files():
    with pytest.raises(ContextParseError):
        parse_context_file(settings(), 'archive.zip', b'not a note')
    with pytest.raises(ContextParseError):
        parse_context_file(settings(), 'note.txt', b'a' * (5 * 1024 * 1024 + 1))
