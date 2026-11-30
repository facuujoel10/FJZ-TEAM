-- Pause Drive export requests from cached staging clients.
-- Existing monthly backup rows and destinations are retained.
revoke execute on function public.finalize_monthly_backup(uuid,date) from authenticated;
