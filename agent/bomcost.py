"""只读导入本地物料表，另存按整批计算的人民币器件成本。"""
import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO
from pathlib import Path
import re
import unicodedata
import zipfile

import openpyxl


MAX_FILE = 8 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLS = 128
MAX_MONEY = Decimal('1000000000')
HEADERS = {
    'ref': ('designator', 'designators', 'reference', 'references', 'ref', 'refs',
            'refdes', 'referencedesignator', '位号', '元件位号', '器件位号', '标号'),
    'part': ('manufacturerpart', 'manufacturerpartnumber', 'mpn', 'partnumber',
             '厂家型号', '制造商型号', '厂商型号', '元器件型号', '型号', '型号或封装', 'part'),
    'footprint': ('footprint', 'package', '封装', '封装名称'),
    'value': ('value', '参数', '标称值', '值', '元件值', '器件值', '规格'),
    'comment': ('comment', 'name', 'description', '名称', '器件名称', '元件名称', '物料名称', '描述'),
    'code': ('supplierpart', 'supplierpartnumber', 'lcscpart', 'lcscpartnumber',
             'lcsc', 'lcscpart#', 'lcsc编号', '立创商城编号', '立创编号', '立创料号',
             '供应商编号', '供应商料号', '供应商编码', '商品编号', '物料编码', '物料编号', '采购料号', '料号', 'code'),
    'qty': ('quantity', 'qty', 'count', '数量', '用量', '单板数量', '单板用量', '数量pcs', '数量个', '数量颗'),
    'price': ('unitprice', 'unitcost', 'price', 'unitpricecny', 'pricecny', 'unitpricermb',
              '单价', '单价元', '单价元个', '单价元颗', '单价元件', '单价元pcs', '单价人民币', '单价cny', '单价rmb',
              '含税单价', '含税单价元', '采购单价', '采购单价元', '参考单价', '参考单价元'),
}


def _text(value):
    if isinstance(value, float):
        # Excel 会把小额单价读为科学计数法，展开后按同样的小数位规则校验。
        value = format(Decimal(str(value)), 'f')
    s = '' if value is None else str(value).strip()
    if len(s) > 8192 or '\x00' in s:
        raise ValueError('物料字段过长或包含非法字符')
    return s


def _safe(value):
    s = _text(value)
    start = unicodedata.normalize('NFKC', s).lstrip('\ufeff \t\r\n')
    return "'" + s if start.startswith(('=', '+', '-', '@')) else s


def _number(raw, label, maximum, integer=False):
    s = _text(raw)
    if not integer:
        s = re.sub(r'^(?:¥|￥|CNY|RMB)\s*|\s*元$', '', s, flags=re.I)
        if re.fullmatch(r'\d{1,3}(?:,\d{3})+(?:\.\d+)?', s):
            s = s.replace(',', '')
    if len(s) > 32 or not re.fullmatch(r'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)', s):
        raise ValueError(label + '需要非负十进制数字')
    try:
        x = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError(label + '无效') from exc
    if integer:
        if not (1 <= x <= maximum and x == int(x)):
            raise ValueError(f'{label}应为 1 至 {maximum} 的整数')
        return int(x)
    if x > maximum or x != x.quantize(Decimal('0.000001')):
        raise ValueError(f'{label}不得超过 {maximum} 元，最多 6 位小数')
    return x


def _amount(x):
    return format(x.normalize(), 'f')


def _headers(row):
    names = [re.sub(r'[\s_()./¥￥-]+', '', unicodedata.normalize('NFKC', _text(x)).lower()) for x in row]
    result = {}
    for key, aliases in HEADERS.items():
        hits = [i for alias in aliases for i, text in enumerate(names) if text == alias]
        if hits:
            if len(hits) > 1 and key in ('qty', 'price'):
                raise ValueError('识别到多个数量列或单价列，请仅保留要使用的一列')
            result[key] = hits[0]
    if 'qty' in result and result.keys() & {'ref', 'code', 'part', 'value', 'comment'}:
        return result
    return None


def _read_rows(stream):
    columns = None
    rows, warnings, seen = [], [], set()
    for i, row in enumerate(stream, 1):
        if i > MAX_ROWS + 32 or len(row) > MAX_COLS:
            raise ValueError('物料表超过 5000 行或 128 列，请先拆分')
        if not columns:
            if i > 30:
                break
            columns = _headers(row)
            continue
        if not any(_text(x) for x in row):
            continue

        def get(key):
            n = columns.get(key, len(row))
            return _text(row[n]) if n < len(row) else ''

        ref = get('ref')
        part = get('part') or get('footprint')
        value = get('value') or get('comment')
        code = get('code')
        if not any((ref, part, value, code)):
            raise ValueError(f'第 {i} 行没有可识别的物料信息，请核对表尾或空行')
        qty = _number(get('qty'), f'第 {i} 行数量', 1000000, True)
        price = get('price')
        if price.startswith('=') or price in ('待报价', '询价', '未报价', '-', '—', 'N/A'):
            price = ''
            warnings.append(f'第 {i} 行没有可直接使用的单价，请手动核实')
        if price:
            price = _amount(_number(price, f'第 {i} 行单价', 1000000))
        refs = [x.upper() for x in re.split(r'[,，;；、\s]+', ref) if x]
        if len(refs) != len(set(refs)) or seen.intersection(refs):
            warnings.append(f'第 {i} 行存在重复位号，请核实是否重复计费')
        if refs and len(refs) != qty:
            warnings.append(f'第 {i} 行的位号数和数量不同，暂按数量列计算')
        seen.update(refs)
        rows.append(dict(ref=ref, part=part, value=value, code=code, qty=qty, price=price))
        if len(rows) > MAX_ROWS:
            raise ValueError('物料行超过 5000 行，请先拆分')
    if columns is None:
        return None
    if not rows:
        raise ValueError('表头下没有物料明细')
    missing = sum(not row['price'] for row in rows)
    if missing:
        warnings.insert(0, f'{missing} 行物料缺少人民币单价，已报价小计不含这些物料')
    return dict(rows=rows, warnings=warnings)


