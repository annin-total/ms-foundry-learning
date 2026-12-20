# 要件 §9.2 に追加する Q-（監督が集約。W-U が反映）

| Q- | 種別 | 内容 | 影響 R-／D- | 確認方法 | 関連 IC-／V- |
|---|---|---|---|---|---|
| Q-49 | 要確認 | azd のソースコードデプロイが zip 作成時に .gitignore 等で `glossary/`・`packages/` を除外するか（除外は直下 .gitignore に置き、app/workflow/.gitignore には書かない） | R-F02、R-F04／D-04、D-15 | B-50-03 で `azd ai agent code download` の zip を確認 | IC-05 |
| Q-50 | 要確認 | 予算の `startDate` が翌月以降の再 deploy で変わる場合に更新エラーになるか | R-N06／D-18 | 再 deploy 時の what-if。エラー時は予算を削除して再実行 | IC-02 |
| Q-51 | 要確認 | `a365LoggingEnabled`（API 2026-03-15-preview）を ARM が受理するか（Bicep の型定義にないため BCP037 を抑止） | R-N12／D-14 | what-if・初回作成。拒否時はプロパティを外して再実行 | IC-02 |
| Q-52 | 要確認 | hosted agent が暗黙作成するアカウント capability host が、アカウント削除をブロックするか | R-N03／D-09 | B-90-02 の結果 | IC-11 |
| Q-57 | 要確認 | Cost Management の query API の版・次元名（`MeterSubCategory`）とコストデータの反映遅延 | R-N04／D-18 | B-80-04 で実行・観察 | IC-10 |
| Q-58 | 推測 | `az group delete` の一括削除で ARM が依存順（PE・NIC・Bastion → VNet）を解決し 1 回で完了するか | R-N03／D-09 | B-90-02 の結果 | IC-11 |
| Q-59 | 要確認 | Azure ポータル・Foundry ポータルの画面名とパス（クォータ、削除済みリソースの管理、エージェントの削除）。CLI を正とする | R-N13／D-06 | 構築時に画面を確認 | IC-09 |

シート更新：P-NET-017（Deny-Agent-Inbound 100、送信元 snet-agent）、P-TOOL-002 の参照手順に B-10-08、RG タグ managedBy の P- 新設
| Q-53 | 要確認 | ローカル実行時の既定のチェックポイント保存先（`CheckpointStoreProvider`）がプロジェクトに接続できるか | R-F02／D-11 | B-50-02 のローカル実行 | IC-06 |

その他の docs 修正（W-U）：要件 §5.2 予備質問「1996 年の返品率」→ 1994 年（R/A は受領日 1995-06-17 以前のみ）。設計書 §5.4 順 3 を REST PUT（api-version=7.4、本文 value・attributes.exp、vault トークン）に。§12.4・§12.8 を destroy の実挙動（RG タグ検証、LA の force 削除、SAL 由来のみ再試行・最大 30 分、RG 一括削除）と 90_teardown.sql 既定（サービスユーザー無効化）、解約表現に合わせる。§8.5 SQL ガード（\ と引用符識別子の拒否、禁止リスト、LIMIT の包み方）、§4.3 NSG Deny-Agent-Inbound、§5.2 エージェントのロールはシークレット単位。verification-log の Q 範囲、静的検証の結果
シート（W-P）：P-RBAC-005 スコープ、code: CLOSE_TIMEOUT_SEC=5・TOOL_ERROR_FOR_MODEL_CHARS=300・ACTION_NARROW、script: PAT_SECRET_NAME・FAILURE_PREVIEW_CHARS=300、P-SF-035=ANY_REGION、P-KV-008 は REST 投入
