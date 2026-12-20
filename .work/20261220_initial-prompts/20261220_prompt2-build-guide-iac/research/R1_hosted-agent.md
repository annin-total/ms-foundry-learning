# R1：hosted agent／MAF Python の裏取り（プロンプト2 用の調査メモ）

- 確認日：2026-12-20（全項目）
- 調査範囲：Microsoft Learn（MCP）、PyPI JSON API、公式 GitHub（`microsoft/agent-framework` タグ `python-1.29.0` と main、`microsoft-foundry/foundry-samples` main）
- 位置づけ：作業記録（正本ではない）。確定した内容は docs（02_design、99_verification-log、ADR）へ反映すること
- 凡例：【事実】一次情報で確認、【推測】根拠からの推論、【要確認】未確定（実機 IC- で確認）
- Context7 は使用せず、ソースコード（リリースタグ）を直接参照して API シグネチャを確認

---

## 0. 設計に影響する差分（先に要約）

| # | 既存設計（02_design ほか） | 確認結果 | 影響箇所 |
|---|---|---|---|
| D1 | ホスティングパッケージ `agent-framework-foundry-hosting-*`（RC） | プロトコル別パッケージ。Responses は **`agent-framework-foundry-hosting-responses` 1.0.0rc2**（共有の `agent-framework-foundry-hosting` 1.0.0rc1 を自動導入）。import は `agent_framework.foundry` から | §6.6、requirements.txt |
| D2 | ワークフローを hosted agent として公開（方式未確定。Q-15） | **`ResponsesWorkflowHostServer`（ネイティブ Workflow 用ホスト）** を使う。`workflow.as_agent()` を `ResponsesHostServer` に渡す方式は RC で**拒否**される。ワークフローは**リクエストごとに組み立てるファクトリ**と `parse_input` が必須 | §8.1、app/workflow の構成 |
| D3 | 環境変数 `APPLICATIONINSIGHTS_CONNECTION_STRING` を「注入されない場合のみ設定」 | **予約名で設定不可**（設定するとバージョン作成が失敗し得る）。プロジェクトに App Insights 接続があるとプラットフォームが注入。→ **プロジェクトの App Insights 接続（category `AppInsights`）を IaC で作る**ことが必須 | §6.5、§6.6、§10、Bicep |
| D4 | 環境変数 `MODEL_DEPLOYMENT_NAME` | 公式サンプル・azd の慣例は **`AZURE_AI_MODEL_DEPLOYMENT_NAME`**（Foundry はモデル名を注入しない）。`FOUNDRY_`／`AGENT_` 接頭辞は予約 | §6.6 の環境変数表、P- |
| D5 | `agent.yaml`（エージェント定義） | **`agent.yaml`／`agent.manifest.yaml` は非推奨**。`azure.yaml` 1 ファイルに集約（`host: azure.ai.agent`＋`codeConfiguration`） | 03_build のファイル構成 |
| D6 | 実行 ID は「エージェント固有 ID かプロジェクト MI か」（Q-19） | **エージェントごとの Entra Agent ID（instance identity）**。作成時に生成、**以後のバージョンでも同一**。プロジェクト MI はコードから使えない。`instance_identity.principal_id` で取得 | §5.1、§5.2、IC-07 |
| D7 | モデル呼び出しのロールは自動付与か（Q-19／Q-20） | **ロール付与不要**（暗黙アクセス）。条件：**プロジェクトエンドポイント経由の Responses API**（`FoundryChatClient` は Responses API を使用）。Chat Completions やアカウントレベル端点は 401 | §5.2 の最終行を削除・簡素化 |
| D8 | 学習者ロール「Foundry User（旧 Azure AI User）」【推測】 | 公式はデプロイに **Foundry Project Manager（プロジェクトスコープ）** を推奨（データプレーン＋Foundry User の割り当て権限）。Foundry User でもバージョン作成・呼び出しは可。Owner／Contributor はデータアクションなし | §5.2、Bicep のロール割り当て |
| D9 | CPU／メモリ 1 vCPU／2 GiB | 組み合わせは固定 7 段階（0.25/0.5Gi〜16/32Gi）。azd では code モードでも `container.resources` で指定（公式サンプル 05-workflows は 0.5/1Gi） | §6.6、P- |
| D10 | ソースコードデプロイの依存取得経路（Q-07） | 公式の外向き許可リストは `mcr.microsoft.com`、`*.login.microsoft.com`（＋App Insights、Agent 365）。**PyPI は列挙されていない** → `remote_build` がどこから PyPI を取得するかは依然【要確認】。NAT で全外向き許可なので現構成では阻害要因は少ない【推測】 | IC-05 |
| D11 | アイドルタイムアウト 15 分（範囲 2〜240 分） | 一致。azd では `sessionConfiguration.idleTimeoutSeconds`（120〜14,400 秒、既定 900） | P- |

---

## 1. Q-15：Python パッケージ・MAF API・エントリポイント

### 1.1 結論：パッケージと版（PyPI、2026-12-20 時点）