def load(path):
    """导入一个本地 CSV 或 XLSX，不执行公式，不刷新外链，不回写输入。"""
    src = Path(path).expanduser()
    ext = src.suffix.lower()
    if ext not in ('.csv', '.xlsx') or str(src).startswith(('\\\\', '//')) or not src.is_file():
        raise ValueError('请选择本地 .xlsx 或 .csv 物料表')
    with src.open('rb') as f:
        raw = f.read(MAX_FILE + 1)
    if not raw or len(raw) > MAX_FILE:
        raise ValueError('请选择非空且不超过 8 MB 的物料表')
    result = None
    if ext == '.csv':
        try:
            text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('gb18030')
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=',;\t').delimiter
        except csv.Error:
            delimiter = ','
        result = _read_rows(csv.reader(StringIO(text, newline=''), delimiter=delimiter, strict=True))
    else:
        with zipfile.ZipFile(BytesIO(raw)) as z:
            if len(z.infolist()) > 1024 or sum(x.file_size for x in z.infolist()) > 48 * 1024 * 1024:
                raise ValueError('工作簿解压后过大，请导出单张物料表')
        wb = openpyxl.load_workbook(BytesIO(raw), read_only=True, keep_links=False, data_only=False)
        try:
            if len(wb.worksheets) > 32:
                raise ValueError('工作表过多，请单独导出物料表')
            for sheet in wb.worksheets:
                if sheet.sheet_state != 'visible':
                    continue
                if (sheet.max_column or 0) > MAX_COLS or (sheet.max_row or 0) > MAX_ROWS + 32:
                    raise ValueError('工作表过大，请单独导出物料明细')
                result = _read_rows(sheet.iter_rows(values_only=True))
                if result:
                    if len(wb.worksheets) > 1:
                        result['warnings'].append(f'仅读入工作表“{sheet.title}”，其他页未计入')
                    break
        finally:
            wb.close()
    if result is None:
        raise ValueError('前 30 行未找到数量列和物料标识，请核对表头')
    return result


def export(data, dest):
    """以元为单位计算，缺价行保留空白，预算按整个批次比较。"""
    dest = Path(dest)
    if dest.suffix.lower() != '.csv' or str(dest).startswith(('\\\\', '//')):
        raise ValueError('成本表请另存为本地 CSV')
    rows = data.get('rows')
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError('请提供 1 至 5000 行物料')
    boards = _number(data.get('boards'), '板数', 100000, True)
    raw_budget = data.get('budget')
    budget = _number(raw_budget, '整批预算', MAX_MONEY) if _text(raw_budget) else None
    total, missing, detail = Decimal(0), 0, []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f'第 {i} 行物料格式无效')
        fields = [_safe(row.get(k)) for k in ('ref', 'part', 'value', 'code')]
        if not any(fields):
            raise ValueError(f'第 {i} 行物料标识为空')
        qty = _number(row.get('qty'), f'第 {i} 行数量', 1000000, True)
        price = _text(row.get('price'))
        cost = ''
        if price:
            unit = _number(price, f'第 {i} 行单价', 1000000)
            subtotal = unit * qty * boards
            total += subtotal
            if total > MAX_MONEY:
                raise ValueError('整批器件成本超出计算范围，请拆分批次')
            price, cost = _amount(unit), _amount(subtotal)
        else:
            missing += 1
        detail.append(fields + [qty, boards, qty * boards, price, cost, '已报价' if price else '待报价'])
    over = budget is not None and total > budget
    status = '未设预算' if budget is None else '已超预算' if over else '待补单价' if missing else '未超预算'
    stream = StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(['位号', '型号或封装', '参数', '采购料号', '单板数量', '板数', '整批数量', '单价（元）',
                     '整批小计（元）', '报价状态', '已报价合计（元）', '待报价行数', '整批预算（元）', '器件预算判定'])
    summary = [_amount(total), missing, _amount(budget) if budget is not None else '', status]
    for i, row in enumerate(detail):
        writer.writerow(row + (summary if i == 0 else [''] * 4))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('x', encoding='utf-8-sig', newline='') as f:
        f.write(stream.getvalue())
    return dict(total=float(total), missing=missing, path=str(dest), over=over)
