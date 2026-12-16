"""Read uploaded .xlsx product data without evaluating workbook formulas."""

from base64 import b64decode
from binascii import Error as Base64Error
from datetime import datetime
from io import BytesIO
from math import isfinite
from re import fullmatch
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

FILE_LIMIT = 1_500_000


def read_rows(encoded, row_limit):
    if not isinstance(encoded, str) or len(encoded) > 4 * ((FILE_LIMIT + 2) // 3):
        raise ValueError("Use an Excel file of 1.5 MB or less.")
    try:
        content = b64decode(encoded, validate=True)
        if len(content) > FILE_LIMIT:
            raise ValueError("Use an Excel file of 1.5 MB or less.")
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 256 or sum(entry.file_size for entry in entries) > 16_000_000:
                raise ValueError("This Excel file is too complex. Copy the product rows into the upload template.")
        workbook = load_workbook(BytesIO(content), read_only=True, keep_links=False)
        try:
            sheet = workbook["Products"] if "Products" in workbook.sheetnames else workbook.worksheets[0]
            sheet.reset_dimensions()
            for number, cells in enumerate(sheet.iter_rows(), 1):
                if number > row_limit * 2 + 1:
                    raise ValueError("Remove extra rows or split the Excel sheet into smaller files.")
                values = [_cell_text(cell, number) for cell in cells]
                while values and not values[-1].strip():
                    values.pop()
                yield number, values
        finally:
            workbook.close()
    except (BadZipFile, Base64Error, InvalidFileException, ParseError, DefusedXmlException, IndexError, KeyError, TypeError, OSError, RuntimeError) as error:
        raise ValueError("Could not read the Excel file. Save it as an .xlsx workbook and try again.") from error


def _cell_text(cell, row):
    value = cell.value
    if value is None:
        return ""
    if cell.data_type in ("f", "e"):
        raise ValueError(f"Excel row {row} contains a formula or a cell error. Paste values before uploading.")
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value):
        if int(value) == value:
            digits = str(int(value))
            width = len(cell.number_format) if fullmatch(r"0+", cell.number_format) else 0
            return digits.zfill(width)
    return str(value)
