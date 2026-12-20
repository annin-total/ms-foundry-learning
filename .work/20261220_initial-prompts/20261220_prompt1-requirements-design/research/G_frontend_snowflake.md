# 調査結果 G：フロントエンド選択肢と Snowflake 簡易構成（G-1〜G-3）

- 調査日：2026-12-20
- 既存調査（C_m365.md、D_snowflake.md）と重複する内容は結論のみ引用
- 凡例：【要確認】＝一次情報で裏取りできていない事項、【推測】＝根拠からの推論
- 注意：マイクロソフトの価格ページ（`www.microsoft.com/ja-jp/...`）は直接取得がタイムアウトしたため、検索結果の要約経由の値を含む。契約前に公式ページで再確認すること

---

## 1. G-1：フロントエンドの選択肢

### 1.1 結論表

| 選択肢 | 必要物 | 追加費用 | 手間 | 閉域との相性 | 判定 |
|---|---|---|---|---|---|
| (a) M365 Copilot Chat（無料版） | M365 の職場アカウント（Business Basic 等）、REST で公開 | M365 ライセンス費のみ。従量課金は不要（テナントデータ不使用時） | 中：REST 3 段（PATCH → publish）。管理者承認は `Shared`（Just you）なら不要 | ◎ 公式に PNA 無効＋`enable_m365_public_endpoint` をサポート（Activity ルートのみ公開） | 公式手順あり。ライセンス取得が最大の障壁 |
| (b) Teams | (a) と同じ | (a) と同じ | (a) と同じ手順 | (a) と同じ | **(a) と同一の公開操作で両方に出る**（別手順は不要） |
| (c) Foundry ポータルのプレイグラウンド | 踏み台 VM（Windows）＋Bastion。ブラウザーで `ai.azure.com` | M365 不要。VM と Bastion の時間課金のみ（既に D-07 で計画済み） | 小：公開作業なし | ◎ 公式に「VM＋Bastion からポータルとプレイグラウンドを確認」と記載 | 最小。M365 ライセンスが不要 |
| (d) 自作 Web | 閉域内に置くか、Foundry へ届く経路が必要 | App Service／Container Apps の時間課金、またはローカル PC なら 0 円 | 中〜大：コード＋認証＋経路 | △〜○：下記 1.3 参照 | 学習目的を広げる場合のみ |

### 1.2 根拠と詳細

| ID | 事実 | 区分 | 根拠 URL | 確認日 |
|---|---|---|---|---|
| G1-1 | ポータルの公開ダイアログ「Teams and Microsoft Copilot」は 1 回の公開で Teams と Microsoft Copilot の両方に出る。REST も同一 API（`microsoft365/publish`）。Teams だけ別手順にはならない | 公式 | https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot ／ https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot-virtual-network | 2026-12-20 |
| G1-2 | PNA 無効プロジェクトはポータル公開不可。REST＋`enable_m365_public_endpoint` が必須。「M365 は agent への private 接続を未サポート」と明記。プライベート側の管理 API は private のまま | 公式 | 同上 | 2026-12-20 |
| G1-3 | 公開スコープ `Shared`（Just you）は管理者承認不要・即時。`Tenant` は管理センターでの承認が必要 | 公式 | 同上 | 2026-12-20 |
| G1-4 | M365 側ライセンス：公開エージェントの利用に Copilot ライセンスは不要。Copilot Chat でカスタムエンジンエージェントは従量課金なしで利用可（共有テナントデータ未使用時） | 公式（C_m365.md §2.4 引用） | https://learn.microsoft.com/microsoft-365/copilot/extensibility/overview-custom-engine-agent | 2026-12-20（既存調査） |
| G1-5 | 閉域 Foundry のポータル／プレイグラウンド確認は、Windows VM＋Azure Bastion で Edge/Chrome から `ai.azure.com` を開く手順が公式にある | 公式 | https://learn.microsoft.com/azure/foundry/agents/how-to/foundry-iq-tutorial-private-inbound | 2026-12-20 |
| G1-6 | PNA 無効時、`azd up` 等のデータプレーン操作はパブリック PC から失敗する。VNet 内の踏み台・VPN からの操作が必要 | 公式 | https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks | 2026-12-20 |
| G1-7 | 閉域 Foundry の呼び出しは `<account>.services.ai.azure.com` が Private DNS で private IP に解決される必要がある。ローカル PC からは VPN／VNet 内クライアントが必要 | 公式 | 同上、https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-hosted-agent-networking | 2026-12-20 |

