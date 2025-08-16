#!/usr/bin/env python3

from datetime import datetime
import os
import sqlite3
import sys

from loguru import logger

from consts import DATABASE_URL_PATH


def create_database(db_path: str = DATABASE_URL_PATH) -> None:
    if os.path.exists(db_path):
        logger.info(f"Removing existing database: {db_path}")
        os.remove(db_path)
    
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    
    try:
        logger.info("Creating articles table...")
        cursor.execute("""
            CREATE TABLE articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                description TEXT,
                author TEXT,
                pub_date TEXT,
                guid TEXT,
                image_url TEXT,
                image_credit TEXT,
                image_description TEXT,
                created_at TIMESTAMP DEFAULT (datetime('now', 'utc'))
            )
        """)
        logger.info("Creating indices for articles...")
        cursor.execute("CREATE UNIQUE INDEX idx_articles_url ON articles (url)")
        cursor.execute("CREATE INDEX idx_articles_pub_date ON articles (pub_date)")

        logger.info("Creating feeds table...")
        cursor.execute("""
            CREATE TABLE feeds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                feed_position INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT (datetime('now', 'utc')),
                FOREIGN KEY (url) REFERENCES articles (url) ON DELETE CASCADE
            )
        """)

        logger.info("Creating indicies for feeds...")
        cursor.execute("CREATE INDEX idx_feeds_url ON feeds (url)")
        cursor.execute("CREATE INDEX idx_feeds_created_at ON feeds (created_at)")
        cursor.execute("CREATE INDEX idx_feeds_position ON feeds (feed_position)")
        
        logger.info("Creating categories table...")
        cursor.execute("""
            CREATE TABLE categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_url TEXT NOT NULL,
                category_text TEXT NOT NULL,
                category_domain TEXT,
                created_at TIMESTAMP DEFAULT (datetime('now', 'utc')),
                FOREIGN KEY (article_url) REFERENCES articles (url) ON DELETE CASCADE
            )
        """)

        logger.info("Creating indices for categories...")
        cursor.execute("CREATE INDEX idx_categories_article_url ON categories (article_url)")
        cursor.execute("CREATE INDEX idx_categories_domain ON categories (category_domain)")

        connection.commit()
        logger.info(f"Database created successfully at path '{db_path}'.")
        
    except sqlite3.Error as e:
        logger.error(f"Error creating database: {e}")
        sys.exit(1)
    
    finally:
        connection.close()


if __name__ == "__main__":
     create_database(DATABASE_URL_PATH)