# Keep the right prompt empty unless Starship has a duration worth showing.
# Capturing the template here avoids spawning another Starship on short panes.
typeset -g _dotfiles_starship_right_template=$RPROMPT
autoload -Uz add-zsh-hook

_dotfiles_starship_duration_precmd() {
    emulate -L zsh
    if (( COLUMNS >= 72 )) && [[ ${STARSHIP_DURATION:-} == <-> ]] &&
        (( 10#$STARSHIP_DURATION >= 5000 )); then
        RPROMPT=$_dotfiles_starship_right_template
    else
        RPROMPT=''
    fi
    return 0
}

# Register after Starship calculates duration and captures the exit status.
add-zsh-hook precmd _dotfiles_starship_duration_precmd
