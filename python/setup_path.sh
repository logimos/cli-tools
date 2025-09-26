#!/bin/bash
# Setup script to add tools to PATH

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${BLUE}🔧 Setting up PATH for development tools${NC}"
echo "============================================="

# Detect shell
if [[ "$SHELL" == *"zsh"* ]]; then
    SHELL_RC="$HOME/.zshrc"
elif [[ "$SHELL" == *"bash"* ]]; then
    SHELL_RC="$HOME/.bashrc"
else
    echo -e "${YELLOW}⚠ Unknown shell: $SHELL${NC}"
    echo "Please manually add this line to your shell configuration:"
    echo "export PATH=\"$SCRIPT_DIR:\$PATH\""
    exit 0
fi

echo -e "${YELLOW}Detected shell: $SHELL${NC}"
echo -e "${YELLOW}Configuration file: $SHELL_RC${NC}"

# Check if PATH is already set
if grep -q "export PATH=\"$SCRIPT_DIR:\$PATH\"" "$SHELL_RC" 2>/dev/null; then
    echo -e "${GREEN}✓ PATH already configured${NC}"
    echo "Tools are already in your PATH"
else
    echo -e "${YELLOW}Adding tools to PATH...${NC}"
    
    # Backup the original file
    cp "$SHELL_RC" "$SHELL_RC.backup.$(date +%Y%m%d_%H%M%S)"
    echo -e "${GREEN}✓ Backup created: $SHELL_RC.backup.$(date +%Y%m%d_%H%M%S)${NC}"
    
    # Add PATH export
    echo "" >> "$SHELL_RC"
    echo "# Development tools" >> "$SHELL_RC"
    echo "export PATH=\"$SCRIPT_DIR:\$PATH\"" >> "$SHELL_RC"
    
    echo -e "${GREEN}✓ PATH configured successfully${NC}"
    echo ""
    echo -e "${YELLOW}To use the tools immediately, run:${NC}"
    echo "source $SHELL_RC"
    echo ""
    echo -e "${YELLOW}Or restart your terminal${NC}"
fi

echo ""
echo -e "${BLUE}🎉 Setup Complete!${NC}"
echo "=================="
echo ""
echo -e "${YELLOW}You can now use these commands from anywhere:${NC}"
echo "  bookmark_manager.py --help"
echo "  git_rebase_squash.py --help"
echo "  git-squash --help"
echo ""
echo -e "${GREEN}Happy coding! 🚀${NC}"
