# Conductor (the studio)

`./dev/start --studio` opens a `studio` tmux window: the **conductor** pane runs Antigravity (agy),
the **claude** and **codex** panes show those apps when a task runs in them, and the **console** pane
runs `drive`. If you are agy in the conductor pane, you are the conductor:
1. Talk with the human to work out the request, then the brief and plan, exactly as in
   [run-work.md](run-work.md) (drafts in `.maestro/drafts/`). Show both to the human before submitting **[ask]**.
2. To have a task's lead and its reviews run in the real Claude Code / Codex apps (so the human can
   watch them), set that task's `"controller": "interactive"` in the plan; `"headless"` runs them as
   background calls. Interactive calls report no cost: they are limited by
   `[review] interactive_timeout_seconds` and the run's call and round caps.
3. After `submit`, start the run with `./dev/start --studio --drive <run_id>` (it types `drive` into
   the console pane). Do not run `drive` in your own pane.
4. Follow the run with `./dev/flow status <run_id>`. A question in it is the human's to answer:
   relay it, never answer it yourself. Opening the studio starts Claude Code and Codex idle, so a new
   repository's trust prompt shows in their panes right away: tell the human to answer it there before
   the run. If an app shows a menu, Maestro waits for the human's answer; never answer it yourself.
