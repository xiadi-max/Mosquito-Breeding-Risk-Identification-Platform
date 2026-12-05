"""Mosaic provider adapters."""

from app.adapters.mosaic.base import MosaicEngine
from app.adapters.mosaic.fake import FakeMosaicEngine
from app.adapters.mosaic.opencv import OpenCVMosaicEngine
from app.core.config import Settings


def create_mosaic_engine(provider: str, settings: Settings) -> MosaicEngine:
    if provider == "imported":
        from app.adapters.mosaic.imported import ImportedMosaicEngine
        return ImportedMosaicEngine()
    if provider == "fake":
        return FakeMosaicEngine()
    if provider == "opencv":
        return OpenCVMosaicEngine(
            work_scale=settings.mosaic_work_scale,
            pano_confidence_threshold=settings.mosaic_pano_confidence_threshold,
            black_border_threshold=settings.mosaic_black_border_threshold,
            output_jpeg_quality=settings.mosaic_output_jpeg_quality,
        )
    if provider == "webodm":
        from app.adapters.mosaic.webodm import WebODMMosaicEngine
        return WebODMMosaicEngine(
            base_url=settings.webodm_url,
            username=settings.webodm_username,
            password=settings.webodm_password,
            verify_ssl=settings.webodm_verify_ssl,
            poll_seconds=settings.webodm_poll_seconds,
            request_timeout_seconds=settings.webodm_request_timeout_seconds,
            orthophoto_resolution=settings.webodm_orthophoto_resolution,
            jpeg_max_side=settings.webodm_jpeg_max_side,
            jpeg_quality=settings.webodm_jpeg_quality,
        )
    raise ValueError(f"unknown mosaic provider: {provider}")


__all__ = ["MosaicEngine", "create_mosaic_engine"]
