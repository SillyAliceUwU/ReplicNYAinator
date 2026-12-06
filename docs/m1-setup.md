# M1: talk to your clone on Telegram

The walking skeleton: your Telegram messages go into a Hindsight bank, Hermes recalls from
it, and the clone answers you on Telegram. Every part is crude on purpose; M2 measures it.

Run the `replic` commands where Hermes runs (in WSL, from your ReplicNYAinator folder,
as `uv run replic ...`). If the chat store lives on the Windows side, point at it with
`--db /mnt/c/.../ReplicNYAinator/data/chats.sqlite`.

1. **Import your chats** (issue #14): open ReplicNYAinator.exe, Import tab, choose your
   Telegram export. Only counts come back.
2. **Start Hindsight** the way you usually do. Check it answers at `http://localhost:8888`
   (set `HINDSIGHT_URL` if yours is elsewhere).
3. **Fill the bank:**
   - `replic bank load --dry-run` shows how many days and messages would go in.
   - `replic bank load` sends them to a new bank `alice`. Hindsight extracts facts with its
     own LLM in the background, so a big history takes a while; `replic bank status` shows
     what was sent. Running it again later sends only new days.
4. **Point Hermes at the bank:**
   - `hermes config set memory.provider hindsight`
   - `replic hermes config` shows the settings; `replic hermes config --write` saves them
     to `~/.hermes/hindsight/config.json` (an existing different file is kept unless you add
     `--force`, and then a backup is made).
   - `replic hermes persona --write` saves a starter persona to `~/.hermes/SOUL.md`. It is
     yours to edit.
5. **Start the model server** (llama.cpp with your main model) the way you usually do.
6. **Check everything:** `replic hermes check` (add `--model-url` if llama.cpp is not on
   port 8080). Every line should say `ok`.
7. **Restart Hermes** and talk to it on Telegram (issue #15: ask 10 questions whose answers
   are in your chats, and say how many replies used your memories).

What the settings do:
- The clone recalls only memories tagged `layer:alice` (your chats), plus facts and
  observations, not only observations.
- Everything Hermes saves from your talks with the clone is tagged `layer:clone`, so the
  clone's words never become your memories (D-47). Your own lines in those talks are in that
  layer too for now; they are training material, not memories (D-43).
- Hermes' built-in memory notes are not copied into your bank.