| パッケージ | 最新版 | 公開日 | 状態 | 用途 |
|---|---|---|---|---|
| `agent-framework-foundry-hosting-responses` | **1.0.0rc2** | 2026-12-18 | RC | `ResponsesHostServer`／`ResponsesWorkflowHostServer` |
| `agent-framework-foundry-hosting` | 1.0.0rc1 | 2026-12-15 | RC | 共有（状態ストア、ID、同意）。上記が `==1.0.0rc1` で依存 |
| `agent-framework-foundry` | 2.1.0 | 2026-12-15 | GA | `FoundryChatClient`。依存 `agent-framework-core<2,>=1.28.0`、`azure-ai-projects<3,>=2.2.0`、`mcp<3,>=2.2.0` |
| `agent-framework-core` | 1.29.0 | 2026-12-18 | GA | Workflow／Executor／`MCPStreamableHTTPTool`／observability |
| `agent-framework`（メタ） | 1.29.0 | 2026-12-18 | GA | `agent-framework-core[all]` を導入（重いので不要） |
| `agent-framework-openai` | 1.19.1 | 2026-12-18 | GA | `FoundryChatClient` の基底 |
| `azure-ai-agentserver-core` | 2.4.0 | 2026-12-17 | GA | ホスト基盤（OpenTelemetry distro 同梱） |
| `azure-ai-agentserver-responses` | 2.5.0 | 2026-12-17 | GA | Responses プロトコル |
| `azure-ai-projects` | 2.12.1 | 2026-12-16 | GA | SDK デプロイ（2.3.0 以降が必須） |
| `mcp` | 2.4.0 | 2026-12-18 | GA | MCP Python SDK |
| （参考）`agent-framework-foundry-hosting-invocations` | 1.0.0rc1 | 2026-12-15 | RC | 不採用 |
| （参考）`azure-ai-agentserver-agentframework` | 1.0.0b17 | 2026-03-16 | 旧 | **使わない**（`agent-framework-core<=1.0.0rc3` 固定の旧系） |
| （参考）`agent-framework-azure-ai` | 1.0.0rc6 | 2026-03-30 | 旧 | **使わない**（`agent-framework-foundry` に置換） |

根拠：
- https://pypi.org/pypi/agent-framework-foundry-hosting-responses/json ほか各パッケージの JSON API（2026-12-20）
- https://learn.microsoft.com/agent-framework/hosting/foundry-hosted-agent （「Python Foundry Hosting Responses and Invocations packages are release candidates … Hosted Agents … generally available」、パッケージ表）（2026-12-20）
- https://github.com/microsoft/agent-framework/blob/main/python/packages/foundry_hosting/MIGRATION.md （pre-RC→RC 移行。`agent-framework-foundry-hosting` は共有コアになりプロトコル別パッケージに置換）（2026-12-20）

`requirements.txt` の推奨（`remote_build` 用。直接依存を固定）：

```text
agent-framework-core==1.29.0
agent-framework-foundry==2.1.0
agent-framework-foundry-hosting-responses==1.0.0rc2
azure-identity
azure-keyvault-secrets
```

- 【推測】`azure-identity`／`azure-keyvault-secrets` の版は構築時に PyPI で確認して固定。推移的依存まで固定する場合は `bundled` 用にロックファイルを別途生成
- 【事実】公式はスキャン整合のため `remote_build` でも直接・推移的依存の版をロックすることを推奨（deploy-hosted-agent-code「Security updates」）

### 1.2 結論：ワークフローの公開方式（エントリポイント）

- 【事実】ネイティブ Workflow は **`ResponsesWorkflowHostServer(workflow=<factory>, parse_input=<callable>)`** でホスト。`workflow` は**リクエストを受け取るファクトリ**（毎回新しいグラフ・Executor・エージェント・クライアント・ツールを生成）。ワークフロー名と Executor ID は固定（チェックポイント復元のため）
- 【事実】`ResponsesHostServer`（エージェント用ホスト）は `WorkflowAgent`（`workflow.as_agent()`）を拒否。foundry-samples の `05-workflows`（`as_agent()`＋`from agent_framework_foundry_hosting import ResponsesHostServer`）は **RC 以前の書き方で、最新パッケージでは動かない**【事実：MIGRATION.md の表】
- 【事実】MCP 接続・資格情報などリクエスト ID を持つ資源はファクトリ内で生成（プロセス共有の MCP 接続は先行リクエストの ID を保持し得る）
- 【事実】ワークフロー出力は `ctx.yield_output(str)` でテキストとして Responses に返る（`_responses_workflow.py` が `str`／`AgentResponse`／`ChatResponse`／`Message` を変換）
- 【事実】`ResponsesWorkflowHostServer` の `checkpoint_store_provider` 既定は `CheckpointStoreProvider`

最小コード例（公式サンプル `python/samples/04-hosting/foundry-hosted-agents/responses/workflows/main.py`、タグ `python-1.29.0` と main で同一。抜粋そのまま）：

```python
from agent_framework import (
    Agent,
    AgentExecutor,
    AgentExecutorRequest,
    Executor,
    Message,
    Workflow,
    WorkflowBuilder,
    WorkflowContext,
    handler,
)
from agent_framework.foundry import (
    CheckpointStoreProvider,
    FoundryChatClient,
    InvalidHostedRequest,
    ResponsesRequest,
    ResponsesWorkflowHostServer,
    WorkflowTurn,
)
from azure.identity import DefaultAzureCredential
...
class StartExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id="start")

    @handler
    async def start(self, request: SloganRequest, ctx: WorkflowContext[AgentExecutorRequest, str]) -> None:
        ctx.set_state("slogan_style", request.style)
        await ctx.send_message(
            AgentExecutorRequest(
                messages=[
                    Message("user", f"Create a {request.style} slogan for {request.topic}."),
                ]
            )
        )


def build_workflow(request: ResponsesRequest) -> Workflow:
    """Build fresh graphs, executors, agents, clients, and credentials with stable graph IDs."""
    start = StartExecutor()
    writer = AgentExecutor(
        SloganAgent("writer", "Write one short slogan for the supplied topic and style."),
        id="writer",
        context_mode="last_agent",
    )
    ...
    return (
        WorkflowBuilder(name="slogan-workflow-v1", start_executor=start, output_from=[formatter])
        .add_edge(start, writer)
        .add_edge(writer, legal)
        .add_edge(legal, formatter)
        .build()
    )


def parse_input(request: ResponsesRequest) -> WorkflowTurn[SloganRequest]:
    """Parse only this turn's Responses text; history and checkpoint selection belong to the host."""
    try:
        slogan_request = SloganRequest.model_validate_json(request.get_input_text() or "")
    except ValidationError as ex:
        # InvalidHostedRequest becomes a caller-visible `invalid_prompt`; other exceptions are `server_error`.
        raise InvalidHostedRequest(
            'Input must be JSON text such as {"topic": "an electric SUV", "style": "retro"}.'
        ) from ex
    return WorkflowTurn(input=slogan_request)


def main() -> None:
    load_dotenv()
    ResponsesWorkflowHostServer(
        workflow=build_workflow,
        parse_input=parse_input,
        checkpoint_store_provider=CheckpointStoreProvider(
            allowed_checkpoint_types=[f"{SloganRequest.__module__}:{SloganRequest.__qualname__}"],
        ),
    ).run()
```

