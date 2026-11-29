"""Export pending monthly check-ins to a dedicated workbook per athlete."""
import hashlib
import os
from urllib.parse import quote

import psycopg
import requests

from workbook import render

SUPABASE = 'https://ztopsjzvxuvfsrqdhtvz.supabase.co'
DRIVE = 'https://www.googleapis.com/drive/v3/files/'
XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def checked(response):
    if not response.ok:
        # Response metadata can include student paths and credentials.
        raise RuntimeError(f'Request failed with HTTP {response.status_code}')
    return response


def run():
    access = checked(requests.post('https://oauth2.googleapis.com/token', timeout=20, data={
        'client_id': os.environ['FJZ_DRIVE_CLIENT_ID'],
        'client_secret': os.environ['FJZ_DRIVE_CLIENT_SECRET'],
        'refresh_token': os.environ['FJZ_DRIVE_REFRESH_TOKEN'],
        'grant_type': 'refresh_token',
    })).json()['access_token']
    drive = requests.Session()
    drive.headers['Authorization'] = f'Bearer {access}'
    storage = {'Authorization': 'Bearer ' + os.environ['FJZ_STAGING_STORAGE_TOKEN']}
    with psycopg.connect(os.environ['FJZ_STAGING_DATABASE_URL']) as db:
        if db.info.host != 'db.ztopsjzvxuvfsrqdhtvz.supabase.co':
            raise RuntimeError('Database must be TEAM FJZ staging')
        candidates = db.execute('''
          select d.athlete_id from public.monthly_backup_destinations d
          where exists (select from public.monthly_backups b
            where b.athlete_id=d.athlete_id and b.exported_revision<b.revision)
          order by d.athlete_id
        ''').fetchall()
        db.commit()
        for (athlete,) in candidates:
            try:
                with db.transaction():
                    export(db, drive, storage, athlete)
            except (ValueError, RuntimeError, requests.RequestException, psycopg.Error) as error:
                print('Backup remains pending:', type(error).__name__, flush=True)


def export(db, drive, storage_headers, athlete):
    destination = db.execute('''
      select folder_id,file_id from public.monthly_backup_destinations
      where athlete_id=%s for update skip locked
    ''', (athlete,)).fetchone()
    if not destination:
        return
    folder, file_id = destination
    file_id = quote(file_id, safe='')
    meta = checked(drive.get(DRIVE+file_id, params={
        'fields': 'id,parents,trashed,mimeType,version',
    }, timeout=20)).json()
    if meta.get('trashed') or meta.get('parents') != [folder] or meta.get('mimeType') != XLSX:
        raise ValueError('Destination no longer matches the registered workbook')
    pending = db.execute('''
      select month,measurement,photos,revision from public.monthly_backups
      where athlete_id=%s and exported_revision<revision order by month for update
    ''', (athlete,)).fetchall()
    if not pending:
        return
    content = checked(drive.get(DRIVE+file_id, params={'alt': 'media'}, timeout=45)).content
    for month, measurement, photos, revision in pending:
        images = []
        for photo in photos:
            path = photo['storage_path']
            if not path.startswith(f'{athlete}/'):
                raise ValueError('Photo belongs to another athlete')
            response = checked(requests.get(
                SUPABASE+'/storage/v1/object/authenticated/progress-photos/'+quote(path),
                headers=storage_headers, timeout=30))
            images.append((photo['pose'], response.content))
        content = render(str(athlete), month, measurement, images, existing=content)
    latest = checked(drive.get(DRIVE+file_id, params={'fields': 'version,parents'}, timeout=20)).json()
    if latest.get('version') != meta.get('version') or latest.get('parents') != [folder]:
        raise ValueError('The workbook changed while preparing the export')
    checked(drive.patch('https://www.googleapis.com/upload/drive/v3/files/'+file_id,
                        params={'uploadType': 'media'}, data=content,
                        headers={'Content-Type': XLSX}, timeout=90))
    persisted = checked(drive.get(DRIVE+file_id, params={'fields': 'md5Checksum'}, timeout=20)).json()
    if persisted.get('md5Checksum') != hashlib.md5(content, usedforsecurity=False).hexdigest():
        raise RuntimeError('Drive did not confirm the expected workbook bytes')
    for month, _, _, revision in pending:
        db.execute('''update public.monthly_backups set exported_revision=%s
          where athlete_id=%s and month=%s and revision=%s''', (revision, athlete, month, revision))


if __name__ == '__main__':
    run()
