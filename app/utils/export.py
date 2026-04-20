"""Generic Excel export helper using openpyxl."""

import io
from datetime import datetime
from urllib.parse import quote

from flask import Response
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side


HEADER_FONT = Font(bold=True, size=11)
HEADER_FILL = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
HEADER_ALIGN = Alignment(horizontal='center', vertical='center', wrap_text=True)
CELL_ALIGN = Alignment(vertical='center', wrap_text=True)
THIN_BORDER = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9'),
)


def export_xlsx(columns, rows, filename='export.xlsx', sheet_name='Sheet1'):
    """Build an Excel file and return a Flask download response.

    Parameters
    ----------
    columns : list[tuple[str, str|callable]]
        Each item is ``(header_label, key_or_func)``.
        - If *key_or_func* is a ``str``, the value is ``row[key]``.
        - If *key_or_func* is callable, the value is ``key_or_func(row)``.
    rows : list[dict]
        Data rows (each a dict).
    filename : str
        Download filename.
    sheet_name : str
        Worksheet name.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name

    # Header row
    for col_idx, (label, _) in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = THIN_BORDER

    # Data rows
    for row_idx, row_data in enumerate(rows, 2):
        for col_idx, (_, key_or_func) in enumerate(columns, 1):
            if callable(key_or_func):
                value = key_or_func(row_data)
            else:
                value = row_data.get(key_or_func, '')
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = CELL_ALIGN
            cell.border = THIN_BORDER

    # Auto-fit column widths (approximate)
    for col_idx, (label, _) in enumerate(columns, 1):
        max_len = len(label) * 2  # CJK chars ≈ 2 units
        for row_idx in range(2, min(len(rows) + 2, 52)):  # sample first 50 rows
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                max_len = max(max_len, min(len(str(val)) + 2, 50))
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = max(max_len, 8)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return Response(
        buf.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