出典：https://github.com/microsoft/agent-framework/blob/python-1.29.0/python/samples/04-hosting/foundry-hosted-agents/responses/workflows/main.py （2026-12-20）

本件への当てはめ【推測：実装方針】：
- `parse_input` はプレイグラウンドの自由文を受けるため `WorkflowTurn(input=request.get_input_text())`（`str`）とする。入力型を Pydantic モデルにする場合は `allowed_checkpoint_types` に登録
- E1→E2→E3 は `Executor` サブクラス＋`@handler`、`ctx.send_message()` で次へ、E3 で `ctx.yield_output(markdown)`。`WorkflowBuilder(name=..., start_executor=e1, output_from=[e3]).add_edge(e1, e2).add_edge(e2, e3).build()`
- E2a・E3 のモデル呼び出しは `Agent(client=FoundryChatClient(...))` を Executor 内で `await agent.run(...)`、または `AgentExecutor` を使う（どちらも公式パターン）

WorkflowBuilder／WorkflowContext のシグネチャ（`python-1.29.0` のソース）：

```python
class WorkflowBuilder:
    def __init__(
        self,
        max_iterations: int = DEFAULT_MAX_ITERATIONS,
        name: str | None = None,
        description: str | None = None,
        *,
        start_executor: Executor | SupportsAgentRun,
        checkpoint_storage: CheckpointStorage | None = None,
        output_from: list[Executor | SupportsAgentRun] | Literal["all"] | None = _MISSING,
        intermediate_output_from: _IntermediateOutputSelection = _MISSING,
        output_executors: list[Executor | SupportsAgentRun] | None = _MISSING,
    ):
# WorkflowContext
    async def send_message(self, message: OutT, target_id: str | None = None) -> None:
    async def yield_output(self, output: W_OutT) -> None:
    def get_state(self, key: str, default: Any = None) -> Any:
    def set_state(self, key: str, value: Any) -> None:
```

出典：https://github.com/microsoft/agent-framework/blob/python-1.29.0/python/packages/core/agent_framework/_workflows/_workflow_builder.py 、同 `_workflow_context.py`（2026-12-20）

### 1.3 結論：Foundry のモデルを呼ぶクライアント

- 【事実】`agent_framework.foundry.FoundryChatClient`（パッケージ `agent-framework-foundry`）。**OpenAI Responses API をプロジェクト経由で使う**クライアント
- 【事実】主な引数：`project_endpoint`（または環境変数 `FOUNDRY_PROJECT_ENDPOINT`）、`model`（または `FOUNDRY_MODEL`）、`credential`、`project_client`、`default_headers`、`timeout` ほか
- 【事実】hosted では `FOUNDRY_MODEL` を設定しない（`FOUNDRY_` 予約）。公式例は `model=os.environ.get("FOUNDRY_MODEL") or os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]`

```python
client = FoundryChatClient(
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    model=os.environ.get("FOUNDRY_MODEL") or os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
    credential=DefaultAzureCredential(),
)
```

出典：https://learn.microsoft.com/agent-framework/hosting/foundry-hosted-agent 、https://github.com/microsoft/agent-framework/blob/python-1.29.0/python/packages/foundry/agent_framework_foundry/_chat_client.py （2026-12-20）

### 1.4 結論：`MCPStreamableHTTPTool` とコードからの直接呼び出し

- 【事実】コンストラクタ（`python-1.29.0`、抜粋）：

```python
class MCPStreamableHTTPTool(MCPTool):
    def __init__(
        self,
        name: str,
        url: str | None = None,
        *,
        tool_name_prefix: str | None = None,
        load_tools: bool = True,
        parse_tool_results: Callable[[types.CallToolResult], str | list[Content]] | None = None,
        load_prompts: bool = True,
        ...
        request_timeout: int | None = _MCP_DEFAULT_READ_TIMEOUT_SECONDS,   # 既定 30 秒
        ...
        allowed_tools: Collection[str] | None = None,
        ...
        http_client: httpx2.AsyncClient | None = None,
        static_headers: Mapping[str, str] | None = None,
        header_provider: Callable[[dict[str, Any]], dict[str, str]] | None = None,
        ...
        tool_result_content: MCPToolResultContentMode = "structured_first",
        **kwargs: Any,
    ) -> None:
```

- 【事実】ヘッダー指定：固定値は `static_headers`（`url` と同一オリジンにのみ付与、クロスオリジンのリダイレクトで除去）。実行時 kwargs 依存は `header_provider`。独自 `http_client` を渡す場合はオリジン制限を自分で実装する必要あり（漏えい注意）→ **`static_headers` を推奨**
- 【事実】LLM を介さない直接呼び出し：`async def call_tool(self, tool_name: str, **kwargs) -> str | list[Content]`。`load_tools=True` が前提（False だと例外）。kwargs は**サーバーが宣言した `inputSchema.properties` に絞り込まれる**（`sql` がツール定義にあること）。既定パーサーは `list[Content]` を返す
- 【事実】`async with tool:` で接続、`close()` で切断。`request_timeout=None` で無効化可

本件の E2b（コード例）【推測：上記 API からの組み立て。未実行】：

