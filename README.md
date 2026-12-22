# claude-session-links

Links that reopen a [Claude Code](https://code.claude.com/docs) session, for your notes:

```markdown
[Session: podcast pipeline](claude-session://f8dfb0c6-3e6e-459e-897a-2ab5c761d07f)
```

Click one in Obsidian (or anything else that opens links) and a terminal opens with that conversation resumed, in the folder it belongs to. So a note can point to the conversation it came from.

## Alternatives

- Claude Code's [own links](https://code.claude.com/docs/en/deep-links), `claude-cli://open`, open a terminal but always start a new session (as of December 2026).
- The Claude desktop app opens `claude://resume?session=SESSION_ID`. If you want your sessions in the app rather than a terminal, try that first. I found it in [bug reports](https://github.com/anthropics/claude-code/issues/111489), not in the documentation, and haven't tested it.

## Install

Linux only. Needs Python 3 and Claude Code, nothing else.

```bash
git clone https://github.com/pitkanentuukka/claude-session-links
cd claude-session-links
./install.sh          # or name a terminal: ./install.sh kitty
```

Keep the folder: the links open the script in it. If you move it, run `install.sh` again.

Supported terminals: xdg-terminal-exec, ghostty, kitty, wezterm, alacritty, foot, gnome-terminal, konsole, xfce4-terminal, x-terminal-emulator and xterm. Without a name, the first one found in that order is used. Only xfce4-terminal has been tried for real so far; reports about the others are welcome.

## Making links

The easiest way is to let Claude add them. Put this in your `CLAUDE.md`:

```markdown
When you create or substantially edit a note, add a link to this session near the top:
[Session: short description](claude-session://SESSION_ID)
Get the ID with: echo "$CLAUDE_CODE_SESSION_ID"
```

By hand: a session's ID is its file name in `~/.claude/projects/`, without `.jsonl`.

Links only work on the computer that has the session, and only until Claude Code deletes it. It [cleans up old sessions](https://code.claude.com/docs/en/settings) after `cleanupPeriodDays`, so raise that if you want your links to last.

## Safety

Any web page can contain a `claude-session://` link, so the script doesn't trust them:

- The link must be exactly one session ID. Anything else is refused.
- The session must already exist on your computer.
- Nothing from the link goes through a shell.
- Opening a session doesn't send anything to Claude. You continue by typing.

## Uninstall

```bash
rm ~/.local/share/applications/claude-session.desktop
```

## Tests

```bash
python3 -m unittest
```

## License

MIT
