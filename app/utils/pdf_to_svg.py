"""PDF → SVG 转换工具.

使用 PyMuPDF (fitz) 将 PDF 第一页转为 SVG. 用于楼层图纸上传后的 SVG 渲染流.

设计原则:
- 只取第一页 (用户描述: 每楼层一个 PDF, 每 PDF 取首页)
- 失败抛 PdfConversionError, 让上层路由返 400
- 不 fallback 到 PNG (按用户要求, 转换失败直接拒绝)
- 检测是否真正包含矢量内容, 给上传者反馈
"""
import os
import logging

log = logging.getLogger(__name__)


class PdfConversionError(Exception):
    """PDF 转 SVG 失败. 携带可直接展示给用户的中文描述."""
    pass


def pdf_to_svg(pdf_path: str, svg_path: str) -> dict:
    """将 PDF 第一页转为 SVG, 返回 {width, height, is_vector}.

    Args:
        pdf_path: 输入 PDF 文件路径 (绝对路径).
        svg_path: 输出 SVG 文件路径 (绝对路径). 父目录需已存在.

    Returns:
        {
          'width': float,        # SVG viewBox 宽 (point, 1 pt = 1/72 in)
          'height': float,       # SVG viewBox 高
          'is_vector': bool,     # True = CAD 矢量导出; False = 含位图嵌入
        }

    Raises:
        PdfConversionError: 文件不存在 / PDF 损坏 / 无页面 / SVG 写入失败.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as e:
        raise PdfConversionError('服务器未安装 PyMuPDF, 请联系管理员') from e

    if not os.path.exists(pdf_path):
        raise PdfConversionError(f'输入 PDF 不存在: {pdf_path}')

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise PdfConversionError(f'PDF 文件损坏或无法读取: {e}') from e

    try:
        if doc.page_count == 0:
            raise PdfConversionError('PDF 没有任何页面')

        page = doc.load_page(0)
        # text_as_path=True: 文字转成路径, 避免环境字体差异
        svg_text = page.get_svg_image(text_as_path=True)

        # 检测是否含位图 (栅格 PDF 转 SVG 会有 <image> 标签嵌入 base64)
        is_vector = '<image' not in svg_text

        try:
            os.makedirs(os.path.dirname(svg_path), exist_ok=True)
            with open(svg_path, 'w', encoding='utf-8') as f:
                f.write(svg_text)
        except OSError as e:
            raise PdfConversionError(f'SVG 写入失败: {e}') from e

        return {
            'width': float(page.rect.width),
            'height': float(page.rect.height),
            'is_vector': is_vector,
        }
    finally:
        doc.close()


def is_pdf(path: str) -> bool:
    """通过文件头判断是不是 PDF (不依赖扩展名)."""
    try:
        with open(path, 'rb') as f:
            return f.read(5) == b'%PDF-'
    except (OSError, IOError):
        return False


# CLI 测试入口
if __name__ == '__main__':
    import sys
    import json
    if len(sys.argv) != 3:
        print('Usage: python pdf_to_svg.py <input.pdf> <output.svg>')
        sys.exit(1)
    try:
        info = pdf_to_svg(sys.argv[1], sys.argv[2])
        print(json.dumps(info, indent=2))
    except PdfConversionError as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(2)