```python
async with MCPStreamableHTTPTool(
    name="snowflake",
    url=os.environ["SNOWFLAKE_MCP_URL"],
    static_headers={"Authorization": f"Bearer {pat}"},
    load_prompts=False,
    allowed_tools=[sql_tool_name],
    request_timeout=50,
) as mcp:
    result = await mcp.call_tool(sql_tool_name, sql=validated_sql)
```

- 【推測】Snowflake 管理 MCP がプロンプト一覧に未対応の場合に備え `load_prompts=False`
- 【事実】ホストのファクトリ方針に従い、MCP ツールはリクエストごとに生成（PAT 文字列のプロセス内キャッシュは可）

出典：https://github.com/microsoft/agent-framework/blob/python-1.29.0/python/packages/core/agent_framework/_mcp.py （L4598〜、`call_tool` L3976〜）（2026-12-20）

### 1.5 既存設計との差分・【要確認】

- 差分：D1、D2、D4（§0）
- 【要確認】`ResponsesWorkflowHostServer` で `str` 入力・`str` 出力のときプレイグラウンドの表示が期待どおりか（IC-06）
- 【要確認】`agent-framework-foundry-hosting-responses` は RC。構築日に PyPI を再確認し版を固定（RK-08）

---

## 2. ソースコードデプロイの定義ファイル（azd／SDK）

### 2.1 結論：azd

| 項目 | 内容 |
|---|---|
| azd 本体 | 1.37.0 以上 |
| 拡張 | **`azure.ai.agents`**（`azd ai agent`、`azure.ai.agent` ホスト）1.0.0-beta.22 以上、**`azure.ai.projects`**（`azure.ai.project` ホスト）1.0.0-beta.15 以上。まとめて入れるなら `azd ext install microsoft.foundry`（メタパッケージ） |
| 定義ファイル | **`azure.yaml` 1 ファイル**（`agent.yaml`／`agent.manifest.yaml` は非推奨） |
| 初期化 | `azd ai agent init --no-prompt --project-id "<project-resource-id>" --deploy-mode code --runtime python_3_13 --entry-point main.py`（`--dep-resolution remote_build|bundled` 任意） |
| デプロイ | `azd deploy`（または `azd up`）。既存プロジェクトは `azure.ai.project` サービスの `endpoint` 指定または `init --project-id` で再利用 |
| Dockerfile | 不要（code モード。Docker も不要） |
| ACR | code モードは不要。private networking 指定時の自動 ACR 作成は非対応 → code モードが前提 |
| 実行場所 | PNA 無効後は VNet 内（踏み台）から `azd deploy`（ARM は届くがデータプレーンは 403／接続拒否） |
| デプロイ後の出力 | azd 環境に `AGENT_<SERVICE>_NAME`、`_VERSION`、`_ENDPOINT`、`_RESPONSES_ENDPOINT` を書き込み。`azd ai agent show` で確認 |

`azure.yaml` 例（公式サンプル `foundry-samples/.../agent-framework/responses/05-workflows/azure.yaml`。code モード）：

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/Azure/azure-dev/main/schemas/v1.0/azure.yaml.json

requiredVersions:
  azd: '>=1.27.1'
  extensions:
    azure.ai.agents: '>=1.0.0-beta.9'
name: agent-framework-workflows-responses
services:
  ai-project:
    host: azure.ai.project
    deployments:
      - name: gpt-5.4-mini
        model:
          format: OpenAI
          name: gpt-5.4-mini
          version: '2026-03-17'
        sku:
          name: GlobalStandard
          capacity: 10
  agent-framework-workflows-responses:
    host: azure.ai.agent
    ...
    project: src/agent-framework-workflows-responses
    language: python
    codeConfiguration:
      runtime: python_3_13
      entryPoint: main.py
    uses:
      - ai-project
    kind: hosted
    name: agent-framework-workflows-responses
    description: An Agent Framework workflow hosted by Foundry.
    protocols:
      - protocol: responses
        version: 2.0.0
    env:
      PYTHONNOUSERSITE: "1"
      AZURE_AI_MODEL_DEPLOYMENT_NAME: ${AZURE_AI_MODEL_DEPLOYMENT_NAME}
    container:
      resources:
        cpu: '0.5'
        memory: 1Gi
infra:
  provider: microsoft.foundry
```

出典：https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/hosted-agents/agent-framework/responses/05-workflows/azure.yaml （2026-12-20）。※同サンプルの `main.py` は RC 前の API（§1.2）なのでコードは流用しない

`azure.yaml` リファレンスの要点（https://learn.microsoft.com/azure/foundry/agents/concepts/azure-yaml-reference 、2026-12-20）：

```yaml
requiredVersions:
    azd: ">=1.37.0"
    extensions:
        azure.ai.agents: ">=1.0.0-beta.22"
        azure.ai.projects: ">=1.0.0-beta.15"
```

```yaml
codeConfiguration:
    runtime: python_3_13
    entryPoint: main.py
    dependencyResolution: remote_build
```

- `entryPoint` は統一 `azure.yaml` ではファイル名 1 つ（azd がランタイムと組み合わせる）。how-to 側の例には `entryPoint: [python, main.py]` の配列表記もあり、表記ゆれ【要確認：azd 拡張の版で受理形式を確認】
- `dependencyResolution` 省略時は `remote_build`
- `language`：code モードは `python`、container モードは `docker`
- `sessionConfiguration.idleTimeoutSeconds`：120〜14,400、既定 900
- `azure.ai.project` の `endpoint`：既存プロジェクトに接続（指定時は新規作成しない）。`network`（`peSubnet`／`agentSubnet`／`dns`）は azd でネットワークを作る場合の設定 → **本件は Bicep で作るため使わない**【推測：設計方針】
- `azd down` は「その環境がプロジェクトを作った場合のみ RG を削除」。既存プロジェクト接続時は何も消さない

本件向け `azure.yaml` 骨子【推測：上記の組み合わせ。未検証】：

```yaml
name: fdylab-agent
requiredVersions:
  azd: ">=1.37.0"
  extensions:
    azure.ai.agents: ">=1.0.0-beta.22"
    azure.ai.projects: ">=1.0.0-beta.15"
