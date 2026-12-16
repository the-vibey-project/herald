# ADR 0016: The model is the Claude Code CLI, on the operator's subscription

**Status:** accepted. Amends ADR 0001.

herald drafted every post with a local model (GPT-OSS 20B through Ollama). That was free, but it
was slow (a long article took ten minutes or more), and its drafts were often dropped by herald's
own checks for invented claims. The operator chose to use the Claude Code CLI instead.

`ClaudeCodeLlm` runs `claude -p` once per prompt, with the prompt on stdin and the reply on
stdout. The run is made as narrow as the CLI allows:

- `--tools ""`: the model has no tools. The prompt contains book text, and a model that can run
  commands must never read text it did not write.
- `--strict-mcp-config`, `--disable-slash-commands`, `--setting-sources ""` and
  `--no-session-persistence`: no MCP servers, skills, hooks or user settings, and no session file.
  Plugins and hooks would add seconds to every call and text to every prompt.
- A short system prompt in place of Claude Code's own, so the reply is only what was asked for.
- `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are removed from the child's environment, so the
  CLI always uses the subscription login and can never fall through to a per-token key.

**What changes in ADR 0001.** "Free" means herald adds no bill. A Claude Code run draws on the
operator's existing subscription allowance, which is paid for whether or not herald uses it. That
is the only declared exception. Every channel's `cost_per_post_micros` guard is unchanged, so no
*channel* can cost money. If a run hits the subscription's usage limit, the model call fails, the
channel is reported as an error, and nothing is posted for it.

Every output check from ADR 0003 and ADR 0005 (verbatim quotes, copy detection, fact-check,
quality score) is unchanged and still decides what may be posted.
