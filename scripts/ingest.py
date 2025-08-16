#!/usr/bin/env python3

import sqlite3
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

import requests
from loguru import logger

from consts import DATABASE_URL_PATH, NYTIMES_RSS_URL


class NYTimesIngester:    
    def __init__(self, db_path: str = DATABASE_URL_PATH):
        self.db_path = db_path
        self.rss_url = NYTIMES_RSS_URL

    def fetch_rss_feed(self) -> str:
        """Fetch RSS feed content from NY Times."""
        try:
            response = requests.get(self.rss_url, timeout=30)
            response.raise_for_status()
            content = response.text
            logger.info(f"Successfully fetched RSS feed ({len(content)} bytes)")
            return content
        except requests.RequestException as e:
            logger.error(f"Failed to fetch RSS feed: {e}")
            raise


    def parse_rss_content(self, content: str) -> List[Dict]:
        try:
            root = ET.fromstring(content)
            
            items = root.findall('.//item')
            articles = []
            
            for i, item in enumerate(items):
                article_data = {
                    'feed_position': i + 1,
                    'url': self._get_text(item, 'link'),
                    'title': self._get_text(item, 'title'),
                    'description': self._get_text(item, 'description'),
                    'author': self._get_text(item, '{http://purl.org/dc/elements/1.1/}creator'),
                    'pub_date': self._get_text(item, 'pubDate'),
                    'guid': self._get_text(item, 'guid'),
                    'categories': self._extract_categories(item),
                    'media': self._extract_media_content(item)
                }
                
                if article_data['url']:  # Only include articles with URLs
                    articles.append(article_data)
            
            logger.info(f"Parsed {len(articles)} articles from RSS feed")
            return articles
            
        except ET.ParseError as e:
            logger.error(f"Failed to parse RSS XML: {e}")
            raise


    def _get_text(self, element: ET.Element, path: str) -> Optional[str]:
        """Safely extract text content from XML element."""
        found = element.find(path)
        return found.text.strip() if found is not None and found.text else None


    def _extract_categories(self, item: ET.Element) -> List[Dict]:
        """Extract category information from item."""
        categories = []
        for category in item.findall('category'):
            cat_data = {
                'text': category.text.strip() if category.text else '',
                'domain': category.get('domain', '')
            }
            if cat_data['text']:
                categories.append(cat_data)
        return categories


    def _extract_media_content(self, item: ET.Element) -> Dict:
        """Extract media content information."""
        media_ns = '{http://search.yahoo.com/mrss/}'
        
        media_content = item.find(f'{media_ns}content')
        media_credit = item.find(f'{media_ns}credit')
        media_desc = item.find(f'{media_ns}description')
        
        return {
            'url': media_content.get('url') if media_content is not None else None,
            'width': media_content.get('width') if media_content is not None else None,
            'height': media_content.get('height') if media_content is not None else None,
            'credit': media_credit.text.strip() if media_credit is not None and media_credit.text else None,
            'description': media_desc.text.strip() if media_desc is not None and media_desc.text else None
        }


    def save_articles_to_db(self, articles: List[Dict]) -> None:
        connection = sqlite3.connect(self.db_path)
        cursor = connection.cursor()
        
        try:
            articles_added = 0
            feeds_added = 0
            categories_added = 0
            
            for article in articles:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO articles (
                        url,
                        title,
                        description,
                        author,
                        pub_date,
                        guid, 
                        image_url,
                        image_credit,
                        image_description
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        article['url'],
                        article['title'],
                        article['description'],
                        article['author'],
                        article['pub_date'],
                        article['guid'],
                        article['media']['url'],
                        article['media']['credit'],
                        article['media']['description']
                    )
                )
                
                if cursor.rowcount > 0:
                    articles_added += 1
                
                cursor.execute(
                    """
                    INSERT INTO feeds (
                        url,
                        feed_position
                    )
                    VALUES (?, ?)
                    """,
                    (article['url'], article['feed_position'])
                )
                feeds_added += 1
                
                for category in article['categories']:
                    cursor.execute(
                        """
                        INSERT INTO categories (
                            article_url,
                            category_text,
                            category_domain
                        )
                        VALUES (?, ?, ?)
                        """,
                        (
                            article['url'],
                            category['text'],
                            category['domain']
                        )
                    )
                    categories_added += 1
            
            connection.commit()
            logger.info(
                f"Database updated: {articles_added} new articles, "
                f"{feeds_added} feed entries, {categories_added} categories"
            )
            
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            connection.rollback()
            raise
        finally:
            connection.close()


    def ingest_once(self) -> None:
        try:
            logger.info("Starting RSS feed ingestion")
            
            rss_content = self.fetch_rss_feed()
            articles = self.parse_rss_content(rss_content)
            
            self.save_articles_to_db(articles)
            
            logger.info("RSS feed ingestion completed successfully")
            
        except Exception as e:
            logger.error(f"Ingestion failed: {e}")
            raise


def main():
    logger.info("New York Times RSS ingester starting...")
    
    try:
        ingester = NYTimesIngester()
        ingester.ingest_once()
        logger.info("Ingestion completed successfully")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
    import sys
    sys.exit(asyncio.run(main()))