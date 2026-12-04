"""Verify the home prompt reads only a cache while refresh runs elsewhere."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / ".config/zsh/starship-yadm.zsh"


@unittest.skipUnless(shutil.which("zsh") and shutil.which("git"), "requires Zsh and Git")
class StarshipYadmTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="starship-yadm-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.cache = self.root / "cache" / "dotfiles" / "yadm-status-testhost"
        self.env = {**os.environ, "HOME": str(self.home),
                    "XDG_CACHE_HOME": str(self.root / "cache"),
                    "TEST_ROOT": str(self.root), "HELPER": str(HELPER),
                    "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}
        self.stub("yadm", 'printf "%s\\n" "$HOME/.git"')
        git = shutil.which("git")
        self.git = lambda *args: subprocess.run([git, *args], cwd=self.home,
                                                env=self.env, check=True,
                                                capture_output=True)
        self.git("init", "-q")
        (self.home / "sample").write_text("original")
        self.git("add", "sample")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-qm", "fixture")

    def stub(self, name, content):
        p = self.bin / name
        p.write_text("#!/bin/sh\n" + content + "\n")
        p.chmod(0o700)

    def shell(self, body):
        return subprocess.run(["zsh", "-fc", 'HOST=testhost; source "$HELPER"; ' + body],
                              cwd=self.home, env=self.env, check=True, timeout=8,
                              capture_output=True, text=True).stdout.strip()

    def put_cache(self, count, age=0):
        self.cache.mkdir(parents=True, exist_ok=True)
        (self.cache / "count").write_text(f"{int(time.time()) - age} {count}\n")

    def test_badge_visibility_and_expiry(self):
        self.put_cache(2)
        body = '_dotfiles_yadm_precmd; print -r -- ${DOTFILES_YADM_DIRTY:-hidden}'
        self.assertEqual(self.shell(body), "2")
        alias = self.root / "home-link"
        alias.symlink_to(self.home, target_is_directory=True)
        self.assertEqual(self.shell('HOME="$TEST_ROOT/home-link"; source "$HELPER"; ' + body), "2")
        self.assertEqual(self.shell('cd /; ' + body), "hidden")
        self.put_cache(0)
        self.assertEqual(self.shell(body), "hidden")
        self.put_cache(2, age=600)
        # Stop background work in this visibility-only fixture.
        self.assertEqual(self.shell('_dotfiles_yadm_next_probe=$((EPOCHSECONDS+60)); ' + body),
                         "hidden")

    def test_worker_counts_tracked_only_and_never_stores_paths(self):
        (self.home / "sample").write_text("modified")
        (self.home / "do-not-store").touch()
        self.shell('_dotfiles_yadm_refresh "$XDG_CACHE_HOME/dotfiles/yadm-status-testhost"')
        self.assertEqual((self.cache / "count").read_text().split()[1:], ["1"])
        (self.home / "sample").write_text("original")
        self.shell('_dotfiles_yadm_refresh "$XDG_CACHE_HOME/dotfiles/yadm-status-testhost"')
        self.assertEqual((self.cache / "count").read_text().split()[1:], ["1"],
                         "second refresh was rate limited")
        (self.cache / "attempt").write_text("1 0\n")
        self.shell('_dotfiles_yadm_refresh "$XDG_CACHE_HOME/dotfiles/yadm-status-testhost"')
        self.assertEqual((self.cache / "count").read_text().split()[1:], ["0"])

    def test_failed_git_preserves_known_count_and_throttles_retry(self):
        self.put_cache(2, age=70)
        self.stub("git", 'printf called >> "$TEST_ROOT/calls"; exit 1')
        body = '_dotfiles_yadm_refresh "$XDG_CACHE_HOME/dotfiles/yadm-status-testhost"'
        self.shell(body)
        self.shell(body)
        self.assertEqual((self.root / "calls").read_text(), "called")
        self.assertEqual((self.cache / "count").read_text().split()[1:], ["2"])

    def test_prompt_does_not_wait_for_git_and_panels_share_a_lock(self):
        self.stub("git", '''
printf 'called\n' >> "$TEST_ROOT/calls"
i=0
while [ ! -f "$TEST_ROOT/go" ]; do
  i=$((i+1))
  [ "$i" -lt 100 ] || exit 1
  sleep .05
done
printf ' M hidden-path\\0'
''')
        body = '_dotfiles_yadm_precmd; print -r -- "${DOTFILES_YADM_DIRTY:-ready}"'
        try:
            # Git cannot finish until the parent creates 'go' after both prompts return.
            self.assertEqual(self.shell(body), "ready")
            self.assertEqual(self.shell(body), "ready")
        finally:
            (self.root / "go").touch()
        for _ in range(100):
            if (self.cache / "count").exists():
                break
            time.sleep(.03)
        self.assertEqual((self.cache / "count").read_text().split()[1:], ["1"])
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["called"])
        self.assertEqual(self.shell(body), "1")


if __name__ == "__main__":
    unittest.main()
