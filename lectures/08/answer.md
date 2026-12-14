# 第8回 解答

## 演習

<!-- 終わらなかった STEP は、空欄のままでかまいません。 -->

- Verdicts of STEP 1-3: STEP 1 pass, STEP 2 fail (citation and expected-lecture rules), STEP 3 pass
- Why STEP 2 failed: the only condition that differed between the two runs was instructions_sha.
  The search results had page numbers, so the cause was deleting the citation instruction

## 宿題

<!-- 基礎・実装・発展のどれか1つに取り組めば完了です。 -->

- 取り組んだレベル：基礎 / 実装 / 発展
    ### 基礎
- 選んだレベル: Basic
- やったこと:
  Ran the same gate 3 times with the backup model, changing only the environment variable
  (no code change):
  `AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model`
  Confirmed that "Changed from the baseline" showed only the model, then compared the summary
  with the baseline and with the STEP 1 run in MLflow.

- 結果:
  - Verdict: Pass — all regression cases passed in all 3 runs (pass rate <1.00>)
  - Citation rate: 1.00 ± 0.00 (baseline 1.00 ± 0.00); search error rate 0.00 (baseline 0.00)
  - Model responses per question: 2.00 (baseline 2.33)
  - Time per question: mean 3.2 s, median 3.0 s, max 4.1 s (baseline mean 2.6 s)
  - Tokens: <backup> vs <baseline>; model_version: <gemini-3.1-flash-lite-xxxx>
  - Decision: It can serve as a fallback during an outage. Quality was the same as the baseline,
    and it needed fewer model calls per question. It was about 0.6 s slower on average, but
    the max was only 4.1 s, so there was no long-tail delay.

- 気づいたこと・疑問:
  - Quality was identical, so the differences were only in speed and number of calls. Even
    though the backup model made fewer calls, it was slower per question, so fewer requests
    does not mean lower latency.
  - With only 3 runs × 3 questions, the sample is small. Before relying on it in production,
    I would test more questions and compare with the median and max, not just the mean.
  - The model name in AIE_MODEL is an alias, so model_version should be recorded to know
    which exact version passed the gate.

    ### 実装

- やったこと:
  Added a rule `cited_pages_retrieved` to `check_answer` in `app/gate.py`: every page cited in
  the answer must be among the pages returned by `search_materials` (`retrieved`).
  - The existing `CITATION` regex captures only the lecture number, not the page, so I added a
    separate regex `CITED_PAGE` that captures both, and kept `CITATION` unchanged.
  - `extract_cited_pages()` returns all (lecture, page) pairs, including extra pages like
    「第2回・PDF p.51、p.52」 (it keeps reading right after each match).
  - The rule passes when `cited_pages <= retrieved` (subset). If there is no citation, this rule
    returns True because the existing citation rule already fails it.
  - Added `'cited_pages_retrieved': '引用ページ'` to `CHECK_NAMES`.

- 結果:
  - Check commands: 第2回・PDF p.52 with retrieved {(2, 52)} → True; p.99 → False
  - Multi-page check: 「第2回・PDF p.51、p.52 と 第3回・PDF p.7」 → {(2, 51), (2, 52), (3, 7)}
  - pytest: 28 passed
  - Gate (`--name new-rule`): all 3 regression cases passed, including the new rule (引用ページ ✓).
    Pass rate 1.00, citation rate 1.00, mean 2.3 s, median 2.2 s, max 2.9 s. Verdict: Pass

- 気づいたこと・疑問:
  - The old citation rule only checked the format, so an invented page like p.99 would have
    passed. The new rule catches made-up page numbers.
  - My first version failed with "no such group" because I assumed the regex had named groups.
    I had to read the existing code before extending it.
  - Stage 0 said "changed from the baseline: none" even though I edited gate.py, because the gate
    code is not one of the inputs that determine the answer. This means a change to the gate itself
    is not detected by the gate, so it needs protection such as CODEOWNERS or required review.
  - Formats like "p.51-52" (ranges) are not handled yet.

  ### Advanced

- やったこと:
  Copied `lectures/08/gate.yml` to `.github/workflows/gate.yml` on the lec08 branch (created on
  the GitHub web page), registered `GEMINI_API_KEY` as an Actions secret, and opened a PR from
  `lec08-gate-test` to `lec08` in my own fork. The test branch deleted the citation instruction
  (「根拠ごとに「第N回・PDF p.N」を付ける…」) from `app/agent.py`. Then I reverted it with
  `git revert` and pushed again. The PR was closed without merging.

- 結果:
  - 1st run (before adding the Actions secret): ✓ in 16 s, but Stage 1 was skipped and only the
    "API key is not registered" warning ran. The gate showed green without checking any answers.
  - After adding the secret and re-running: ✗ (exit code 1).
    - Stage 0: 28 passed; "changed from the baseline: 指示 (instructions)", so Stage 1 was required
    - Stage 1: all 3 cases failed on 出典 and 根拠の回. Pass rate 0.00, citation rate 0.00
      (baseline 1.00). Verdict: 不合格 — "this change is stopped by the gate"
  - After `git revert`: ✓. Stage 0 "changed: none", Stage 1 all 3 cases passed on all 5 rules
    (pass rate 1.00, mean 1.9 s). Verdict: 合格

- 気づいたこと・疑問:
  - Unit tests (Stage 0) passed in both cases. Only the LLM-based Stage 1 caught the regression.
  - A missing API key makes the gate green, because the warning step does not fail the job.
    Anyone who can remove the secret or edit the workflow can skip Stage 1. The job should fail
    when the key is missing, at least for PRs to the protected branch.
  - My new rule (引用ページ) stayed ✓ in the failing run, because there were no citations (an
    empty set is a subset of retrieved). This is intended: the citation rule already catches it.
  - Edits to `app/gate.py` or the workflow are not seen as a "change" by the gate itself.
    To stop people who modify the code from rewriting the gate:
    - Branch protection / rulesets on main: require the `gate` status check to pass, require a
      pull request review before merging, and block direct pushes and force pushes
    - CODEOWNERS: put `.github/workflows/`, `app/gate.py`, `data/eval/` and the baseline files
      under a separate owner, and enable "Require review from Code Owners", so changes to the
      gate need someone else's approval