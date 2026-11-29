-- Replacement and deletion detach the photo row before removing its old file.
create policy progress_photos_delete_detached
on storage.objects for delete to authenticated
using (
  bucket_id = 'progress-photos'
  and exists (
    select 1 from public.athletes a
    where a.id::text = (storage.foldername(objects.name))[1]
      and (a.user_id = (select auth.uid()) or a.coach_id = (select auth.uid()))
  )
  and not exists (
    select 1 from public.progress_photos p where p.storage_path = objects.name
  )
);
