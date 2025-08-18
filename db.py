import asyncpg
import os

DATABASE_URL = os.getenv("DATABASE_URL")

async def create_tables():
    conn = await asyncpg.connect(DATABASE_URL)
    await conn.execute("""
    CREATE TABLE IF NOT EXISTS clients (
        id SERIAL PRIMARY KEY,
        user_id BIGINT UNIQUE,
        full_name TEXT,
        phone TEXT,
        city TEXT,
        neighborhood TEXT
    )
    """)
    await conn.execute("""
    CREATE TABLE IF NOT EXISTS captains (
        id SERIAL PRIMARY KEY,
        user_id BIGINT UNIQUE,
        full_name TEXT,
        phone TEXT,
        city TEXT,
        neighborhoods TEXT[],
        car_type TEXT,
        plate_number TEXT,
        username TEXT
    )
    """)
    await conn.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        id SERIAL PRIMARY KEY,
        client_id BIGINT,
        captain_id BIGINT,
        city TEXT,
        neighborhood TEXT,
        status TEXT
    )
    """)
    await conn.close()

async def add_client(user_id, full_name, phone, city, neighborhood):
    conn = await asyncpg.connect(DATABASE_URL)
    await conn.execute("""
    INSERT INTO clients (user_id, full_name, phone, city, neighborhood)
    VALUES ($1, $2, $3, $4, $5)
    ON CONFLICT (user_id) DO UPDATE SET
        full_name = EXCLUDED.full_name,
        phone = EXCLUDED.phone,
        city = EXCLUDED.city,
        neighborhood = EXCLUDED.neighborhood
    """, user_id, full_name, phone, city, neighborhood)
    await conn.close()

async def add_captain(user_id, full_name, phone, city, neighborhoods, car_type, plate_number, username):
    conn = await asyncpg.connect(DATABASE_URL)
    await conn.execute("""
    INSERT INTO captains (user_id, full_name, phone, city, neighborhoods, car_type, plate_number, username)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    ON CONFLICT (user_id) DO UPDATE SET
        full_name = EXCLUDED.full_name,
        phone = EXCLUDED.phone,
        city = EXCLUDED.city,
        neighborhoods = EXCLUDED.neighborhoods,
        car_type = EXCLUDED.car_type,
        plate_number = EXCLUDED.plate_number,
        username = EXCLUDED.username
    """, user_id, full_name, phone, city, neighborhoods, car_type, plate_number, username)
    await conn.close()