### 1.3 (d) 自作 Web の経路案

| 案 | 内容 | 利点 | 欠点 |
|---|---|---|---|
| d-1 踏み台 VM 上で Web を動かす | VM 内でローカル UI（Streamlit 等）を起動し、Foundry の `/responses` を private 経由で呼ぶ | 追加リソース 0。閉域のまま | 見た目は踏み台のブラウザー限定。(c) とほぼ同じ価値 |
| d-2 App Service＋VNet 統合 | Web を App Service に置き、VNet 統合で Foundry の PE へ到達 | 本格的な構成を学べる | App Service 課金、認証（Entra）設計が追加。リソースが増える |
| d-3 ローカル PC＋VPN | P2S VPN ゲートウェイを新設 | 手元で開発できる | VPN Gateway の時間課金と DNS 設計が増える。(c) より複雑 |
| d-4 Foundry をパブリック公開＋IP 制限 | 閉域を諦める | 簡単 | 本計画の主題（閉域）に反する |

- 「Foundry が閉域のとき、Web から Foundry へ届く経路が要る」は事実（G1-7）。経路なしの自作 Web は動かない
- 【推測】学習目的の最小構成は (c)。(a)/(b) は M365 ライセンスが取れる場合のみ追加

### 1.4 M365 ライセンス

| 項目 | 内容 | 区分 | 根拠 URL | 確認日 |
|---|---|---|---|---|
| Business Basic 日本価格 | ¥1,049／ユーザー／月（年払い・自動更新・税抜）。Microsoft 日本語ページの表示（検索要約経由） | 公式【要確認：ページ直接取得は不可】 | https://www.microsoft.com/ja-jp/microsoft-365/business/microsoft-365-business-basic | 2026-12-20 |
| 価格改定 | 2026-07-01 に商用 M365 の定価を改定。Business Basic は米国定価 $6 → $7.50（+25%）。旧価格は ¥899 前後（比較ページ表示） | 公式報道・検索要約 | https://www.microsoft.com/licensing/news/2026-M365-Packaging-Pricing-Updates ／ https://atmarkit.itmedia.co.jp/ait/articles/2512/24/news064.html | 2026-12-20 |
| 月払い・月契約 | Microsoft 直販の月払い／月契約の価格は取得できず。再販（ソフトバンク）の改定後：年契約の月払い 1,101 円、月間契約の月払い 1,259 円（税抜の想定）。月間契約は年契約月払い比で約 +14% | 再販価格【要確認】 | https://www.softbank.jp/business/service/cloud/microsoft-365/pdf/cidna-m365-20260701correctprice-notice.pdf | 2026-12-20 |
| 1 か月の無料試用 | Business Basic に試用版が現在あるかは取得できず | 【要確認】 | （公式の試用ページで確認） | — |
| Teams Essentials | ¥599／ユーザー／月（年払い・税抜）。2026-07 の改定対象外との報道。Exchange（メール）と Office アプリは含まない。Entra ID の職場アカウントは作成される | 検索要約【要確認】 | https://www.microsoft.com/ja-jp/microsoft-teams/essentials | 2026-12-20 |
| Essentials で足りるか | Teams 自体は使える。ただし Copilot Chat（無料）を Essentials で利用できるか、およびカスタムエンジンエージェントの動作は未確認 | 【要確認】【推測：Teams 経由のみなら足りる可能性が高い】 | — | — |
| M365 Developer Program サンドボックス | E5・25 ユーザー・最大 90 日、無料。ただし対象は Visual Studio Pro/Enterprise 契約者、ISV Success／MAICPP パートナー、Premier/Unified サポート契約者など。**個人の無条件取得は不可**。判定に数日〜数週間の場合あり。サンドボックスは**別テナント**になる | 公式 | https://learn.microsoft.com/office/developer-program/microsoft-365-developer-program ／ https://learn.microsoft.com/office/developer-program/microsoft-365-developer-program-get-started ／ https://learn.microsoft.com/office/developer-program/microsoft-365-developer-program-faq | 2026-12-20 |
| サンドボックス利用時の注意 | 別テナントになるため、Azure サブスクリプションと Entra テナントを揃える設計（D-01）と衝突する【推測：サンドボックステナント側で Azure サブスクリプションを作る必要が出る】 | 【推測・要確認】 | — | — |
| 学習での費用目安 | 1 ライセンス 1 か月（Business Basic）：年契約 1,049 円、月契約は約 1,200〜1,260 円（税抜）【推測：再販価格からの換算】。いずれも最短 1 か月分 | 【推測】 | 上記 | 2026-12-20 |