services:
  ai-project:
    host: azure.ai.project
    endpoint: ${FOUNDRY_PROJECT_ENDPOINT_URL}   # Bicep で作成済みのプロジェクト。変数名は FOUNDRY_ 以外の azd 環境変数でも可
  agent-fdylab-sql:
    host: azure.ai.agent
    project: app/workflow
    language: python
    kind: hosted
    name: agent-fdylab-sql
    uses:
      - ai-project
    codeConfiguration:
      runtime: python_3_13
      entryPoint: main.py
      dependencyResolution: remote_build
    protocols:
      - protocol: responses
        version: 2.0.0
    env:
      PYTHONNOUSERSITE: "1"
      AZURE_AI_MODEL_DEPLOYMENT_NAME: ${AZURE_AI_MODEL_DEPLOYMENT_NAME}
      KEY_VAULT_URI: ${KEY_VAULT_URI}
      SNOWFLAKE_PAT_SECRET_NAME: snowflake-pat
      SNOWFLAKE_MCP_URL: ${SNOWFLAKE_MCP_URL}
      SNOWFLAKE_MCP_SQL_TOOL: ${SNOWFLAKE_MCP_SQL_TOOL}
      SQL_MAX_ROWS: "100"
      WORKFLOW_TIMEOUT_SEC: "240"
      WORKFLOW_MODE: sql
      ENABLE_SENSITIVE_DATA: "false"
    container:
      resources:
        cpu: "1"
        memory: 2Gi
    sessionConfiguration:
      idleTimeoutSeconds: 900
```

- 【要確認】`endpoint` に `${VAR}` 展開が効くか（リファレンスは `${VAR}` を全体で解決と記載。init `--project-id` 指定時の生成内容を IC-05 で確認）
- 【事実】環境変数は最大 77 個、名前は英字／`_` 始まりの英数字と `_` のみ、値は文字列

### 2.2 結論：SDK（`azure-ai-projects` 2.3.0 以降）

出典：https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code （2026-12-20）。抜粋そのまま：

```python
created = project.agents.create_version_from_code(
    agent_name=AGENT_NAME,
    definition=HostedAgentDefinition(
        cpu="1",
        memory="2Gi",
        code_configuration=CodeConfiguration(
            runtime="python_3_13",
            entry_point=["python", "main.py"],
            dependency_resolution="remote_build",
        ),
        protocol_versions=[
            ProtocolVersionRecord(protocol="responses", version="2.0.0")
        ],
        environment_variables={
            "AZURE_AI_MODEL_DEPLOYMENT_NAME": "gpt-5.4-mini",
            "PYTHONNOUSERSITE": "1",
        },
    ),
    code=(ZIP_PATH.name, code_zip_bytes, "application/zip"),
    code_zip_sha256=code_zip_sha256,
    description="Hello-world code agent",
)
```

- ポーリング：`project.agents.get_version(agent_name=..., agent_version=...)["status"]` が `creating`→`active`／`failed`（`error.code`／`error.message` に pip の失敗行）
- 呼び出し：`project.get_openai_client(agent_name=AGENT_NAME).responses.create(input=...)`
- zip は**ルート直下にフラット**（`main.py`、`requirements.txt`、bundled なら `packages/`）。上限 250 MB
- bundled の依存作成（Windows 踏み台の例、公式そのまま）：

```cmd
pip install -r requirements.txt --target packages --platform manylinux2014_x86_64 --python-version 3.13 --implementation cp --only-binary=:all:

tar -a -c -f agent-code.zip main.py requirements.txt packages
```

- REST：`POST {endpoint}/agents?api-version=v1`（multipart：`metadata` を先、`code` を後。ヘッダー `x-ms-agent-name`、`x-ms-code-zip-sha256`）。トークンは `az account get-access-token --resource https://ai.azure.com`
- 更新は同じ multipart を `POST {endpoint}/agents/{name}`。zip の SHA と定義が同一なら新バージョンを作らない（内容アドレス型）
- 【事実】`remote_build` で 10 分超 `creating` のままなら `bundled` に切り替えが公式の対処

### 2.3 CPU／メモリ（サンドボックスサイズ）

| CPU | メモリ |
|---|---|
| 0.25 | 0.5 GiB |
| 0.5 | 1 GiB |
| 1 | 2 GiB |
| 2 | 4 GiB |
| 4〜16 | 8〜32 GiB |

出典：https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents#sandbox-sizes （2026-12-20）。課金は割り当て量×稼働時間（アイドルタイムアウトまで課金）

### 2.4 既存設計との差分・【要確認】

- 差分：D5、D9、D11。`azd ai agent init`／`deploy`／`up` は設計どおり。拡張名の表記ゆれ（Q-15）は **`azure.ai.agents`（拡張 ID）／`azure.ai.agent`（azure.yaml の host 値）／`microsoft.foundry`（メタ）** で解消
- 【要確認】`entryPoint` の文字列／配列の受理（azd 拡張の版依存）

---

## 3. 環境変数（プラットフォーム注入・予約）

### 3.1 結論

