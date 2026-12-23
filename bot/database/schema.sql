CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, username TEXT, first_name TEXT NOT NULL, full_name TEXT, phone TEXT,
 is_blocked INTEGER DEFAULT 0, is_reachable INTEGER DEFAULT 1, reminders_enabled INTEGER DEFAULT 1,
 created_at INTEGER DEFAULT(unixepoch()), updated_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS barbers(
 id INTEGER PRIMARY KEY, telegram_id INTEGER UNIQUE, name TEXT NOT NULL, description TEXT DEFAULT '',
 is_active INTEGER DEFAULT 1, created_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS services(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT DEFAULT '', price_cents INTEGER CHECK(price_cents>=0),
 duration_minutes INTEGER CHECK(duration_minutes>0), is_active INTEGER DEFAULT 1, created_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS barber_services(
 barber_id INTEGER REFERENCES barbers, service_id INTEGER REFERENCES services, PRIMARY KEY(barber_id,service_id));
CREATE TABLE IF NOT EXISTS working_hours(
 barber_id INTEGER REFERENCES barbers,weekday INTEGER CHECK(weekday BETWEEN 0 AND 6),
 start_time TEXT,end_time TEXT,is_working INTEGER DEFAULT 1, PRIMARY KEY(barber_id,weekday));
CREATE TABLE IF NOT EXISTS breaks(
 barber_id INTEGER REFERENCES barbers, weekday INTEGER,start_time TEXT,end_time TEXT,
 PRIMARY KEY(barber_id,weekday,start_time));
CREATE TABLE IF NOT EXISTS blocked_slots(
 id INTEGER PRIMARY KEY,barber_id INTEGER REFERENCES barbers,start_at INTEGER,end_at INTEGER,
 reason TEXT,created_by INTEGER,created_at INTEGER DEFAULT(unixepoch()),CHECK(start_at<end_at));
CREATE TABLE IF NOT EXISTS bookings(
 id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users,barber_id INTEGER NOT NULL REFERENCES barbers,
 service_id INTEGER NOT NULL REFERENCES services,service_name TEXT,barber_name TEXT,client_name TEXT,
 client_phone TEXT,comment TEXT,start_at INTEGER NOT NULL,end_at INTEGER NOT NULL,buffer_minutes INTEGER,
 price_cents INTEGER,status TEXT CHECK(status IN ('pending','confirmed','completed','declined','cancelled','no_show')),
 attendance_confirmed INTEGER DEFAULT 0,created_by INTEGER,created_at INTEGER DEFAULT(unixepoch()),
 updated_at INTEGER DEFAULT(unixepoch()), revision INTEGER DEFAULT 0,CHECK(start_at<end_at));
CREATE INDEX IF NOT EXISTS calendar_idx ON bookings(barber_id,start_at,status);
CREATE INDEX IF NOT EXISTS client_idx ON bookings(user_id,start_at);
CREATE TABLE IF NOT EXISTS notifications(
 id INTEGER PRIMARY KEY,booking_id INTEGER REFERENCES bookings,recipient_id INTEGER,type TEXT,
 scheduled_at INTEGER,sent_at INTEGER,status TEXT DEFAULT 'waiting',attempts INTEGER DEFAULT 0,
 revision INTEGER, UNIQUE(booking_id,recipient_id,type,revision));
CREATE INDEX IF NOT EXISTS due_idx ON notifications(status,scheduled_at);
CREATE TABLE IF NOT EXISTS waitlist(
 id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users,service_id INTEGER REFERENCES services,
 barber_id INTEGER REFERENCES barbers,requested_date TEXT,status TEXT DEFAULT 'waiting',created_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS reviews(
 id INTEGER PRIMARY KEY,booking_id INTEGER UNIQUE REFERENCES bookings,user_id INTEGER REFERENCES users,
 barber_id INTEGER REFERENCES barbers,rating INTEGER CHECK(rating BETWEEN 1 AND 5),comment TEXT,
 created_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS broadcasts(
 id INTEGER PRIMARY KEY,admin_id INTEGER,text TEXT,photo_id TEXT,status TEXT,delivered INTEGER DEFAULT 0,
 skipped INTEGER DEFAULT 0,failed INTEGER DEFAULT 0,created_at INTEGER DEFAULT(unixepoch()));
CREATE TABLE IF NOT EXISTS fsm_storage(
 storage_key TEXT PRIMARY KEY,state TEXT,data TEXT DEFAULT '{}',updated_at INTEGER DEFAULT(unixepoch()));
