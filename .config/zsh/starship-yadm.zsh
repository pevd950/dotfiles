# The prompt consumes a cached count; only the disowned worker runs Git.
zmodload zsh/datetime || return 0
autoload -Uz add-zsh-hook
typeset -g _dotfiles_yadm_home=${HOME:A}

_dotfiles_yadm_read_cache() {
    local -r file=$1
    [[ -O "$file" && -f "$file" && ! -L "$file" ]] || return 1
    IFS=' ' read -r _yadm_stamp _yadm_count < "$file" || return 1
    [[ $_yadm_stamp == <-> && ${#_yadm_stamp} -le 12 &&
       $_yadm_count == <-> && ${#_yadm_count} -le 9 ]]
}

_dotfiles_yadm_refresh() {
    emulate -L zsh
    setopt pipefail
    umask 077

    local -r cache=$1
    local _yadm_stamp _yadm_count lock_fd attempt repo count tmp
    zmodload zsh/system || return 0
    command mkdir -p -- "$cache" || return 0
    [[ -O "$cache" && -d "$cache" && ! -L "$cache" ]] || return 0
    [[ ! -L "$cache/lock" ]] || return 0
    : >> "$cache/lock" || return 0
    zsystem flock -t 0 -f lock_fd "$cache/lock" || return 0

    # One attempt per minute across all shells, including after failures.
    if _dotfiles_yadm_read_cache "$cache/attempt"; then
        attempt=$(( EPOCHSECONDS - 10#$_yadm_stamp ))
        (( attempt >= 0 && attempt < 60 )) && return 0
    fi
    tmp=$(command mktemp "$cache/.write.XXXXXXXX") || return 0
    trap 'command rm -f -- "$tmp"' EXIT
    print -r -- "$EPOCHSECONDS 0" >| "$tmp" &&
        command mv -f -- "$tmp" "$cache/attempt" || return 0

    repo=$(command yadm introspect repo) || return 0
    [[ -n "$repo" && -d "$repo" ]] || return 0
    count=$(
        command git --no-optional-locks --git-dir="$repo" --work-tree="$HOME" \
            -c core.fsmonitor=false status --porcelain=v1 -z --no-renames \
            --untracked-files=no --ignore-submodules=all |
        {
            local -i n=0
            local record
            while IFS= read -r -d '' record; do
                (( ++n ))
            done
            print -r -- "$n"
        }
    ) || return 0

    # Atomic publication; readers see a complete old or new count, never paths.
    tmp=$(command mktemp "$cache/.write.XXXXXXXX") || return 0
    print -r -- "$EPOCHSECONDS $count" >| "$tmp" &&
        command mv -f -- "$tmp" "$cache/count"
}

_dotfiles_yadm_precmd() {
    emulate -L zsh
    unset DOTFILES_YADM_DIRTY
    [[ "$PWD" == "$HOME" || "$PWD" == "$_dotfiles_yadm_home" ]] || return 0
    (( $+commands[yadm] && $+commands[git] )) || return 0

    local -r cache="${XDG_CACHE_HOME:-$HOME/.cache}/dotfiles/yadm-status-${HOST//[^a-zA-Z0-9_.-]/_}"
    local _yadm_stamp _yadm_count
    local -i age=301 now=$EPOCHSECONDS
    if _dotfiles_yadm_read_cache "$cache/count"; then
        age=$(( now - 10#$_yadm_stamp ))
        if (( age >= 0 && age <= 300 && 10#$_yadm_count > 0 )); then
            export DOTFILES_YADM_DIRTY=$_yadm_count
        fi
    fi

    if (( (age < 0 || age >= 60) && now >= ${_dotfiles_yadm_next_probe:-0} )); then
        typeset -gi _dotfiles_yadm_next_probe=$(( now + 60 ))
        (_dotfiles_yadm_refresh "$cache") </dev/null >/dev/null 2>&1 &!
    fi
    return 0
}

# Run after Starship captures the previous command's status.
add-zsh-hook precmd _dotfiles_yadm_precmd