---

## 2. G-2：Snowflake の選択肢

### 2.1 結論表

| 項目 | 結論 | 区分 | 根拠 URL | 確認日 |
|---|---|---|---|---|
| トライアルで選べるエディション | サインアップ時にクラウド・リージョン・エディションを選択（作成後に変更不可）。Snowflake の案内は Enterprise 推奨。**Business Critical が選択肢にあるかは公式文書に明記なし** | 公式（選択可）／BC は【要確認】 | https://docs.snowflake.com/en/user-guide/admin-trial-account | 2026-12-20 |
| トライアル期間・残高 | 30 日または無償残高消化の早い方。額は公式文書に明記なし（400 USD は二次情報） | 公式／二次情報【要確認】 | 同上 | 2026-12-20 |
| クレジット単価（Azure Japan East、オンデマンド） | Standard 2.85／Enterprise 4.30／Business Critical 5.70 USD。発効 2026-12-18 | 公式（D_snowflake.md §2.6 引用） | Snowflake Service Consumption Table | 2026-12-20（既存調査） |
| 学習の試算（ウェアハウス 3 クレジット相当） | Standard 約 8.6 USD／Enterprise 約 12.9 USD／BC 約 17.1 USD。トライアル期間中は無償残高から消費 | 【推測】 | 同上 | 2026-12-20 |
| 管理 MCP サーバーのエディション条件 | 公式 MCP ドキュメントにエディション要件の記載なし。ただし Cortex 系ツールは AI 機能（トライアルは既定無効、カード登録で有効化）。`SYSTEM_EXECUTE_SQL` ツールの呼び出しロールには `SNOWFLAKE.CORTEX_USER` または `CORTEX_AGENT_USER` データベースロールが必要 | 公式／トライアルで MCP 自体が無効化されるかは【要確認】 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp | 2026-12-20 |
| BC が必要な機能 | 学習範囲（SQL 照会、PAT、ネットワークポリシー）に BC 限定機能は不要。Private Link 自体の BC 要件は D_snowflake.md を参照（Azure Private Link のセルフサービス構成可否は既存調査の【要確認】） | 【推測】 | https://docs.snowflake.com/en/user-guide/intro-editions | 2026-12-20 |
| トライアルの非対応機能 | External network access、Hybrid tables、Outbound private connectivity、Openflow、Duo MFA。**インバウンド Private Link の可否は記載なし** | 公式 | https://docs.snowflake.com/en/user-guide/admin-trial-account | 2026-12-20 |

### 2.2 Private Link なし（パブリック URL＋ネットワークポリシー）の注意点

| ID | 注意点 | 区分 | 根拠 URL |
|---|---|---|---|
| G2-1 | ネットワークポリシーがある場合、MCP クライアントの送信元 IP をネットワークルールで許可する必要がある。ブロックされると、認証情報が正しくても `invalid_client` と表示され原因がわかりにくい | 公式 | https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| G2-2 | サービスユーザーは、クライアント IP を許可するネットワークポリシーなしでは PAT を生成・使用できない。人のユーザーは PAT を生成できても認証には使えない | 公式 | 同上 |
| G2-3 | 認証は OAuth 推奨。PAT は最小権限ロールに制限。動的クライアント登録は非対応 | 公式 | 同上 |
| G2-4 | 閉域 Foundry の hosted agent からの送信元 IP：公開宛先へ出る場合、委任サブネットの送信を NAT Gateway または Azure Firewall 経由にし、その**パブリック IP を許可**する。許可リストは自分のネットワークから作り、サービスタグでは絞れない | 公式 | https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive |
| G2-5 | 結果として、Private Link なしでも**固定の送信元 IP（Firewall か NAT Gateway のパブリック IP）が 1 つ必要**。Firewall を日次削除すると IP が変わる可能性があり、ネットワークポリシーを更新する手間が出る【推測：パブリック IP を常設層に分離すれば固定可能】 | 公式（IP の考え方）／【推測】 | 同上 |
| G2-6 | 公式 MCP ドキュメントは、PrivateLink 環境でも SaaS クライアントにはパブリック URL を使うよう案内。トライアルの Private Link 構成可否が未確定のため、パブリック＋IP 制限は有力な代替 | 公式／【推測】 | 同上 |
| G2-7 | 簡易化の代償：Snowflake 向け通信が Azure → インターネット → Snowflake になる（TLS 保護済み）。IP 制限と PAT の最小権限で緩和。学習データはサンプル DB のみ | 【推測】 | — |

