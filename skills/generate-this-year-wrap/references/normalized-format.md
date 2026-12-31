# Normalized format

UTF-8 JSON Lines, one line per **user** message. Pass it with `--import FILE` (can be repeated, and combined with `--source`).

```json
{"ts": "2026-05-04T21:13:00+07:00", "session": "abc", "source": "chatgpt", "origin": "human", "project": "/home/me/code/garden", "title": "Watering plan", "text": "make a watering plan for my balcony"}
```

| Field | Needed | Meaning |
|---|---|---|
| `ts` | yes | ISO 8601 with offset, or epoch seconds or milliseconds |
| `session` | yes | id of the chat, stable per chat |
| `source` | yes | short name of the tool |
| `origin` | no | `human`, `agent`, or leave it out. Anything else counts as unclear and is **not** counted as the user's |
| `project` | no | absolute folder, used for the work/personal split. Without it the chat is personal |
| `title` | no | chat title |
| `text` | no | what the user typed. Needed for habits and excerpts. The script masks it before you read it |
| `id` | no | unique message id. Repeated ids are dropped |

Do not include AI replies, tool output or attached file contents. Write the file to the output folder, not into a repo, and delete it afterwards if the user wants.
