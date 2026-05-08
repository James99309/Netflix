"""PDF -> PNG 预览图栅格化.

PyMuPDF 渲染首页为 PNG, 长边 2400px. 用于 Step 1 预览 / 大图业务底图.
矢量精度由 SVG 路径承担, 此处只为快速浏览/避免大 SVG 卡顿.
"""
import os
import logging

log = logging.getLogger(__name__)


class PngConversionError(Exception):
    pass


PREVIEW_LONG_EDGE = 2400  # 长边像素 (B+A+A+C 决策, 平衡清晰度/体积)


def pdf_to_png(pdf_path: str, png_path: str, long_edge: int = PREVIEW_LONG_EDGE) -> dict:
    """PDF 第一页 -> PNG, 长边 long_edge px. 返回 {width, height, bytes}."""
    try:
        import fitz
    except ImportError as e:
        raise PngConversionError('服务器未安装 PyMuPDF') from e

    if not os.path.exists(pdf_path):
        raise PngConversionError(f'PDF 不存在: {pdf_path}')

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise PngConversionError(f'PDF 无法读取: {e}') from e

    try:
        if doc.page_count == 0:
            raise PngConversionError('PDF 没有页面')
        page = doc.load_page(0)
        rect = page.rect
        long_pt = max(rect.width, rect.height)
        if long_pt <= 0:
            raise PngConversionError('PDF 页面尺寸异常')
        zoom = long_edge / long_pt
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)  # alpha=False -> 白底
        try:
            os.makedirs(os.path.dirname(png_path), exist_ok=True)
            pix.save(png_path)
        except Exception as e:
            raise PngConversionError(f'PNG 写入失败: {e}') from e
        size = os.path.getsize(png_path) if os.path.isfile(png_path) else 0
        return {'width': pix.width, 'height': pix.height, 'bytes': size}
    finally:
        doc.close()
