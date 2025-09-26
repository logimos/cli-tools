#!/bin/bash
# Installation script for development tools

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Installing Development Tools${NC}"
echo "=================================="

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check Python version
echo -e "${YELLOW}Checking Python version...${NC}"
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"
    
    # Check if version is 3.9 or higher
    if python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
        echo -e "${GREEN}✓ Python version is compatible (3.9+)${NC}"
    else
        echo -e "${RED}✗ Python 3.9+ required, found $PYTHON_VERSION${NC}"
        exit 1
    fi
else
    echo -e "${RED}✗ Python 3 not found${NC}"
    echo "Please install Python 3.9 or higher"
    exit 1
fi

# Check for sqlite3 support
echo -e "${YELLOW}Checking SQLite support...${NC}"
if python3 -c "import sqlite3" 2>/dev/null; then
    echo -e "${GREEN}✓ SQLite support available${NC}"
else
    echo -e "${YELLOW}⚠ SQLite support not available${NC}"
    echo "Installing python3-sqlite3..."
    
    # Try to install sqlite3 support
    if command -v apt-get &> /dev/null; then
        sudo apt-get update && sudo apt-get install -y python3-sqlite3
    elif command -v yum &> /dev/null; then
        sudo yum install -y python3-sqlite3
    elif command -v brew &> /dev/null; then
        # macOS - sqlite3 is usually pre-installed
        echo -e "${YELLOW}On macOS, sqlite3 should be pre-installed${NC}"
    else
        echo -e "${RED}✗ Could not install sqlite3 support automatically${NC}"
        echo "Please install python3-sqlite3 manually"
    fi
fi

# Check Git
echo -e "${YELLOW}Checking Git...${NC}"
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version | cut -d' ' -f3)
    echo -e "${GREEN}✓ Git $GIT_VERSION found${NC}"
else
    echo -e "${RED}✗ Git not found${NC}"
    echo "Please install Git"
    exit 1
fi

# Make scripts executable
echo -e "${YELLOW}Making scripts executable...${NC}"
chmod +x bookmark_manager.py
chmod +x git_rebase_squash.py
chmod +x git-squash
echo -e "${GREEN}✓ Scripts made executable${NC}"

# Test the tools
echo -e "${YELLOW}Testing tools...${NC}"

# Test bookmark manager
if python3 bookmark_manager.py --help &> /dev/null; then
    echo -e "${GREEN}✓ Bookmark manager working${NC}"
else
    echo -e "${RED}✗ Bookmark manager test failed${NC}"
fi

# Test git rebase tool
if python3 git_rebase_squash.py --help &> /dev/null; then
    echo -e "${GREEN}✓ Git rebase tool working${NC}"
else
    echo -e "${RED}✗ Git rebase tool test failed${NC}"
fi

# Test bash wrapper
if ./git-squash --help &> /dev/null; then
    echo -e "${GREEN}✓ Git squash wrapper working${NC}"
else
    echo -e "${RED}✗ Git squash wrapper test failed${NC}"
fi

# Create symlinks in /usr/local/bin for global access (optional)
echo -e "${YELLOW}Creating global symlinks (optional)...${NC}"
read -p "Create symlinks in /usr/local/bin for global access? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    sudo ln -sf "$SCRIPT_DIR/bookmark_manager.py" /usr/local/bin/bookmark-manager
    sudo ln -sf "$SCRIPT_DIR/git_rebase_squash.py" /usr/local/bin/git-rebase-squash
    sudo ln -sf "$SCRIPT_DIR/git-squash" /usr/local/bin/git-squash
    echo -e "${GREEN}✓ Global symlinks created${NC}"
    echo "You can now use: bookmark-manager, git-rebase-squash, git-squash from anywhere"
else
    echo -e "${YELLOW}⚠ Skipping global symlinks${NC}"
    echo "You can run tools from this directory or add it to your PATH"
fi

# Show usage examples
echo -e "\n${BLUE}🎉 Installation Complete!${NC}"
echo "=========================="
echo -e "\n${YELLOW}Usage Examples:${NC}"
echo ""
echo -e "${BLUE}Bookmark Manager:${NC}"
echo "  ./bookmark_manager.py --report                    # Analyze bookmarks"
echo "  ./bookmark_manager.py --organize-toolbar          # Show toolbar suggestions"
echo "  ./bookmark_manager.py --clean --remove-duplicates # Clean up bookmarks"
echo ""
echo -e "${BLUE}Git Rebase & Squash:${NC}"
echo "  ./git-squash --status                            # Check git status"
echo "  ./git-squash --squash 3                          # Rebase and squash last 3 commits"
echo "  ./git-squash --restore                           # Restore from backup"
echo ""
echo -e "${BLUE}Configuration:${NC}"
echo "  Edit bookmark_rules.json to customize categorization rules"
echo "  Edit toolbar_folders in the rules file to control toolbar organization"
echo ""
echo -e "${GREEN}Happy coding! 🚀${NC}"
