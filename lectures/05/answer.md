# 第5回 解答

## 演習

- 回答モデル（実行時の`[model]`）：gemini-3.5-flash-lite
- 比較した質問：
  - Q1 (single page): "In Lecture 2, what does LoRA freeze and what does it train? What does QLoRA add?" (evidence: Lec 2 p.52)
  - Q2 (multi-page): "In Lecture 3, how does compaction differ from cross-session memory? Do all daily notes become long-term memory?" (evidence: Lec 3 p.13, 39, 40)
  - Q4 (not in materials): "What is the measured average response time and accuracy of our RAG system?"
- 対象資料（全文投入と他の方式で範囲が違う点も記録）：Full text = all 9 documents in the course JSON (438 pages, 228,008 chars of input). Vector search / Tree / Graph = Lectures 1–3 main lectures only (214 pages). The full text also includes the exercise materials, where Q1 appears as an exercise question (confirmed with `grep`). This scope difference affected not only cost but also the model's behavior (see below).

### 各方式の結果

**Q1 (LoRA / QLoRA)**

| 方式 | 回答の要点・正しさ | 引用ページと根拠 | 時間（秒） | 入力／出力トークン数 | モデル応答回数 | 生成API推定費用（USD） |
|---|---|---|---|---|---|---|
| 全文投入 | Partial. Pointed to the right pages but did not explain LoRA/QLoRA; only said "please check the materials" (hint only) | Lec 2 p.51, 52 | 3.52 | 117,023 / 169 | 1 | $0.035529 |
| ベクトル検索 | Correct. Freezes original weights; trains only small matrices A, B (low-rank delta). QLoRA adds 4-bit compression of the original weights | Lec 2 p.51, 52 (stated on p.52) | 7.39 | 3,024 / 243 | 2 | $0.001515 |
| Tree | Correct. Same as vector search, plus "<1% of parameters" and "works on a Colab GPU" | Lec 2 p.51, 52 (full text read for p.51, p.52) | 17.72 | 13,694 / 382 | 6 | $0.005063 |
| Graph | Correct. Same content as vector search | Lec 2 p.51, 52 | 12.34 | 5,769 / 211 | 2 | $0.002258 |

Note: 1 run per condition. Several 503 (overloaded) errors occurred during the session, so times are indicative only.

**Q2 / Q4 (vector search only)**

| 質問 | 回答の要点・正しさ | 引用ページ | 時間（秒） | 入力／出力トークン数 | モデル応答回数 | 生成API推定費用（USD） |
|---|---|---|---|---|---|---|
| Q2 | Correct. Compaction = summarize old history within one session; memory = write outside the context and carry across sessions. Daily notes move to long-term memory only if they pass the nightly review ("dreaming") criteria | Lec 3 p.39, 40, 65 (p.13 not cited) | 3.93 | 4,617 / 369 | 2 | $0.002308 |
| Q4 | Correctly said there are no measured values in the materials; no fabrication | Lec 2 p.13 (as related explanation) | 3.23 | 2,879 / 173 | 2 | $0.001296 |

