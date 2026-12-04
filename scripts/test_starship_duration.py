"""Exercise the Zsh duration gate and the shared Starship configuration."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DURATION = ROOT / ".config/zsh/starship-duration.zsh"
HOST = ROOT / ".config/zsh/starship-host.zsh"
CONFIG = ROOT / ".config/starship.toml"
ZSH = shutil.which("zsh")
STARSHIP = shutil.which("starship")
PALETTE = ("YELLOW", "CYAN", "BLUE", "MAGENTA", "GREEN", "RED", "WHITE",
           "BRIGHT_BLUE", "ORANGE")


@unittest.skipUnless(ZSH, "requires Zsh")
class DurationTests(unittest.TestCase):
    def test_gate_restores_the_exact_template_only_for_long_wide_prompts(self):
        result = subprocess.run([ZSH, "-fc", '''
            RPROMPT='$(template --right --keep-existing-flags)'
            STARSHIP_CMD_STATUS=1
            STARSHIP_PIPE_STATUS=(1 0)
            source "$DURATION"
            [[ $precmd_functions[-1] == _dotfiles_starship_duration_precmd ]] || exit 2
            for pair in 71:5000 72:4999 72:5000 80:6000 120: 90:invalid 40:10000; do
                COLUMNS=${pair%%:*}
                STARSHIP_DURATION=${pair#*:}
                _dotfiles_starship_duration_precmd
                print -r -- "$COLUMNS/$STARSHIP_DURATION/${RPROMPT:-empty}"
                [[ $STARSHIP_CMD_STATUS == 1 && "${STARSHIP_PIPE_STATUS[*]}" == "1 0" ]] || exit 3
            done
        '''], env={**os.environ, "DURATION": str(DURATION)}, capture_output=True, check=True,
            text=True)
        self.assertEqual(result.stdout.splitlines(), [
            "71/5000/empty", "72/4999/empty", "72/5000/$(template --right --keep-existing-flags)",
            "80/6000/$(template --right --keep-existing-flags)", "120//empty",
            "90/invalid/empty", "40/10000/empty",
        ])

    def test_hook_registration_is_after_starship_and_the_badge(self):
        shell = (ROOT / ".config/zsh/zshrc").read_text()
        self.assertLess(shell.index("starship init zsh"), shell.index("starship-yadm.zsh"))
        self.assertLess(shell.index("starship-yadm.zsh"), shell.index("starship-duration.zsh"))


class PaletteTests(unittest.TestCase):
    def test_palette_backgrounds_are_distinct_and_contrast_is_readable(self):
        def luminance(hex_color):
            values = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
                      for v in values]
            return sum(c * w for c, w in zip(linear, (.2126, .7152, .0722)))

        config = CONFIG.read_text()
        bgs = set()
        for module in ("hostname", *[f"env_var.DOTFILES_HOST_{c}" for c in PALETTE]):
            # Look only through the next blank line, not later modules.
            stanza = config.split(f"[{module}]\n", 1)[1].split("\n\n", 1)[0]
            match = re.search(r"style = 'bold fg:(#[a-f0-9]{6}) bg:(#[a-f0-9]{6})'", stanza)
            self.assertIsNotNone(match, module)
            fg, bg = match.groups()
            self.assertGreaterEqual((luminance(bg) + .05) / (luminance(fg) + .05), 4.5,
                                    module)
            if module != "hostname":
                self.assertNotIn(bg, bgs)
                bgs.add(bg)
            if module == "env_var.DOTFILES_HOST_GREEN":
                self.assertEqual((fg, bg), ("#17251b", "#a6d4a0"))


@unittest.skipUnless(ZSH and STARSHIP, "requires Zsh and Starship")
class RenderTests(unittest.TestCase):
    def test_command_duration_is_right_only_and_host_marker_tracks_ssh(self):
        with tempfile.TemporaryDirectory() as home:
            env = {key: value for key, value in os.environ.items()
                   if not key.startswith(("SSH_", "DOTFILES_HOST_"))}
            env.update(HOME=home, TERM="xterm-256color", HOST_HELPER=str(HOST),
                       DOTFILES_HOST_COLOR="GREEN", STARSHIP_CONFIG=str(CONFIG),
                       STARSHIP=STARSHIP, STARSHIP_SHELL="zsh", DOTFILES_YADM_DIRTY="2")
            def prompt(command):
                return subprocess.run([ZSH, "-fc", command], env=env, cwd=home, check=True,
                                      capture_output=True, text=True).stdout
            setup = 'HOST=testbox; source "$HOST_HELPER"; '
            local = prompt(setup + '"$STARSHIP" prompt --cmd-duration=5000')
            self.assertIn(" testbox ", local)
            self.assertIn("yadm:2", local)
            self.assertNotIn("🌐", local)
            self.assertNotIn("5s", local)
            self.assertIn("\x1b[1m%}➜", local)
            ssh = prompt('SSH_CONNECTION=dummy; ' + setup + '"$STARSHIP" prompt --status=1')
            self.assertIn(" 🌐testbox ", ssh)
            self.assertIn("\x1b[1;31m%}➜", ssh)
            fallback = prompt('export SSH_CONNECTION=dummy; "$STARSHIP" prompt')
            self.assertIn(" 🌐", fallback)
            self.assertFalse(prompt('"$STARSHIP" prompt --right --cmd-duration=4999').strip())
            self.assertIn("5s", prompt('"$STARSHIP" prompt --right --cmd-duration=5000'))


if __name__ == "__main__":
    unittest.main()