---

## 3. G-3：MCP 以外の選択肢（参考）

| 方式 | 内容 | 難易度 | 利点 | 欠点 | 根拠 |
|---|---|---|---|---|---|
| A. Snowflake 管理 MCP（`SYSTEM_EXECUTE_SQL`） | MAF の MCP クライアントから PAT で呼ぶ | 低〜中：Snowflake 側で `CREATE MCP SERVER`、ロール・PAT・ネットワークポリシー設定 | Snowflake・MCP の両方を体験できる。ツール定義が宣言的 | トライアルでの有効化は【要確認】。Snowflake 側の作業が増える | D_snowflake.md、https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-mcp |
| B. SQL API（REST） | MAF のツール関数から HTTPS で SQL を POST。認証は OAuth／キーペア JWT／WIF（PAT はトークン種別として言及あり、記載は薄い） | 中：関数を自作、非同期結果の取得処理、JWT 生成 | MCP やサーバー側オブジェクト不要 | ツール関数の実装・結果整形を自作。認証が JWT で面倒 | https://docs.snowflake.com/en/developer-guide/sql-api/index ／ https://docs.snowflake.com/en/developer-guide/sql-api/authenticating |
| C. Python コネクタ（snowflake-connector-python） | ツール関数内で接続・実行 | **低**：コード量が最小。ユーザー／パスワード＋MFA の扱いは学習用なら PAT かキーペアで回避 | 一番簡単で試行錯誤しやすい | hosted agent のコンテナにパッケージを入れる。MCP の体験は得られない。ネットワークは A/B と同条件（IP 許可が必要） | 【推測】（公式の簡易手順は未確認：https://docs.snowflake.com/en/developer-guide/python-connector/python-connector） |

- 【推測】A も B・C も Snowflake へのネットワーク経路条件は同じ（G2-1〜G2-5）。違いは「認証トークンの扱い」と「ツール定義の場所」のみ
- 【推測】C が最も簡単、A は MCP 学習が目的なら価値あり。Foundry が主題で Snowflake 学習は従なら C が妥当

---

## 4. 設計への示唆

| 論点 | 示唆 |
|---|---|
| フロントエンド | (c) を既定、(a)/(b) をオプション。(a)/(b) の最大障壁は M365 ライセンス（最短 1 か月分、1,049〜1,260 円程度）と、Developer Program が個人では取りにくい点 |
| Teams | (a) と同一手順。比較表では 1 行にまとめて「Teams 経由は追加手順なし」と書ける |
| 自作 Web | 閉域では経路が追加で必要（VM 内起動か App Service＋VNet 統合）。学習目的が広がるため将来拡張に留めるのが妥当【推測】 |
| Snowflake エディション | Standard で足りる見込み（Standard 2.85 USD は BC 5.70 USD の半額）。ただしトライアルで選べるか未確認 |
| Snowflake 接続 | パブリック＋ネットワークポリシーが簡単。Foundry の送信元は Firewall／NAT のパブリック IP 固定が前提（G2-4, G2-5） |

## 5. 【要確認】一覧

| # | 項目 | 確認方法 |
|---|---|---|
| 1 | Business Basic の月契約価格・1 か月試用の有無（Microsoft 直販） | Microsoft 365 管理センター／購入ページ |
| 2 | Teams Essentials で Copilot Chat／カスタムエンジンエージェントが使えるか | 実機または公式ライセンス表 |
| 3 | 個人が Developer Program サンドボックスを取得できるか | https://developer.microsoft.com/microsoft-365/profile |
| 4 | Snowflake トライアルで Business Critical／Standard が選べるか | signup.snowflake.com（JS 描画で未取得） |
| 5 | Snowflake トライアルで MCP サーバー（`SYSTEM_EXECUTE_SQL`）が AI 機能扱いで無効か | トライアル作成後に `CREATE MCP SERVER` を試行 |
| 6 | Snowflake SQL API で PAT が正式対応か | https://docs.snowflake.com/en/developer-guide/sql-api/authenticating（記載は薄い） |
| 7 | Firewall 割り当て解除後にパブリック IP が維持されるか | V-08（別調査） |

## 6. セルフチェック

- 既存調査（C、D）は結論のみ引用し、重複調査は避けた
- 価格はマイクロソフト公式ページの直接取得に失敗したため、検索要約と再販価格を含む。【要確認】を付けた
- Standard／Enterprise の単価は既存調査の Consumption Table の値。再取得はしていない
