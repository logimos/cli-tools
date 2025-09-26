#!/usr/bin/env python3
"""
Git Rebase and Squash Tool

A tool to safely rebase your branch with main and squash commits with better conflict handling.
Features:
- Interactive conflict resolution
- Automatic backup creation
- Rollback capability
- Progress tracking
- Smart conflict detection and resolution suggestions
"""

import subprocess
import os
import sys
import argparse
import json
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re


class GitRebaseSquash:
    """Main class for handling git rebase and squash operations."""
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).resolve()
        self.backup_dir = self.repo_path / ".git_rebase_backup"
        self.log_file = self.repo_path / ".git_rebase_log.json"
        self.original_branch = None
        self.main_branch = "main"
        
    def run_git_command(self, command: List[str], capture_output: bool = True) -> Tuple[int, str, str]:
        """Run a git command and return exit code, stdout, stderr."""
        try:
            result = subprocess.run(
                ["git"] + command,
                cwd=self.repo_path,
                capture_output=capture_output,
                text=True,
                timeout=300  # 5 minute timeout
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", "Command timed out"
        except Exception as e:
            return -1, "", str(e)
    
    def get_current_branch(self) -> Optional[str]:
        """Get the current branch name."""
        exit_code, stdout, stderr = self.run_git_command(["branch", "--show-current"])
        if exit_code == 0:
            return stdout.strip()
        return None
    
    def get_commit_count(self, branch: str) -> int:
        """Get the number of commits on a branch."""
        exit_code, stdout, stderr = self.run_git_command(["rev-list", "--count", branch])
        if exit_code == 0:
            return int(stdout.strip())
        return 0
    
    def get_commit_list(self, branch: str, limit: int = 10) -> List[Dict]:
        """Get a list of recent commits on a branch."""
        exit_code, stdout, stderr = self.run_git_command([
            "log", f"--max-count={limit}", "--pretty=format:%H|%s|%an|%ad",
            "--date=short", branch
        ])
        
        commits = []
        if exit_code == 0:
            for line in stdout.strip().split('\n'):
                if line:
                    parts = line.split('|', 3)
                    if len(parts) >= 4:
                        commits.append({
                            'hash': parts[0],
                            'message': parts[1],
                            'author': parts[2],
                            'date': parts[3]
                        })
        return commits
    
    def check_repo_status(self) -> Dict:
        """Check the current repository status."""
        status = {
            'is_git_repo': False,
            'has_uncommitted_changes': False,
            'current_branch': None,
            'main_branch_exists': False,
            'ahead_of_main': 0,
            'behind_main': 0
        }
        
        # Check if it's a git repo
        if not (self.repo_path / ".git").exists():
            return status
        
        status['is_git_repo'] = True
        
        # Get current branch
        current_branch = self.get_current_branch()
        status['current_branch'] = current_branch
        
        if not current_branch:
            return status
        
        # Check for uncommitted changes
        exit_code, stdout, stderr = self.run_git_command(["status", "--porcelain"])
        if exit_code == 0 and stdout.strip():
            status['has_uncommitted_changes'] = True
        
        # Check if main branch exists
        exit_code, stdout, stderr = self.run_git_command(["branch", "--list", self.main_branch])
        if exit_code == 0 and stdout.strip():
            status['main_branch_exists'] = True
            
            # Check ahead/behind status
            exit_code, stdout, stderr = self.run_git_command([
                "rev-list", "--left-right", "--count", f"{self.main_branch}...{current_branch}"
            ])
            if exit_code == 0:
                parts = stdout.strip().split('\t')
                if len(parts) == 2:
                    status['behind_main'] = int(parts[0])
                    status['ahead_of_main'] = int(parts[1])
        
        return status
    
    def create_backup(self) -> bool:
        """Create a backup of the current state."""
        try:
            if self.backup_dir.exists():
                shutil.rmtree(self.backup_dir)
            
            self.backup_dir.mkdir(exist_ok=True)
            
            # Create backup of current branch
            current_branch = self.get_current_branch()
            if current_branch:
                backup_branch = f"{current_branch}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                exit_code, stdout, stderr = self.run_git_command(["branch", backup_branch])
                
                if exit_code == 0:
                    # Save backup info
                    backup_info = {
                        'original_branch': current_branch,
                        'backup_branch': backup_branch,
                        'timestamp': datetime.now().isoformat(),
                        'commit_count': self.get_commit_count(current_branch)
                    }
                    
                    with open(self.log_file, 'w') as f:
                        json.dump(backup_info, f, indent=2)
                    
                    print(f"✓ Backup created: {backup_branch}")
                    return True
                else:
                    print(f"✗ Failed to create backup: {stderr}")
                    return False
            else:
                print("✗ No current branch to backup")
                return False
                
        except Exception as e:
            print(f"✗ Error creating backup: {e}")
            return False
    
    def restore_backup(self) -> bool:
        """Restore from backup."""
        try:
            if not self.log_file.exists():
                print("✗ No backup log found")
                return False
            
            with open(self.log_file, 'r') as f:
                backup_info = json.load(f)
            
            backup_branch = backup_info['backup_branch']
            original_branch = backup_info['original_branch']
            
            # Check if backup branch exists
            exit_code, stdout, stderr = self.run_git_command(["branch", "--list", backup_branch])
            if exit_code != 0 or not stdout.strip():
                print(f"✗ Backup branch {backup_branch} not found")
                return False
            
            # Reset current branch to backup
            exit_code, stdout, stderr = self.run_git_command(["reset", "--hard", backup_branch])
            if exit_code == 0:
                print(f"✓ Restored from backup: {backup_branch}")
                return True
            else:
                print(f"✗ Failed to restore backup: {stderr}")
                return False
                
        except Exception as e:
            print(f"✗ Error restoring backup: {e}")
            return False
    
    def fetch_latest(self) -> bool:
        """Fetch latest changes from remote."""
        print("Fetching latest changes...")
        exit_code, stdout, stderr = self.run_git_command(["fetch", "origin"])
        if exit_code == 0:
            print("✓ Fetched latest changes")
            return True
        else:
            print(f"✗ Failed to fetch: {stderr}")
            return False
    
    def update_main_branch(self) -> bool:
        """Update main branch to latest."""
        print(f"Updating {self.main_branch} branch...")
        
        # Switch to main branch
        exit_code, stdout, stderr = self.run_git_command(["checkout", self.main_branch])
        if exit_code != 0:
            print(f"✗ Failed to checkout {self.main_branch}: {stderr}")
            return False
        
        # Pull latest changes
        exit_code, stdout, stderr = self.run_git_command(["pull", "origin", self.main_branch])
        if exit_code == 0:
            print(f"✓ Updated {self.main_branch} branch")
            return True
        else:
            print(f"✗ Failed to pull {self.main_branch}: {stderr}")
            return False
    
    def interactive_conflict_resolution(self, conflict_files: List[str]) -> bool:
        """Interactive conflict resolution."""
        print("\n" + "="*60)
        print("CONFLICT RESOLUTION")
        print("="*60)
        
        for i, file_path in enumerate(conflict_files, 1):
            print(f"\n{i}. Resolving conflicts in: {file_path}")
            
            # Show conflict markers
            try:
                with open(self.repo_path / file_path, 'r') as f:
                    content = f.read()
                
                conflict_sections = re.findall(r'<<<<<<<.*?\n(.*?)\n=======\n(.*?)\n>>>>>>>.*?\n', content, re.DOTALL)
                
                if conflict_sections:
                    print(f"Found {len(conflict_sections)} conflict(s) in {file_path}")
                    
                    for j, (ours, theirs) in enumerate(conflict_sections, 1):
                        print(f"\nConflict {j}:")
                        print("=" * 40)
                        print("YOUR CHANGES:")
                        print("-" * 20)
                        print(ours[:500] + ("..." if len(ours) > 500 else ""))
                        print("\nTHEIR CHANGES:")
                        print("-" * 20)
                        print(theirs[:500] + ("..." if len(theirs) > 500 else ""))
                        
                        while True:
                            choice = input(f"\nChoose resolution for conflict {j}:\n"
                                         f"  [k]eep yours\n"
                                         f"  [t]ake theirs\n"
                                         f"  [m]anual edit\n"
                                         f"  [s]kip this file\n"
                                         f"Choice: ").lower().strip()
                            
                            if choice in ['k', 'keep', 'yours']:
                                # Keep ours
                                content = content.replace(f"<<<<<<< HEAD\n{ours}\n=======\n{theirs}\n>>>>>>>", ours)
                                break
                            elif choice in ['t', 'take', 'theirs']:
                                # Take theirs
                                content = content.replace(f"<<<<<<< HEAD\n{ours}\n=======\n{theirs}\n>>>>>>>", theirs)
                                break
                            elif choice in ['m', 'manual', 'edit']:
                                # Manual edit
                                print(f"\nOpening {file_path} for manual editing...")
                                print("Edit the file to resolve conflicts, then save and close.")
                                input("Press Enter when done editing...")
                                break
                            elif choice in ['s', 'skip']:
                                print(f"Skipping {file_path}")
                                return False
                            else:
                                print("Invalid choice. Please try again.")
                
                # Write resolved content back
                if choice not in ['s', 'skip']:
                    with open(self.repo_path / file_path, 'w') as f:
                        f.write(content)
                    
                    # Stage the resolved file
                    exit_code, stdout, stderr = self.run_git_command(["add", file_path])
                    if exit_code == 0:
                        print(f"✓ Resolved conflicts in {file_path}")
                    else:
                        print(f"✗ Failed to stage {file_path}: {stderr}")
                        return False
                        
            except Exception as e:
                print(f"✗ Error resolving conflicts in {file_path}: {e}")
                return False
        
        return True
    
    def rebase_with_main(self) -> bool:
        """Rebase current branch with main."""
        current_branch = self.get_current_branch()
        if not current_branch:
            print("✗ No current branch")
            return False
        
        print(f"Rebasing {current_branch} with {self.main_branch}...")
        
        # Start interactive rebase
        exit_code, stdout, stderr = self.run_git_command([
            "rebase", "-i", f"{self.main_branch}"
        ], capture_output=False)
        
        # Check if rebase was successful
        exit_code, stdout, stderr = self.run_git_command(["status", "--porcelain"])
        if exit_code == 0 and "rebase" in stdout:
            # Rebase in progress, check for conflicts
            exit_code, stdout, stderr = self.run_git_command(["diff", "--name-only", "--diff-filter=U"])
            if exit_code == 0 and stdout.strip():
                conflict_files = stdout.strip().split('\n')
                print(f"\n⚠️  Conflicts detected in: {', '.join(conflict_files)}")
                
                if self.interactive_conflict_resolution(conflict_files):
                    # Continue rebase
                    exit_code, stdout, stderr = self.run_git_command(["rebase", "--continue"])
                    if exit_code == 0:
                        print("✓ Rebase completed successfully")
                        return True
                    else:
                        print(f"✗ Failed to continue rebase: {stderr}")
                        return False
                else:
                    print("✗ Conflict resolution failed")
                    return False
            else:
                # No conflicts, continue rebase
                exit_code, stdout, stderr = self.run_git_command(["rebase", "--continue"])
                if exit_code == 0:
                    print("✓ Rebase completed successfully")
                    return True
                else:
                    print(f"✗ Failed to continue rebase: {stderr}")
                    return False
        else:
            # Check if rebase completed
            exit_code, stdout, stderr = self.run_git_command(["status"])
            if "rebase" not in stdout:
                print("✓ Rebase completed successfully")
                return True
            else:
                print(f"✗ Rebase failed: {stderr}")
                return False
    
    def squash_commits(self, num_commits: int) -> bool:
        """Squash the last N commits."""
        print(f"Squashing last {num_commits} commits...")
        
        # Start interactive rebase to squash
        exit_code, stdout, stderr = self.run_git_command([
            "rebase", "-i", f"HEAD~{num_commits}"
        ], capture_output=False)
        
        # Check if squash was successful
        exit_code, stdout, stderr = self.run_git_command(["status"])
        if "rebase" not in stdout:
            print("✓ Commits squashed successfully")
            return True
        else:
            print(f"✗ Squash failed: {stderr}")
            return False
    
    def run_full_process(self, num_commits_to_squash: Optional[int] = None) -> bool:
        """Run the complete rebase and squash process."""
        print("🚀 Starting Git Rebase and Squash Process")
        print("=" * 50)
        
        # Check repository status
        status = self.check_repo_status()
        if not status['is_git_repo']:
            print("✗ Not a git repository")
            return False
        
        if status['has_uncommitted_changes']:
            print("✗ You have uncommitted changes. Please commit or stash them first.")
            return False
        
        if not status['main_branch_exists']:
            print(f"✗ {self.main_branch} branch not found")
            return False
        
        if status['current_branch'] == self.main_branch:
            print("✗ You're already on the main branch")
            return False
        
        # Show current status
        print(f"Current branch: {status['current_branch']}")
        print(f"Commits ahead of {self.main_branch}: {status['ahead_of_main']}")
        print(f"Commits behind {self.main_branch}: {status['behind_main']}")
        
        # Create backup
        if not self.create_backup():
            print("✗ Failed to create backup. Aborting.")
            return False
        
        try:
            # Fetch latest changes
            if not self.fetch_latest():
                return False
            
            # Update main branch
            if not self.update_main_branch():
                return False
            
            # Switch back to feature branch
            current_branch = status['current_branch']
            exit_code, stdout, stderr = self.run_git_command(["checkout", current_branch])
            if exit_code != 0:
                print(f"✗ Failed to checkout {current_branch}: {stderr}")
                return False
            
            # Rebase with main
            if not self.rebase_with_main():
                print("✗ Rebase failed. You can restore from backup using --restore")
                return False
            
            # Squash commits if requested
            if num_commits_to_squash and num_commits_to_squash > 0:
                if not self.squash_commits(num_commits_to_squash):
                    print("✗ Squash failed. You can restore from backup using --restore")
                    return False
            
            print("\n🎉 SUCCESS!")
            print("=" * 20)
            print("✓ Branch rebased with main")
            if num_commits_to_squash:
                print(f"✓ Last {num_commits_to_squash} commits squashed")
            print("✓ Backup available for rollback if needed")
            
            return True
            
        except KeyboardInterrupt:
            print("\n⚠️  Process interrupted by user")
            print("You can restore from backup using --restore")
            return False
        except Exception as e:
            print(f"\n✗ Unexpected error: {e}")
            print("You can restore from backup using --restore")
            return False


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Git Rebase and Squash Tool")
    parser.add_argument("--repo", default=".", help="Repository path (default: current directory)")
    parser.add_argument("--main-branch", default="main", help="Main branch name (default: main)")
    parser.add_argument("--squash", type=int, help="Number of commits to squash")
    parser.add_argument("--status", action="store_true", help="Show repository status")
    parser.add_argument("--restore", action="store_true", help="Restore from backup")
    parser.add_argument("--backup-only", action="store_true", help="Create backup only")
    
    args = parser.parse_args()
    
    tool = GitRebaseSquash(args.repo)
    tool.main_branch = args.main_branch
    
    if args.status:
        status = tool.check_repo_status()
        print("Repository Status:")
        print(f"  Git repo: {status['is_git_repo']}")
        print(f"  Current branch: {status['current_branch']}")
        print(f"  Uncommitted changes: {status['has_uncommitted_changes']}")
        print(f"  {args.main_branch} exists: {status['main_branch_exists']}")
        print(f"  Ahead of {args.main_branch}: {status['ahead_of_main']}")
        print(f"  Behind {args.main_branch}: {status['behind_main']}")
        
        if status['current_branch']:
            commits = tool.get_commit_list(status['current_branch'], 5)
            print(f"\nRecent commits on {status['current_branch']}:")
            for commit in commits:
                print(f"  {commit['hash'][:8]} - {commit['message']} ({commit['author']})")
    
    elif args.restore:
        if tool.restore_backup():
            print("✓ Backup restored successfully")
        else:
            print("✗ Failed to restore backup")
    
    elif args.backup_only:
        if tool.create_backup():
            print("✓ Backup created successfully")
        else:
            print("✗ Failed to create backup")
    
    else:
        # Run full process
        success = tool.run_full_process(args.squash)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
