# Tools without a built-in reader

Built in: Claude Code, Cursor, VS Code Copilot. For anything else, turn that tool's history into the format in `normalized-format.md`. **Nothing on this page was tested on real data.** Tell the user that.

## Order of work

1. Ask the tool itself: a history, export or session-list command in its help or official docs.
2. Look for local history, read-only. List file names and sizes first, do not print contents. Places to look:

   | Tool | Where to look (may differ per version) |
   |---|---|
   | Gemini CLI | `~/.gemini/tmp/*/chats/` |
   | Codex CLI | `~/.codex/sessions/`, `~/.codex/history.jsonl` |
   | OpenCode | `~/.local/share/opencode/` |
   | Copilot CLI | `~/.copilot/` |
   | Others | `~/.<tool>/`, `~/.config/<tool>/`, `~/.local/share/<tool>/`, `~/Library/Application Support/<Tool>/`, `%APPDATA%\<Tool>\` |

3. No local history (ChatGPT, Claude or Gemini on the web): ask the user to request the data export in that product's settings and give you the downloaded file. ChatGPT and Claude exports contain a `conversations.json`.

## Converting

- Check the structure by printing keys and types only, never values.
- Write a small converter in the output folder. Open files and databases read-only: for SQLite use `file:...?mode=ro`.
- Keep user messages only. Skip replies, tool results, system text and attachments.
- `origin`: `human` only with evidence, such as a chat typed in an interactive app. Scripted or scheduled runs and subagents are `agent`. Not sure: leave it out.
- Use timestamps from inside the file. File dates only as a last resort, and tell the user.
- Compare your count with what the tool shows before you go on.

Then run `scan --import FILE` and continue with the normal steps.
