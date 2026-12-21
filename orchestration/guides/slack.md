# Slack approvals

Optional, and only when the human asks for it or agrees to it **[ask]**.

If the human wants to answer questions from their phone and
`./dev/flow slack serve --help` works on this pin: add `extras = ["slack"]` to `[runtime]` and
rerun `./dev/bootstrap` (this installs `slack_sdk`; it is the one `[runtime]` edit you may make
without an upgrade request), then add
```toml
[slack]
approver_config = "~/.config/maestro/slack-approver.json"
```
and run `./dev/flow slack serve` beside `drive`. The approver file and the Keychain tokens are the
human's to create; never read, print or copy a token. If `slack serve` is missing, the pinned
runtime predates Slack: say so, and do not change the pin.
