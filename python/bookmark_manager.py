#!/usr/bin/env python3
"""
Bookmark Manager Tool

A tool to clean up and organize browser bookmarks by:
- Detecting and removing duplicates
- Organizing bookmarks into logical folders
- Cleaning up empty folders
- Providing statistics and analysis

Supports Chrome and Firefox bookmarks.
"""

import json
import os
import shutil
import argparse
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import re


@dataclass
class Bookmark:
    """Represents a bookmark with its metadata."""
    name: str
    url: str
    date_added: str
    folder_path: str
    id: str = ""
    
    def __hash__(self):
        """Create hash based on URL for duplicate detection."""
        return hash(self.url.lower().strip())
    
    def __eq__(self, other):
        """Compare bookmarks by URL."""
        if not isinstance(other, Bookmark):
            return False
        return self.url.lower().strip() == other.url.lower().strip()


class BookmarkManager:
    """Main class for managing bookmarks."""
    
    def __init__(self):
        self.bookmarks: List[Bookmark] = []
        self.duplicates: List[Tuple[Bookmark, Bookmark]] = []
        self.folder_stats: Dict[str, int] = {}
        
    def find_browser_bookmarks(self) -> Dict[str, str]:
        """Find bookmark files for different browsers."""
        bookmark_paths = {}
        
        # Chrome/Chromium paths
        chrome_paths = [
            "~/.config/google-chrome/Default/Bookmarks",
            "~/.config/chromium/Default/Bookmarks",
            "~/Library/Application Support/Google/Chrome/Default/Bookmarks",  # macOS
        ]
        
        # Firefox paths
        firefox_paths = [
            "~/.mozilla/firefox/*/places.sqlite",
            "~/Library/Application Support/Firefox/Profiles/*/places.sqlite",  # macOS
        ]
        
        for path in chrome_paths:
            expanded_path = Path(path).expanduser()
            if expanded_path.exists():
                bookmark_paths["chrome"] = str(expanded_path)
                break
        
        # For Firefox, we'll look for the most recent profile
        for path_pattern in firefox_paths:
            import glob
            matches = glob.glob(Path(path_pattern).expanduser().as_posix())
            if matches:
                # Get the most recently modified
                latest = max(matches, key=os.path.getmtime)
                bookmark_paths["firefox"] = latest
                break
        
        return bookmark_paths
    
    def load_chrome_bookmarks(self, file_path: str) -> List[Bookmark]:
        """Load bookmarks from Chrome's JSON format."""
        bookmarks = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            def extract_bookmarks(node, folder_path=""):
                if node.get('type') == 'url':
                    bookmark = Bookmark(
                        name=node.get('name', ''),
                        url=node.get('url', ''),
                        date_added=node.get('date_added', ''),
                        folder_path=folder_path,
                        id=node.get('id', '')
                    )
                    bookmarks.append(bookmark)
                elif node.get('type') == 'folder':
                    current_folder = f"{folder_path}/{node.get('name', '')}" if folder_path else node.get('name', '')
                    for child in node.get('children', []):
                        extract_bookmarks(child, current_folder)
            
            # Extract from bookmark bar, other bookmarks, and synced bookmarks
            roots = data.get('roots', {})
            for root_name, root_data in roots.items():
                if isinstance(root_data, dict) and 'children' in root_data:
                    for child in root_data['children']:
                        extract_bookmarks(child, root_name)
            
        except Exception as e:
            print(f"Error loading Chrome bookmarks: {e}")
        
        return bookmarks
    
    def load_firefox_bookmarks(self, file_path: str) -> List[Bookmark]:
        """Load bookmarks from Firefox's SQLite database."""
        bookmarks = []
        
        try:
            import sqlite3
            
            # Create a temporary copy to avoid locking issues
            temp_path = f"{file_path}.temp"
            shutil.copy2(file_path, temp_path)
            
            conn = sqlite3.connect(temp_path)
            cursor = conn.cursor()
            
            # Query to get bookmarks with folder information
            query = """
            SELECT 
                b.title,
                b.url,
                datetime(b.dateAdded/1000000, 'unixepoch') as date_added,
                f.title as folder_name,
                b.id
            FROM moz_bookmarks b
            JOIN moz_places p ON b.fk = p.id
            LEFT JOIN moz_bookmarks f ON b.parent = f.id
            WHERE b.type = 1 AND p.url IS NOT NULL
            ORDER BY b.dateAdded DESC
            """
            
            cursor.execute(query)
            rows = cursor.fetchall()
            
            for row in rows:
                bookmark = Bookmark(
                    name=row[0] or '',
                    url=row[1] or '',
                    date_added=row[2] or '',
                    folder_path=row[3] or 'Unfiled',
                    id=str(row[4]) if row[4] else ''
                )
                bookmarks.append(bookmark)
            
            conn.close()
            os.remove(temp_path)
            
        except Exception as e:
            print(f"Error loading Firefox bookmarks: {e}")
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
        
        return bookmarks
    
    def find_duplicates(self) -> List[Tuple[Bookmark, Bookmark]]:
        """Find duplicate bookmarks based on URL."""
        seen = {}
        duplicates = []
        
        for bookmark in self.bookmarks:
            url_key = bookmark.url.lower().strip()
            if url_key in seen:
                duplicates.append((seen[url_key], bookmark))
            else:
                seen[url_key] = bookmark
        
        self.duplicates = duplicates
        return duplicates
    
    def analyze_folders(self) -> Dict[str, int]:
        """Analyze folder structure and count bookmarks per folder."""
        folder_counts = {}
        
        for bookmark in self.bookmarks:
            folder = bookmark.folder_path or "Unfiled"
            folder_counts[folder] = folder_counts.get(folder, 0) + 1
        
        self.folder_stats = folder_counts
        return folder_counts
    
    def load_rules(self, rules_file: str = "bookmark_rules.json") -> Dict:
        """Load categorization rules from external file."""
        rules_path = Path(rules_file)
        if not rules_path.exists():
            # Try relative to script directory
            script_dir = Path(__file__).parent
            rules_path = script_dir / rules_file
        
        if rules_path.exists():
            try:
                with open(rules_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load rules file {rules_path}: {e}")
        
        # Fallback to default rules
        return {
            "categories": {
                "Social Media": {"patterns": ["facebook", "twitter", "instagram", "linkedin", "youtube", "tiktok", "reddit"]},
                "News": {"patterns": ["news", "bbc", "cnn", "reuters", "guardian", "nytimes"]},
                "Development": {"patterns": ["github", "stackoverflow", "dev.to", "medium", "docs."]},
                "Shopping": {"patterns": ["amazon", "ebay", "shop", "store", "buy"]},
                "Entertainment": {"patterns": ["netflix", "hulu", "disney", "spotify", "music"]},
                "Work": {"patterns": ["office", "teams", "slack", "zoom", "calendar"]},
                "Education": {"patterns": ["coursera", "udemy", "khan", "edu", "learning"]}
            },
            "toolbar_folders": ["Development", "Work", "Social Media", "News"],
            "settings": {"min_folder_size": 1, "auto_organize": True}
        }
    
    def suggest_organization(self, rules_file: str = "bookmark_rules.json") -> Dict[str, List[str]]:
        """Suggest folder organization based on URL patterns from rules file."""
        rules = self.load_rules(rules_file)
        categories = rules.get("categories", {})
        
        suggestions = {category: [] for category in categories.keys()}
        
        patterns = {}
        for category, config in categories.items():
            pattern_list = config.get("patterns", [])
            # Create regex pattern from list
            escaped_patterns = [re.escape(pattern) for pattern in pattern_list]
            patterns[category] = [f"({'|'.join(escaped_patterns)})"]
        
        for bookmark in self.bookmarks:
            url_lower = bookmark.url.lower()
            for category, pattern_list in patterns.items():
                for pattern in pattern_list:
                    if re.search(pattern, url_lower):
                        suggestions[category].append(bookmark.url)
                        break
        
        return suggestions
    
    def generate_report(self) -> str:
        """Generate a comprehensive report of bookmark analysis."""
        report = []
        report.append("=" * 60)
        report.append("BOOKMARK ANALYSIS REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Basic statistics
        report.append("BASIC STATISTICS:")
        report.append(f"  Total bookmarks: {len(self.bookmarks)}")
        report.append(f"  Duplicates found: {len(self.duplicates)}")
        report.append(f"  Unique folders: {len(self.folder_stats)}")
        report.append("")
        
        # Folder analysis
        report.append("FOLDER ANALYSIS:")
        for folder, count in sorted(self.folder_stats.items(), key=lambda x: x[1], reverse=True):
            report.append(f"  {folder}: {count} bookmarks")
        report.append("")
        
        # Duplicates
        if self.duplicates:
            report.append("DUPLICATE BOOKMARKS:")
            for i, (orig, dup) in enumerate(self.duplicates[:10], 1):  # Show first 10
                report.append(f"  {i}. {orig.name}")
                report.append(f"     Original: {orig.folder_path}")
                report.append(f"     Duplicate: {dup.folder_path}")
                report.append(f"     URL: {orig.url}")
                report.append("")
            
            if len(self.duplicates) > 10:
                report.append(f"  ... and {len(self.duplicates) - 10} more duplicates")
                report.append("")
        
        # Organization suggestions
        suggestions = self.suggest_organization()
        report.append("ORGANIZATION SUGGESTIONS:")
        for category, urls in suggestions.items():
            if urls:
                report.append(f"  {category}: {len(urls)} bookmarks")
        report.append("")
        
        # Toolbar organization
        rules = self.load_rules()
        toolbar_folders = rules.get("toolbar_folders", [])
        if toolbar_folders:
            report.append("TOOLBAR ORGANIZATION SUGGESTIONS:")
            for folder in toolbar_folders:
                if folder in suggestions and suggestions[folder]:
                    report.append(f"  {folder}: {len(suggestions[folder])} bookmarks")
            report.append("")
        
        return "\n".join(report)
    
    def clean_bookmarks(self, remove_duplicates: bool = True, min_folder_size: int = 1) -> List[Bookmark]:
        """Clean bookmarks by removing duplicates and empty folders."""
        cleaned = []
        seen_urls = set()
        
        for bookmark in self.bookmarks:
            url_key = bookmark.url.lower().strip()
            
            if remove_duplicates and url_key in seen_urls:
                continue
            
            seen_urls.add(url_key)
            cleaned.append(bookmark)
        
        # Filter out bookmarks from folders that are too small
        if min_folder_size > 1:
            folder_counts = {}
            for bookmark in cleaned:
                folder = bookmark.folder_path
                folder_counts[folder] = folder_counts.get(folder, 0) + 1
            
            cleaned = [b for b in cleaned if folder_counts.get(b.folder_path, 0) >= min_folder_size]
        
        return cleaned


def main():
    """Main function to run the bookmark manager."""
    parser = argparse.ArgumentParser(description="Clean and organize browser bookmarks")
    parser.add_argument("--browser", choices=["chrome", "firefox", "auto"], default="auto",
                       help="Browser to analyze (default: auto-detect)")
    parser.add_argument("--file", help="Path to bookmark file (overrides auto-detection)")
    parser.add_argument("--report", action="store_true", help="Generate analysis report")
    parser.add_argument("--clean", action="store_true", help="Show cleaned bookmarks")
    parser.add_argument("--remove-duplicates", action="store_true", help="Remove duplicates")
    parser.add_argument("--min-folder-size", type=int, default=1,
                       help="Minimum bookmarks per folder (default: 1)")
    parser.add_argument("--output", help="Output file for cleaned bookmarks")
    parser.add_argument("--rules", default="bookmark_rules.json",
                       help="Path to rules configuration file (default: bookmark_rules.json)")
    parser.add_argument("--organize-toolbar", action="store_true",
                       help="Suggest toolbar organization based on rules")
    
    args = parser.parse_args()
    
    manager = BookmarkManager()
    
    # Find bookmark files
    if args.file:
        bookmark_paths = {"custom": args.file}
    else:
        bookmark_paths = manager.find_browser_bookmarks()
    
    if not bookmark_paths:
        print("No bookmark files found. Please specify --file or ensure browser bookmarks exist.")
        return
    
    # Load bookmarks
    print("Loading bookmarks...")
    for browser, path in bookmark_paths.items():
        print(f"Found {browser} bookmarks: {path}")
        
        if browser in ["chrome", "custom"]:
            bookmarks = manager.load_chrome_bookmarks(path)
        elif browser == "firefox":
            bookmarks = manager.load_firefox_bookmarks(path)
        else:
            continue
        
        manager.bookmarks.extend(bookmarks)
        print(f"Loaded {len(bookmarks)} bookmarks from {browser}")
    
    if not manager.bookmarks:
        print("No bookmarks loaded.")
        return
    
    # Analyze bookmarks
    print("\nAnalyzing bookmarks...")
    duplicates = manager.find_duplicates()
    folder_stats = manager.analyze_folders()
    
    # Generate report
    if args.report:
        report = manager.generate_report()
        print("\n" + report)
        
        # Save report to file
        report_file = f"bookmark_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        print(f"\nReport saved to: {report_file}")
    
    # Toolbar organization
    if args.organize_toolbar:
        print("\n" + "="*60)
        print("TOOLBAR ORGANIZATION SUGGESTIONS")
        print("="*60)
        
        rules = manager.load_rules(args.rules)
        toolbar_folders = rules.get("toolbar_folders", [])
        suggestions = manager.suggest_organization(args.rules)
        
        print(f"Recommended toolbar folders: {', '.join(toolbar_folders)}")
        print("\nBookmarks for each toolbar folder:")
        
        for folder in toolbar_folders:
            if folder in suggestions and suggestions[folder]:
                print(f"\n{folder} ({len(suggestions[folder])} bookmarks):")
                for url in suggestions[folder][:5]:  # Show first 5
                    print(f"  - {url}")
                if len(suggestions[folder]) > 5:
                    print(f"  ... and {len(suggestions[folder]) - 5} more")
    
    # Clean bookmarks
    if args.clean or args.remove_duplicates:
        print("\nCleaning bookmarks...")
        cleaned = manager.clean_bookmarks(
            remove_duplicates=args.remove_duplicates,
            min_folder_size=args.min_folder_size
        )
        
        print(f"Original: {len(manager.bookmarks)} bookmarks")
        print(f"Cleaned: {len(cleaned)} bookmarks")
        print(f"Removed: {len(manager.bookmarks) - len(cleaned)} bookmarks")
        
        if args.output:
            # Save cleaned bookmarks as JSON
            cleaned_data = []
            for bookmark in cleaned:
                cleaned_data.append({
                    "name": bookmark.name,
                    "url": bookmark.url,
                    "folder_path": bookmark.folder_path,
                    "date_added": bookmark.date_added
                })
            
            with open(args.output, 'w') as f:
                json.dump(cleaned_data, f, indent=2)
            print(f"Cleaned bookmarks saved to: {args.output}")


if __name__ == "__main__":
    main()