- 検索だけを実行して見つかったページと、その本文で確認できたこと：`app.retrieval "LoRA QLoRA difference"` returned Lec 2 p.52 (#1), p.51 (#2), p.60, p.47, p.61. p.52 states both answers directly ("freeze original weights, train only a small delta (LoRA); also compress the original weights to 4-bit (QLoRA)"), and p.51 summarizes the same in the PEFT comparison. p.60, p.47 and p.61 are on the same topic (QLoRA exercise, RAG vs. FT) but do not contain the answer, i.e. noise.
- `--trace`で見えたツール呼び出し（ツール名・引数・回数、Treeでたどった目次など）：
  - Vector search: `search_materials({'query': 'LoRA freeze train QLoRA'})` × 1.
  - Tree: `browse_tree({})` (lecture list) → `browse_tree('lec02-main')` → `browse_tree('lec02-main-s045')` (chapter "選んだモデルを、いつ・どう直すか", 18 candidate pages with first lines) → `browse_tree('lec02-main-p051')` (771 chars) → `browse_tree('lec02-main-p052')` (717 chars). 5 tool calls, 6 model responses.
  - Graph: `search_graph({'query': 'LoRA freeze train QLoRA'})` × 1; first seed was p.52. (The trace output is truncated, so the full list of expanded pages was not checked.)
  - Q2 (vector search): split into 2 searches, `search_materials('compaction')` and `search_materials('cross-session memory daily notes long-term memory')`.
- 取得した情報が足りなかった例、取得できたのに回答へ使えなかった例：
  - Retrieved but not used: in full-text mode the model had p.52 in its input and located it, but did not answer. Cause: the last instruction line "宿題の答えそのものは書かず、考え方のヒントで導く" + the exercise materials in the full text, where Q1 appears as an exercise question → the model treated it as homework. Vector/Tree/Graph only see the main lectures, so they answered directly. Same instructions + different context → different behavior.
  - Q2: p.13 (one of the expected evidence pages) was not cited by vector search.
  - No case in which the needed evidence was missing from the search results for Q1.
- 今回の用途に採用したい方式と、その理由・比較条件の限界：Vector search. It gave a correct answer with the right citations at ~1/39 of the full-text input tokens and ~1/23 of the cost. Tree was also correct but needed 6 model responses and was the slowest. Graph added tokens (~1.9×) without adding evidence for this single-page question. Limits: (1) full text has a wider scope (9 docs vs. Lectures 1–3), so the comparison is not strictly fair; (2) only 1 run per condition; (3) Tree/Graph were tested only on the single-page question.
- 気づき・疑問：
  - Fitting in the context ≠ being used: full text located the answer but behaved differently because of what else was in the context.
  - Tree's first-sentence previews were enough to pick the right chapter for this question. Does that still hold for cross-chapter questions?
  - Q4 was handled well: the model distinguished an illustrative example (p.13: "3 out of 5 correct") from actual measured results.

## 宿題

<!-- 基礎・実装・発展のどれか1つに取り組めば完了です。 -->

- 取り組んだレベル：実装 (main). I also did a 基礎 change first; it is kept in both conditions of the 実装 comparison.
- やったこと（変更したファイル・設定・処理、または設計した取得方法）：
  - **基礎** (`app/agent.py`): changed the last line of `INSTRUCTIONS` from「宿題の答えそのものは書かず、考え方のヒントで導く。」to「宿題の答えそのものは書かず、考え方のヒントで導く。ただし講義スライドの内容を確認する質問には、根拠ページを付けて直接答える。」<!-- 要確認: 実際に入れた文言に合わせる -->
  - **実装** (`app/retrieval.py`, `app/config.py`):
    - Added `add_neighbor_pages(hits, window)`: after vector search (top 5), adds the pages before/after each hit.
    - Same document only: pages are looked up by `(document_id, page)` from `load_pages()`, which also keeps the Lectures 1–3 scope (`RAG_DOCUMENT_IDS`).
    - No duplicates: a `seen` set is filled with all original hits before expanding, so p.51 is not added again as a neighbor of p.52.
    - Order: each original hit, then its neighbors right after it. Added pages carry `neighbor_of` (source hit) and `distance: None`.
    - `RAG_NEIGHBOR_WINDOW` in `config.py`, read from an env variable (0 = normal search, 1 = ±1 page), so before/after differ only by this one setting.
    - `search_graph` calls `search(query, neighbor_window=0)`, so Graph seeds are unchanged.
    - `python -m app.retrieval` prints a "(前後ページとして追加: … の隣)" marker for added pages.
  - Sanity check: "LoRA QLoRA difference" → 5 pages (window 0) vs. 11 pages (window 1); `duplicate: False`, `cross-doc: False`.
- 比較した質問と、固定した条件（モデル・対象資料など）：
  - Questions: Q1 (LoRA, Lec 2 p.52), Q2 (compaction/memory, Lec 3 p.13, 39, 40), Q3 "In Lecture 2, Quiz 4: which use case is Fine-Tuning best suited for, and what is the correct answer?" (Lec 2 p.56–57), Q4 (not in materials).
  - Fixed: model (gemini-3.5-flash-lite), materials (Lectures 1–3 main lectures), `RAG_TOP_K` = 5, instructions (with the 基礎 change), vector-search mode. Varied: `RAG_NEIGHBOR_WINDOW` 0 / 1 only.
- 結果（変更前後の回答・根拠、`--trace`の出力、時間・トークン数・生成API推定費用など）：

**基礎 (full-text mode, before → after the instruction change)**

| 質問 | 条件 | 回答 | 引用 | 時間（秒） | 入力／出力トークン数 | 生成API推定費用（USD） |
|---|---|---|---|---|---|---|
| Q1 | before | Hint only, no explanation | p.51, 52 | 3.52 | 117,023 / 169 | $0.035529 |
| Q1 | after | Direct answer (freeze original weights, train small delta; QLoRA = 4-bit compression), plus one hint line at the end | p.51–52 | 5.63 | 117,023 / 248 | $0.035727 |
| Q4 | after (full text) | Correctly said no measured values; no fabrication | lec01 p.35, lec05 p.25 (related) | 3.62 | 117,015 / 165 | $0.035517 |
| Q4 | after (vector search) | Correctly said no measured values; no fabrication | Lec 2 p.13 (related) | 2.71 | 3,199 / 150 | $0.001335 |

**実装 (vector search, `RAG_NEIGHBOR_WINDOW` 0 → 1)**

| 質問 | Window | 検索回数 | モデル応答回数 | 回答 | 引用 | 時間（秒） | 入力／出力トークン数 | 生成API推定費用（USD） |
|---|---|---|---|---|---|---|---|---|
| Q1 | 0 | 1 | 2 | Correct | p.51, 52 | 2.74 | 3,064 / 239 | $0.001517 |
| Q1 | 1 | 1 | 2 | Correct (same) | p.51, 52 | 3.03 | 5,443 / 242 | $0.002238 |
| Q2 | 0 | 2 | 3 | Correct | p.13, 39, 40, 65 | 4.92 | 6,677 / 400 | $0.003003 |
| Q2 | 1 | 1 | 2 | Correct | p.38, 39, 40, 65 (p.13 in input but not cited) | 3.55 | 4,636 / 301 | $0.002143 |
| Q3 | 0 | 1 | 2 | Correct (B) | p.46, 56, 57 | 2.71 | 2,077 / 320 | $0.001423 |
| Q3 | 1 | 1 | 2 | Correct (B) | p.56–57 | 2.64 | 4,969 / 297 | $0.002233 |
| Q4 | 0 | 1 | 2 | Correctly refused | p.13 (related) | 3.25 | 2,919 / 139 | $0.001223 |
| Q4 | 1 | 1 | 2 | Correctly refused | p.13, 28 (related) | 3.44 | 6,715 / 156 | $0.002404 |

Q2 pages with window 1 (from `app.retrieval` with the agent's exact query): original hits p.65, 38, 39, 40, 13; added neighbors p.64, 66, 37, 41, 12, 14.

- 改善した例と、残る失敗・制約：
  - **基礎 improved:** full-text mode now answers Q1 directly instead of giving hints only. Regression check: Q4 is still correctly refused in both full-text and vector-search modes.
  - **基礎 remaining issues:** the model still adds a hint line at the end (it applies both clauses). The full-text answer is less precise than vector search: it calls the trained part "adapter" (a different PEFT method on p.51) and omits low-rank A·B. Input tokens are unchanged (117K), so the fix changes behavior but not cost (still ~23× vector search).
  - **実装 wins:** none on these 4 questions. Answers were correct in both conditions, and neighbor pages never supplied evidence that vector search had missed.
  - **実装 noise:** Q1, Q3, Q4 answers unchanged while input tokens rose +78% to +139%. Q3: my hypothesis (search hits the quiz page, answer on the next page) was wrong, because the answer page p.57 repeats the question and vector search hit it directly.
  - **Q2 caveat:** window 0 used fewer tokens per search but made a redundant 2nd search (all expected evidence was already in the 1st result), so its total was higher (6,677 vs. 4,636). Same query and same top-5 in both runs → this gap comes from run-to-run variation in the agent's decision, not from neighbor pages. In window 1, p.13 was in the input but not cited, possibly buried among the 6 extra pages.
  - **How I checked:** ran `app.retrieval` with the agent's exact query under window 1 and used the `neighbor_of` markers to separate original hits from added pages. This overturned my first reading that p.40 came from neighbor expansion.
  - **Constraints:** 1 run per condition; the agent writes slightly different queries across runs (e.g. Q1 added "add"), so search input was not fully fixed; time differences (≤1.4 s) are within noise.
- 気づき・疑問：
  - Same instructions + different context → different behavior. Scope differences between methods matter beyond token cost.
  - For lecture slides where one slide is a self-contained explanation and vector search already finds it, ±1 page roughly doubles input tokens without improving answers. I would not turn it on by default.
  - It may help when one explanation spans several slides and search hits only one of them. None of my 4 questions was such a case. Next: find such questions, and test expanding only the top-1 hit or only neighbors with the same section title.
  - Question: to separate the agent's decision variability (Q2's extra search) from the effect of a retrieval change, how many runs per condition are enough?
  - AI tool use: I used Claude to interpret traces, draft the neighbor-page code and draft this write-up. I ran all commands myself and verified the `grep` result, the retrieval outputs and the cited page contents.