from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as SpreadsheetImage
from openpyxl.styles import Font
from PIL import Image, ImageOps

MEASUREMENTS = (
    ('Peso (kg)', 'weight_kg'), ('Pecho (cm)', 'chest_cm'),
    ('Cintura (cm)', 'waist_cm'), ('Abdomen (cm)', 'abdomen_cm'),
    ('Cadera (cm)', 'hip_cm'), ('Brazo izq. (cm)', 'arm_left_cm'),
    ('Brazo der. (cm)', 'arm_right_cm'), ('Muslo izq. (cm)', 'thigh_left_cm'),
    ('Muslo der. (cm)', 'thigh_right_cm'),
)
POSES = {'front': 'Frente', 'side': 'Perfil', 'back': 'Espalda', 'other': 'Otra'}
INDEX = '_TEAM_FJZ'


def render(athlete_id, month, measurement, photos, existing=None):
    book = load_workbook(BytesIO(existing)) if existing else Workbook()
    if existing:
        if INDEX not in book or book[INDEX]['A1'].value != athlete_id:
            raise ValueError('La planilla no pertenece a esta ficha')
    else:
        index = book.active
        index.title = INDEX
        index['A1'] = athlete_id
        index.sheet_state = 'hidden'
    key = month.strftime('%Y-%m')
    if key in book:
        position = book.index(book[key])
        book.remove(book[key])
        sheet = book.create_sheet(key, position)
    else:
        sheet = book.create_sheet(key)
    sheet.append(['TEAM FJZ · Check-in mensual'])
    sheet['A1'].font = Font(bold=True)
    sheet.append(['Fecha', measurement['measured_on']])
    sheet.append([])
    for label, field in MEASUREMENTS:
        sheet.append([label, measurement.get(field)])
    sheet.append(['Observaciones', measurement.get('notes')])
    sheet.cell(sheet.max_row, 2).data_type = 's'  # Notes are data even if they start with "=".
    for column in 'ABCD':
        sheet.column_dimensions[column].width = 33
    for column, (pose, content) in enumerate(photos, 1):
        cell = sheet.cell(15, column, POSES[pose])
        with Image.open(BytesIO(content)) as source:
            photo = ImageOps.exif_transpose(source)
            photo.thumbnail((215, 305))
            buffer = BytesIO()
            photo.convert('RGB').save(buffer, 'JPEG', quality=90)
        buffer.seek(0)
        sheet.add_image(SpreadsheetImage(buffer), sheet.cell(16, column).coordinate)
    book.active = sheet
    output = BytesIO()
    book.save(output)
    return output.getvalue()