| 変数 | 注入 | 内容 |
|---|---|---|
| `FOUNDRY_PROJECT_ENDPOINT` | ○ | プロジェクトエンドポイント（`azure.yaml` に宣言しない） |
| `FOUNDRY_PROJECT_ARM_ID` | ○ | プロジェクトの ARM ID |
| `FOUNDRY_AGENT_NAME`／`FOUNDRY_AGENT_ID`／`FOUNDRY_AGENT_VERSION` | ○ | エージェント情報 |
| `FOUNDRY_AGENT_SESSION_ID` | ○ | セッション ID |
| `FOUNDRY_HOSTING_ENVIRONMENT` | ○ | Foundry 上で `1` |
| `FOUNDRY_AGENT_DEFAULT_INSTANCE_CLIENT_ID`／`FOUNDRY_AGENT_INSTANCE_CLIENT_ID`／`FOUNDRY_AGENT_BLUEPRINT_CLIENT_ID` | ○ | Agent ID のクライアント ID（トークンサービスの ID 選択用） |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | ○（**プロジェクトに App Insights 接続がある場合のみ**） | 予約。上書き不可 |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | △ | 自前の OTLP コレクター用（ユーザー設定可） |
| `PORT`（8088）、`HOME`（`/home/session`）、`SSE_KEEPALIVE_INTERVAL`（15） | ○ | 予約 |
| `PYTHONNOUSERSITE` | ○（新規サンドボックスで `1` に強制） | 自分の設定にも `"1"` を入れる（公式推奨） |
| `IDENTITY_ENDPOINT`／`IDENTITY_HEADER` | ○ | トークンサービス（上書き禁止）【事実：own-AKS のトラブルシュート記載。managed hosted でも同方式と推測】 |
| `SSL_CERT_FILE`／`REQUESTS_CA_BUNDLE`／`GRPC_DEFAULT_SSL_ROOTS_FILE_PATH`／`NODE_EXTRA_CA_CERTS` | ○（egress 検査時に CA バンドル） | **上書き・固定しない**。CA は約 30 日でローテーション |

- 予約名（設定すると失敗し得る）：`FOUNDRY_*`、`AGENT_*`、`PORT`、`HOME`、`SSE_KEEPALIVE_INTERVAL`、`WS_KEEPALIVE_INTERVAL`、`APPLICATIONINSIGHTS_CONNECTION_STRING`、`APPLICATIONINSIGHTS_AUTH_MODE`
- Python は `requests` 等で `verify=certifi.where()` を固定しない（`httpx`／`requests` の既定挙動を使う）

根拠：
- https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-env-variables （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-token-service#identity-selection （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails#network-egress-controls （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-telemetry （2026-12-20）

### 3.2 既存設計との差分

- D3、D4。§6.6 の表から `APPLICATIONINSIGHTS_CONNECTION_STRING` 行を削除し、「プロジェクトの App Insights 接続で注入」に置換
- §6.6 の TLS 方針（`SSL_CERT_FILE`／`REQUESTS_CA_BUNDLE` を尊重）は公式と一致

---

## 4. Q-19：hosted agent の実行 ID

### 4.1 結論

- 【事実】**エージェントごとの Microsoft Entra Agent ID（instance identity）**。エージェント作成時に専用の agent blueprint と既定インスタンスの ID が作られ、**新バージョンでも同じ ID を保持**（付与したロールは後続バージョンにも有効）
- 【事実】プロジェクト MI はエージェントのコードから使えない。コードは `DefaultAzureCredential`（内部の `ManagedIdentityCredential`）でトークンサービスから Agent ID のトークンを取得。`WorkloadIdentityCredential` は不可
- 【事実】新規 Agent ID には RBAC が自動付与されない（Key Vault 等は手動）
- 【事実】取得方法：
  - azd：`azd ai agent show -o json` の `.instance_identity.principal_id`
  - Python SDK：`project_client.agents.get(agent_name="...").instance_identity["principal_id"]`
  - REST：`GET {project_endpoint}/agents/{name}?api-version=v1`（リソース `https://ai.azure.com`）の `instance_identity.principal_id`
- 【事実】割り当ては `--assignee-object-id` と `--assignee-principal-type ServicePrincipal` を使う（Graph 参照問題の回避）。反映に 5〜10 分見込む

```bash
az role assignment create \
    --assignee-object-id "$AGENT_IDENTITY" \
    --assignee-principal-type ServicePrincipal \
    --role "Key Vault Secrets User" \
    --scope "<key-vault-resource-id>"
```

（上記はストレージ向け公式例のロール・スコープを Key Vault に置換したもの【推測】。PowerShell は `(azd ai agent show -o json | ConvertFrom-Json).instance_identity.principal_id`）

- 【事実】モデル呼び出しは**ロール不要**（暗黙アクセス：プロジェクトエンドポイントの Responses API＋セッションストレージ）。Chat Completions・アカウントレベル端点は 401 → `FoundryChatClient`（Responses）なら不要
- 【事実】Entra 認証の App Insights 取り込み（接続の authType=`ProjectManagedIdentity`）を使う場合のみ、Agent ID に **Monitoring Metrics Publisher** が必要。ApiKey（接続文字列）方式なら不要

根拠：
- https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-token-service （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#retrieve-the-agent-identity-for-role-assignments （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-permissions#agent-access-beyond-defaults （2026-12-20）
- https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/hosted-agents/agent-framework/responses/10-downstream-azure/README.md （2026-12-20）
- https://learn.microsoft.com/azure/foundry/observability/how-to/trace-ingestion-entra-authentication （2026-12-20）

### 4.2 既存設計との差分

- D6、D7。§5.2「エージェントのデプロイ後に付与」は**正しい**（ID はエージェント作成時に生成されるため Bicep で事前付与不可）。§5.2 の「実行 ID がプロジェクト MI と判明した場合は Bicep に切替」は不要になる
- 再デプロイ（新バージョン）では再付与不要。**エージェントを削除・再作成すると新 ID** になり再付与が必要【推測：「作成時に生成」からの推論】
- 【要確認】Key Vault（PE）へ Agent ID トークンで到達できるか（Q-08、IC-07）

---

## 5. Q-20：学習者に必要なロール

### 5.1 結論

