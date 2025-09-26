# Development Tools

This directory contains useful development tools for managing bookmarks and git operations.

## Tools

### 1. Bookmark Manager (`bookmark_manager.py`)

A comprehensive tool for cleaning up and organizing browser bookmarks.

#### Features
- **Duplicate Detection**: Finds and removes duplicate bookmarks based on URL
- **Multi-Browser Support**: Works with Chrome and Firefox bookmarks
- **Folder Analysis**: Analyzes bookmark organization and suggests improvements
- **Smart Categorization**: Automatically categorizes bookmarks by content type
- **Backup & Export**: Creates backups and exports cleaned bookmarks

#### Usage

```bash
# Basic analysis and report
./bookmark_manager.py --report

# Auto-detect browser and generate report
./bookmark_manager.py --browser auto --report

# Clean bookmarks and remove duplicates
./bookmark_manager.py --clean --remove-duplicates

# Specify custom bookmark file
./bookmark_manager.py --file ~/path/to/bookmarks.json --report

# Export cleaned bookmarks
./bookmark_manager.py --clean --remove-duplicates --output cleaned_bookmarks.json
```

#### Options
- `--browser {chrome,firefox,auto}`: Browser to analyze (default: auto-detect)
- `--file PATH`: Path to bookmark file (overrides auto-detection)
- `--report`: Generate analysis report
- `--clean`: Show cleaned bookmarks
- `--remove-duplicates`: Remove duplicate bookmarks
- `--min-folder-size N`: Minimum bookmarks per folder (default: 1)
- `--output FILE`: Output file for cleaned bookmarks
- `--rules FILE`: Path to rules configuration file (default: bookmark_rules.json)
- `--organize-toolbar`: Suggest toolbar organization based on rules

#### Example Output
```
BOOKMARK ANALYSIS REPORT
============================================================
Generated: 2024-01-15 14:30:25

BASIC STATISTICS:
  Total bookmarks: 1,247
  Duplicates found: 23
  Unique folders: 15

FOLDER ANALYSIS:
  Bookmarks Bar: 45 bookmarks
  Other Bookmarks: 1,202 bookmarks
  Social Media: 156 bookmarks
  Development: 89 bookmarks
  News: 67 bookmarks
```

### 2. Git Rebase and Squash Tool (`git_rebase_squash.py`)

A safer way to rebase your branch with main and squash commits with better conflict handling.

#### Features
- **Automatic Backup**: Creates backups before any operations
- **Interactive Conflict Resolution**: Guided conflict resolution with options
- **Progress Tracking**: Shows detailed progress and status
- **Rollback Capability**: Easy restoration from backup if something goes wrong
- **Smart Detection**: Automatically detects repository state and conflicts

#### Usage

```bash
# Simple rebase with main (no squashing)
./git_rebase_squash.py

# Rebase with main and squash last 3 commits
./git_rebase_squash.py --squash 3

# Use different main branch
./git_rebase_squash.py --main-branch develop --squash 2

# Check repository status
./git_rebase_squash.py --status

# Create backup only
./git_rebase_squash.py --backup-only

# Restore from backup if something went wrong
./git_rebase_squash.py --restore
```

#### Bash Wrapper (`git-squash`)

For easier usage, there's a bash wrapper:

```bash
# Rebase with main and squash last 3 commits
./git-squash --squash 3

# Check status
./git-squash --status

# Restore from backup
./git-squash --restore
```

#### Options
- `--squash N`: Number of commits to squash
- `--main-branch BRANCH`: Main branch name (default: main)
- `--repo PATH`: Repository path (default: current directory)
- `--status`: Show repository status
- `--restore`: Restore from backup
- `--backup-only`: Create backup only

#### Safety Features
1. **Automatic Backup**: Before any operation, creates a backup branch
2. **Conflict Resolution**: Interactive conflict resolution with clear options
3. **Rollback**: Easy restoration if something goes wrong
4. **Status Checking**: Validates repository state before operations
5. **Progress Tracking**: Shows detailed progress and error messages

