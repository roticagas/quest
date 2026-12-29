#!/usr/bin/env bash
# ==============================================================================
# quest — Installer for Google Antigravity & Claude Code
#
# Quick Install:
#   curl -fsSL https://raw.githubusercontent.com/roticagas/quest/main/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/roticagas/quest/main/install.sh | bash -s -- --claude
#
# Options:
#   --global             Install globally (Default)
#                          Antigravity: ~/.gemini/config/plugins/quest
#                          Claude Code: ~/.claude/skills/quest-* (backed by ~/.claude/plugins/quest)
#   --workspace [DIR]    Install to project workspace in DIR (Default: current directory)
#                          Antigravity: [DIR]/.agents/plugins/quest
#                          Claude Code: [DIR]/.claude/skills/quest-*
#   --claude             Target Claude Code instead of Antigravity
# ==============================================================================

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

REPO_URL="https://github.com/roticagas/quest.git"
NAME="quest"
PLATFORM="antigravity"
MODE="global"
WORKSPACE_DIR="$(pwd)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --global|--plugin)
      MODE="global"
      shift
      ;;
    --workspace)
      MODE="workspace"
      if [[ $# -gt 1 && ! "$2" =~ ^-- ]]; then
        WORKSPACE_DIR="$2"
        shift 2
      else
        shift
      fi
      ;;
    --claude)
      PLATFORM="claude"
      shift
      ;;
    -h|--help)
      echo "Usage: install.sh [OPTIONS]"
      echo ""
      echo "Options:"
      echo "  --global             Install globally for all projects [Default]"
      echo "                         Antigravity: ~/.gemini/config/plugins/quest"
      echo "                         Claude Code: ~/.claude/skills/quest-*"
      echo "  --workspace [DIR]    Install to specific project workspace"
      echo "                         Antigravity: [DIR]/.agents/plugins/quest"
      echo "                         Claude Code: [DIR]/.claude/skills/quest-*"
      echo "  --claude             Target Claude Code instead of Antigravity"
      echo "  -h, --help           Show this help message"
      exit 0
      ;;
    *)
      echo -e "${RED}Unknown option: $1${NC}"
      exit 1
      ;;
  esac
done

echo -e "${BOLD}${CYAN}"
echo "  quest — Installer"
echo "  ================="
echo -e "${NC}"

if ! command -v git >/dev/null 2>&1; then
  echo -e "${RED}Error: 'git' is required but not installed.${NC}"
  exit 1
fi

# Detect whether script is executed from a local clone
LOCAL_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ "${BASH_SOURCE[0]}" != "bash" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if [ -f "${SCRIPT_DIR}/plugin.json" ]; then
    LOCAL_DIR="${SCRIPT_DIR}"
  fi
fi

install_repo_to() {
  local target_dir="$1"
  mkdir -p "$(dirname "${target_dir}")"
  if [ -n "${LOCAL_DIR}" ]; then
    echo -e "Linking local repository (${LOCAL_DIR}) -> ${target_dir}..."
    ln -sfn "${LOCAL_DIR}" "${target_dir}"
    echo -e "${GREEN}Linked.${NC}"
  elif [ -d "${target_dir}/.git" ]; then
    echo -e "Existing installation detected. Pulling latest changes..."
    git -C "${target_dir}" pull --ff-only
    echo -e "${GREEN}Updated.${NC}"
  elif [ -e "${target_dir}" ]; then
    echo -e "${YELLOW}Directory '${target_dir}' exists and is not a git repo. Backing up...${NC}"
    mv "${target_dir}" "${target_dir}.bak.$(date +%s)"
    git clone "${REPO_URL}" "${target_dir}"
    echo -e "${GREEN}Installed.${NC}"
  else
    echo -e "Cloning repository from GitHub..."
    git clone "${REPO_URL}" "${target_dir}"
    echo -e "${GREEN}Installed.${NC}"
  fi
}

if [ "$PLATFORM" = "antigravity" ]; then
  if [ "$MODE" = "workspace" ]; then
    TARGET_DIR="${WORKSPACE_DIR}/.agents/plugins/${NAME}"
  else
    TARGET_DIR="${HOME}/.gemini/config/plugins/${NAME}"
  fi
  echo -e "Target: ${BOLD}${TARGET_DIR}${NC}"
  install_repo_to "${TARGET_DIR}"
else
  # Claude Code discovers individual skills under .claude/skills/<skill-name>/
  if [ "$MODE" = "workspace" ]; then
    PLUGIN_HOME="${WORKSPACE_DIR}/.claude/plugins/${NAME}"
    SKILLS_DIR="${WORKSPACE_DIR}/.claude/skills"
  else
    PLUGIN_HOME="${HOME}/.claude/plugins/${NAME}"
    SKILLS_DIR="${HOME}/.claude/skills"
  fi
  echo -e "Target plugin store: ${BOLD}${PLUGIN_HOME}${NC}"
  install_repo_to "${PLUGIN_HOME}"
  mkdir -p "${SKILLS_DIR}"
  for skill_path in "${PLUGIN_HOME}"/skills/quest-*; do
    skill_name="$(basename "${skill_path}")"
    ln -sfn "${skill_path}" "${SKILLS_DIR}/${skill_name}"
    echo -e "${GREEN}Linked skill:${NC} ${SKILLS_DIR}/${skill_name}"
  done
fi

# Check Python + PyYAML for scripts/verify_quest.py
if command -v python3 >/dev/null 2>&1; then
  if ! python3 -c "import yaml" >/dev/null 2>&1; then
    echo ""
    echo -e "${YELLOW}Note: PyYAML is not installed for the default 'python3'.${NC}"
    echo "  scripts/verify_quest.py requires PyYAML. Install it with:"
    echo "    python3 -m pip install -r requirements.txt   # or: pip install pyyaml"
  fi
else
  echo ""
  echo -e "${YELLOW}Note: 'python3' was not found in PATH. scripts/verify_quest.py requires Python 3.10+ and PyYAML.${NC}"
fi

echo ""
echo -e "${BOLD}${GREEN}Installation Complete!${NC}"
echo ""
echo "Available commands:"
echo -e "  ${BOLD}/quest-new${NC}     Draft or edit quests/<name>.yaml from plain language + verify"
echo -e "  ${BOLD}/quest-verify${NC}  Validate quest YAML graph and render Mermaid diagram"
echo -e "  ${BOLD}/quest-run${NC}     Start, resume, or step through a Q### run (idempotent loop)"
echo -e "  ${BOLD}/quest-log${NC}     List Q### runs and inspect Run Path, TRIED, and Parked"
echo -e "  ${BOLD}/quest-retro${NC}   Analyze Q### traces and propose flow/rule patches"
echo ""
