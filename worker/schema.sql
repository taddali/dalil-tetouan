-- عدّاد النقرات: صف واحد لكل نقرة، بلا أي معطى شخصي.
-- لا عنوان IP، لا كوكيز، لا معرّف زائر. اليوم فقط (bucket) لحساب الأرقام الشهرية.
CREATE TABLE IF NOT EXISTS hits (
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  b      TEXT NOT NULL,            -- معرّف النشاط (slug)
  t      TEXT NOT NULL,            -- نوع النقرة: call | wa | map
  day    TEXT NOT NULL,            -- YYYY-MM-DD (توقيت المغرب)
  CHECK (t IN ('call','wa','map'))
);
CREATE INDEX IF NOT EXISTS idx_hits_b_day ON hits (b, day);