| 操作 | 必要ロール（公式） | 本件の推奨 |
|---|---|---|
| リソース作成・削除・パージ・ロール割り当て | Owner（または Contributor＋RBAC 管理者） | サブスクリプション Owner（既存） |
| エージェント作成・バージョン作成・更新 | Foundry User／Foundry Project Manager／Foundry Owner（プロジェクト） | **Foundry Project Manager（プロジェクト）**（公式のデプロイ要件。azd が Agent ID へのロール付与を行う場合に必要） |
| エージェント呼び出し（プレイグラウンド・Responses） | Foundry Agent Consumer（最小）／Foundry User 以上 | 上記で包含 |
| トレースの閲覧 | Owner／Contributor／Monitoring Reader（App Insights）。Foundry User はメトリックのみ | Owner で包含 |
| Key Vault シークレット投入 | Key Vault Secrets Officer（例：private CA 手順で「To upload secrets, Key Vault Secrets Officer」） | Key Vault Secrets Officer（Key Vault スコープ） |
| パージ | `deletedAccounts/delete`（Contributor ならサブスクリプションスコープ） | Owner で包含 |

- 【事実】Owner／Contributor はデータアクションを含まない（エージェント作成・呼び出し不可）
- 【事実】**Azure AI Developer は hosted agent には不十分**（Hub 用）
- 【事実】ロール改名：Foundry User＝旧 Azure AI User、Foundry Project Manager＝旧 Azure AI Project Manager ほか（ID は不変）
- 【事実】プロジェクト作成者が Foundry User を割り当てられる場合、作成者とプロジェクト MI に Foundry User（アカウントスコープ）が自動付与される

根拠：
- https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-permissions （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code#required-permissions （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/private-certificate-authority#prerequisites （2026-12-20）
- https://learn.microsoft.com/azure/ai-services/recover-purge-resources#purge-a-deleted-resource （2026-12-20）

### 5.2 既存設計との差分・【要確認】

- D8。§5.2 の学習者ロールを「Foundry Project Manager（プロジェクト）」に変更推奨（Foundry User でも作成・呼び出しは可。どちらにするかは設計判断）
- 【要確認】Bicep でプロジェクト作成時に学習者への Foundry User 自動付与が起きるか（デプロイ主体が学習者の場合）。重複割り当ては Bicep 側で避ける

---

## 6. Q-02／Q-03／Q-07：VNet 注入・PNA 無効での制約

### 6.1 結論

| 論点 | 結果 | 区分 |
|---|---|---|
| hosted agent と VNet 注入 | サポート。注入はアカウント作成時のみ（後付け不可） | 【事実】 |
| PNA 無効で azd／SDK を実行する場所 | VNet 内（踏み台）。公式も「Bastion／jump host で azd を実行」を明記 | 【事実】 |
| 自動作成 ACR | private networking では非対応 → code モードか既存イメージ | 【事実】 |
| ソースコードデプロイの外向き要件 | `mcr.microsoft.com`、`*.login.microsoft.com`。トレース用に App Insights 取り込み端点、Agent 365 有効時は `agent365.svc.cloud.microsoft` | 【事実】 |
| `remote_build` の PyPI 取得経路（Q-07） | 公式の許可リストに PyPI の記載なし。ビルドが委任サブネット経由か Microsoft 側かは不明。private CA は remote build に効かない（private feed は bundled を推奨） | 【要確認】（NAT で全外向き可のため、委任サブネット経由でも成功見込み【推測】） |
| プレイグラウンド（Q-03） | ネットワーク分離プロジェクトでは「private endpoint に到達できるクライアントからエージェントプレイグラウンドを使う」と公式記載（Preview Web アプリは 403）。hosted agent 専用の明記はない。azd deploy 出力に「Agent playground (portal)」リンクが出る | 【事実】＋hosted 固有は【要確認】（IC-06） |
| Basic＋注入＋hosted の同時成立（Q-02） | 3 者同時の明記は引き続きなし | 【要確認】（IC-01／IC-06） |
| PE アドレス | `192.168.0.0/24` は避ける（sandbox 内部網と重複） | 【事実】（現設計 10.1.1.0/24 で適合） |
| 委任サブネット名 | 63 バイト以内 | 【事実】（`snet-agent` で適合） |
| トラブルシュート | Foundry Reachability Analyzer、diagnostic agent（hosted で DNS/TCP/TLS/HTTP を検査） | 【事実】 |

根拠：
- https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks （templates／azd 両ピボット）（2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code#firewall-requirements-for-private-virtual-networks （2026-12-20）
- https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#troubleshooting （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/private-certificate-authority#known-limitations （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-hosted-agent-networking （2026-12-20）

### 6.2 既存設計との差分

- 大きな差分なし。D10（Q-07 は未解消のまま、許可リストの具体名を追記可能）

---

## 7. 削除・パージ・提供状況

### 7.1 結論

hosted agent の削除：

| 手段 | コマンド |
|---|---|
| azd | `azd ai agent delete agent-fdylab-sql --force --no-prompt`（バージョン単位は `--version 1`） |
| Python SDK | `project.agents.delete(agent_name=AGENT_NAME, force=True)`、`project.agents.delete_version(agent_name=..., agent_version=..., force=True)` |
| REST | `DELETE {endpoint}/agents/{name}?api-version=v1&force=true` |

- 【事実】アクティブ／未失効のアイドルセッションがあると `409`。`force=true` でセッションごと削除（取り消し不可）。セッションは 30 日無操作で自動削除
- 【事実】`azd down` は既存プロジェクトに接続した環境では**何も削除しない**（RG もエージェントも残る）→ 全削除は Bicep／az の RG 削除＋パージで行う
- 【推測】Foundry アカウントを削除すればエージェントも消えるため、全削除スクリプトでのエージェント個別削除は任意（Agent ID の Entra 上の後始末は【要確認】）

Foundry アカウントの削除・パージ：

```azurecli
az cognitiveservices account delete -n <account> -g <rg>
az cognitiveservices account purge -l japaneast -n <account> -g <rg>
# 代替（公式手順）
az resource delete --ids /subscriptions/{subscriptionId}/providers/Microsoft.CognitiveServices/locations/{location}/resourceGroups/{resourceGroup}/deletedAccounts/{resourceName}
```