#### Example Workflow
```bash
# 1. Check current status
./git-squash --status

# 2. Rebase with main and squash last 3 commits
./git-squash --squash 3

# 3. If conflicts occur, the tool will guide you through resolution
# 4. If something goes wrong, restore from backup
./git-squash --restore
```

## Installation

### Quick Install
```bash
# Run the automated installer
./install.sh

# Add tools to your PATH (optional)
./setup_path.sh
```

### Manual Installation
Both tools are Python 3.9+ compatible and require minimal dependencies:

```bash
# Make tools executable
chmod +x bookmark_manager.py
chmod +x git_rebase_squash.py
chmod +x git-squash

# For Firefox bookmark support, you may need sqlite3
# On Ubuntu/Debian:
sudo apt-get install python3-sqlite3

# On macOS:
# sqlite3 is usually pre-installed
```

### Dependencies
**No external Python packages required!** Both tools use only standard library modules:
- `sqlite3` (built into Python 3.9+) for Firefox bookmark support
- Standard library modules (json, os, subprocess, etc.)

## Requirements

### Bookmark Manager
- Python 3.9+
- `sqlite3` (for Firefox support)
- Access to browser bookmark files

### Git Rebase and Squash Tool
- Python 3.9+
- Git installed and configured
- Repository with proper git history

## File Locations

### Chrome Bookmarks
- Linux: `~/.config/google-chrome/Default/Bookmarks`
- macOS: `~/Library/Application Support/Google/Chrome/Default/Bookmarks`

### Firefox Bookmarks
- Linux: `~/.mozilla/firefox/*/places.sqlite`
- macOS: `~/Library/Application Support/Firefox/Profiles/*/places.sqlite`

## Configuration

### Bookmark Rules (`bookmark_rules.json`)

The bookmark manager uses an external configuration file to define categorization rules and toolbar organization:

```json
{
  "categories": {
    "Social Media": {
      "patterns": ["facebook", "twitter", "instagram", "linkedin", "youtube"],
      "description": "Social networking platforms"
    },
    "Development": {
      "patterns": ["github", "stackoverflow", "dev.to", "docs."],
      "description": "Development tools and resources"
    }
  },
  "toolbar_folders": ["Development", "Work", "Social Media", "News"],
  "settings": {
    "min_folder_size": 1,
    "auto_organize": true
  }
}
```

#### Customizing Rules
- **Add new categories**: Add entries to the `categories` object
- **Modify patterns**: Edit the `patterns` array for each category
- **Control toolbar**: Edit the `toolbar_folders` array to specify which folders should appear in the toolbar
- **Adjust settings**: Modify the `settings` object for behavior control

#### Toolbar Organization
The `toolbar_folders` array controls which categories are suggested for your browser's bookmark toolbar. The tool will:
1. Analyze your bookmarks against the categorization rules
2. Suggest which bookmarks belong in each toolbar folder
3. Show you exactly which bookmarks would go in each folder

Example usage:
```bash
# Show toolbar organization suggestions
./bookmark_manager.py --organize-toolbar

# Use custom rules file
./bookmark_manager.py --rules my_custom_rules.json --organize-toolbar
```

## Troubleshooting

### Bookmark Manager
- **"No bookmark files found"**: Ensure browser is closed and bookmarks exist
- **"Permission denied"**: Check file permissions on bookmark files
- **"SQLite error"**: Install python3-sqlite3 package

### Git Rebase and Squash Tool
- **"Not a git repository"**: Run from within a git repository
- **"Uncommitted changes"**: Commit or stash changes first
- **"Backup failed"**: Check git permissions and disk space
- **"Conflicts detected"**: Use the interactive conflict resolution

## Contributing

Feel free to improve these tools by:
1. Adding support for more browsers
2. Improving conflict resolution strategies
3. Adding more bookmark organization features
4. Enhancing error handling and user experience
