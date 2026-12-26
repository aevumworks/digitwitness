-- Bounded reference statement for a single known row in a trigger-free demo.
-- Bind :delta as an exact signed INTEGER, not a JavaScript Number or decimal text.
UPDATE t
SET v = v + :delta
WHERE id = 1
  AND typeof(v) = 'integer'
  AND typeof(:delta) = 'integer'
  AND CASE
      WHEN :delta > 0 THEN v <= 9223372036854775807 - :delta
      WHEN :delta < 0 THEN v >= -9223372036854775808 - :delta
      ELSE 1
  END
RETURNING v AS value, typeof(v) AS storage;
