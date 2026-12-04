-- The affiliate/creator program page was removed from the app; drop its launch
-- announcement so the landing page no longer links to a missing route.
DELETE FROM "announcements"
WHERE "href" LIKE '/affiliate%' OR "href" LIKE '/settings/creator-program%';
