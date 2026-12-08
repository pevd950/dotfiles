# Dotfiles

Personal dotfiles managed with [yadm](https://yadm.io).

## New computer

Install prerequisites for your OS:

```sh
# macOS (Homebrew required)
brew install yadm python shellcheck

# Debian/Ubuntu
sudo apt install yadm zsh git curl python3-venv shellcheck stow fzf fd-find bat direnv
```

Preserve any existing files that conflict with the clone.

Bootstrap installs dependencies and configures runtimes, skill links, and
macOS 1Password/Git/SSH integration. Review it before running.

```sh
yadm clone --no-bootstrap https://github.com/pevd950/dotfiles.git
yadm config local.class personal  # or work
yadm bootstrap
```

On Linux, replace the last command with
`DOTFILES_INSTALL_LINUX_SHELL_TOOLS=1 yadm bootstrap` to install shell tools.

## Update

Commit or stash tracked local changes before pulling.

```sh
yadm status
yadm pull --ff-only
yadm alt
```

Run `yadm bootstrap` only when you need setup changes applied.

### Keep Claude Code settings local

The live `~/.claude/settings.json` is owned by each machine. Dotfiles track
portable Claude instructions and commands, not runtime settings, hooks configured
on a specific machine, or permission policies.

Before pulling the commit that first removes this file from tracking, make a
private local backup if the live file exists:

```sh
(
  set -eu
  umask 077
  relative=".local/state/dotfiles/claude-settings-backups"
  dir="$HOME/$relative"
  # Old main may not ignore this directory yet. Protect it locally first.
  cd "$HOME"
  if ! yadm check-ignore -q -- "$relative/"; then
    exclude=$(yadm rev-parse --path-format=absolute --git-path info/exclude)
    test ! -L "$exclude"
    printf '\n/%s/\n' "$relative" >> "$exclude"
  fi
  yadm check-ignore -q -- "$relative/settings.probe"
  mkdir -p "$dir"
  test ! -L "$dir"
  backup=$(mktemp "$dir/settings.XXXXXXXX")
  cat "$HOME/.claude/settings.json" > "$backup"
  cmp -s "$backup" "$HOME/.claude/settings.json"
  printf 'Verified backup: %s\n' "$backup"
)
```

If the pull refuses because of local edits, stop rather than forcing it. If the
pull succeeds and the previous tracked copy is removed, restore your verified
backup before using Claude Code. Do not overwrite an existing live file or add
the backup to yadm. A new install does not create this setting file.

If a rollback would put this path back under version control, first back up
and verify the current local file again. Use Git’s `--no-overwrite-ignore`
option for the checkout, switch, or merge as applicable; stop if it would
replace the ignored file. Do not run Claude until you have confirmed the
local settings still match the verified copy.

### Terminal prompt

Start a new Zsh session after pulling. The shared Starship prompt starts with a
short, color-coded hostname chip. The 🌐 marker means SSH. Long commands show
their duration on the right when the terminal is at least 72 columns wide.
To pick a color instead of
using the automatic palette, put this in the untracked
`~/.config/zsh/custom/exports-local.zsh` (or `~/.zshrc_custom/exports-local.zsh`
if still using the legacy layout):

```zsh
export DOTFILES_HOST_COLOR=BLUE
```

Choices: `YELLOW`, `CYAN`, `BLUE`, `MAGENTA`, `GREEN`, `RED`, `WHITE`,
`BRIGHT_BLUE`, or `ORANGE`. No per-host Starship config file is needed. An
existing `STARSHIP_CONFIG` override still takes precedence.

At home, `yadm:N` shows the latest cached count of changed tracked files. It
refreshes in the background at most once a minute as you use the prompt; a
missing badge can mean clean or not checked yet. Use `ys` (`yadm status`) for
the exact list and `swift --version` when you need the toolchain version.

## Windows

From a separate Git checkout of this repo, preview and apply:

```powershell
.\scripts\setup-windows.ps1
.\scripts\setup-windows.ps1 -Apply
```

Copies Codex guidance, Craft, task management, cross-host context, and the linked
GitHub media reference. No packages installed. Different existing files, linked
paths, and custom `CODEX_HOME` require manual review. Move reviewed conflicts
aside and rerun; start a fresh Codex chat to load the guidance.

## WSL (optional source checkout)

After reviewing the distro, run in **PowerShell as Administrator**:

```powershell
wsl --install --distribution Ubuntu-24.04 --no-launch
```

Launch Ubuntu to create a user. Inside Ubuntu, review packages before installing:

```sh
sudo apt-get update
apt-get --simulate install --no-install-recommends git yadm ca-certificates
sudo apt-get install --no-install-recommends git yadm ca-certificates
mkdir -p "$HOME/.local/share/dotfiles-source"
yadm clone --no-bootstrap -w "$HOME/.local/share/dotfiles-source" https://github.com/pevd950/dotfiles.git
```

Use an account without an existing YADM repository. This only checks out source;
Windows Codex uses the Windows setup above. Do not run the full bootstrap here.
