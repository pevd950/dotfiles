# Pick a stable palette slot once, using only Zsh builtins. The shared config
# names colors, not hosts; a machine can override the slot in exports-local.zsh.
_dotfiles_starship_host() {
    emulate -L zsh
    local short_host=${(L)HOST%%.*}
    short_host=${short_host//[^a-z0-9_-]/_}
    local -a colors=(YELLOW CYAN BLUE MAGENTA GREEN RED WHITE BRIGHT_BLUE)
    local color
    unset DOTFILES_HOST_ACTIVE
    for color in "${colors[@]}" ORANGE; do
        unset "DOTFILES_HOST_${color}"
    done
    [[ -n "$short_host" ]] || return 0

    local preferred=${(U)DOTFILES_HOST_COLOR}
    if [[ "$preferred" == ORANGE ]] || (( ${colors[(Ie)$preferred]} )); then
        color=$preferred
    else
        local -i pos byte hash=0
        for (( pos = 1; pos <= ${#short_host}; pos++ )); do
            printf -v byte '%d' "'${short_host[pos]}"
            (( hash = ((hash * 37) ^ byte) & 0xffffffff ))
        done
        color=${colors[1 + ((hash ^ (hash >> 16)) % ${#colors})]}
    fi
    if [[ -n "${SSH_CONNECTION:-}${SSH_CLIENT:-}${SSH_TTY:-}" ]]; then
        short_host="🌐$short_host"
    fi
    typeset -gx "DOTFILES_HOST_${color}=$short_host" DOTFILES_HOST_ACTIVE=1
}
_dotfiles_starship_host
unfunction _dotfiles_starship_host
