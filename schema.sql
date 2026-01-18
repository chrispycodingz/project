CREATE TABLE users (
id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
username TEXT NOT NULL,
hash TEXT NOT NULL
);
CREATE TABLE sqlite_sequence(name,seq);
CREATE TABLE collection (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    price NUMERIC NOT NULL,
    image TEXT NOT NULL,
    set_name TEXT NOT NULL, pop_report INTEGER DEFAULT 0, graded_target_price REAL,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
CREATE INDEX idx_user_cards ON collection (user_id);
CREATE INDEX idx_user_collection ON collection (user_id, id, name, graded_target_price);
