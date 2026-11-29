from io import BytesIO
from unicodedata import normalize

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as SpreadsheetImage
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageOps

MONTHS = ('Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
          'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre')
FIELDS = ('weight_kg','chest_cm','waist_cm','hip_cm','arm_left_cm','thigh_left_cm','notes')
LABELS = ('Peso', 'Pecho', 'Cintura', 'Cadera', 'Brazo', 'Muslo', 'Observaciones')
POSES = {'front': 1, 'side': 6, 'back': 11}
INDEX = '_TEAM_FJZ'


def plain(value):
    return ''.join(c for c in normalize('NFD', str(value or '').strip().lower())
                   if not '\u0300' <= c <= '\u036f')


def save(book):
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def template():
    book = Workbook()
    sheet = book.active
    sheet.title = 'Planilla general'
    sheet['A1'] = 'TEAM FJZ · Planilla de seguimiento'
    sheet['A23'] = 'PROGRESO DEL ALUMNO - MES'
    sheet['A38'] = 'CHEQUEOS FOTOGRÁFICOS — 12 MESES'
    for col, label in enumerate(('Mes', *LABELS, *(f'Δ {x} vs inicio' for x in LABELS[:6])), 1):
        sheet.cell(24, col, label)
    for index in range(12):
        row = 25 + index
        for col in range(2, 8):
            letter = sheet.cell(row, col).column_letter
            sheet.cell(row, col+7, f'=IF(OR({letter}{row}="",${letter}$25=""),"",{letter}{row}-${letter}$25)')
        header = 39 + 13*index
        sheet.cell(header, 1, 'MES')
        for col, name in zip(POSES.values(), ('FRENTE','PERFIL','ESPALDA')):
            sheet.cell(header+1, col, name)
            sheet.cell(header+2, col, 'INSERTAR FOTO')
    for row in (1, 23, 24, 38):
        for cell in sheet[row]:
            cell.fill = PatternFill('solid', fgColor='24242A')
            cell.font = Font(bold=True, color='FFFFFF')
            cell.alignment = Alignment(wrap_text=True)
    sheet.freeze_panes = 'B25'
    return save(book)


def render(athlete_id, month, measurement, photos, existing):
    book = load_workbook(BytesIO(existing))
    sheet = book['Planilla general']
    if not plain(sheet['A23'].value).startswith('progreso del alumno') or not plain(sheet['A38'].value).startswith('chequeos fotograficos') or tuple(plain(sheet.cell(24,c).value) for c in range(2,9)) != tuple(map(plain,LABELS)):
        raise ValueError('La estructura de la planilla cambió')
    index = book[INDEX] if INDEX in book else book.create_sheet(INDEX)
    if index['A1'].value not in (None, athlete_id):
        raise ValueError('La planilla pertenece a otra ficha')
    index['A1'] = athlete_id
    index.sheet_state = 'hidden'
    label = MONTHS[month.month-1]
    key = month.strftime('%Y-%m')
    rows = {entry[0]: entry[1] for entry in index.iter_rows(min_row=2,max_col=2,values_only=True) if entry[0]}
    row = rows.get(key)
    if row is None:
        candidates = [r for r in range(25,37) if plain(sheet.cell(r,1).value) == plain(label)]
        if len(candidates)>1:
            raise ValueError('El mes aparece en más de una fila')
        if not candidates:
            candidates = [r for r in range(25,37) if sheet.cell(r,1).value is None]
        if not candidates:
            raise ValueError('La planilla ya tiene 12 meses')
        row = candidates[0]
        if row in rows.values() or any(sheet.cell(row,c).value is not None for c in range(2,9)):
            raise ValueError('El mes ya tiene un registro manual o pertenece a otro año')
    header = 39+13*(row-25)
    if plain(sheet.cell(header,1).value) not in ('','mes',plain(label)) or tuple(plain(sheet.cell(header+1,c).value) for c in POSES.values()) != ('frente','perfil','espalda'):
        raise ValueError('El bloque fotográfico no coincide con la fila mensual')
    slots = {(header+1,c-1) for c in POSES.values()}
    existing_images = [img for img in sheet._images if (img.anchor._from.row,img.anchor._from.col) in slots]
    if key not in rows:
        if existing_images:
            raise ValueError('El mes ya tiene fotos cargadas manualmente')
        index.append([key,row])
    for col, field in enumerate(FIELDS,2):
        cell = sheet.cell(row,col)
        cell.value = measurement.get(field)
        if field =='notes' and cell.value is not None:
            cell.data_type = 's'
    sheet.cell(row,1,label)
    sheet.cell(header,1,label.upper())
    sheet._images[:] = [img for img in sheet._images if img not in existing_images]
    for pose, content in photos:
        if pose not in POSES:
            continue
        location = sheet.cell(header+2,POSES[pose])
        if plain(location.value) == 'insertar foto':
            location.value = None
        with Image.open(BytesIO(content)) as source:
            photo = ImageOps.exif_transpose(source).convert('RGB')
            photo.thumbnail((215,215))
            buffer = BytesIO()
            photo.save(buffer,'JPEG',quality=90)
        buffer.seek(0)
        sheet.add_image(SpreadsheetImage(buffer),location.coordinate)
    return save(book)
