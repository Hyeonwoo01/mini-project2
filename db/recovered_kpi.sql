-- 2026-07-15 dashboard results transcribed from dashboard_02_tab1_market_table.png.
-- These are the published values at the precision shown in the table.
CREATE TABLE recovered_kpi (
    dong_name TEXT PRIMARY KEY,
    living_pop_2030 REAL NOT NULL,
    resident_pop_2030 INTEGER NOT NULL CHECK (resident_pop_2030 > 0),
    cafe_count INTEGER NOT NULL CHECK (cafe_count > 0)
);

INSERT INTO recovered_kpi
    (dong_name, living_pop_2030, resident_pop_2030, cafe_count)
VALUES
    ('반포본동', 44708.2846, 40, 12),
    ('북아현동', 575954.0612, 4563, 32),
    ('화곡제8동', 672276.6337, 6571, 46),
    ('명동', 480202.4068, 605, 290),
    ('개포1동', 104852.0419, 5074, 2),
    ('소공동', 302462.3969, 623, 188),
    ('성수2가제3동', 621812.9753, 3123, 180),
    ('회현동', 285451.8415, 882, 163),
    ('행당제1동', 402150.4418, 5077, 65),
    ('삼성1동', 472079.7823, 3254, 144);
