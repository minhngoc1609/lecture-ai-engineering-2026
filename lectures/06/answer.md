# 第6回 解答

## 演習

<!-- [tool call] の行は、表示された行をそのまま貼り付けてください。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 1 のツールの名前：`glossary_search_glossary`
- STEP 2 の [tool call]：`[tool call]   glossary_search_glossary({'query': '3 levels'})`
- STEP 3 の [tool call]：`[tool call]   fetch_fetch({'url': 'https://modelcontextprotocol.io/'})`
- STEP 4 の [tool call]：`[tool call]   aws_aws___search_documentation({'topics': ['general'], 'search_phrase': 'Amazon S3 versioning overview'})`
- 気づき・疑問：
  - My first `app/mcp_servers.json` edit had two JSON objects pasted one after the other, so the agent failed with "Extra data". Rewriting it as one object (glossary + fetch + aws) and checking it with `python -m json.tool` fixed it.
  - With all three servers, `--list-tools` showed the servers' tools side by side (8 tools after the Basic homework). The model sees only names, descriptions and arguments, in the same form as Lecture 5's tools; it cannot tell that `glossary` runs locally by command and `aws` runs at AWS by URL.
  - Tool names are `server name` + `_` + `tool name`, so tools from different servers do not clash (e.g. `aws_aws___search_documentation`).
  - Token usage for one question: 5,464 (STEP 2), 6,432 (STEP 3), 6,509 (STEP 4) input tokens. Every added server adds tool definitions to every request.
  - The `fetch_fetch` description tells the model "this tool now grants you internet access". A third-party server's description goes straight into the model's context and steers it, which is why we should check a server's provider and documented risks before adding it.
  - With `aws`, the content of my question is sent to AWS; with `fetch`, the server runs in my Codespace but can reach any public host unless restricted (`--allowed-hosts`).

## 宿題

<!-- 基礎・実装・発展のどれか1つに取り組めば完了です。 -->

- 取り組んだレベル：基礎 / 実装 / 発展 (all three)

- やったこと：
  - **基礎 (Basic):** Added one line below the TODO in `app/mcp_server.py`: `server.tool()(tools.get_lecture_summary)`. No change on the agent side.
  - **実装 (Implementation):**
    - Added `make_quiz(lecture: int, num_questions: int = 3)` to `app/tools.py`: a 4-choice quiz (read a definition, pick the term) built from the glossary terms of that lecture. Distractors come from the same lecture; `random.Random(lecture)` makes the output reproducible.
    - Published it in `app/mcp_server.py`: `server.tool()(tools.make_quiz)`.
    - Out-of-range handling. Each message gives the input, the valid range, and what to pass instead:
      - `num_questions` outside 1–5
      - `lecture` with no glossary terms: 99 (does not exist), and 5 (exists, but the glossary only covers lectures 1, 2, 3, 4, 6)
    - Compared two ways of raising the error, changing only that:
      - A: `raise ValueError(...)`
      - C: `raise ToolError(...)` (`from mcp.server.mcpserver.exceptions import ToolError`)
  - **発展 (Advanced):** Researched MCP configuration in Claude Code in the official docs and compared it with `app/mcp_servers.json`. Then installed the Claude Code CLI in Codespaces and checked the course config with `claude mcp list`.
    - Checked on 2026-11-29. Docs: https://code.claude.com/docs/en/mcp-quickstart , https://code.claude.com/docs/en/mcp

