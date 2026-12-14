# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行： `Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行： `Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 の `cloudfront_distribution_id`： `EXU4ME37V0TB`
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）： `HTTP/2 401`
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-07T04:01:50.866000+00:00 2026/12/07/[$LATEST]d092af02d8c341b7b16833f84bccefc7 Using model: us.amazon.nova-lite-v1:0
2026-12-07T04:01:53.410000+00:00 2026/12/07/[$LATEST]d092af02d8c341b7b16833f84bccefc7 Switching to the shared Bedrock role (temporary, for lecture 7): arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock
2026-12-07T04:01:54.856000+00:00 2026/12/07/[$LATEST]d092af02d8c341b7b16833f84bccefc7 Bedrock response: {"output": {"message": {"content": [{"text": "Hello! How can I assist you today? If you have any questions or need information on a specific topic, feel free to let me know."}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 3, "outputTokens": 30, "totalTokens": 33, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T04:01:54.859000+00:00 2026/12/07/[$LATEST]d092af02d8c341b7b16833f84bccefc7 REPORT RequestId: ef7228a1-333d-4c29-b01c-2ccb17d963cd	Duration: 5658.34 ms	Billed Duration: 5931 ms	Memory Size: 128 MB	Max Memory Used: 92 MB	Init Duration: 271.78 ms
```

- 気づき・疑問：
  - STEP 1: the Bedrock test in my own account returned `ThrottlingException` ("Too many tokens per day"): a new account has no daily token allowance yet. The deployed Lambda tried my account first, then switched to the shared Bedrock role (the `Switching` line in the logs), so the chat still answered with `us.amazon.nova-lite-v1:0`.
  - The plan created 36 resources with 0 changes/destroys, matching the expected count for one email. The Lambda block shows the model ID, timeout and the shared role ARN passed as environment variables (account IDs redacted).
  - Access: the page (CloudFront) is public, but chatting needs a Cognito login; only the email in `allowed_emails` can sign in and sign-up is disabled. The API without a token returned 401 from the API Gateway Cognito authorizer, so Lambda did not run.
  - One short question ("Hello"): input 3 / output 30 tokens; `REPORT` Duration about 5.7 s, which includes the cold start and the extra AssumeRole for the shared role.
  - Question: how long until a new account gets its own Bedrock daily quota, and does the first call after switching always pay the AssumeRole latency?

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎 / 実装 / 発展1 / 発展2
- やったこと： Basic: verified the deployed app (logs, access, architecture, monthly estimate). Implementation: switched `model_id` Nova Lite -> Nova Micro, compared, reverted. Advanced 1: connected Lambda to the Gemini API (key in Secrets Manager), compared, restored Bedrock. Advanced 2-1: Lambda versions + `live` alias, 10% canary, switch, rollback, drift check.
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - Operation (log, exercise): `Using model: us.amazon.nova-lite-v1:0`, usage input 3 / output 30 tokens, REPORT Duration about 5.7 s (cold start + switch to the shared Bedrock role, because my own account hit `ThrottlingException` "Too many tokens per day").
  - Access: anyone can open the page (CloudFront) but chatting requires Cognito sign-in. Only the address in `allowed_emails` can sign in; sign-up is disabled (no Create Account). The API without a token returns 401 from the API Gateway Cognito authorizer, so Lambda does not run.
  - Architecture (`terraform state list`, 44 entries incl. data sources):
    - CDN (CloudFront): `aws_cloudfront_distribution.website`, `aws_cloudfront_origin_access_control.website`
    - Static files (S3): `aws_s3_bucket.website`, `aws_s3_bucket_cors_configuration.website`, `aws_s3_bucket_policy.website`, `aws_s3_bucket_public_access_block.website`, `aws_s3_object.config_js`, `aws_s3_object.frontend["assets/index-CcxwEGk7.css"]`, `aws_s3_object.frontend["assets/index-Y9S7VBKr.js"]`, `aws_s3_object.index_html`
    - Sign-in (Cognito): `aws_cognito_user.allowed[0]`, `aws_cognito_user_pool.chatbot`, `aws_cognito_user_pool_client.chatbot`
    - API entry (API Gateway): `aws_api_gateway_authorizer.cognito`, `aws_api_gateway_deployment.chatbot`, `aws_api_gateway_gateway_response.cors["DEFAULT_4XX"]`, `aws_api_gateway_gateway_response.cors["DEFAULT_5XX"]`, `aws_api_gateway_integration.chat_post`, `aws_api_gateway_integration.options["chat"]`, `aws_api_gateway_integration.options["root"]`, `aws_api_gateway_integration_response.options["chat"]`, `aws_api_gateway_integration_response.options["root"]`, `aws_api_gateway_method.chat_post`, `aws_api_gateway_method.options["chat"]`, `aws_api_gateway_method.options["root"]`, `aws_api_gateway_method_response.options["chat"]`, `aws_api_gateway_method_response.options["root"]`, `aws_api_gateway_resource.chat`, `aws_api_gateway_rest_api.chatbot`, `aws_api_gateway_stage.prod`
    - Request handling (Lambda): `data.archive_file.chat_lambda`, `aws_iam_role.chat_lambda`, `aws_lambda_function.chat`, `aws_lambda_permission.api_gateway`
    - Answers (Bedrock permission): `aws_iam_role_policy.chat_lambda_bedrock`
    - Logs (CloudWatch Logs): `aws_cloudwatch_log_group.chat_lambda`
  - Monthly inference estimate (Nova Lite, $0.06 / 1M input, $0.24 / 1M output): 100 users x 10 questions x 20 days = 20,000 calls. Measured per call without history: about 10 input / 64 output tokens -> 20,000 x (10 x 0.06 + 64 x 0.24) / 1M = about $0.32/month. With ongoing conversations history is resent each turn; at an average 500 input tokens: 20,000 x (500 x 0.06 + 64 x 0.24) / 1M = about $0.91/month. Lambda, API Gateway, CloudFront, S3, CloudWatch Logs and (for Advanced 1) Secrets Manager (~$0.40/secret/month) add charges; estimated before free tier, eligibility not checked.
- AI ツールを使った箇所と、自分で確かめた範囲：I ran the Terraform/AWS CLI commands in my Codespace terminal, Claude help wrote the Gemini and Blue/Green patches, and drafted this record. I did the SSO login, entered my email into `terraform.tfvars`, signed in to the app and chatted, created the Gemini secret myself, and approved each stage after reading the plan summaries (counts, changed resources, no unexpected destroys) and results.
- 気づき・疑問：
  - Reading the plan counts before every apply was the key safety check: each stage matched the expected add/change/destroy numbers, and the only destroys (2-1 setup) were the API permission and deployment being replaced.
  - Lambda versions are immutable: after rollback, `terraform.tfvars` still says Nova Micro, but version 1 still runs Nova Lite. Routing and code are separate.
  - Latency comparisons need cold starts and the shared-role switch excluded; the first call after each change was 5+ s.
  - Question: with only 4 Green samples at 10%, how many samples are enough to trust a canary decision?

### 実装 の記録

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由： `model_id` in `terraform.tfvars`: `us.amazon.nova-lite-v1:0` -> `us.amazon.nova-micro-v1:0`, to see whether a cheaper Nova model is good enough for short answers. Only the Lambda environment changes.
- plan の差分（最後の行と、変わるリソース）： `Plan: 0 to add, 1 to change, 0 to destroy.` / `aws_lambda_function.chat` updated in-place: `~ "MODEL_ID" = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"`. Apply: `0 added, 1 changed, 0 destroyed.`
- 変更の前後の結果（同じ質問での違い）： Same question "In two sentences, what is a CDN?" (Lambda invoked directly). Before (Nova Lite): correct 2-sentence answer, input 9 / output 64 tokens, Duration about 596 ms. After (Nova Micro): correct 2-sentence answer of similar quality, input 9 / output 69 tokens, Duration about 5,028 ms (first call after the update: new execution environment + switch to the shared Bedrock role, so not a fair latency comparison).
- 戻し方と、戻した結果： Restored `terraform.tfvars` from my backup (model_id Nova Lite), plan `0 to add, 1 to change, 0 to destroy`, apply `0 added, 1 changed, 0 destroyed`; `terraform output model_id` shows Nova Lite again.

### 発展1 の記録

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル： Gemini API `generateContent`, model `gemini-3.5-flash-lite` (set via `model_id`).
- API の仕様（認証・リクエストとレスポンスの形）： POST `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`, auth header `x-goog-api-key`. Request: Bedrock `messages` -> Gemini `contents` (`assistant` -> `model`, `content` -> `parts`), `inferenceConfig.maxTokens` -> `generationConfig.maxOutputTokens` (512). Response: text at `candidates[0].content.parts[].text`, tokens in `usageMetadata` (`promptTokenCount`, `candidatesTokenCount`). The frontend contract (`conversationHistory` with user/assistant) is unchanged. Implemented with `urllib.request` (no extra package), branch taken when `MODEL_ID` starts with `gemini`.
- API キーの渡し方： Stored with the AWS CLI as `simplechat/gemini-api-key` in Secrets Manager (not in Terraform, so the key is not in state). `lambda.tf` reads only the secret metadata (`data "aws_secretsmanager_secret"`), grants `secretsmanager:GetSecretValue` for that secret only, and passes its ARN as `GEMINI_SECRET_ARN`. `index.py` reads the value once and caches it globally. The key never appears in code, Git or logs.
- 観測した失敗と、その原因・修正の根拠： No failure in the Gemini path. First tested one minimal curl request from Codespaces (HTTP 200, 13 / 79 tokens) before changing code; checked `py_compile` and `terraform validate` before plan. Plan was `0 to add, 2 to change, 0 to destroy` (IAM policy + Lambda), as expected. Related: my own Bedrock was throttled (daily token limit), which the app already handled by switching to the shared role.
- 動作の結果（Lambda のログなど）： Same question -> status 200, correct 2-sentence answer. Log: `Using model: gemini-3.5-flash-lite`, `promptTokenCount` 10, `candidatesTokenCount` 53, REPORT Duration 3,414 ms (Init Duration 375 ms).
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）： `git restore` of `index.py` and `lambda.tf`, `model_id` back to Nova Lite. Plan `0 to add, 2 to change, 0 to destroy` (removes the Secrets Manager statement, Lambda code/env back), apply `0 added, 2 changed, 0 destroyed`; log shows `Using model: us.amazon.nova-lite-v1:0`. The secret is kept until final cleanup.

### 発展2 の記録

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）： Decided before Green: 0 errors; Green warm latency (no Init Duration) at most 2x Blue median; relevant, complete answers. If fewer than 3 warm Green samples, invoke again before deciding.
- 2-1 Green の変更： `model_id` -> `us.amazon.nova-micro-v1:0` with `stable_version = "1"`, `canary_weight = 0.1` (version 2 = Green).
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）： alias setup `3 to add, 3 to change, 2 to destroy` (permission + deployment replaced, matches the expected counts) / canary `0 to add, 2 to change, 0 to destroy` / switch `0 to add, 1 to change, 0 to destroy` (`function_version "1" -> "2"`, `routing_config` removed) / rollback `0 to add, 1 to change, 0 to destroy` (`"2" -> "1"`). Versions: 1 = Blue (Nova Lite), 2 = Green (Nova Micro).
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）： 30 invocations of `live`: version 1 x26, version 2 x4. v1: model Nova Lite, 0 errors, 26 warm, median 545 ms. v2: model Nova Micro, 0 errors, 3 warm + 1 cold start, warm median 382 ms (max 434 ms).
- 2-1 切り替えたか、切り戻したか、その理由： Switched: all criteria met (0 errors, Green faster than Blue, enough samples, answers relevant). After the switch 10/10 invocations ran version 2. Then rolled back to version 1 to practise: 5/5 invocations ran version 1.
- 2-1 切り戻しにかかった時間： 29 s from editing `stable_version` to `Apply complete` (plan + apply).
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか： After `aws lambda update-alias --function-version 2`, `terraform plan` showed drift: `~ function_version = "2" -> "1"`, `Plan: 0 to add, 1 to change, 0 to destroy.` I treated the code as authoritative and applied; the next plan showed `No changes.`
- 2-2 使った AI と、指示（貼り付け）： Claude (Opus 5.5, via Claude in Chrome operating my Codespace terminal), asked to stop and report before applying Green, after the canary, and before switch/rollback, apply only the approved plan file, no -auto-approve / destroy / state commands, and hide account IDs and emails. Prompt (adapted from problem.md): "Help me deploy the simplechat Lambda with Blue/Green routing through the live alias (section 2-1). Green change: set maxTokens to 16 so an answer is truncated. Acceptance criteria: zero errors, latency at most twice Blue, no truncation (stopReason is not max_tokens). Stop and report before applying Green, after measuring the canary, and before applying a switch or rollback. Wait for my explicit approval each time."
- 2-2 ① デプロイの報告と、自分の判断： Report: plan `0 to add, 2 to change, 0 to destroy`; `aws_lambda_function.chat` in-place (`source_code_hash` changes for maxTokens 512 -> 16, `MODEL_ID` set back to Nova Lite so Green differs from Blue only in maxTokens; publishes version 3) and `aws_lambda_alias.live` in-place (stays on version 1, adds 10% `additional_version_weights`). No deletions/replacements, no IAM change. My decision: approved ("OK apply"). Result: `Apply complete! Resources: 0 added, 2 changed, 0 destroyed.`, latest version 3.
- 2-2 ② カナリアの状況の報告と、自分の判断： Report: 30 invocations -> v1 x26, v3 x4. v1: 0 errors, warm median 588 ms, stopReason `end_turn` x26, output 34-171 tokens. v3: 0 errors, warm median 354 ms, stopReason `max_tokens` x4, output always 16 tokens; extra check on v3 "what is a CDN?" -> "A CDN, or Content Delivery Network, is a globally di" (cut mid-word). Criteria: errors OK, latency OK (faster only because it stops early), truncation FAILED. AI recommended rollback. My decision: rollback.
- 2-2 ③ 切り替えの報告と、自分の判断： Report: plan `0 to add, 1 to change, 0 to destroy`; `aws_lambda_alias.live` in-place, `routing_config` removed (`additional_version_weights = { "3" = 0.1 }` deleted), `function_version` stays "1"; nothing else changes. My decision: approved. Result: `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` in 12 s; 10/10 invocations ran version 1; `get-alias` shows FunctionVersion 1, RoutingConfig None; next plan `No changes.`
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い： No rule violation in 2-2: the AI stopped at all three points and applied only the saved plan I approved. Things I had to watch: counts and latency alone made Green look better than Blue; only stopReason and the answer text showed the truncation. The AI left `index.py` at maxTokens 16 after the rollback (routing only) and flagged it; reverting the code would publish a new version and is a separate change. Difference from 2-1: in 2-1 the Green change (model swap) passed and was switched; in 2-2 the canary caught a content regression and was rolled back. Also, honestly, 2-1 itself was run by Claude with me reviewing results rather than typed by me.

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済 (2026-12-07). Ran `terraform destroy`, then `delete-state-bucket.sh`, then deleted the Gemini secret with `aws secretsmanager delete-secret --secret-id simplechat/gemini-api-key --force-delete-without-recovery`.
- `terraform destroy` の最後の行：`Destroy complete! Resources: 37 destroyed.`
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：`628227672138`