-- Auto Edit (beta): the per-task Auto Edit request (AutoEditSettings.to_json()).
-- NULL = off. Gated by AUTO_EDIT_BETA; rows written with it are honoured only on deployments that enable it.
-- Undo: ALTER TABLE tasks DROP COLUMN auto_edit;

ALTER TABLE tasks ADD COLUMN IF NOT EXISTS auto_edit JSONB;