- 【事実】`az cognitiveservices account purge`（必須 `--location`、`--name`、`--resource-group`）、`show-deleted`、`recover` が存在
- 【事実】パージ権限 `Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts/delete`（Contributor はサブスクリプションスコープ必須）
- 【事実】削除順：Foundry を削除→パージ→SAL（`legionservicelink`）の消滅確認→サブネット／VNet。`CanNotDelete` ロックは SAL 削除を阻害

提供状況：
- 【事実】hosted agent は Japan East で提供（Agents・Private VNet とも Yes）。Japan East の同時セッション既定上限 2,000
- 【事実】Japan West も Private VNet＝Yes（代替候補）

根拠：
- https://learn.microsoft.com/azure/foundry/agents/how-to/manage-hosted-agent#delete-an-agent （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code#clean-up-resources （2026-12-20）
- https://learn.microsoft.com/cli/azure/cognitiveservices/account?view=azure-cli-latest （purge）（2026-12-20）
- https://learn.microsoft.com/azure/ai-services/recover-purge-resources （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions （2026-12-20）
- https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents#limits,-pricing,-and-availability （2026-12-20）

### 7.2 既存設計との差分

- なし（V-22 と一致）。`azd down` が既存プロジェクトでは無効な点を 03_build に明記すること

---

## 8. OpenTelemetry／App Insights（MAF 側の設定）

### 8.1 結論

- 【事実】ホスティングライブラリ（`azure-ai-agentserver-*`）が OpenTelemetry distro を同梱し、**コードでのエクスポーター設定は不要**。`APPLICATIONINSIGHTS_CONNECTION_STRING`（プラットフォーム注入）があれば App Insights へ、`OTEL_EXPORTER_OTLP_ENDPOINT` があれば OTLP へも送る
- 【事実】`APPLICATIONINSIGHTS_CONNECTION_STRING` が注入されるのは**プロジェクトに App Insights 接続（監視）が構成されている場合のみ**
- 【事実】Bicep／ARM で接続を作る場合：`category: AppInsights`、`authType: ProjectManagedIdentity`（プロジェクト MI に Monitoring Metrics Publisher が必要、hosted の場合は Agent ID にも必要）または `ApiKey`（キー＝接続文字列全体）。接続文字列は `metadata.ApplicationInsightsConnectionString`
- 【事実】MAF はネイティブ計装（既定で有効）。スパン：`invoke_agent`、`chat`、`execute_tool`、MCP は `tools/call` クライアントスパン。`ENABLE_INSTRUMENTATION=false` で無効、`ENABLE_SENSITIVE_DATA` は既定 false（プロンプト本文を記録しない）
- 【事実】独自スパン：`from agent_framework import get_tracer` → `with get_tracer().start_as_current_span("fdylab.e1.glossary") as span: span.set_attribute(...)`（OpenTelemetry 標準の tracer を返す）
- 【事実】ローカルで `python main.py` 直接実行ではテレメトリは送られない（`azd ai agent run` 経由）
- 【事実】ポータルの Playground 横の **Traces** タブで会話・トレースを確認可能
- 【事実】hosted の公式サンプルは `ENABLE_SENSITIVE_DATA: 'false'` を `env` に明示

根拠：
- https://learn.microsoft.com/azure/foundry/agents/how-to/configure-hosted-agent-telemetry （2026-12-20）
- https://learn.microsoft.com/azure/foundry/observability/how-to/trace-ingestion-entra-authentication （2026-12-20）
- https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup （2026-12-20）
- https://github.com/microsoft/agent-framework/blob/main/python/samples/04-hosting/foundry-hosted-agents/responses/observability/README.md （2026-12-20）
- https://github.com/microsoft/agent-framework/blob/python-1.29.0/python/packages/core/agent_framework/observability.py （`get_tracer`、L1434〜）（2026-12-20）

### 8.2 既存設計との差分・【要確認】

- D3（接続の IaC 化が必須）。`authType` は KISS で **`ApiKey`（接続文字列）**を推奨【推測：ロール付与の追加が不要なため】。`ProjectManagedIdentity` を選ぶ場合はプロジェクト MI と Agent ID の両方に Monitoring Metrics Publisher
- 【要確認】テンプレート 11 が App Insights 接続を作るか（R2 担当と突き合わせ）
- 【要確認】独自スパンが `AppDependencies` に入るか（§10.3。OpenTelemetry の INTERNAL スパンは通常 `AppDependencies`【推測】）
- 【要確認】設計 §8.2 の `proxy_timeout`（約 300 秒）は本調査では一次情報を再確認していない

---

## 9. 残る【要確認】一覧（実機・構築時）

| ID 候補 | 内容 | 確認方法 |
|---|---|---|
| Q-02 | Basic＋VNet 注入＋hosted の同時成立 | IC-01／IC-06 |
| Q-03 | プレイグラウンドで hosted agent（ワークフローホスト）と対話できるか、`str` 入出力の表示 | IC-06 |
| Q-07 | `remote_build` の PyPI 取得経路（NAT 経由で成功するか） | IC-05。失敗時 `bundled` |
| Q-08 | Agent ID で Key Vault（PE）に到達 | IC-07 |
| Q-15 残 | RC 版の固定（構築日に PyPI 再確認）、azd の `entryPoint` 表記、`endpoint: ${VAR}` の展開 | 構築時 |
| 新規 | App Insights 接続を Bicep で作る方法（テンプレート 11 の有無）と注入の確認 | IC-06 後に `azd ai agent monitor`／Traces タブ |
| 新規 | エージェント削除・再作成時の Agent ID の扱い（Entra 上の残存） | 全削除時 |

---

## 改訂履歴

| 版 | 日付 | 内容 |
|---|---|---|
| 1.0 | 2026-12-20 | 初版 |
