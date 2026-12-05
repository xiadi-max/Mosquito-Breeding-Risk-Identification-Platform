from pathlib import Path
import io
import pytest
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from app.services.export_service import ExportJobExecutor
from app.services.mosaic_service import JobExecutionError


def test_configured_chinese_font_is_embedded(test_settings):
    default=ExportJobExecutor(None,test_settings)
    path=default._font_path()
    test_settings.pdf_font_path=path
    executor=ExportJobExecutor(None,test_settings)
    assert executor._font_path()==path
    buffer=io.BytesIO();canvas=Canvas(buffer)
    canvas.setFont(executor._font(),12);canvas.drawString(40,700,"中文报告");canvas.save()
    page=PdfReader(buffer).pages[0]
    assert "中文报告" in page.extract_text()
    fonts=[value.get_object() for value in page["/Resources"]["/Font"].values()]
    assert any("/FontFile2" in font["/FontDescriptor"] for font in fonts if "/FontDescriptor" in font)


def test_missing_configured_font_has_actionable_error(test_settings,tmp_path):
    test_settings.pdf_font_path=tmp_path/"missing.ttf"
    with pytest.raises(JobExecutionError,match="fonts-wqy-zenhei"):
        ExportJobExecutor(None,test_settings)._font_path()


def test_linux_system_font_candidate_is_checked(test_settings,monkeypatch):
    import app.services.export_service as module
    source=ExportJobExecutor(None,test_settings)._font_path()
    system=Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
    real_ttfont=module.TTFont;real_pil=module.ImageFont.truetype
    monkeypatch.setattr(Path,"is_file",lambda self:self==system)
    monkeypatch.setattr(module,"TTFont",lambda name,path:real_ttfont(name,str(source)))
    monkeypatch.setattr(module.ImageFont,"truetype",lambda path,size:real_pil(str(source),size))
    assert ExportJobExecutor(None,test_settings)._font_path()==system