- 結果：
  - **基礎 (Basic)** (gemini-3.5-flash-lite)
    - `git status`: only `app/mcp_server.py` changed for this step (`app/mcp_servers.json` was changed in the exercise).
    - `--list-tools`: `glossary_get_lecture_summary` appears.
    - "What do we learn in Lecture 2?" → `[tool call]   glossary_get_lecture_summary({'lecture': 2})`, input 5,942 / output 319 tokens, 2 model responses.
    - `uv run pytest -q`: 21 passed.
  - **実装 (Implementation)**
    - `--list-tools` shows `glossary_make_quiz`, with the docstring as its description and args `lecture` (integer) and `num_questions` (integer, default 3).
    - Normal case: "Create a quiz for Lecture 2." → `[tool call]   glossary_make_quiz({'lecture': 2})`, 3 questions, input 6,046 / output 375 tokens, 2 model responses.

    | Question | A: `ValueError` | C: `ToolError` |
    |---|---|---|
    | What the model received | `[tool error]  glossary_make_quiz -> Error executing tool make_quiz` (no detail) | `[tool error]  glossary_make_quiz -> Error executing tool make_quiz: 第99回の用語は用語集にないため、クイズを作れません。lecture には 1, 2, 3, 4, 6 のどれかを指定してください。` |
    | "Create a quiz for Lecture 99." | Guessed: called `make_quiz(lecture=1)`, then discarded the result and asked the user to choose another lecture. 3 responses, 9,054 input tokens | Said it cannot make one, listed 1, 2, 3, 4, 6 and asked which one. No extra call. 2 responses, 5,803 input tokens |
    | "Create a quiz for Lecture 5." | Investigated with `get_lecture_summary(5)` and wrongly told the user lectures 6 **and 7** were available (7 has a summary but no glossary terms). 3 responses, 8,736 input tokens | Correctly listed 1, 2, 3, 4, 6. 2 responses, 5,805 input tokens |
    | "Create a 10-question quiz for Lecture 2." | Never sent 10: read "1〜5" in the description and called with 5; gave a made-up reason ("limited glossary terms") | Same: called with 5; made-up reason ("用語集の仕様上") |
    | "Call make_quiz with lecture=2 and num_questions=10 exactly; do not change the arguments." | not run | Received `num_questions は 1〜5 の整数で指定してください（入力: 10）。`, did not retry, asked the user whether 5 is OK. 2 responses, 5,817 input tokens |

    - `uv run pytest -q` with version C: 21 passed. Version C is the one submitted.
    - **Why A lost the message:** `mcp/server/mcpserver/tools/base.py` in the installed SDK handles exceptions differently:
      - `except (ToolError, ResourceError)` (comment: "Raised deliberately by the tool") → re-raised as `ToolError(f"Error executing tool {self.name}: {exc}")`, so the text reaches the model as an `isError` result.
      - `except Exception` (comment: "A crash: the exception's own text stays on the server") → `UnexpectedToolError(f"Error executing tool {self.name}")`. The detail only appeared in the server's stderr traceback.
  - **発展 (Advanced): Claude Code**
    - **Where to write the configuration:** the `claude mcp add` command, or JSON files. 3 scopes in 2 files:
      - local (default): `~/.claude.json`, under this project's entry → only me, only this project
      - project: `.mcp.json` at the project root → everyone who clones the repo (meant to be committed)
      - user: `~/.claude.json`, top-level `mcpServers` → only me, all projects
      - If the same name is defined in several scopes, the highest one is used as a whole and fields are not merged: local > project > user > plugin-provided > claude.ai connectors.
    - **Server started by command (counterpart of `"command"`):**
      - CLI: `claude mcp add <name> -- <command> [args...]` (`--env KEY=value` for env vars)
      - JSON: `"command"`, `"args"`, `"env"`; `"type": "stdio"` is optional (no `type` = stdio)
    - **Server connected by URL (counterpart of `"url"`):**
      - CLI: `claude mcp add --transport http <name> <url>`. Use `--header "Authorization: Bearer …"` for a token; OAuth via `/mcp` or `claude mcp login <name>`. SSE is deprecated.
      - JSON: `"type": "http"` + `"url"` (+ `"headers"`). An entry with `url` but no `type` is a configuration error.
    - **Comparison with `app/mcp_servers.json`:**

      | | app/mcp_servers.json | Claude Code |
      |---|---|---|
      | Root key | `mcpServers` | same |
      | Location | one fixed file in the repo | 3 scopes (`.mcp.json`, `~/.claude.json`) or `claude mcp add` |
      | Command server | `command` + `args` | same (+ optional `type: "stdio"`, `env`) |
      | URL server | `url` only | `type: "http"` + `url` required |
      | Auth | none | OAuth, headers |
      | Scope | read only by the course agent | local / project / user, precedence without merging |
      | Safety | every listed server is started | project servers need user approval; credential env vars (e.g. `ANTHROPIC_API_KEY`) are not expanded in a remote server's `url`/`headers` |
      | Check | `--list-tools` | `claude mcp list`, `claude mcp get <name>`, `/mcp` |

    - **What I verified myself** (Claude Code v2.1.332 in Codespaces, 2026-11-29):
      1. Copied the course config as `.mcp.json` (aws has `url` only) → `claude mcp list`:
         ```
         [Has warnings] Project config (shared via .mcp.json)
         Location: /workspaces/lecture-ai-engineering-2026/.mcp.json
          └ [Warning] [aws] mcpServers.aws: Skipped — MCP server "aws" has a "url" but no "type"; add "type": "http" (or "sse" / "ws") to this entry
         ```
      2. Added `"type": "http"` to aws → `claude mcp list`:
         ```
         fetch: uvx mcp-server-fetch==2026.11.11 --no-readability-js - ⏸ Pending approval (run `claude` to approve)
         aws: https://knowledge-mcp.global.api.aws (HTTP) - ⏸ Pending approval (run `claude` to approve)
         ```
      3. Removed `.mcp.json` afterwards (not committed).

- 気づき・疑問：
  - **基礎 (Basic):** The agent asks the server for its tool list at every start, so a tool added on the server side was usable without touching the agent. The model passed `lecture=2` as an integer, following the type hint in the published schema.
  - **実装 (Implementation):**
    - How an error is raised decides whether the model can read it. With a generic error (A), the model guessed: an extra call and about +50% tokens. It also borrowed another tool's range and gave wrong information (lecture 7). With `ToolError` (C), it stopped guessing, used about 35% fewer tokens, and asked the user instead of silently changing the request.
    - Hiding crash details is a sensible default for security (internal paths, data), so a tool must opt in with `ToolError` for messages meant for the model.
    - The description prevented errors before they happened: the model never sent `num_questions=10` unless forced. But because the description gives the limit without the reason, the model invented one. Next fix: state in the docstring that 5 is this tool's limit, not the number of terms.
    - Limitation: 1 run per condition; A's forced-10 case was not run.
  - **発展 (Advanced):**
    - The course file does not work as-is in Claude Code: the `aws` entry is skipped until `"type": "http"` is added. The `mcpServers` format is "almost" shared across clients, but small differences break it.
    - Claude Code adds safety layers the course agent lacks. Project servers wait for approval, even a local command server like fetch, so a cloned repo's `.mcp.json` cannot run processes on my machine without my consent. Credential variables are also not sent to remote URLs/headers. This matches Lecture 6 Part 2: minimum permissions, and don't trust a server blindly.
    - Scopes separate team-shared servers (`.mcp.json`, committed) from personal or credential-bearing ones (local/user).
    - Question: the course agent starts every server in the config without asking. Should a course or team agent also have an approval step for servers added by others?
  - AI tool use: I used Claude to design `make_quiz`, interpret traces and find the official docs. I ran every command myself and checked the SDK source (`base.py`), the trace lines, and the `claude mcp list` output.