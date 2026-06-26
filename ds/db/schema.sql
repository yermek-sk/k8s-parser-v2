-- 1. Создаем таблицу, если ее вообще нет
CREATE TABLE IF NOT EXISTS ads (
    id SERIAL PRIMARY KEY,
    title TEXT,
    price INTEGER,
    link TEXT UNIQUE,
    pub_date TEXT
);
