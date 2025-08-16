#!/usr/bin/env python3

from datetime import datetime, timedelta, timezone
import os
import random
import sqlite3
from typing import Optional, Tuple
from urllib.parse import urlparse

from loguru import logger
from PIL import Image, ImageDraw, ImageFont
import requests

from consts import DATABASE_URL_PATH


class ImageProcessor:
    def __init__(self, db_path: str = DATABASE_URL_PATH):
        self.db_path = db_path
        self.target_size = (400, 300)
        self.temp_dir = "./temp"


    def get_recent_article_with_image(self) -> Optional[Tuple[str, str, str, str]]:
        connection = sqlite3.connect(self.db_path)
        cursor = connection.cursor()
        
        try:
            one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=6)
            cursor.execute(
                """
                SELECT
                    url,
                    image_url,
                    title,
                    author
                FROM articles 
                WHERE
                    created_at >= ? AND
                    image_url IS NOT NULL
                """,
                (one_hour_ago.strftime('%Y-%m-%d %H:%M:%S'),)
            )
            articles = cursor.fetchall()
            
            if not articles:
                logger.warning("No articles with images found in the last hour")
                return None

            selected = random.choice(articles)
            article_url, image_url, title, author = selected

            logger.info(f"Selected article: '{title[:50]}...' with image: {image_url}")
            return article_url, image_url, title, author
            
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return None
        finally:
            connection.close()


    def download_image(self, image_url: str) -> Optional[str]:
        try:
            response = requests.get(image_url, timeout=30, stream=True)
            response.raise_for_status()
            
            parsed_url = urlparse(image_url)
            url_ext = os.path.splitext(parsed_url.path)[1].lower()
            
            content_type = response.headers.get('content-type', '')
            if 'jpeg' in content_type or url_ext == '.jpg':
                ext = '.jpg'
            elif 'png' in content_type or url_ext == '.png':
                ext = '.png'
            else:
                ext = '.jpg'

            raw_path = os.path.join(self.temp_dir, f"raw{ext}")

            with open(raw_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Downloaded raw image to {raw_path}")
            return raw_path
            
        except requests.RequestException as e:
            logger.error(f"Failed to download image: {e}")
            return None
        except OSError as e:
            logger.error(f"Failed to save image: {e}")
            return None


    def resize_cover_style(self, image: Image.Image) -> Image.Image:
        original_width, original_height = image.size
        target_width, target_height = self.target_size
        
        scale_width = target_width / original_width
        scale_height = target_height / original_height
        
        scale = max(scale_width, scale_height)
        
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        left = (new_width - target_width) // 2
        top = (new_height - target_height) // 2
        right = left + target_width
        bottom = top + target_height
        
        cropped = resized.crop((left, top, right, bottom))
        
        logger.info(f"Resized from {image.size} to {cropped.size} using cover style")
        return cropped


    def wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
        """Wrap text to fit within max_width."""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = f"{current_line} {word}".strip()
            bbox = font.getbbox(test_line)
            line_width = bbox[2] - bbox[0]
            
            if line_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return lines
    
    def add_text_overlay(self, image: Image.Image, title: str, author: str) -> Image.Image:
        """Add title and byline text overlay with white background."""
        # Load font
        font_path = "./fonts/DepartureMono-Regular.otf"
        font_size = 13
        font = ImageFont.truetype(font_path, font_size)
        
        # Prepare text
        title_text = title
        byline_text = f"by {author}" if author else ""
        
        # Create drawing context for measuring text
        draw = ImageDraw.Draw(image)
        
        # Set max width for text (leave some margin from image edges)
        max_text_width = self.target_size[0] - 40  # 20px margin on each side
        
        # Wrap title text
        title_lines = self.wrap_text(title_text, font, max_text_width)
        
        # Wrap byline text if it exists
        byline_lines = self.wrap_text(byline_text, font, max_text_width) if byline_text else []
        
        # Calculate line height
        line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]  # Use "Ag" for height reference
        line_spacing = 2
        
        # Calculate total text dimensions
        all_lines = title_lines + byline_lines
        max_line_width = 0
        for line in all_lines:
            bbox = font.getbbox(line)
            line_width = bbox[2] - bbox[0]
            max_line_width = max(max_line_width, line_width)
        
        total_height = (len(title_lines) + len(byline_lines)) * line_height + (len(title_lines) + len(byline_lines) - 1) * line_spacing
        if title_lines and byline_lines:
            total_height += 5  # Extra spacing between title and byline
        
        # Add padding
        padding = 4
        bar_width = self.target_size[0]
        bar_height = total_height + (padding * 2)
        
        # Draw white background bar
        bar_x = 0
        bar_y = 0
        draw.rectangle(
            [(bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height)],
            fill='white'
        )
        
        # Draw title lines in black
        current_y = bar_y + padding
        for line in title_lines:
            draw.text((bar_x + padding, current_y), line, fill='black', font=font)
            current_y += line_height + line_spacing
        
        # Add extra spacing before byline
        if title_lines and byline_lines:
            current_y += 3
        
        # Draw byline lines in gray
        for line in byline_lines:
            draw.text((bar_x + padding, current_y), line, fill='gray', font=font)
            current_y += line_height + line_spacing
        
        logger.info(f"Added text overlay: {len(title_lines)} title lines, {len(byline_lines)} byline lines")
        return image


    def convert_to_one_bit(self, image: Image.Image) -> Image.Image:
        grayscale = image.convert('L')
        one_bit = grayscale.convert('1', dither=Image.Dither.FLOYDSTEINBERG)
        return one_bit


    def process_image(self) -> bool:
        try:
            article_data = self.get_recent_article_with_image()
            if not article_data:
                return False
            
            article_url, image_url, title, author = article_data
            
            raw_path = self.download_image(image_url)
            if not raw_path:
                return False
            
            with Image.open(raw_path) as img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                resized = self.resize_cover_style(img)
                with_text = self.add_text_overlay(resized, title, author)
                one_bit = self.convert_to_one_bit(with_text)
                
                processed_path = os.path.join(self.temp_dir, "processed.png")
                one_bit.save(processed_path, "PNG")

                logger.info(f"Processing complete: {article_url}")
                return True
                
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            return False


def main():
    logger.info("Starting image processing...")
    
    processor = ImageProcessor()
    success = processor.process_image()
    
    if success:
        logger.info("Image processing completed successfully")
        return 0
    else:
        logger.error("Image processing failed")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())