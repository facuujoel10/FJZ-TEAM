"""Export pending monthly check-ins to a dedicated workbook per athlete."""
import argparse
import hashlib
import os
import re
from urllib.parse import quote

import psycopg
from psycopg.conninfo import conninfo_to_dict
import requests

from workbook import render

SUPABASE = 'https://ztopsjzvxuvfsrqdhtvz.supabase.co'
DRIVE = 'https://www.googleapis.com/drive/v3/files/'
XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
STAGING_REF = 'ztopsjzvxuvfsrqdhtvz'
QA_ATHLETE = '127f4919-1f6b-4776-8c25-558cbfade332'
QA_DESTINATION = ('1Uv2A6Q1ak5UhDcP8uKUU3_wimh9E37mQ', '1MWaOMLk4PgeZWdLgnRSYasXecV32WJWX')


def staging_connection(dsn):
    config = conninfo_to_dict(dsn)
    host = config.get('host', '')
    direct = host == f'db.{STAGING_REF}.supabase.co'
    pooler = (re.fullmatch(r'aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com', host)
              and config.get('user', '').endswith('.'+STAGING_REF))
    if not (direct or pooler) or config.get('port', '5432') != '5432' or config.get('hostaddr'):
        raise ValueError('Connection must target TEAM FJZ staging on port 5432')
    return config



def checked(response):
    if not response.ok:
        # Response metadata can include student paths and credentials.
        raise RuntimeError(f'Request failed with HTTP {response.status_code}')
    return response


def run(qa_only=False):
    access = checked(requests.post('https://oauth2.googleapis.com/token', timeout=20, data={
        'client_id': os.environ['FJZ_DRIVE_CLIENT_ID'],
        'client_secret': os.environ['FJZ_DRIVE_CLIENT_SECRET'],
        'refresh_token': os.environ['FJZ_DRIVE_REFRESH_TOKEN'],
        'grant_type': 'refresh_token',
    })).json()['access_token']
    drive = requests.Session()
    drive.headers['Authorization'] = f'Bearer {access}'
    storage_token = os.environ.get('FJZ_STAGING_STORAGE_TOKEN')
    storage = {'Authorization': 'Bearer ' + storage_token} if storage_token else None
    connection = staging_connection(os.environ['FJZ_STAGING_DATABASE_URL'])
    with psycopg.connect(**(connection | {'sslmode': 'verify-full', 'sslrootcert': 'system', 'connect_timeout': 20})) as db:
        if qa_only:
            with db.transaction():
                if not export(db, drive, storage, QA_ATHLETE, QA_DESTINATION):
                    raise RuntimeError('No pending QA check-in was exported')
            print('PASS: monthly check-in persisted in the QA workbook')
            return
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


def export(db, drive, storage_headers, athlete, expected_destination=None):
    destination = db.execute('''
      select folder_id,file_id from public.monthly_backup_destinations
      where athlete_id=%s for update skip locked
    ''', (athlete,)).fetchone()
    if not destination:
        return
    if expected_destination is not None and destination != expected_destination:
        raise ValueError('QA workbook destination changed')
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
            if not storage_headers:
                raise RuntimeError('Storage authorization is required for this check-in')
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

    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--qa-only', action='store_true')
    try:
        run(parser.parse_args().qa_only)
    except (KeyError, ValueError, RuntimeError, requests.RequestException, psycopg.Error) as error:
        if isinstance(error, (KeyError, RuntimeError)):
            raise SystemExit(str(error)) from None
        raise SystemExit(f'Monthly backup failed: {type(error).__name__}') from None
